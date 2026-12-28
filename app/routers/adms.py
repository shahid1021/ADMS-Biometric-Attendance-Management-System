"""ZKTeco PUSH-compatible ADMS endpoints."""

from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import PlainTextResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.models.attendance import AttendanceRecord
from app.models.device_command import DeviceCommand
from app.models.device import Device
from app.models.employee import Employee
from app.schemas.attendance import AttendanceResponse
from app.schemas.device import DeviceResponse
from app.schemas.employee import EmployeeCreate, EmployeeResponse
from app.schemas.history import HistoryRequest, HistoryRequestResponse
from app.schemas.device_user import (
    DeviceUserRegistrationRequest,
    DeviceUserRegistrationResponse,
)
from app.services.adms_service import (
    ingest_attendance,
    next_device_command,
    queue_history_command,
    queue_user_registration_command,
    register_device,
)

router = APIRouter(tags=["ADMS PUSH"])
Database = Annotated[Session, Depends(get_db)]


@router.get("/iclock/cdata", response_class=PlainTextResponse)
def device_handshake(
    request: Request,
    db: Database,
    serial_number: Annotated[str, Query(alias="SN")],
) -> str:
    """Register a device during its standard ADMS check-in."""
    query = request.query_params
    register_device(
        db,
        serial_number,
        query.get("DeviceName"),
        query.get("platform"),
        query.get("firmwareversion") or query.get("pushver"),
    )
    return "GET OPTION FROM: ATTLOG Stamp=0"


@router.post("/iclock/cdata", response_class=PlainTextResponse)
async def receive_transactions(
    request: Request,
    db: Database,
    serial_number: Annotated[str, Query(alias="SN")],
    table: Annotated[str | None, Query()] = None,
) -> str:
    """Receive tab-separated ATTLOG transactions from a device."""
    device = register_device(db, serial_number, None, None, None)
    body = (await request.body()).decode("utf-8", errors="replace")
    if table and table.upper() != "ATTLOG":
        return "OK"
    ingest_attendance(db, device, body)
    return "OK"


@router.post("/iclock/devicecmd", response_class=PlainTextResponse)
async def device_command_result(
    db: Database,
    serial_number: Annotated[str, Query(alias="SN")],
) -> str:
    """Acknowledge command results reported by a device."""
    device = register_device(db, serial_number, None, None, None)
    command = db.scalar(
        select(DeviceCommand)
        .where(
            DeviceCommand.device_id == device.id,
            DeviceCommand.status == "delivered",
        )
        .order_by(DeviceCommand.delivered_at.desc(), DeviceCommand.id.desc())
    )
    if command is not None:
        command.status = "completed"
        db.commit()
    return "OK"


@router.get("/iclock/getrequest", response_class=PlainTextResponse)
def get_device_request(
    db: Database,
    serial_number: Annotated[str, Query(alias="SN")],
) -> str:
    """Answer a device polling request when no server command is pending."""
    device = register_device(db, serial_number, None, None, None)
    command = next_device_command(db, device)
    return command.command if command is not None else "OK"


@router.get("/iclock/ping", response_class=PlainTextResponse)
def device_ping(
    db: Database,
    serial_number: Annotated[str, Query(alias="SN")],
) -> str:
    """Acknowledge device connectivity checks."""
    register_device(db, serial_number, None, None, None)
    return "OK"


@router.post(
    "/api/devices/{serial_number}/history",
    response_model=HistoryRequestResponse,
)
def request_device_history(
    serial_number: str,
    history: HistoryRequest,
    db: Database,
) -> HistoryRequestResponse:
    """Queue a bounded historical ATTLOG download for a device."""
    device = db.scalar(select(Device).where(Device.serial_number == serial_number))
    if device is None:
        raise HTTPException(status_code=404, detail="Device is not registered.")
    try:
        command = queue_history_command(db, device, history.start, history.end)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    return HistoryRequestResponse(
        command_id=command.id,
        device_serial_number=serial_number,
        start=history.start,
        end=history.end,
        status=command.status,
    )


@router.post(
    "/api/devices/{serial_number}/users",
    response_model=DeviceUserRegistrationResponse,
    status_code=201,
)
def register_device_user(
    serial_number: str,
    user: DeviceUserRegistrationRequest,
    db: Database,
) -> DeviceUserRegistrationResponse:
    """Queue one user-information update for a device."""
    device = db.scalar(select(Device).where(Device.serial_number == serial_number))
    if device is None:
        raise HTTPException(status_code=404, detail="Device is not registered.")
    try:
        command = queue_user_registration_command(
            db,
            device,
            user.user_pin,
            user.full_name,
        )
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    return DeviceUserRegistrationResponse(
        command_id=command.id,
        device_serial_number=serial_number,
        user_pin=user.user_pin,
        full_name=user.full_name,
        status=command.status,
    )


@router.get("/api/devices", response_model=list[DeviceResponse])
def list_devices(db: Database) -> list[Device]:
    """List devices that have checked in with this server."""
    return list(db.scalars(select(Device).order_by(Device.serial_number)))


@router.post("/api/employees", response_model=EmployeeResponse, status_code=201)
def create_employee(employee: EmployeeCreate, db: Database) -> Employee:
    """Create or update employee details for a device user PIN."""
    existing = db.scalar(
        select(Employee).where(Employee.user_pin == employee.user_pin)
    )
    if existing is None:
        existing = Employee(user_pin=employee.user_pin)
        db.add(existing)

    existing.full_name = employee.full_name
    existing.employee_code = employee.employee_code
    existing.department = employee.department
    existing.designation = employee.designation
    existing.is_active = employee.is_active
    db.commit()
    db.refresh(existing)
    return existing


@router.get("/api/employees", response_model=list[EmployeeResponse])
def list_employees(db: Database) -> list[Employee]:
    """List employee details mapped to device user PINs."""
    return list(db.scalars(select(Employee).order_by(Employee.user_pin)))


@router.get("/api/attendance", response_model=list[AttendanceResponse])
def list_attendance(
    db: Database,
    limit: int = Query(default=100, ge=1, le=1000),
    start: datetime | None = None,
    end: datetime | None = None,
) -> list[AttendanceRecord]:
    """List the most recently received attendance transactions."""
    query = select(AttendanceRecord)
    if start is not None:
        query = query.where(AttendanceRecord.punch_time >= start)
    if end is not None:
        query = query.where(AttendanceRecord.punch_time <= end)
    records = list(
        db.scalars(query.order_by(AttendanceRecord.punch_time.desc()).limit(limit))
    )
    employee_by_pin = {
        employee.user_pin: EmployeeResponse.model_validate(employee)
        for employee in db.scalars(select(Employee))
    }
    return [
        AttendanceResponse(
            id=record.id,
            device_id=record.device_id,
            user_pin=record.user_pin,
            punch_time=record.punch_time,
            status=record.status,
            verify_type=record.verify_type,
            work_code=record.work_code,
            employee=employee_by_pin.get(record.user_pin),
        )
        for record in records
    ]

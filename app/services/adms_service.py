"""Services for device registration and ADMS attendance ingestion."""

from datetime import datetime
import hashlib
import logging

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.attendance import AttendanceRecord
from app.models.device_command import DeviceCommand
from app.models.device import Device

logger = logging.getLogger(__name__)


def register_device(
    db: Session,
    serial_number: str,
    device_name: str | None,
    platform: str | None,
    firmware_version: str | None,
) -> Device:
    """Register a device or update its metadata when it checks in."""
    device = db.scalar(select(Device).where(Device.serial_number == serial_number))
    if device is None:
        device = Device(serial_number=serial_number)
        db.add(device)

    device.device_name = device_name or device.device_name
    device.platform = platform or device.platform
    device.firmware_version = firmware_version or device.firmware_version
    device.last_seen_at = datetime.now().astimezone()
    db.commit()
    db.refresh(device)
    return device


def ingest_attendance(
    db: Session,
    device: Device,
    body: str,
) -> int:
    """Parse tab-separated ATTLOG rows and persist new transactions."""
    inserted = 0
    for line in body.splitlines():
        if not line.strip():
            continue
        fields = line.rstrip("\r").split("\t")
        if len(fields) < 2:
            logger.warning("Ignoring malformed ADMS attendance row: %r", line)
            continue

        try:
            user_pin = fields[0].strip()
            punch_time = datetime.strptime(
                fields[1].strip(),
                "%Y-%m-%d %H:%M:%S",
            )
            status = _optional_int(fields, 2)
            verify_type = _optional_int(fields, 3)
        except ValueError:
            logger.warning("Ignoring invalid ADMS attendance row: %r", line)
            continue

        if not user_pin:
            logger.warning("Ignoring ADMS attendance row without a PIN: %r", line)
            continue

        work_code = fields[4].strip() if len(fields) > 4 and fields[4].strip() else None
        source_key = hashlib.sha256(
            f"{device.serial_number}|{line}".encode("utf-8")
        ).hexdigest()

        existing = db.scalar(
            select(AttendanceRecord).where(
                AttendanceRecord.device_id == device.id,
                AttendanceRecord.source_key == source_key,
            )
        )
        if existing is not None:
            continue

        db.add(
            AttendanceRecord(
                device_id=device.id,
                user_pin=user_pin,
                punch_time=punch_time,
                status=status,
                verify_type=verify_type,
                work_code=work_code,
                source_key=source_key,
                raw_data=line,
            )
        )
        inserted += 1

    db.commit()
    return inserted


def queue_history_command(
    db: Session,
    device: Device,
    start: datetime,
    end: datetime,
) -> DeviceCommand:
    """Queue a bounded ATTLOG history query for the device."""
    pending = db.scalar(
        select(DeviceCommand).where(
            DeviceCommand.device_id == device.id,
            DeviceCommand.status == "pending",
        )
    )
    if pending is not None:
        raise ValueError("A history request is already pending for this device.")

    command = (
        "C:DATA QUERY ATTLOG "
        f"StartTime={start:%Y-%m-%d %H:%M:%S} "
        f"EndTime={end:%Y-%m-%d %H:%M:%S}"
    )
    queued = DeviceCommand(device_id=device.id, command=command)
    db.add(queued)
    db.commit()
    db.refresh(queued)
    return queued


def queue_user_registration_command(
    db: Session,
    device: Device,
    user_pin: str,
    full_name: str,
) -> DeviceCommand:
    """Queue a user-information update for the device's next ADMS poll."""
    pending = db.scalar(
        select(DeviceCommand).where(
            DeviceCommand.device_id == device.id,
            DeviceCommand.status == "pending",
        )
    )
    if pending is not None:
        raise ValueError("A device command is already pending for this device.")

    command = (
        "C:DATA UPDATE USERINFO "
        f"PIN={user_pin}\tName={full_name}\tPrivilege=0\t"
        "Passwd=\tCard=\tGroup=1"
    )
    queued = DeviceCommand(device_id=device.id, command=command)
    db.add(queued)
    db.commit()
    db.refresh(queued)
    return queued


def next_device_command(db: Session, device: Device) -> DeviceCommand | None:
    """Return and mark the next pending command for a device."""
    command = db.scalar(
        select(DeviceCommand)
        .where(
            DeviceCommand.device_id == device.id,
            DeviceCommand.status == "pending",
        )
        .order_by(DeviceCommand.created_at, DeviceCommand.id)
    )
    if command is None:
        return None

    command.status = "delivered"
    command.attempts += 1
    command.delivered_at = datetime.now().astimezone()
    db.commit()
    return command


def _optional_int(fields: list[str], index: int) -> int | None:
    if len(fields) <= index or not fields[index].strip():
        return None
    return int(fields[index].strip())

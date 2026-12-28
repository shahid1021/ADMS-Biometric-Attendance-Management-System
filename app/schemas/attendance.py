"""Attendance API response schemas."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.schemas.employee import EmployeeResponse


class AttendanceResponse(BaseModel):
    """Serialized attendance record."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    device_id: int
    user_pin: str
    punch_time: datetime
    status: int | None
    verify_type: int | None
    work_code: str | None
    employee: EmployeeResponse | None = None

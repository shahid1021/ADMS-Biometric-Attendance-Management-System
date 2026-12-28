"""Attendance transaction model."""

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base

if TYPE_CHECKING:
    from app.models.device import Device


class AttendanceRecord(Base):
    """A validated attendance transaction received from a device."""

    __tablename__ = "attendance_records"
    __table_args__ = (
        UniqueConstraint("device_id", "source_key", name="uq_attendance_device_source"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    device_id: Mapped[int] = mapped_column(ForeignKey("devices.id"), index=True)
    user_pin: Mapped[str] = mapped_column(String(100), index=True)
    punch_time: Mapped[datetime] = mapped_column(DateTime(timezone=False), index=True)
    status: Mapped[int | None] = mapped_column(Integer)
    verify_type: Mapped[int | None] = mapped_column(Integer)
    work_code: Mapped[str | None] = mapped_column(String(100))
    source_key: Mapped[str] = mapped_column(String(64))
    raw_data: Mapped[str] = mapped_column(Text)
    device: Mapped["Device"] = relationship(back_populates="attendance_records")

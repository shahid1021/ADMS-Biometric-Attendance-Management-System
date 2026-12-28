"""Biometric device model."""

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base

if TYPE_CHECKING:
    from app.models.attendance import AttendanceRecord
    from app.models.device_command import DeviceCommand


class Device(Base):
    """A registered eSSL/ZKTeco-compatible biometric device."""

    __tablename__ = "devices"

    id: Mapped[int] = mapped_column(primary_key=True)
    serial_number: Mapped[str] = mapped_column(String(100), unique=True, index=True)
    device_name: Mapped[str | None] = mapped_column(String(150))
    platform: Mapped[str | None] = mapped_column(String(100))
    firmware_version: Mapped[str | None] = mapped_column(String(100))
    last_seen_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
    )
    attendance_records: Mapped[list["AttendanceRecord"]] = relationship(
        back_populates="device",
        cascade="all, delete-orphan",
    )
    commands: Mapped[list["DeviceCommand"]] = relationship(
        back_populates="device",
        cascade="all, delete-orphan",
    )

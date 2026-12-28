"""History synchronization request schemas."""

from datetime import datetime

from pydantic import BaseModel, Field, model_validator


class HistoryRequest(BaseModel):
    """Inclusive date-time range to request from a device."""

    start: datetime
    end: datetime

    @model_validator(mode="after")
    def validate_range(self) -> "HistoryRequest":
        if self.end <= self.start:
            raise ValueError("end must be later than start")
        if (self.end - self.start).days > 31:
            raise ValueError("history range cannot exceed 31 days")
        return self


class HistoryRequestResponse(BaseModel):
    """Queued history command metadata."""

    command_id: int
    device_serial_number: str
    start: datetime
    end: datetime
    status: str = Field(description="pending until delivered to the device")

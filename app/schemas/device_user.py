"""Schemas for registering users on an ADMS device."""

from pydantic import BaseModel, Field


class DeviceUserRegistrationRequest(BaseModel):
    """User identity to add or update on a device."""

    user_pin: str = Field(min_length=1, max_length=100)
    full_name: str = Field(min_length=1, max_length=200)


class DeviceUserRegistrationResponse(BaseModel):
    """Queued device user-registration command metadata."""

    command_id: int
    device_serial_number: str
    user_pin: str
    full_name: str
    status: str = Field(description="pending until delivered to the device")

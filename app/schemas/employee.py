"""Employee API schemas."""

from pydantic import BaseModel, ConfigDict, Field


class EmployeeCreate(BaseModel):
    """Employee details to register against a device PIN."""

    user_pin: str = Field(min_length=1, max_length=100)
    full_name: str = Field(min_length=1, max_length=200)
    employee_code: str | None = None
    department: str | None = None
    designation: str | None = None
    is_active: bool = True


class EmployeeResponse(EmployeeCreate):
    """Serialized employee details."""

    model_config = ConfigDict(from_attributes=True)

    id: int

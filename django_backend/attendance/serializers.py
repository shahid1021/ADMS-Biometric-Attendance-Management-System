from rest_framework import serializers

from attendance.models import AttendanceRecord
from employees.models import Employee


class AttendanceSerializer(serializers.ModelSerializer):
    employee = serializers.SerializerMethodField()

    class Meta:
        model = AttendanceRecord
        fields = [
            "id",
            "device_id",
            "user_pin",
            "punch_time",
            "status",
            "verify_type",
            "work_code",
            "employee",
        ]

    def get_employee(self, record: AttendanceRecord) -> dict | None:
        employee = Employee.objects.filter(user_pin=record.user_pin).first()
        if employee is None:
            return None
        return {
            "id": employee.id,
            "user_pin": employee.user_pin,
            "full_name": employee.full_name,
            "employee_code": employee.employee_code,
            "department": employee.department,
            "designation": employee.designation,
            "is_active": employee.is_active,
        }

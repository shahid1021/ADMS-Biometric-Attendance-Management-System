from rest_framework import serializers

from employees.models import Employee


class EmployeeSerializer(serializers.ModelSerializer):
    class Meta:
        model = Employee
        fields = [
            "id",
            "user_pin",
            "full_name",
            "employee_code",
            "department",
            "designation",
            "is_active",
        ]

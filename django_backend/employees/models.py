"""Employee model mapped to the existing PostgreSQL table."""

from django.db import models


class Employee(models.Model):
    user_pin = models.CharField(max_length=100, unique=True)
    full_name = models.CharField(max_length=200)
    employee_code = models.CharField(max_length=100, null=True, blank=True)
    department = models.CharField(max_length=150, null=True, blank=True)
    designation = models.CharField(max_length=150, null=True, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(null=True)

    class Meta:
        managed = False
        db_table = "employees"

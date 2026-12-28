"""Attendance model mapped to the existing PostgreSQL table."""

from django.db import models


class AttendanceRecord(models.Model):
    device_id = models.IntegerField()
    user_pin = models.CharField(max_length=100)
    punch_time = models.DateTimeField()
    status = models.IntegerField(null=True)
    verify_type = models.IntegerField(null=True)
    work_code = models.CharField(max_length=100, null=True)

    class Meta:
        managed = False
        db_table = "attendance_records"
        ordering = ["-punch_time"]

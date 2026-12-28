from django.contrib import admin

from attendance.models import AttendanceRecord


@admin.register(AttendanceRecord)
class AttendanceAdmin(admin.ModelAdmin):
    list_display = ("user_pin", "punch_time", "status", "verify_type", "device_id")
    list_filter = ("status", "verify_type")
    search_fields = ("user_pin",)

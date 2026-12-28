from django.contrib import admin
from django.contrib import messages
from django.http import HttpResponseNotAllowed
from django.shortcuts import redirect
from django.urls import path
from django.conf import settings

from employees.models import Employee


@admin.register(Employee)
class EmployeeAdmin(admin.ModelAdmin):
    list_display = ("user_pin", "full_name", "department", "is_active")
    search_fields = ("user_pin", "full_name", "employee_code")
    change_list_template = "admin/employees/employee/change_list.html"

    def get_urls(self):
        urls = super().get_urls()
        custom_urls = [
            path(
                "sync-users/",
                self.admin_site.admin_view(self.sync_users),
                name="employees_employee_sync_users",
            ),
        ]
        return custom_urls + urls

    def sync_users(self, request):
        if request.method != "POST":
            return HttpResponseNotAllowed(["POST"])

        try:
            from zk import ZK
            from zk.exception import ZKError

            client = ZK(
                settings.ZK_DEVICE_HOST,
                port=settings.ZK_DEVICE_PORT,
                timeout=settings.ZK_DEVICE_TIMEOUT,
                ommit_ping=True,
            )
            connection = client.connect()
            try:
                users = connection.get_users() or []
            finally:
                connection.disconnect()
        except (OSError, ZKError) as exc:
            self.message_user(
                request,
                f"Device user sync failed: {exc}",
                level=messages.ERROR,
            )
            return redirect("..")

        inserted = 0
        updated = 0
        for user in users:
            user_pin = str(user.user_id).strip()
            full_name = (user.name or "").strip()
            if not user_pin or not full_name:
                continue
            employee, created = Employee.objects.update_or_create(
                user_pin=user_pin,
                defaults={"full_name": full_name},
            )
            if created:
                inserted += 1
            else:
                updated += 1

        self.message_user(
            request,
            f"Device user sync complete: {inserted} added, {updated} updated.",
            level=messages.SUCCESS,
        )
        return redirect("..")

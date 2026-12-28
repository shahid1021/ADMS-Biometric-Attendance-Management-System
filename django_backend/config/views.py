"""Operational endpoints for the Django management service."""

from django.db import OperationalError, connection
from django.http import JsonResponse


def index(request):
    return JsonResponse({"service": "ADMS Django management API", "status": "ok"})


def health(request):
    return JsonResponse({"status": "ok"})


def db_check(request):
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT current_database()")
            database_name = cursor.fetchone()[0]
    except OperationalError as exc:
        return JsonResponse(
            {"status": "error", "detail": str(exc)},
            status=503,
        )

    return JsonResponse({"status": "ok", "database": database_name})

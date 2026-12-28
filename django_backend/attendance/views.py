from django.db.models import QuerySet
from rest_framework import viewsets

from attendance.models import AttendanceRecord
from attendance.serializers import AttendanceSerializer


class AttendanceViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = AttendanceSerializer

    def get_queryset(self) -> QuerySet[AttendanceRecord]:
        queryset = AttendanceRecord.objects.all()
        start = self.request.query_params.get("start")
        end = self.request.query_params.get("end")
        if start:
            queryset = queryset.filter(punch_time__gte=start)
        if end:
            queryset = queryset.filter(punch_time__lte=end)
        return queryset[:1000]

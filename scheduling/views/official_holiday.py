from datetime import date

from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from core.jalali import to_jalali
from scheduling.models import OfficialHoliday
from scheduling.serializers.official_holiday import OfficialHolidaySerializer
from scheduling.services.official_holiday_sync import ensure_year, sync_year


class OfficialHolidayViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = OfficialHoliday.objects.all().order_by("date")
    serializer_class = OfficialHolidaySerializer
    permission_classes = [IsAuthenticated]

    def _requested_years(self):
        params = self.request.query_params
        explicit = params.get("jalali_year")
        if explicit:
            try:
                return {int(explicit)}
            except (TypeError, ValueError):
                return set()

        years = set()
        for key in ("date_from", "date_to"):
            raw = params.get(key)
            if not raw:
                continue
            try:
                years.add(to_jalali(date.fromisoformat(raw)).year)
            except ValueError:
                continue
        return years

    def get_queryset(self):
        for year in self._requested_years():
            ensure_year(year)

        queryset = super().get_queryset()
        params = self.request.query_params

        date_from = params.get("date_from")
        if date_from:
            queryset = queryset.filter(date__gte=date_from)

        date_to = params.get("date_to")
        if date_to:
            queryset = queryset.filter(date__lte=date_to)

        jalali_year = params.get("jalali_year")
        if jalali_year:
            queryset = queryset.filter(jalali_year=jalali_year)

        return queryset

    @action(detail=False, methods=["post"], url_path="refresh")
    def refresh(self, request):
        if not request.user.is_superuser:
            return Response(
                {"detail": "فقط مدیر کل می‌تواند به‌روزرسانی دستی را اجرا کند."},
                status=status.HTTP_403_FORBIDDEN,
            )

        raw_year = request.data.get("jalali_year")
        try:
            year = int(raw_year) if raw_year else to_jalali(date.today()).year
        except (TypeError, ValueError):
            return Response(
                {"detail": "سال شمسی نامعتبر است."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            result = sync_year(year, force=True)
        except Exception as exc:
            return Response(
                {"detail": f"به‌روزرسانی تعطیلات رسمی ناموفق بود: {exc}"},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )
        return Response(result)

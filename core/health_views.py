from django.db import connection
from django.http import JsonResponse
from django.views import View


class HealthCheckView(View):
    http_method_names = ["get", "head"]

    def get(self, request):
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
                cursor.fetchone()
        except Exception:
            return JsonResponse({"status": "unhealthy"}, status=503)
        return JsonResponse({"status": "ok"})

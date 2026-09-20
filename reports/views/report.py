from rest_framework.exceptions import (
    ValidationError,
)
from rest_framework.permissions import (
    IsAuthenticated,
)
from rest_framework.response import Response
from rest_framework.views import APIView

from core.models import AuditLog
from core.services import audit_log
from messaging.services import (
    BaleError,
    send_bale_text,
)
from reports.permissions import (
    ReportsPermission,
    SendReportsPermission,
)
from reports.serializers import (
    ReportRequestSerializer,
    ReportSendSerializer,
)
from reports.services import (
    build_bale_report,
)

class ReportPreviewAPIView(
    APIView
):
    permission_classes = [
        IsAuthenticated,
        ReportsPermission,
    ]

    def post(
        self,
        request,
    ):
        serializer = (
            ReportRequestSerializer(
                data=request.data,
                context={
                    "request":
                        request,
                },
            )
        )

        serializer.is_valid(
            raise_exception=True
        )

        data = (
            serializer.validated_data
        )


        try:
            report = build_bale_report(
                organization=(
                    data["organization"]
                ),
                report_type=(
                    data["report_type"]
                ),
                report_date=(
                    data["report_date"]
                ),
                shift=data["shift"],
                instructor=data.get(
                    "instructor"
                ),
            )

        except ValueError as exc:
            raise ValidationError({
                "detail":
                    str(exc)
            }) from exc


        return Response(
            report
        )


class ReportSendAPIView(
    APIView
):
    permission_classes = [
        IsAuthenticated,
        SendReportsPermission,
    ]

    def post(
        self,
        request,
    ):
        serializer = (
            ReportSendSerializer(
                data=request.data,
                context={
                    "request":
                        request,
                },
            )
        )

        serializer.is_valid(
            raise_exception=True
        )

        data = (
            serializer.validated_data
        )


        try:
            report = build_bale_report(
                organization=(
                    data["organization"]
                ),
                report_type=(
                    data["report_type"]
                ),
                report_date=(
                    data["report_date"]
                ),
                shift=data["shift"],
                instructor=data.get(
                    "instructor"
                ),
            )

        except ValueError as exc:
            raise ValidationError({
                "detail":
                    str(exc)
            }) from exc


        try:
            parts = send_bale_text(
                chat_id=(
                    data["chat_id"]
                ),
                text=report["text"],
            )

        except BaleError as exc:
            raise ValidationError({
                "bale":
                    str(exc)
            }) from exc


        target = data.get(
            "target"
        )


        audit_log(
            action=AuditLog.Action.SEND,
            actor=request.user,
            organization=(
                data["organization"]
            ),
            app_label="reports",
            model_name="report",
            object_id=(
                data["report_type"]
            ),
            object_repr=(
                f"Report: "
                f"{data['report_type']}"
            ),
            message=(
                "ارسال گزارش از Sending Center"
            ),
            metadata={
                "report_date":
                    data[
                        "report_date"
                    ].isoformat(),

                "shift":
                    data["shift"],

                "target_id": (
                    target.id
                    if target
                    else None
                ),

                "target_title": (
                    target.title
                    if target
                    else ""
                ),

                "direct_chat_id":
                    bool(
                        not target
                    ),

                "parts":
                    parts,
            },
            request=request,
        )


        return Response({
            "sent": True,
            "parts": parts,
            "target": (
                target.title
                if target
                else "Chat ID"
            ),
            "text":
                report["text"],
        })
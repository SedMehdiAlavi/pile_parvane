from django.http import JsonResponse
from django.shortcuts import (
    get_object_or_404,
)
from django.views import View
from django.views.generic import TemplateView

from crm.models import Registration
from crm.serializers.public_registration import (
    PublicReceiptUploadSerializer,
    PublicRegistrationSerializer,
)
from crm.services import (
    submit_public_registration,
)
from operations.models import Service
from organizations.models import Organization


class PublicRegistrationView(
    TemplateView
):
    template_name = (
        "public/registration.html"
    )

    def get_context_data(
        self,
        **kwargs,
    ):
        context = super().get_context_data(
            **kwargs
        )

        organization = (
            get_object_or_404(
                Organization,
                slug=self.kwargs[
                    "organization_slug"
                ],
                is_active=True,
            )
        )


        context["organization"] = organization

        context["services"] = (
            Service.objects
            .filter(
                organization=organization,
                is_active=True,
                registration_open=True,
            )
            .order_by("title")
        )

        return context


class PublicRegistrationSubmitView(
    View
):
    def post(
        self,
        request,
        organization_slug,
    ):
        organization = get_object_or_404(
            Organization,
            slug=organization_slug,
            is_active=True,
        )


        data = {
            "operation_id":
                request.POST.get(
                    "operation_id"
                ),

            "parent_name":
                request.POST.get(
                    "parent_name"
                ),

            "phone":
                request.POST.get(
                    "phone"
                ),

            "phone2":
                request.POST.get(
                    "phone2",
                    "",
                ),

            "city":
                request.POST.get(
                    "city",
                    "",
                ),

            "contact_methods":
                request.POST.getlist(
                    "contact_methods"
                ),

            "preferred_contact":
                request.POST.get(
                    "preferred_contact",
                    "",
                ),

            "messenger_id":
                request.POST.get(
                    "messenger_id",
                    "",
                ),

            "child_name":
                request.POST.get(
                    "child_name"
                ),

            "birth_date":
                request.POST.get(
                    "birth_date"
                ),

            "gender":
                request.POST.get(
                    "gender",
                    "",
                ),

            "concern":
                request.POST.get(
                    "concern",
                    "",
                ),

            "service_id":
                request.POST.get(
                    "service_id"
                ),

            "source":
                request.POST.get(
                    "source",
                    "website",
                ),

            "amount":
                request.POST.get(
                    "amount"
                ) or None,

            "payment_date":
                request.POST.get(
                    "payment_date"
                ) or None,
        }


        if request.FILES.get("receipt"):
            data["receipt"] = (
                request.FILES["receipt"]
            )


        serializer = (
            PublicRegistrationSerializer(
                data=data,
                context={
                    "organization":
                        organization,
                },
            )
        )


        if not serializer.is_valid():
            return JsonResponse(
                {
                    "ok": False,
                    "errors":
                        serializer.errors,
                },
                status=400,
            )


        registration, created = (
            submit_public_registration(
                organization=organization,
                data=(
                    serializer
                    .validated_data
                ),
            )
        )


        return JsonResponse({
            "ok": True,
            "duplicate": not created,
            "tracking_code":
                registration.code,
            "message":
                "اطلاعات شما با موفقیت ثبت شد.",
        })


class PublicReceiptUploadView(
    View
):
    def post(
        self,
        request,
        organization_slug,
    ):
        organization = get_object_or_404(
            Organization,
            slug=organization_slug,
            is_active=True,
        )


        serializer = (
            PublicReceiptUploadSerializer(
                data={
                    "registration_code":
                        request.POST.get(
                            "registration_code"
                        ),

                    "phone":
                        request.POST.get(
                            "phone"
                        ),

                    "receipt":
                        request.FILES.get(
                            "receipt"
                        ),

                    "amount":
                        request.POST.get(
                            "amount"
                        )
                        or None,

                    "payment_date":
                        request.POST.get(
                            "payment_date"
                        )
                        or None,
                }
            )
        )


        if not serializer.is_valid():
            return JsonResponse(
                {
                    "ok": False,
                    "errors":
                        serializer.errors,
                },
                status=400,
            )


        data = serializer.validated_data


        registration = (
            Registration.objects
            .filter(
                organization=organization,
                code__iexact=(
                    data[
                        "registration_code"
                    ]
                ),
                parent__phone=data["phone"],
            )
            .first()
        )


        if registration is None:
            return JsonResponse(
                {
                    "ok": False,
                    "message":
                        "ثبت‌نام با این مشخصات پیدا نشد.",
                },
                status=404,
            )


        if (
            registration.payment_status
            == Registration
            .PaymentStatus.CONFIRMED
        ):
            return JsonResponse(
                {
                    "ok": False,
                    "message":
                        "پرداخت این ثبت‌نام قبلاً تأیید شده است.",
                },
                status=400,
            )


        registration.receipt = (
            data["receipt"]
        )

        registration.payment_status = (
            Registration.PaymentStatus
            .RECEIPT_RECEIVED
        )


        if "amount" in data:
            registration.amount = (
                data["amount"]
            )


        if "payment_date" in data:
            registration.payment_date = (
                data["payment_date"]
            )


        registration.full_clean()
        registration.save()


        return JsonResponse({
            "ok": True,
            "message": (
                "رسید ثبت شد و در انتظار "
                "تأیید حسابداری است."
            ),
        })
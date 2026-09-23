from urllib.parse import urlencode

from django.db.models import Q, TextField
from django.db.models.functions import Cast
from django.urls import reverse
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import User
from crm.models import Child, Lead, Parent, Registration
from operations.models import Instructor, Service
from scheduling.models import Program


PERSIAN_DIGITS = "۰۱۲۳۴۵۶۷۸۹"
ARABIC_DIGITS = "٠١٢٣٤٥٦٧٨٩"
ASCII_DIGITS = "0123456789"

_NORMALIZE_TABLE = str.maketrans({
    "ي": "ی",
    "ى": "ی",
    "ك": "ک",
    "ة": "ه",
    "ۀ": "ه",
    **{source: target for source, target in zip(PERSIAN_DIGITS, ASCII_DIGITS)},
    **{source: target for source, target in zip(ARABIC_DIGITS, ASCII_DIGITS)},
})
_ASCII_TO_PERSIAN = str.maketrans(ASCII_DIGITS, PERSIAN_DIGITS)


CATEGORY_VALUES = {
    "all",
    "people",
    "crm",
    "services",
    "calendar",
}

GROUP_ORDER = {
    "people": 0,
    "crm": 1,
    "services": 2,
    "calendar": 3,
}


class GlobalSearchAPIView(APIView):
    """Permission-aware global search for the authenticated panel."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user

        if (
            not user.is_superuser
            and (
                not user.organization_id
                or not user.organization.is_active
            )
        ):
            raise PermissionDenied(
                "کاربر به مجموعهٔ فعال دسترسی ندارد."
            )

        query = (request.query_params.get("q") or "").strip()
        category = (
            request.query_params.get("category")
            or "all"
        ).strip().lower()

        if category not in CATEGORY_VALUES:
            raise ValidationError({
                "category": "دستهٔ جست‌وجو معتبر نیست."
            })

        if len(query) > 100:
            raise ValidationError({
                "q": "عبارت جست‌وجو حداکثر ۱۰۰ نویسه است."
            })

        if not query:
            return Response({
                "query": "",
                "category": category,
                "count": 0,
                "results": [],
            })

        variants = _query_variants(query)
        normalized_query = _normalize_text(query)
        results = []

        if category in {"all", "people"}:
            self._search_people(
                user=user,
                variants=variants,
                normalized_query=normalized_query,
                results=results,
            )

        if category in {"all", "crm"}:
            self._search_crm(
                user=user,
                variants=variants,
                normalized_query=normalized_query,
                results=results,
            )

        if category in {"all", "services"}:
            self._search_services(
                user=user,
                variants=variants,
                normalized_query=normalized_query,
                results=results,
            )

        if category in {"all", "calendar"}:
            self._search_calendar(
                user=user,
                variants=variants,
                normalized_query=normalized_query,
                results=results,
            )

        results.sort(
            key=lambda item: (
                item.pop("_score"),
                GROUP_ORDER.get(item["group"], 99),
                item["title"],
            )
        )
        results = results[:50]

        return Response({
            "query": query,
            "category": category,
            "count": len(results),
            "results": results,
        })

    def _search_people(
        self,
        *,
        user,
        variants,
        normalized_query,
        results,
    ):
        organization_filter = _organization_filter(user)

        # A child result opens the family page, so both permissions are
        # intentionally required. This avoids returning a link the user
        # cannot actually open.
        if (
            _has_perm(user, "crm.view_parent")
            and _has_perm(user, "crm.view_child")
        ):
            queryset = (
                Child.objects
                .filter(**organization_filter)
                .filter(_contains_any(
                    [
                        "name",
                        "parent__name",
                        "parent__phone",
                        "concern",
                    ],
                    variants,
                ))
                .select_related("parent", "organization")
                .order_by("name", "id")[:12]
            )

            for child in queryset:
                search_term = child.parent.phone or child.parent.name
                _append_result(
                    results,
                    normalized_query=normalized_query,
                    result_type="child",
                    group="people",
                    title=child.name,
                    meta=_meta(
                        f"کودک · والد: {child.parent.name}",
                        child.organization,
                        user,
                    ),
                    url=_panel_search_url(
                        "core:customers",
                        search_term,
                    ),
                    search_blob=" ".join([
                        child.name,
                        child.parent.name,
                        child.parent.phone,
                        child.concern or "",
                    ]),
                    object_id=child.id,
                )

        if _has_perm(user, "crm.view_parent"):
            queryset = (
                Parent.objects
                .filter(**organization_filter)
                .filter(_contains_any(
                    [
                        "name",
                        "phone",
                        "phone2",
                        "city",
                        "messenger_id",
                        "note",
                    ],
                    variants,
                ))
                .select_related("organization")
                .order_by("name", "id")[:12]
            )

            for parent in queryset:
                _append_result(
                    results,
                    normalized_query=normalized_query,
                    result_type="parent",
                    group="people",
                    title=parent.name,
                    meta=_meta(
                        f"والد · {parent.phone}",
                        parent.organization,
                        user,
                    ),
                    url=_panel_search_url(
                        "core:customers",
                        parent.phone or parent.name,
                    ),
                    search_blob=" ".join([
                        parent.name,
                        parent.phone,
                        parent.phone2 or "",
                        parent.city or "",
                        parent.messenger_id or "",
                    ]),
                    object_id=parent.id,
                )

        if _has_perm(user, "operations.view_instructor"):
            queryset = Instructor.objects.filter(
                _contains_any(
                    ["full_name", "mobile"],
                    variants,
                )
            )

            if user.is_superuser:
                queryset = queryset.prefetch_related("organizations")
            else:
                queryset = queryset.filter(
                    organization_memberships__organization_id=(
                        user.organization_id
                    )
                )

            queryset = queryset.distinct().order_by(
                "full_name", "id"
            )[:12]

            for instructor in queryset:
                if user.is_superuser:
                    org_names = ", ".join(
                        organization.name
                        for organization in instructor.organizations.all()
                    )
                    meta = f"مربی · {instructor.mobile}"
                    if org_names:
                        meta += f" · {org_names}"
                else:
                    meta = f"مربی · {instructor.mobile}"

                _append_result(
                    results,
                    normalized_query=normalized_query,
                    result_type="instructor",
                    group="people",
                    title=instructor.full_name,
                    meta=meta,
                    url=_panel_search_url(
                        "core:instructors",
                        instructor.mobile or instructor.full_name,
                    ),
                    search_blob=(
                        f"{instructor.full_name} {instructor.mobile}"
                    ),
                    object_id=instructor.id,
                )

        if _has_perm(user, "accounts.view_user"):
            queryset = User.objects.filter(
                _contains_any(
                    [
                        "username",
                        "first_name",
                        "last_name",
                        "email",
                        "mobile",
                        "position",
                        "groups__name",
                    ],
                    variants,
                )
            ).select_related("organization").distinct()

            if not user.is_superuser:
                queryset = queryset.filter(
                    organization_id=user.organization_id,
                    is_superuser=False,
                )

            queryset = queryset.order_by("first_name", "last_name", "id")[:12]

            for target in queryset:
                title = target.get_full_name().strip() or target.username
                organization = target.organization
                role = target.position or target.username
                if target.is_superuser:
                    role = "مدیر کل"

                _append_result(
                    results,
                    normalized_query=normalized_query,
                    result_type="user",
                    group="people",
                    title=title,
                    meta=_meta(
                        f"کاربر · {role}",
                        organization,
                        user,
                    ),
                    url=_panel_search_url(
                        "core:users",
                        target.username,
                    ),
                    search_blob=" ".join([
                        title,
                        target.username,
                        target.mobile,
                        target.email,
                        target.position or "",
                    ]),
                    object_id=target.id,
                )

    def _search_crm(
        self,
        *,
        user,
        variants,
        normalized_query,
        results,
    ):
        organization_filter = _organization_filter(user)

        if _has_perm(user, "crm.view_lead"):
            queryset = (
                Lead.objects
                .filter(**organization_filter)
                .annotate(
                    needs_search_text=Cast("needs", TextField()),
                    tags_search_text=Cast("tags", TextField()),
                )
                .filter(_contains_any(
                    [
                        "full_name",
                        "mobile",
                        "subject",
                        "notes",
                        "next_action",
                        "needs_search_text",
                        "tags_search_text",
                        "interested_service__title",
                        "assigned_to__username",
                        "assigned_to__first_name",
                        "assigned_to__last_name",
                    ],
                    variants,
                ))
                .select_related(
                    "organization",
                    "interested_service",
                    "assigned_to",
                )
                .distinct()
                .order_by("full_name", "id")[:12]
            )

            for lead in queryset:
                _append_result(
                    results,
                    normalized_query=normalized_query,
                    result_type="lead",
                    group="crm",
                    title=lead.full_name,
                    meta=_meta(
                        f"لید · {lead.get_status_display()} · {lead.mobile}",
                        lead.organization,
                        user,
                    ),
                    url=_panel_search_url(
                        "core:leads",
                        lead.mobile or lead.full_name,
                    ),
                    search_blob=" ".join([
                        lead.full_name,
                        lead.mobile,
                        lead.subject or "",
                        lead.notes or "",
                        lead.next_action or "",
                        " ".join(lead.needs or []),
                        " ".join(lead.tags or []),
                    ]),
                    object_id=lead.id,
                )

        if _has_perm(user, "crm.view_registration"):
            queryset = (
                Registration.objects
                .filter(**organization_filter)
                .filter(_contains_any(
                    [
                        "code",
                        "parent__name",
                        "parent__phone",
                        "child__name",
                        "service__title",
                        "program__title",
                        "note",
                    ],
                    variants,
                ))
                .select_related(
                    "organization",
                    "parent",
                    "child",
                    "service",
                    "program",
                )
                .distinct()
                .order_by("-created_at", "id")[:12]
            )

            for registration in queryset:
                _append_result(
                    results,
                    normalized_query=normalized_query,
                    result_type="registration",
                    group="crm",
                    title=registration.child.name,
                    meta=_meta(
                        (
                            f"ثبت‌نام {registration.code} · "
                            f"{registration.get_status_display()} · "
                            f"{registration.service.title}"
                        ),
                        registration.organization,
                        user,
                    ),
                    url=_panel_search_url(
                        "core:registrations",
                        registration.code,
                    ),
                    search_blob=" ".join([
                        registration.code,
                        registration.child.name,
                        registration.parent.name,
                        registration.parent.phone,
                        registration.service.title,
                        registration.program.title
                        if registration.program_id
                        else "",
                    ]),
                    object_id=registration.id,
                )

    def _search_services(
        self,
        *,
        user,
        variants,
        normalized_query,
        results,
    ):
        if not _has_perm(user, "operations.view_service"):
            return

        queryset = (
            Service.objects
            .filter(**_organization_filter(user))
            .filter(_contains_any(
                [
                    "title",
                    "description",
                    "program_type__name",
                ],
                variants,
            ))
            .select_related("organization", "program_type")
            .distinct()
            .order_by("title", "id")[:15]
        )

        for service in queryset:
            state = "فعال" if service.is_active else "غیرفعال"
            _append_result(
                results,
                normalized_query=normalized_query,
                result_type="service",
                group="services",
                title=service.title,
                meta=_meta(
                    f"خدمت · {state}",
                    service.organization,
                    user,
                ),
                url=_panel_search_url(
                    "core:services",
                    service.title,
                ),
                search_blob=(
                    f"{service.title} {service.description or ''} "
                    f"{service.program_type.name if service.program_type_id else ''}"
                ),
                object_id=service.id,
            )

    def _search_calendar(
        self,
        *,
        user,
        variants,
        normalized_query,
        results,
    ):
        if not _has_perm(user, "scheduling.view_program"):
            return

        queryset = (
            Program.objects
            .filter(**_organization_filter(user))
            .filter(_contains_any(
                [
                    "title",
                    "session_name",
                    "service__title",
                    "room__title",
                    "type__name",
                    "instructors__full_name",
                    "instructors__mobile",
                ],
                variants,
            ))
            .select_related(
                "organization",
                "service",
                "room",
                "type",
            )
            .prefetch_related("instructors")
            .distinct()
            .order_by("title", "id")[:15]
        )

        for program in queryset:
            instructor_names = "، ".join(
                instructor.full_name
                for instructor in program.instructors.all()
            )
            meta_bits = [
                "برنامه",
                program.get_status_display(),
                program.session_name or program.service.title,
            ]
            if instructor_names:
                meta_bits.append(instructor_names)

            _append_result(
                results,
                normalized_query=normalized_query,
                result_type="program",
                group="calendar",
                title=program.title,
                meta=_meta(
                    " · ".join(meta_bits),
                    program.organization,
                    user,
                ),
                url=_panel_search_url(
                    "core:programs",
                    program.title,
                ),
                search_blob=" ".join([
                    program.title,
                    program.session_name or "",
                    program.service.title,
                    program.room.title,
                    program.type.name if program.type_id else "",
                    instructor_names,
                ]),
                object_id=program.id,
            )


def _has_perm(user, permission):
    return bool(user.is_superuser or user.has_perm(permission))


def _organization_filter(user):
    if user.is_superuser:
        return {}
    return {"organization_id": user.organization_id}


def _contains_any(fields, variants):
    query = Q()
    for field in fields:
        for variant in variants:
            query |= Q(**{f"{field}__icontains": variant})
    return query


def _query_variants(query):
    original = " ".join(query.split())
    normalized = _normalize_text(original)
    persian_digits = normalized.translate(_ASCII_TO_PERSIAN)

    variants = []
    for value in (original, normalized, persian_digits):
        if value and value not in variants:
            variants.append(value)
    return variants


def _normalize_text(value):
    return " ".join(
        str(value or "")
        .translate(_NORMALIZE_TABLE)
        .lower()
        .split()
    )


def _score_result(normalized_query, title, search_blob):
    title_value = _normalize_text(title)
    blob_value = _normalize_text(search_blob)

    if title_value == normalized_query:
        return 0
    if title_value.startswith(normalized_query):
        return 1
    if normalized_query in title_value:
        return 2
    if blob_value.startswith(normalized_query):
        return 3
    return 4


def _append_result(
    results,
    *,
    normalized_query,
    result_type,
    group,
    title,
    meta,
    url,
    search_blob,
    object_id,
):
    results.append({
        "id": object_id,
        "type": result_type,
        "group": group,
        "title": title,
        "meta": meta,
        "url": url,
        "_score": _score_result(
            normalized_query,
            title,
            search_blob,
        ),
    })


def _meta(text, organization, user):
    if user.is_superuser and organization is not None:
        return f"{text} · {organization.name}"
    return text


def _panel_search_url(
    view_name,
    search_term,
    **extra_params,
):
    params = {
        "search": search_term,
        "from_global_search": "1",
    }
    params.update({
        key: value
        for key, value in extra_params.items()
        if value not in (None, "")
    })
    return f"{reverse(view_name)}?{urlencode(params)}"

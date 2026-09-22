from django.core.exceptions import (
    PermissionDenied,
    ValidationError,
)
from django.db import transaction
from django.utils import timezone

from operations.models import (
    Instructor,
    OrganizationInstructor,
)
from scheduling.models import (
    Session,
    SessionInstructor,
)
from scheduling.services.conflicts import (
    find_session_conflicts,
    has_hard_conflicts,
)
from scheduling.services.session_generation import (
    SessionConflictError,
)


def _validate_session(session):
    if session.status != Session.Status.SCHEDULED:
        raise ValidationError({
            "session": (
                "مربی‌های جلسه فقط در وضعیت "
                "زمان‌بندی‌شده قابل تغییر هستند."
            )
        })


def _validate_instructor(session, instructor):
    if not instructor.is_active:
        raise ValidationError({
            "instructor_id": "مربی انتخاب‌شده غیرفعال است."
        })

    has_membership = (
        OrganizationInstructor.objects.filter(
            organization_id=(
                session.program.organization_id
            ),
            instructor=instructor,
            is_active=True,
        ).exists()
    )

    if not has_membership:
        raise ValidationError({
            "instructor_id": (
                "این مربی همکاری فعالی با مجموعه ندارد."
            )
        })


def _find_instructor_conflicts(
    session,
    instructor_id,
):
    return find_session_conflicts(
        organization_id=(
            session.program.organization_id
        ),
        room=session.room,
        starts_at=session.starts_at,
        ends_at=session.ends_at,
        instructor_ids={instructor_id},
        exclude_session_id=session.id,
        check_room=False,
    )


def _handle_conflicts(
    *,
    session,
    conflicts,
    actor,
    allow_override,
    override_reason,
):
    if not conflicts:
        return

    preview = {
        "session_id": session.id,
        "has_conflicts": True,
        "conflicts": conflicts,
    }

    if has_hard_conflicts(conflicts) or not allow_override:
        raise SessionConflictError(preview)

    if not actor.has_perm(
        "scheduling.override_session_conflict"
    ):
        raise PermissionDenied(
            "اجازه عبور از تداخل را ندارید."
        )

    if not override_reason.strip():
        raise ValidationError({
            "override_reason": (
                "ثبت دلیل Override الزامی است."
            )
        })

    session.is_conflict_overridden = True
    session.override_by = actor
    session.override_reason = override_reason.strip()
    session.overridden_at = timezone.now()

    session.full_clean()
    session.save(
        update_fields=[
            "is_conflict_overridden",
            "override_by",
            "override_reason",
            "overridden_at",
            "updated_at",
        ]
    )


@transaction.atomic
def add_session_instructor(
    *,
    session_id,
    instructor_id,
    role,
    notes,
    actor,
    allow_override=False,
    override_reason="",
):
    session = (
        Session.objects
        .select_for_update()
        .select_related(
            "program",
            "program__organization",
            "room",
        )
        .get(pk=session_id)
    )

    _validate_session(session)

    instructor = (
        Instructor.objects
        .select_for_update()
        .get(pk=instructor_id)
    )

    _validate_instructor(session, instructor)

    if SessionInstructor.objects.filter(
        session=session,
        instructor=instructor,
    ).exists():
        raise ValidationError({
            "instructor_id": (
                "این مربی قبلاً به جلسه اضافه شده است."
            )
        })

    primary_exists = SessionInstructor.objects.filter(
        session=session,
        role=SessionInstructor.Role.PRIMARY,
    ).exists()

    if role == SessionInstructor.Role.PRIMARY:
        if primary_exists:
            raise ValidationError({
                "role": "این جلسه قبلاً مربی اصلی دارد."
            })
    elif not primary_exists:
        raise ValidationError({
            "role": (
                "جلسه باید ابتدا یک مربی اصلی داشته باشد."
            )
        })

    conflicts = _find_instructor_conflicts(
        session,
        instructor.id,
    )

    _handle_conflicts(
        session=session,
        conflicts=conflicts,
        actor=actor,
        allow_override=allow_override,
        override_reason=override_reason,
    )

    assignment = SessionInstructor(
        session=session,
        instructor=instructor,
        assigned_by=actor,
        role=role,
        notes=notes,
    )

    assignment.full_clean()
    assignment.save()

    return assignment


@transaction.atomic
def update_session_instructor(
    *,
    session_id,
    assignment_id,
    role=None,
    notes=None,
):
    session = (
        Session.objects
        .select_for_update()
        .get(pk=session_id)
    )

    _validate_session(session)

    assignment = (
        SessionInstructor.objects
        .select_for_update()
        .select_related(
            "instructor",
            "session__program",
        )
        .get(
            pk=assignment_id,
            session=session,
        )
    )

    new_role = role or assignment.role

    if (
        assignment.role == SessionInstructor.Role.PRIMARY
        and new_role != SessionInstructor.Role.PRIMARY
    ):
        raise ValidationError({
            "role": (
                "نقش مربی اصلی را مستقیماً تغییر ندهید؛ "
                "از عملیات جایگزینی استفاده کنید."
            )
        })

    if (
        assignment.role != SessionInstructor.Role.PRIMARY
        and new_role == SessionInstructor.Role.PRIMARY
    ):
        primary_exists = SessionInstructor.objects.filter(
            session=session,
            role=SessionInstructor.Role.PRIMARY,
        ).exclude(pk=assignment.pk).exists()

        if primary_exists:
            raise ValidationError({
                "role": "این جلسه قبلاً مربی اصلی دارد."
            })

    assignment.role = new_role

    if notes is not None:
        assignment.notes = notes

    assignment.full_clean()
    assignment.save()

    return assignment


@transaction.atomic
def remove_session_instructor(
    *,
    session_id,
    assignment_id,
):
    session = (
        Session.objects
        .select_for_update()
        .get(pk=session_id)
    )

    _validate_session(session)

    assignment = (
        SessionInstructor.objects
        .select_for_update()
        .get(
            pk=assignment_id,
            session=session,
        )
    )

    if assignment.role == SessionInstructor.Role.PRIMARY:
        raise ValidationError({
            "role": (
                "مربی اصلی قابل حذف نیست؛ "
                "ابتدا او را جایگزین کنید."
            )
        })

    assignment.delete()


@transaction.atomic
def replace_session_instructor(
    *,
    session_id,
    assignment_id,
    new_instructor_id,
    actor,
    notes=None,
    allow_override=False,
    override_reason="",
):
    session = (
        Session.objects
        .select_for_update()
        .select_related(
            "program",
            "program__organization",
            "room",
        )
        .get(pk=session_id)
    )

    _validate_session(session)

    old_assignment = (
        SessionInstructor.objects
        .select_for_update()
        .select_related("instructor")
        .get(
            pk=assignment_id,
            session=session,
        )
    )

    if old_assignment.instructor_id == new_instructor_id:
        raise ValidationError({
            "new_instructor_id": (
                "مربی جدید با مربی فعلی یکسان است."
            )
        })

    instructor_ids = sorted({
        old_assignment.instructor_id,
        new_instructor_id,
    })

    locked_instructors = {
        instructor.id: instructor
        for instructor in (
            Instructor.objects
            .select_for_update()
            .filter(id__in=instructor_ids)
            .order_by("id")
        )
    }

    new_instructor = locked_instructors.get(
        new_instructor_id
    )

    if new_instructor is None:
        raise ValidationError({
            "new_instructor_id": (
                "مربی انتخاب‌شده وجود ندارد."
            )
        })

    _validate_instructor(session, new_instructor)

    if SessionInstructor.objects.filter(
        session=session,
        instructor=new_instructor,
    ).exclude(pk=old_assignment.pk).exists():
        raise ValidationError({
            "new_instructor_id": (
                "مربی جدید از قبل در جلسه حضور دارد."
            )
        })

    conflicts = _find_instructor_conflicts(
        session,
        new_instructor.id,
    )

    _handle_conflicts(
        session=session,
        conflicts=conflicts,
        actor=actor,
        allow_override=allow_override,
        override_reason=override_reason,
    )

    role = old_assignment.role
    final_notes = (
        old_assignment.notes
        if notes is None
        else notes
    )

    old_assignment.delete()

    new_assignment = SessionInstructor(
        session=session,
        instructor=new_instructor,
        assigned_by=actor,
        role=role,
        notes=final_notes,
    )

    new_assignment.full_clean()
    new_assignment.save()

    return new_assignment
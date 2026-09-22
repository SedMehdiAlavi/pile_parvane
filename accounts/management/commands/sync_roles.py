from django.contrib.auth.models import (
    Group,
    Permission,
)
from django.core.management.base import (
    BaseCommand,
    CommandError,
)
from django.db import transaction


ROLE_PERMISSIONS = {
    "organization_admin": (
        # Organizations
        "organizations.view_organization",
        "organizations.change_organization",

        # Users
        "accounts.view_user",
        "accounts.add_user",
        "accounts.change_user",
        "accounts.manage_user_access",

        # Services
        "operations.view_service",
        "operations.add_service",
        "operations.change_service",

        # Rooms
        "operations.view_room",
        "operations.add_room",
        "operations.change_room",

        # Instructors
        "operations.view_instructor",
        "operations.add_instructor",
        "operations.change_instructor",

        # Organization instructors
        "operations.view_organizationinstructor",
        "operations.add_organizationinstructor",
        "operations.change_organizationinstructor",

        # Programs
        "scheduling.view_program",
        "scheduling.add_program",
        "scheduling.change_program",

        # Program instructors
        "scheduling.view_programinstructor",
        "scheduling.add_programinstructor",
        "scheduling.change_programinstructor",
        "scheduling.delete_programinstructor",

        # Sessions
        "scheduling.view_session",
        "scheduling.change_session",

        # Session instructors
        "scheduling.view_sessioninstructor",
        "scheduling.add_sessioninstructor",
        "scheduling.change_sessioninstructor",
        "scheduling.delete_sessioninstructor",

        # Conflict override
        "scheduling.override_session_conflict",

        # Leads
        "crm.view_lead",
        "crm.add_lead",
        "crm.change_lead",

        # Follow-ups and lead history
        "crm.view_followup",
        "crm.add_followup",
        "crm.change_followup",
        "crm.delete_followup",
        "crm.view_leadaction",

        # Parents
        "crm.view_parent",
        "crm.add_parent",
        "crm.change_parent",

        # Children
        "crm.view_child",
        "crm.add_child",
        "crm.change_child",

        # Registrations
        "crm.view_registration",
        "crm.add_registration",
        "crm.change_registration",

        # Payments
        "crm.view_payment",
        "crm.add_payment",
        "crm.change_payment",

        # Attendance
        "crm.view_attendance",
        "crm.add_attendance",
        "crm.change_attendance",
        
        #Messaging
        "messaging.view_message",
        "messaging.add_message",
        "messaging.change_message",
        "messaging.view_messagedelivery",
        
        #Conflicts
        "scheduling.view_instructorunavailability",
        "scheduling.add_instructorunavailability",
        "scheduling.change_instructorunavailability",
        "scheduling.delete_instructorunavailability",
        
        #Calendar
        "scheduling.view_calendaroverride",
        "scheduling.add_calendaroverride",
        "scheduling.change_calendaroverride",
        "scheduling.delete_calendaroverride",
        
        #Disruption
        "scheduling.view_disruption",
        "scheduling.add_disruption",
        "scheduling.change_disruption",
        
        #Program type
        "operations.view_programtype",
        "operations.add_programtype",
        "operations.change_programtype",
        "operations.delete_programtype",
        
        # Access requests
        "accounts.view_accessrequest",
        "accounts.change_accessrequest",
        
        # Audit Log
        "core.view_auditlog",
        "core.view_securityevent",
        "core.view_security_logs",
        
        # Bale
        "messaging.view_baletarget",
        "messaging.add_baletarget",
        "messaging.change_baletarget",
        "messaging.delete_baletarget",

        # Reports
        "messaging.view_reports",
        "messaging.send_reports",
        "messaging.manage_sending_center",
        
        # Scheduled reports
        "messaging.view_reportschedule",
        "messaging.add_reportschedule",
        "messaging.change_reportschedule",
        "messaging.delete_reportschedule",
        "messaging.view_reportdelivery",
    ),

    "scheduler": (
        # Organization
        "organizations.view_organization",

        # Required operational data
        "operations.view_service",
        "operations.view_room",
        "operations.view_instructor",
        "operations.view_organizationinstructor",

        # Programs
        "scheduling.view_program",
        "scheduling.add_program",
        "scheduling.change_program",

        # Program instructors
        "scheduling.view_programinstructor",
        "scheduling.add_programinstructor",
        "scheduling.change_programinstructor",
        "scheduling.delete_programinstructor",

        # Sessions
        "scheduling.view_session",
        "scheduling.change_session",

        # Session instructors
        "scheduling.view_sessioninstructor",
        "scheduling.add_sessioninstructor",
        "scheduling.change_sessioninstructor",
        "scheduling.delete_sessioninstructor",

        # Data needed while scheduling
        "crm.view_registration",
        "crm.view_child",
        "crm.view_attendance",
        "crm.change_attendance",
        
        #Messaging
        "messaging.view_message",
        "messaging.add_message",
        "messaging.view_messagedelivery",
        
        #Conflicts
        "scheduling.view_instructorunavailability",
        "scheduling.add_instructorunavailability",
        "scheduling.change_instructorunavailability",
        "scheduling.delete_instructorunavailability",
        
        #Calendar
        "scheduling.view_calendaroverride",
        "scheduling.add_calendaroverride",
        "scheduling.change_calendaroverride",
        "scheduling.delete_calendaroverride",
        
        #Disruption
        "scheduling.view_disruption",
        "scheduling.add_disruption",
        "scheduling.change_disruption",
        
        #Program type
        "operations.view_programtype",
        "operations.add_programtype",
        "operations.change_programtype",
        
        # Reports
        "messaging.view_baletarget",
        "messaging.view_reports",
        "messaging.send_reports",
    ),

    "crm_operator": (
        # Organization
        "organizations.view_organization",

        # Needed for assigning leads
        "accounts.view_user",

        # Needed for selecting services/programs
        "operations.view_service",
        "scheduling.view_program",

        # Leads
        "crm.view_lead",
        "crm.add_lead",
        "crm.change_lead",

        # Follow-ups and lead history
        "crm.view_followup",
        "crm.add_followup",
        "crm.change_followup",
        "crm.delete_followup",
        "crm.view_leadaction",

        # Parents
        "crm.view_parent",
        "crm.add_parent",
        "crm.change_parent",

        # Children
        "crm.view_child",
        "crm.add_child",
        "crm.change_child",

        # Registrations
        "crm.view_registration",
        "crm.add_registration",
        "crm.change_registration",

        # Payments
        "crm.view_payment",
        "crm.add_payment",

        # Attendance
        "crm.view_attendance",
        
        #Messaging
        "messaging.view_message",
        "messaging.add_message",
        "messaging.view_messagedelivery",
    ),

    "viewer": (
        # Organization
        "organizations.view_organization",

        # Users
        "accounts.view_user",

        # Operations
        "operations.view_service",
        "operations.view_room",
        "operations.view_instructor",
        "operations.view_organizationinstructor",

        # Scheduling
        "scheduling.view_program",
        "scheduling.view_programinstructor",
        "scheduling.view_session",
        "scheduling.view_sessioninstructor",

        # CRM
        "crm.view_lead",
        "crm.view_followup",
        "crm.view_leadaction",
        "crm.view_parent",
        "crm.view_child",
        "crm.view_registration",
        "crm.view_payment",
        "crm.view_attendance",
        
        #Messaging
        "messaging.view_message",
        
        #Conflicts
        "scheduling.view_instructorunavailability",
        
        #Calendar
        "scheduling.view_calendaroverride",
        
        #Disruption
        "scheduling.view_disruption",
        
        #Program type
        "operations.view_programtype",
        
        # Reports
        "messaging.view_reports",
        "messaging.view_reportdelivery",
    ),
}


class Command(BaseCommand):
    help = (
        "Create or update application roles and "
        "synchronize their permissions."
    )

    @transaction.atomic
    def handle(self, *args, **options):
        requested_permissions = {
            permission_name
            for permission_names in ROLE_PERMISSIONS.values()
            for permission_name in permission_names
        }

        app_labels = {
            permission_name.split(".", 1)[0]
            for permission_name in requested_permissions
        }

        permissions = (
            Permission.objects
            .select_related("content_type")
            .filter(
                content_type__app_label__in=app_labels,
            )
        )

        permissions_by_name = {
            (
                f"{permission.content_type.app_label}."
                f"{permission.codename}"
            ): permission
            for permission in permissions
        }

        missing_permissions = sorted(
            requested_permissions
            - permissions_by_name.keys()
        )

        if missing_permissions:
            formatted_permissions = "\n".join(
                f"  - {permission_name}"
                for permission_name
                in missing_permissions
            )

            raise CommandError(
                "Some permissions do not exist. "
                "Run migrations first:\n"
                f"{formatted_permissions}"
            )

        for role_name, permission_names in (
            ROLE_PERMISSIONS.items()
        ):
            group, created = (
                Group.objects.get_or_create(
                    name=role_name,
                )
            )

            group.permissions.set(
                permissions_by_name[
                    permission_name
                ]
                for permission_name
                in permission_names
            )

            action = (
                "created"
                if created
                else "updated"
            )

            self.stdout.write(
                self.style.SUCCESS(
                    f'Role "{role_name}" {action}.'
                )
            )

        self.stdout.write(
            self.style.SUCCESS(
                "All roles synchronized successfully."
            )
        )
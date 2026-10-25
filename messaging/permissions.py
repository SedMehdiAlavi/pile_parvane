from rest_framework.permissions import (
    BasePermission,
)

from messaging.access import can_view_messages


class MessagePermission(BasePermission):
    permission_map = {
        "list":
            "messaging.view_message",

        "retrieve":
            "messaging.view_message",

        "create":
            "messaging.add_message",

        "mark_read":
            "messaging.view_message",

        "deliveries":
            "messaging.view_messagedelivery",
            
        "unread_count":
            "messaging.view_message",
    }

    def has_permission(
        self,
        request,
        view,
    ):
        user = request.user

        if not user.is_authenticated:
            return False

        if user.is_superuser:
            return True

        if (
            not user.organization_id
            or not user.organization.is_active
        ):
            return False

        if view.action in {
            "list",
            "retrieve",
            "mark_read",
            "unread_count",
        }:
            return can_view_messages(user)

        permission = (
            self.permission_map.get(
                view.action
            )
        )

        return bool(
            permission
            and user.has_perm(
                permission
            )
        )
        

class BaleTargetPermission(
    BasePermission
):
    permission_map = {
        "list":
            "messaging.view_baletarget",

        "retrieve":
            "messaging.view_baletarget",

        "create":
            "messaging.add_baletarget",

        "update":
            "messaging.change_baletarget",

        "partial_update":
            "messaging.change_baletarget",

        "destroy":
            "messaging.delete_baletarget",

        "test":
            "messaging.change_baletarget",
    }

    def has_permission(
        self,
        request,
        view,
    ):
        user = request.user

        if not user.is_authenticated:
            return False

        if user.is_superuser:
            return True

        if (
            not user.organization_id
            or not user.organization.is_active
        ):
            return False

        permission = (
            self.permission_map.get(
                view.action
            )
        )

        return bool(
            permission
            and user.has_perm(
                permission
            )
        )

    def has_object_permission(
        self,
        request,
        view,
        obj,
    ):
        return (
            request.user.is_superuser
            or obj.organization_id
            == request.user.organization_id
        )
        
class ReportSchedulePermission(
    BasePermission
):

    permission_map = {

        "list":
            "messaging.view_reportschedule",

        "retrieve":
            "messaging.view_reportschedule",

        "create":
            "messaging.add_reportschedule",

        "update":
            "messaging.change_reportschedule",

        "partial_update":
            "messaging.change_reportschedule",

        "destroy":
            "messaging.delete_reportschedule",
    }


    def has_permission(
        self,
        request,
        view,
    ):

        user = request.user


        if not user.is_authenticated:
            return False


        if user.is_superuser:
            return True


        permission = (
            self.permission_map
            .get(view.action)
        )


        return bool(
            permission
            and user.has_perm(
                permission
            )
        )
        
class ReportDeliveryPermission(
    BasePermission
):

    def has_permission(
        self,
        request,
        view,
    ):

        user = request.user


        if not user.is_authenticated:
            return False


        if user.is_superuser:
            return True


        return user.has_perm(
            "messaging.view_reportdelivery"
        )



    def has_object_permission(
        self,
        request,
        view,
        obj,
    ):

        user = request.user


        return (
            user.is_superuser
            or
            obj.organization_id
            ==
            user.organization_id
        )
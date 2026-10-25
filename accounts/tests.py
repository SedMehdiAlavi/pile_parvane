from django.contrib.auth.models import Group, Permission
from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APIClient

from accounts.models import User
from organizations.models import Organization


class UserRoleManagementTests(TestCase):
    def setUp(self):
        self.organization = Organization.objects.create(
            name="آزمایش",
            slug="role-tests",
            phone="02112345678",
            email="role-org@example.test",
        )
        self.admin = User.objects.create_superuser(
            username="role-admin",
            password="TemporaryPass!234",
            email="role-admin@example.test",
            mobile="09120000001",
        )
        self.member = User.objects.create_user(
            username="role-member",
            password="TemporaryPass!234",
            email="role-member@example.test",
            mobile="09120000002",
            organization=self.organization,
        )
        self.client = APIClient()
        self.client.force_authenticate(user=self.admin)
        self.viewer = Group.objects.create(name="viewer")
        self.crm = Group.objects.create(name="crm_operator")

    def test_roles_have_human_readable_labels_and_descriptions(self):
        response = self.client.get(reverse("accounts:user-access-options"))
        self.assertEqual(response.status_code, 200)
        roles = {item["name"]: item for item in response.data["roles"]}
        self.assertEqual(roles["viewer"]["label"], "مشاهده‌گر")
        self.assertEqual(
            roles["crm_operator"]["label"], "مسئول پذیرش و ثبت‌نام"
        )
        self.assertTrue(roles["viewer"]["description"])

    def test_multiple_roles_replace_manual_permission_overrides(self):
        permission = Permission.objects.get(
            content_type__app_label="accounts",
            codename="view_user",
        )
        self.member.user_permissions.add(permission)
        self.member.denied_permissions.add(permission)
        response = self.client.post(
            reverse("accounts:user-set-access", args=[self.member.pk]),
            data={
                "roles": ["viewer", "crm_operator"],
                "allowed_permissions": [],
                "denied_permissions": [],
            },
            format="json",
        )
        self.assertEqual(response.status_code, 200, response.data)
        self.member.refresh_from_db()
        self.assertSetEqual(
            set(self.member.groups.values_list("name", flat=True)),
            {"viewer", "crm_operator"},
        )
        self.assertEqual(self.member.user_permissions.count(), 0)
        self.assertEqual(self.member.denied_permissions.count(), 0)

    def test_no_roles_is_rejected(self):
        response = self.client.post(
            reverse("accounts:user-set-access", args=[self.member.pk]),
            data={"roles": [], "allowed_permissions": [], "denied_permissions": []},
            format="json",
        )
        self.assertEqual(response.status_code, 400)

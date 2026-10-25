"""The personal message inbox is available to normal organization users."""

from datetime import time

from django.contrib.auth.models import Permission
from django.test import TestCase
from django.urls import reverse
from django.test import Client

from accounts.models import User
from messaging.models import Message, MessageDelivery
from organizations.models import Organization


class MessageMailboxVisibilityTests(TestCase):
    def setUp(self):
        self.organization = Organization.objects.create(
            name="First Org",
            slug="first-org",
            phone="02100000001",
            email="first@example.com",
            open_time=time(8),
            close_time=time(20),
            closed_weekdays=[],
        )
        self.other_organization = Organization.objects.create(
            name="Other Org",
            slug="other-org",
            phone="02100000002",
            email="other@example.com",
            open_time=time(8),
            close_time=time(20),
            closed_weekdays=[],
        )
        self.member = User.objects.create_user(
            username="ordinary-member",
            password="test-pass",
            email="member@example.com",
            mobile="09120000001",
            organization=self.organization,
        )
        self.colleague = User.objects.create_user(
            username="colleague",
            password="test-pass",
            email="colleague@example.com",
            mobile="09120000002",
            organization=self.organization,
        )
        self.outsider = User.objects.create_user(
            username="outside-member",
            password="test-pass",
            email="outside@example.com",
            mobile="09120000003",
            organization=self.other_organization,
        )
        self.received = Message.objects.create(
            organization=self.organization,
            sender=self.colleague,
            title="For member",
            body="Private recipient message",
        )
        MessageDelivery.objects.create(
            message=self.received,
            user=self.member,
            channel=MessageDelivery.Channel.IN_APP,
            run_key="1",
        )
        self.sent = Message.objects.create(
            organization=self.organization,
            sender=self.member,
            title="By member",
            body="Personal sent message",
        )
        self.private_colleague = Message.objects.create(
            organization=self.organization,
            sender=self.colleague,
            title="For colleague only",
            body="Should be hidden",
        )
        self.private_other_org = Message.objects.create(
            organization=self.other_organization,
            sender=self.outsider,
            title="Other org secret",
            body="Should be hidden",
        )
        self.client = Client()
        self.client.force_login(self.member)

    def test_member_without_message_role_can_use_personal_mailbox(self):
        self.assertFalse(self.member.has_perm("messaging.view_message"))
        page = self.client.get(reverse("core:messages"))
        self.assertEqual(page.status_code, 200)
        self.assertContains(page, "پیام‌ها")

        messages = self.client.get(reverse("messaging:message-list"))
        self.assertEqual(messages.status_code, 200)
        items = messages.json().get("results", [])
        ids = {item["id"] for item in items}
        self.assertEqual(ids, {self.received.id, self.sent.id})

        inbox = self.client.get(
            reverse("messaging:message-list"), {"box": "inbox"}
        )
        self.assertEqual(inbox.status_code, 200)
        self.assertEqual(
            {item["id"] for item in inbox.json().get("results", [])},
            {self.received.id},
        )
        sent = self.client.get(
            reverse("messaging:message-list"), {"box": "sent"}
        )
        self.assertEqual(sent.status_code, 200)
        self.assertEqual(
            {item["id"] for item in sent.json().get("results", [])},
            {self.sent.id},
        )
        unread = self.client.get(reverse("messaging:message-unread-count"))
        self.assertEqual(unread.status_code, 200)
        self.assertEqual(unread.json()["count"], 1)

    def test_unpermitted_member_cannot_send_or_access_delivery_reports(self):
        self.assertEqual(
            self.client.post(reverse("messaging:message-list"), {}, content_type="application/json").status_code,
            403,
        )
        self.assertEqual(
            self.client.get(
                reverse("messaging:message-deliveries", args=[self.received.id])
            ).status_code,
            403,
        )
        self.assertEqual(
            self.client.get(
                reverse("messaging:message-detail", args=[self.private_colleague.id])
            ).status_code,
            404,
        )
        self.assertEqual(
            self.client.get(
                reverse("messaging:message-detail", args=[self.private_other_org.id])
            ).status_code,
            404,
        )

    def test_explicit_permission_denial_disables_mailbox(self):
        denial = Permission.objects.get(
            content_type__app_label="messaging",
            codename="view_message",
        )
        self.member.denied_permissions.add(denial)
        self.assertEqual(self.client.get(reverse("core:messages")).status_code, 403)
        self.assertEqual(
            self.client.get(reverse("messaging:message-list")).status_code, 403,
        )
        self.assertEqual(
            self.client.get(reverse("messaging:message-unread-count")).status_code,
            403,
        )

    def test_inactive_organization_cannot_use_mailbox(self):
        self.organization.is_active = False
        self.organization.save(update_fields=["is_active"])
        self.member.refresh_from_db()
        self.assertEqual(self.client.get(reverse("core:messages")).status_code, 403)
        self.assertEqual(
            self.client.get(reverse("messaging:message-list")).status_code, 403,
        )

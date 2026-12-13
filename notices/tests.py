from datetime import timedelta

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import User
from society.models import Society, Flat

from .models import Notice


class NoticeWorkflowTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user("notice-admin", password="Pass1234!", role=User.Role.ADMIN)
        self.other_admin = User.objects.create_user("other-notice-admin", password="Pass1234!", role=User.Role.ADMIN)
        self.resident = User.objects.create_user("notice-resident", password="Pass1234!", role=User.Role.RESIDENT)
        self.other_resident = User.objects.create_user("other-notice-resident", password="Pass1234!", role=User.Role.RESIDENT)

        self.society = Society.objects.create(
            name="Notice Society",
            address="10 Notice Road",
            city="Pune",
            state="Maharashtra",
            pincode="411001",
            administrator=self.admin,
        )
        self.other_society = Society.objects.create(
            name="Other Notice Society",
            address="20 Notice Road",
            city="Mumbai",
            state="Maharashtra",
            pincode="400001",
            administrator=self.other_admin,
        )
        self.flat = Flat.objects.create(society=self.society, block="N", flat_number="101")
        self.flat.residents.add(self.resident)

        self.published_notice = Notice.objects.create(
            society=self.society,
            title="Lift maintenance announcement",
            content="Lift maintenance will take place during the scheduled service window.",
            priority=Notice.Priority.HIGH,
            is_published=True,
            created_by=self.admin,
        )

    def test_admin_can_create_published_notice(self):
        self.client.force_login(self.admin)
        response = self.client.post(reverse("notices:create"), {
            "society": self.society.pk,
            "title": "Water supply announcement",
            "content": "Water supply will be restored at the scheduled time.",
            "priority": Notice.Priority.NORMAL,
            "is_published": "on",
            "expires_at": (timezone.now() + timedelta(days=5)).strftime("%Y-%m-%dT%H:%M"),
        })
        self.assertEqual(response.status_code, 302)
        notice = Notice.objects.get(title="Water supply announcement")
        self.assertTrue(notice.is_published)
        self.assertIsNotNone(notice.published_at)

    def test_resident_can_view_published_notice_for_assigned_society(self):
        self.client.force_login(self.resident)
        response = self.client.get(reverse("notices:detail", args=[self.published_notice.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Lift maintenance announcement")

    def test_resident_cannot_view_notice_from_another_society(self):
        other_notice = Notice.objects.create(
            society=self.other_society,
            title="Other society announcement",
            content="This notice belongs to another society.",
            is_published=True,
            created_by=self.other_admin,
        )
        self.client.force_login(self.resident)
        response = self.client.get(reverse("notices:detail", args=[other_notice.pk]))
        self.assertEqual(response.status_code, 302)

    def test_resident_cannot_view_draft_or_expired_notice(self):
        draft = Notice.objects.create(
            society=self.society,
            title="Draft notice",
            content="This draft is not available to residents.",
            is_published=False,
            created_by=self.admin,
        )
        expired = Notice.objects.create(
            society=self.society,
            title="Expired notice",
            content="This expired notice is not available to residents.",
            is_published=True,
            expires_at=timezone.now() - timedelta(days=1),
            created_by=self.admin,
        )
        self.client.force_login(self.resident)
        self.assertEqual(self.client.get(reverse("notices:detail", args=[draft.pk])).status_code, 302)
        self.assertEqual(self.client.get(reverse("notices:detail", args=[expired.pk])).status_code, 302)

    def test_admin_cannot_edit_another_admins_notice(self):
        other_notice = Notice.objects.create(
            society=self.other_society,
            title="Restricted notice",
            content="Only the other society administrator may edit this.",
            is_published=True,
            created_by=self.other_admin,
        )
        self.client.force_login(self.admin)
        response = self.client.get(reverse("notices:edit", args=[other_notice.pk]))
        self.assertEqual(response.status_code, 302)

    def test_notice_form_validation(self):
        self.client.force_login(self.admin)
        response = self.client.post(reverse("notices:create"), {
            "society": self.society.pk,
            "title": "Bad",
            "content": "Short",
            "priority": Notice.Priority.NORMAL,
        })
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Notice.objects.filter(title="Bad").exists())

    def test_admin_can_delete_managed_notice(self):
        self.client.force_login(self.admin)
        response = self.client.post(reverse("notices:delete", args=[self.published_notice.pk]))
        self.assertEqual(response.status_code, 302)
        self.assertFalse(Notice.objects.filter(pk=self.published_notice.pk).exists())

    def test_resident_cannot_delete_notice(self):
        self.client.force_login(self.resident)
        response = self.client.post(reverse("notices:delete", args=[self.published_notice.pk]))
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Notice.objects.filter(pk=self.published_notice.pk).exists())

    def test_anonymous_user_is_redirected_to_login(self):
        response = self.client.get(reverse("notices:list"))
        self.assertEqual(response.status_code, 302)

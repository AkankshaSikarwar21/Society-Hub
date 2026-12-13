from datetime import timedelta

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import User
from society.models import Society, Flat

from .models import Facility, Booking


class FacilityBookingTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user("facility-admin", password="Pass1234!", role=User.Role.ADMIN)
        self.other_admin = User.objects.create_user("other-facility-admin", password="Pass1234!", role=User.Role.ADMIN)
        self.resident = User.objects.create_user("facility-resident", password="Pass1234!", role=User.Role.RESIDENT)
        self.other_resident = User.objects.create_user("other-facility-resident", password="Pass1234!", role=User.Role.RESIDENT)

        self.society = Society.objects.create(
            name="Facility Society",
            address="30 Facility Road",
            city="Pune",
            state="Maharashtra",
            pincode="411001",
            administrator=self.admin,
        )
        self.other_society = Society.objects.create(
            name="Other Facility Society",
            address="40 Facility Road",
            city="Mumbai",
            state="Maharashtra",
            pincode="400001",
            administrator=self.other_admin,
        )
        self.flat = Flat.objects.create(society=self.society, block="F", flat_number="101")
        self.flat.residents.add(self.resident)
        self.other_flat = Flat.objects.create(society=self.other_society, block="G", flat_number="201")
        self.other_flat.residents.add(self.other_resident)

        self.facility = Facility.objects.create(
            society=self.society,
            name="Community Hall",
            description="Hall for society events",
            location="Ground floor",
            capacity=100,
            hourly_rate="500.00",
            is_active=True,
        )

    def test_admin_can_create_facility(self):
        self.client.force_login(self.admin)
        response = self.client.post(reverse("facilities:create"), {
            "society": self.society.pk,
            "name": "Tennis Court",
            "description": "Court for resident matches",
            "location": "Block F",
            "capacity": 4,
            "hourly_rate": "100.00",
            "is_active": "on",
        })
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Facility.objects.filter(name="Tennis Court", society=self.society).exists())

    def test_resident_can_create_valid_booking(self):
        start = timezone.now() + timedelta(days=2)
        end = start + timedelta(hours=2)
        self.client.force_login(self.resident)
        response = self.client.post(reverse("facilities:booking_create", args=[self.facility.pk]), {
            "facility": self.facility.pk,
            "flat": self.flat.pk,
            "start_time": start.strftime("%Y-%m-%dT%H:%M"),
            "end_time": end.strftime("%Y-%m-%dT%H:%M"),
            "purpose": "Family celebration",
            "notes": "Small gathering",
        })
        self.assertEqual(response.status_code, 302)
        booking = Booking.objects.get(purpose="Family celebration")
        self.assertEqual(booking.resident, self.resident)
        self.assertEqual(booking.status, Booking.Status.PENDING)

    def test_resident_cannot_book_for_flat_in_another_society(self):
        start = timezone.now() + timedelta(days=3)
        end = start + timedelta(hours=2)
        self.client.force_login(self.resident)
        response = self.client.post(reverse("facilities:booking_create", args=[self.facility.pk]), {
            "facility": self.facility.pk,
            "flat": self.other_flat.pk,
            "start_time": start.strftime("%Y-%m-%dT%H:%M"),
            "end_time": end.strftime("%Y-%m-%dT%H:%M"),
            "purpose": "Unauthorized booking",
        })
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Booking.objects.filter(purpose="Unauthorized booking").exists())

    def test_admin_can_approve_pending_booking(self):
        booking = Booking.objects.create(
            facility=self.facility,
            resident=self.resident,
            flat=self.flat,
            start_time=timezone.now() + timedelta(days=4),
            end_time=timezone.now() + timedelta(days=4, hours=2),
            purpose="Resident meeting",
        )
        self.client.force_login(self.admin)
        response = self.client.post(reverse("facilities:booking_approve", args=[booking.pk]))
        self.assertEqual(response.status_code, 302)
        booking.refresh_from_db()
        self.assertEqual(booking.status, Booking.Status.APPROVED)
        self.assertEqual(booking.reviewed_by, self.admin)

    def test_overlapping_booking_cannot_be_approved(self):
        start = timezone.now() + timedelta(days=5)
        end = start + timedelta(hours=3)
        first = Booking.objects.create(
            facility=self.facility,
            resident=self.resident,
            flat=self.flat,
            start_time=start,
            end_time=end,
            purpose="First booking",
            status=Booking.Status.APPROVED,
        )
        second = Booking.objects.create(
            facility=self.facility,
            resident=self.other_resident,
            flat=self.flat,
            start_time=start + timedelta(hours=1),
            end_time=end + timedelta(hours=1),
            purpose="Overlapping booking",
        )
        self.client.force_login(self.admin)
        response = self.client.post(reverse("facilities:booking_approve", args=[second.pk]))
        self.assertEqual(response.status_code, 302)
        second.refresh_from_db()
        self.assertEqual(second.status, Booking.Status.PENDING)

    def test_resident_can_cancel_own_booking(self):
        booking = Booking.objects.create(
            facility=self.facility,
            resident=self.resident,
            flat=self.flat,
            start_time=timezone.now() + timedelta(days=6),
            end_time=timezone.now() + timedelta(days=6, hours=1),
            purpose="Cancelable booking",
        )
        self.client.force_login(self.resident)
        response = self.client.post(reverse("facilities:booking_cancel", args=[booking.pk]))
        self.assertEqual(response.status_code, 302)
        booking.refresh_from_db()
        self.assertEqual(booking.status, Booking.Status.CANCELLED)

    def test_resident_cannot_cancel_other_residents_booking(self):
        booking = Booking.objects.create(
            facility=self.facility,
            resident=self.other_resident,
            flat=self.other_flat,
            start_time=timezone.now() + timedelta(days=7),
            end_time=timezone.now() + timedelta(days=7, hours=1),
            purpose="Other resident booking",
        )
        self.client.force_login(self.resident)
        response = self.client.post(reverse("facilities:booking_cancel", args=[booking.pk]))
        self.assertEqual(response.status_code, 302)
        booking.refresh_from_db()
        self.assertEqual(booking.status, Booking.Status.PENDING)

    def test_anonymous_user_is_redirected_to_login(self):
        response = self.client.get(reverse("facilities:list"))
        self.assertEqual(response.status_code, 302)

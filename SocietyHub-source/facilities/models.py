from django.conf import settings
from django.db import models
from django.utils import timezone


class Facility(models.Model):
    society = models.ForeignKey(
        "society.Society",
        on_delete=models.CASCADE,
        related_name="facilities",
    )
    name = models.CharField(max_length=150)
    description = models.TextField(blank=True)
    location = models.CharField(max_length=200, blank=True)
    capacity = models.PositiveIntegerField(default=1)
    hourly_rate = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0,
    )
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["society__name", "name"]
        constraints = [
            models.UniqueConstraint(
                fields=["society", "name"],
                name="unique_facility_in_society",
            )
        ]

    def __str__(self):
        return f"{self.name} - {self.society.name}"


class Booking(models.Model):
    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending"
        APPROVED = "APPROVED", "Approved"
        REJECTED = "REJECTED", "Rejected"
        CANCELLED = "CANCELLED", "Cancelled"
        COMPLETED = "COMPLETED", "Completed"

    facility = models.ForeignKey(
        Facility,
        on_delete=models.CASCADE,
        related_name="bookings",
    )
    resident = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="facility_bookings",
    )
    flat = models.ForeignKey(
        "society.Flat",
        on_delete=models.CASCADE,
        related_name="facility_bookings",
    )
    start_time = models.DateTimeField()
    end_time = models.DateTimeField()
    purpose = models.CharField(max_length=250)
    notes = models.TextField(blank=True)
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
    )
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reviewed_facility_bookings",
    )
    reviewed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-start_time"]
        indexes = [
            models.Index(fields=["facility", "start_time", "end_time"]),
            models.Index(fields=["status"]),
        ]

    def clean(self):
        super().clean()
        if self.start_time and self.end_time:
            if self.end_time <= self.start_time:
                from django.core.exceptions import ValidationError
                raise ValidationError({"end_time": "End time must be after start time."})

    @property
    def duration_hours(self):
        if not self.start_time or not self.end_time:
            return 0
        return round((self.end_time - self.start_time).total_seconds() / 3600, 2)

    def is_overlapping(self):
        if not self.facility_id or not self.start_time or not self.end_time:
            return False
        overlapping_statuses = [self.Status.PENDING, self.Status.APPROVED]
        qs = Booking.objects.filter(
            facility_id=self.facility_id,
            status__in=overlapping_statuses,
            start_time__lt=self.end_time,
            end_time__gt=self.start_time,
        )
        if self.pk:
            qs = qs.exclude(pk=self.pk)
        return qs.exists()

    def __str__(self):
        return f"{self.facility.name} - {self.start_time:%d %b %Y %H:%M}"

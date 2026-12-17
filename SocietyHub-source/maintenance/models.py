
from django.db import models


class MaintenanceTicket(models.Model):

    class Urgency(models.TextChoices):
        LOW = "LOW", "Low"
        MEDIUM = "MEDIUM", "Medium"
        HIGH = "HIGH", "High"
        CRITICAL = "CRITICAL", "Critical"

    # Unique ID generated from the imported dataset
    source_id = models.CharField(
        max_length=64,
        unique=True,
        help_text="Unique identifier from the imported dataset.",
    )

    # Original maintenance request text
    ticket_text = models.TextField()

    # Summary fields from the first issue
    category = models.CharField(max_length=50, default="other")
    sub_category = models.CharField(max_length=100, blank=True)
    location = models.CharField(max_length=100, blank=True)

    urgency = models.CharField(
        max_length=10,
        choices=Urgency.choices,
        default=Urgency.MEDIUM,
    )

    # Preserve every issue associated with this ticket
    issues = models.JSONField(default=list, blank=True)

    vendor_type = models.CharField(max_length=100, blank=True)

    entry_required = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["category", "urgency"]),
        ]

    def __str__(self):
        return f"{self.category} - {self.urgency}"

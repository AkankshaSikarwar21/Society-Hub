from django.contrib.auth.models import AbstractUser
from django.db import models

class User(AbstractUser):

    class Role(models.TextChoices):
        ADMIN = "ADMIN", "Admin"
        RESIDENT = "RESIDENT", "Resident"
        SECURITY = "SECURITY", "Security Guard"
        MAINTENANCE = "MAINTENANCE", "Maintenance Staff"

    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.RESIDENT
    )

    phone = models.CharField(
        max_length=15,
        blank=True
    )

    assigned_societies = models.ManyToManyField(
        "society.Society",
        blank=True,
        related_name="assigned_staff",
    )

    def __str__(self):
        return f"{self.username} ({self.get_role_display()})"
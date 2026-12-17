
from django.db import models
from django.conf import settings


class Society(models.Model):
    name = models.CharField(max_length=200)
    address = models.TextField()
    city = models.CharField(max_length=100)
    state = models.CharField(max_length=100)
    pincode = models.CharField(max_length=10)

    administrator = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="managed_societies",
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name_plural = "Societies"
        ordering = ["name"]

    def __str__(self):
        return self.name


class Flat(models.Model):
    society = models.ForeignKey(
        Society,
        on_delete=models.CASCADE,
        related_name="flats",
    )

    block = models.CharField(max_length=50)
    flat_number = models.CharField(max_length=20)
    floor = models.PositiveIntegerField(default=0)
    area_sqft = models.PositiveIntegerField(
        null=True,
        blank=True,
    )

    residents = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        blank=True,
        related_name="society_flats",
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["block", "flat_number"]
        constraints = [
            models.UniqueConstraint(
                fields=["society", "block", "flat_number"],
                name="unique_flat_in_society",
            )
        ]

    def __str__(self):
        return f"{self.block} - {self.flat_number}"

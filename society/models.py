from django.db import models


class Block(models.Model):
    name = models.CharField(max_length=50, unique=True)
    description = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Flat(models.Model):

    STATUS_CHOICES = [
        ("occupied", "Occupied"),
        ("vacant", "Vacant"),
    ]

    block = models.ForeignKey(
        Block,
        on_delete=models.CASCADE,
        related_name="flats"
    )

    flat_number = models.CharField(max_length=20)
    floor_number = models.PositiveIntegerField(default=0)

    resident_name = models.CharField(
        max_length=100,
        blank=True
    )

    resident_phone = models.CharField(
        max_length=15,
        blank=True
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="vacant"
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["block__name", "floor_number", "flat_number"]
        constraints = [
            models.UniqueConstraint(
                fields=["block", "flat_number"],
                name="unique_flat_per_block"
            )
        ]

    def __str__(self):
        return f"{self.block.name} - {self.flat_number}"
from django.contrib import admin
from .models import Block, Flat


@admin.register(Block)
class BlockAdmin(admin.ModelAdmin):
    list_display = ("name", "description")
    search_fields = ("name",)


@admin.register(Flat)
class FlatAdmin(admin.ModelAdmin):
    list_display = (
        "flat_number",
        "block",
        "floor_number",
        "resident_name",
        "status",
    )

    list_filter = ("block", "status", "floor_number")

    search_fields = (
        "flat_number",
        "resident_name",
        "resident_phone",
    )
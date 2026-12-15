
from django.contrib import admin
from .models import Society, Flat


@admin.register(Society)
class SocietyAdmin(admin.ModelAdmin):
    list_display = ("name", "city", "state", "pincode", "administrator")
    search_fields = ("name", "city", "state", "pincode")
    list_filter = ("city", "state")


@admin.register(Flat)
class FlatAdmin(admin.ModelAdmin):
    list_display = ("flat_number", "block", "society", "floor", "area_sqft")
    list_filter = ("society", "block", "floor")
    search_fields = ("flat_number", "block", "society__name")
    filter_horizontal = ("residents",)

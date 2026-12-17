from django.contrib import admin

from .models import Facility, Booking


@admin.register(Facility)
class FacilityAdmin(admin.ModelAdmin):
    list_display = ("name", "society", "location", "capacity", "hourly_rate", "is_active")
    list_filter = ("society", "is_active")
    search_fields = ("name", "location", "society__name")
    ordering = ("society", "name")


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ("facility", "resident", "flat", "start_time", "end_time", "status", "reviewed_by")
    list_filter = ("status", "facility__society", "facility")
    search_fields = ("resident__username", "flat__flat_number", "facility__name", "purpose")
    ordering = ("-start_time",)

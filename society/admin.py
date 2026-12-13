from django.contrib import admin
from .models import Society, Flat


class FlatInline(admin.TabularInline):
    model = Flat
    extra = 1


@admin.register(Society)
class SocietyAdmin(admin.ModelAdmin):
    list_display = ("name", "city", "state", "pincode", "administrator")
    search_fields = ("name", "city", "pincode")
    list_filter = ("city", "state")
    inlines = [FlatInline]


@admin.register(Flat)
class FlatAdmin(admin.ModelAdmin):
    list_display = ("block", "flat_number", "society", "floor")
    search_fields = ("block", "flat_number")
    list_filter = ("society", "block")
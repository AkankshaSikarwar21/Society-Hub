from django import forms
from django.utils import timezone

from society.models import Society, Flat

from .models import Facility, Booking


class FacilityForm(forms.ModelForm):
    class Meta:
        model = Facility
        fields = ["society", "name", "description", "location", "capacity", "hourly_rate", "is_active"]
        widgets = {
            "society": forms.Select(attrs={"class": "form-select"}),
            "name": forms.TextInput(attrs={"class": "form-control"}),
            "description": forms.Textarea(attrs={"class": "form-control", "rows": 4}),
            "location": forms.TextInput(attrs={"class": "form-control"}),
            "capacity": forms.NumberInput(attrs={"class": "form-control", "min": "1"}),
            "hourly_rate": forms.NumberInput(attrs={"class": "form-control", "min": "0", "step": "0.01"}),
            "is_active": forms.CheckboxInput(attrs={"class": "form-check-input"}),
        }

    def __init__(self, *args, allowed_societies=None, **kwargs):
        super().__init__(*args, **kwargs)
        if allowed_societies is not None:
            self.fields["society"].queryset = allowed_societies

    def clean_name(self):
        name = self.cleaned_data["name"].strip()
        if len(name) < 3:
            raise forms.ValidationError("Facility name must contain at least 3 characters.")
        return name

    def clean_capacity(self):
        capacity = self.cleaned_data["capacity"]
        if capacity < 1:
            raise forms.ValidationError("Capacity must be at least 1.")
        return capacity

    def clean_hourly_rate(self):
        rate = self.cleaned_data["hourly_rate"]
        if rate < 0:
            raise forms.ValidationError("Hourly rate cannot be negative.")
        return rate


class BookingForm(forms.ModelForm):
    class Meta:
        model = Booking
        fields = ["facility", "flat", "start_time", "end_time", "purpose", "notes"]
        widgets = {
            "facility": forms.Select(attrs={"class": "form-select"}),
            "flat": forms.Select(attrs={"class": "form-select"}),
            "start_time": forms.DateTimeInput(attrs={"class": "form-control", "type": "datetime-local"}),
            "end_time": forms.DateTimeInput(attrs={"class": "form-control", "type": "datetime-local"}),
            "purpose": forms.TextInput(attrs={"class": "form-control", "placeholder": "Purpose of booking"}),
            "notes": forms.Textarea(attrs={"class": "form-control", "rows": 4, "placeholder": "Optional notes"}),
        }

    def clean_purpose(self):
        purpose = self.cleaned_data["purpose"].strip()
        if len(purpose) < 5:
            raise forms.ValidationError("Purpose must contain at least 5 characters.")
        return purpose

    def clean(self):
        cleaned_data = super().clean()
        start_time = cleaned_data.get("start_time")
        end_time = cleaned_data.get("end_time")
        facility = cleaned_data.get("facility")

        if start_time and end_time:
            if end_time <= start_time:
                self.add_error("end_time", "End time must be after start time.")
            if start_time < timezone.now():
                self.add_error("start_time", "Booking start time cannot be in the past.")

        if facility and start_time and end_time:
            overlaps = Booking.objects.filter(
                facility=facility,
                status__in=[Booking.Status.PENDING, Booking.Status.APPROVED],
                start_time__lt=end_time,
                end_time__gt=start_time,
            )
            if self.instance.pk:
                overlaps = overlaps.exclude(pk=self.instance.pk)
            if overlaps.exists():
                raise forms.ValidationError("This facility is already booked or pending during that time.")

        return cleaned_data


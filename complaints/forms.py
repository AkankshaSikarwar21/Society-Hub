from django import forms

from .models import Complaint


class ComplaintForm(forms.ModelForm):
    class Meta:
        model = Complaint
        fields = ["flat", "title", "description", "category", "priority"]
        widgets = {
            "flat": forms.Select(attrs={"class": "form-select"}),
            "title": forms.TextInput(attrs={"class": "form-control", "placeholder": "Brief complaint subject"}),
            "description": forms.Textarea(attrs={"class": "form-control", "rows": 5, "placeholder": "Describe the issue and any relevant details"}),
            "category": forms.Select(attrs={"class": "form-select"}),
            "priority": forms.Select(attrs={"class": "form-select"}),
        }

    def clean_title(self):
        title = self.cleaned_data["title"].strip()
        if len(title) < 5:
            raise forms.ValidationError("Subject must be at least 5 characters.")
        return title

    def clean_description(self):
        description = self.cleaned_data["description"].strip()
        if len(description) < 10:
            raise forms.ValidationError("Description must be at least 10 characters.")
        return description


class AdminComplaintForm(forms.ModelForm):
    class Meta:
        model = Complaint
        fields = ["priority", "status", "assigned_to", "admin_remarks"]
        widgets = {
            "priority": forms.Select(attrs={"class": "form-select"}),
            "status": forms.Select(attrs={"class": "form-select"}),
            "assigned_to": forms.Select(attrs={"class": "form-select"}),
            "admin_remarks": forms.Textarea(attrs={"class": "form-control", "rows": 4}),
        }


class MaintenanceComplaintForm(forms.ModelForm):
    class Meta:
        model = Complaint
        fields = ["status", "admin_remarks"]
        widgets = {
            "status": forms.Select(attrs={"class": "form-select"}),
            "admin_remarks": forms.Textarea(attrs={"class": "form-control", "rows": 4}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["status"].choices = [
            (Complaint.Status.IN_PROGRESS, "In Progress"),
            (Complaint.Status.RESOLVED, "Resolved"),
        ]

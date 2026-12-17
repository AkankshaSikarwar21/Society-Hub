from django import forms

from accounts.models import User

from .models import Society, Flat


class SocietyForm(forms.ModelForm):
    class Meta:
        model = Society
        fields = ["name", "address", "city", "state", "pincode", "administrator"]
        widgets = {
            "name": forms.TextInput(attrs={"class": "form-control"}),
            "address": forms.Textarea(attrs={"class": "form-control", "rows": 3}),
            "city": forms.TextInput(attrs={"class": "form-control"}),
            "state": forms.TextInput(attrs={"class": "form-control"}),
            "pincode": forms.TextInput(attrs={"class": "form-control", "maxlength": "10"}),
            "administrator": forms.Select(attrs={"class": "form-select"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["administrator"].queryset = User.objects.filter(role=User.Role.ADMIN, is_active=True)

    def clean_name(self):
        name = self.cleaned_data["name"].strip()
        if len(name) < 3:
            raise forms.ValidationError("Society name must contain at least 3 characters.")
        return name

    def clean_pincode(self):
        pincode = self.cleaned_data["pincode"].strip()
        if not pincode.isdigit() or len(pincode) < 4:
            raise forms.ValidationError("Enter a valid numeric pincode.")
        return pincode


class FlatForm(forms.ModelForm):
    class Meta:
        model = Flat
        fields = ["society", "block", "flat_number", "floor", "area_sqft"]
        widgets = {
            "society": forms.Select(attrs={"class": "form-select"}),
            "block": forms.TextInput(attrs={"class": "form-control"}),
            "flat_number": forms.TextInput(attrs={"class": "form-control"}),
            "floor": forms.NumberInput(attrs={"class": "form-control", "min": "0"}),
            "area_sqft": forms.NumberInput(attrs={"class": "form-control", "min": "1"}),
        }

    def clean_block(self):
        return self.cleaned_data["block"].strip().upper()

    def clean_flat_number(self):
        return self.cleaned_data["flat_number"].strip().upper()


class ResidentAssignmentForm(forms.Form):
    residents = forms.ModelMultipleChoiceField(
        queryset=User.objects.none(),
        required=False,
        widget=forms.SelectMultiple(attrs={"class": "form-select", "size": "8"}),
        help_text="Hold Ctrl/Cmd to select multiple residents.",
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["residents"].queryset = User.objects.filter(
            role=User.Role.RESIDENT,
            is_active=True,
        ).order_by("first_name", "username")

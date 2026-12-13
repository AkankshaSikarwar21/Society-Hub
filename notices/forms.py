from django import forms

from society.models import Society

from .models import Notice


class NoticeForm(forms.ModelForm):
    class Meta:
        model = Notice
        fields = ["society", "title", "content", "priority", "is_published", "expires_at"]
        widgets = {
            "society": forms.Select(attrs={"class": "form-select"}),
            "title": forms.TextInput(attrs={"class": "form-control", "placeholder": "Notice title"}),
            "content": forms.Textarea(attrs={"class": "form-control", "rows": 7, "placeholder": "Notice details"}),
            "priority": forms.Select(attrs={"class": "form-select"}),
            "is_published": forms.CheckboxInput(attrs={"class": "form-check-input"}),
            "expires_at": forms.DateTimeInput(attrs={"class": "form-control", "type": "datetime-local"}),
        }

    def __init__(self, *args, allowed_societies=None, **kwargs):
        super().__init__(*args, **kwargs)
        if allowed_societies is not None:
            self.fields["society"].queryset = allowed_societies

    def clean_title(self):
        title = self.cleaned_data["title"].strip()
        if len(title) < 5:
            raise forms.ValidationError("Notice title must contain at least 5 characters.")
        return title

    def clean_content(self):
        content = self.cleaned_data["content"].strip()
        if len(content) < 10:
            raise forms.ValidationError("Notice content must contain at least 10 characters.")
        return content

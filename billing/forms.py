from django import forms

from society.models import Flat

from .models import MaintenanceBill, PaymentTransaction


class MaintenanceBillForm(forms.ModelForm):
    class Meta:
        model = MaintenanceBill
        fields = [
            "flat",
            "bill_number",
            "billing_month",
            "maintenance_amount",
            "additional_charges",
            "due_date",
            "description",
        ]
        widgets = {
            "flat": forms.Select(attrs={"class": "form-select"}),
            "bill_number": forms.TextInput(attrs={"class": "form-control", "placeholder": "Example: SOC-2026-001"}),
            "billing_month": forms.DateInput(attrs={"class": "form-control", "type": "date"}),
            "maintenance_amount": forms.NumberInput(attrs={"class": "form-control", "min": "0", "step": "0.01"}),
            "additional_charges": forms.NumberInput(attrs={"class": "form-control", "min": "0", "step": "0.01"}),
            "due_date": forms.DateInput(attrs={"class": "form-control", "type": "date"}),
            "description": forms.Textarea(attrs={"class": "form-control", "rows": 4, "placeholder": "Optional bill description"}),
        }

    def clean_bill_number(self):
        bill_number = self.cleaned_data["bill_number"].strip().upper()
        if len(bill_number) < 3:
            raise forms.ValidationError("Bill number must contain at least 3 characters.")
        return bill_number

    def clean_maintenance_amount(self):
        amount = self.cleaned_data["maintenance_amount"]
        if amount < 0:
            raise forms.ValidationError("Maintenance amount cannot be negative.")
        return amount

    def clean_additional_charges(self):
        charges = self.cleaned_data["additional_charges"]
        if charges < 0:
            raise forms.ValidationError("Additional charges cannot be negative.")
        return charges

    def clean(self):
        cleaned_data = super().clean()
        billing_month = cleaned_data.get("billing_month")
        due_date = cleaned_data.get("due_date")

        if billing_month and billing_month.day != 1:
            self.add_error("billing_month", "Billing month must use the first day of the month.")
        if billing_month and due_date and due_date < billing_month:
            self.add_error("due_date", "Due date cannot be before the billing month.")
        return cleaned_data


class PaymentTransactionForm(forms.ModelForm):
    class Meta:
        model = PaymentTransaction
        fields = ["payer", "amount", "payment_date", "payment_method", "transaction_reference"]
        widgets = {
            "payer": forms.Select(attrs={"class": "form-select"}),
            "amount": forms.NumberInput(attrs={"class": "form-control", "min": "0", "step": "0.01"}),
            "payment_date": forms.DateTimeInput(attrs={"class": "form-control", "type": "datetime-local"}),
            "payment_method": forms.Select(attrs={"class": "form-select"}),
            "transaction_reference": forms.TextInput(attrs={"class": "form-control", "placeholder": "Bank, UPI or cheque reference"}),
        }

    def clean_amount(self):
        amount = self.cleaned_data["amount"]
        if amount <= 0:
            raise forms.ValidationError("Payment amount must be greater than zero.")
        return amount

    def clean_transaction_reference(self):
        return self.cleaned_data["transaction_reference"].strip()


from django.urls import path

from . import views

app_name = "billing"

urlpatterns = [
    path("", views.bill_list, name="list"),
    path("create/", views.bill_create, name="create"),
    path("export/bills/", views.export_bills_report, name="export_bills_report"),
    path("export/payments/", views.export_payments_report, name="export_payments_report"),
    path("<int:pk>/", views.bill_detail, name="detail"),
    path("<int:pk>/manage/", views.bill_manage, name="manage"),
    path("<int:bill_pk>/payments/create/", views.payment_create, name="payment_create"),
    path("payments/", views.payment_list, name="payment_list"),
    path("payments/<int:pk>/", views.payment_detail, name="payment_detail"),
    path("payments/<int:pk>/manage/", views.payment_manage, name="payment_manage"),
    path("payments/<int:pk>/receipt/", views.payment_receipt, name="payment_receipt"),
]

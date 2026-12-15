
from django.urls import path

from . import views

app_name = "complaints"

urlpatterns = [
    path("", views.complaint_list, name="list"),
    path("register/", views.complaint_create, name="create"),

    path(
        "export/",
        views.export_complaints_report,
        name="export_report",
    ),

    path("<int:pk>/", views.complaint_detail, name="detail"),
    path("<int:pk>/manage/", views.complaint_manage, name="manage"),
]

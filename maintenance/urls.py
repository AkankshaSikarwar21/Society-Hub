
from django.urls import path
from . import views

app_name = "maintenance"

urlpatterns = [
    path(
        "dashboard/",
        views.maintenance_dashboard,
        name="dashboard",
    ),
]
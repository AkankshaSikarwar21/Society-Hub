
from django.urls import path
from accounts.views import dashboard_view
from . import views

urlpatterns = [
    path("", dashboard_view, name="dashboard"),

    path(
        "reports/",
        views.reports_dashboard,
        name="reports",
    ),
]

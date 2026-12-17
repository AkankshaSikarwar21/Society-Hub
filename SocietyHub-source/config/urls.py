
from django.contrib import admin
from django.urls import path, include

from accounts.views import home_view


urlpatterns = [
    path("", home_view, name="home"),
    path("admin/", admin.site.urls),

    path("accounts/", include("accounts.urls")),
    path("dashboard/", include("dashboard.urls")),
    path("visitors/", include("visitors.urls")),
    path("complaints/", include("complaints.urls")),
    path("billing/", include("billing.urls")),
    path("society/", include("society.urls")),
    path("facilities/", include("facilities.urls")),
    path("notices/", include("notices.urls")),
    path("maintenance/", include("maintenance.urls")),
]

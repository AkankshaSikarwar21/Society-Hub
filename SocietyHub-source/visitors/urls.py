
from django.urls import path
from . import views

app_name = "visitors"

urlpatterns = [
    path("", views.visitor_list, name="list"),
    path("register/", views.register_visitor, name="register"),

    path(
        "export/",
        views.export_visitor_report,
        name="export_report",
    ),

    path("<int:pk>/approve/", views.approve_visitor, name="approve"),
    path("<int:pk>/reject/", views.reject_visitor, name="reject"),
    path("<int:pk>/check-in/", views.check_in_visitor, name="check_in"),
    path("<int:pk>/check-out/", views.check_out_visitor, name="check_out"),
]

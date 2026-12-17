from django.urls import path

from . import views

app_name = "society"

urlpatterns = [
    path("", views.society_list, name="list"),
    path("create/", views.society_create, name="create"),
    path("<int:pk>/", views.society_detail, name="detail"),
    path("<int:pk>/edit/", views.society_edit, name="edit"),
    path("<int:pk>/flats/create/", views.flat_create, name="flat_create"),
    path("flats/<int:pk>/", views.flat_detail, name="flat_detail"),
    path("flats/<int:pk>/edit/", views.flat_edit, name="flat_edit"),
    path("flats/<int:pk>/residents/", views.resident_assignment, name="resident_assignment"),
    path("flats/manage/", views.manage_flats, name="manage_flats"),
    path("analytics/occupancy/",views.occupancy_analytics,name="occupancy_analytics",),	
    path("analytics/occupancy/export/",views.export_occupancy_report,name="export_occupancy_report",
),
path(
    "analytics/residents/export/",
    views.export_resident_report,
    name="export_resident_report",
),
path(
    "residents/directory/",
    views.resident_directory,
    name="resident_directory",
),

]

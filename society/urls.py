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
]

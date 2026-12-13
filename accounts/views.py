
from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.views import PasswordChangeView
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.views.decorators.http import require_POST
from django.urls import reverse_lazy

from .forms import ResidentRegistrationForm, ProfileForm
from dashboard.services import get_dashboard_context


def register_view(request):

    if request.user.is_authenticated:
        return redirect("dashboard")

    if request.method == "POST":
        form = ResidentRegistrationForm(request.POST)

        if form.is_valid():
            user = form.save()
            login(request, user)

            messages.success(
                request,
                "Your SocietyHub account has been created successfully!"
            )

            return redirect("dashboard")

    else:
        form = ResidentRegistrationForm()

    return render(request, "accounts/register.html", {"form": form})


def login_view(request):

    if request.user.is_authenticated:
        return redirect("dashboard")

    if request.method == "POST":
        username = request.POST.get("username")
        password = request.POST.get("password")

        user = authenticate(
            request,
            username=username,
            password=password
        )

        if user is not None:
            login(request, user)
            return redirect("dashboard")

        messages.error(request, "Invalid username or password.")

    return render(request, "accounts/login.html")


def home_view(request):
    if request.user.is_authenticated:
        return redirect("dashboard")
    return render(request, "home/index.html")


@login_required
def dashboard_view(request):

    role = request.user.role

    if role == "ADMIN":
        template = "dashboard/admin_dashboard.html"

    elif role == "RESIDENT":
        template = "dashboard/resident_dashboard.html"

    elif role == "SECURITY":
        template = "dashboard/security_dashboard.html"

    elif role == "MAINTENANCE":
        template = "dashboard/maintenance_dashboard.html"

    else:
        template = "dashboard/resident_dashboard.html"

    context = get_dashboard_context(request.user)
    return render(request, template, context)


@login_required
def profile_view(request):
    if request.method == "POST":
        form = ProfileForm(request.POST, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, "Your profile has been updated.")
            return redirect("profile")
    else:
        form = ProfileForm(instance=request.user)
    return render(request, "accounts/profile.html", {"form": form})


class SocietyPasswordChangeView(PasswordChangeView):
    template_name = "accounts/password_change.html"
    success_url = reverse_lazy("profile")

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, "Your password has been changed.")
        return response


@login_required
@require_POST
def logout_view(request):
    logout(request)
    messages.success(request, "You have been logged out.")
    return redirect("login")

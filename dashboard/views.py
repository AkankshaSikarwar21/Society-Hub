
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect

from .services import get_dashboard_context


@login_required
def reports_dashboard(request):

    # Only administrators can access society reports
    if request.user.role != "ADMIN" and not request.user.is_superuser:
        messages.error(
            request,
            "You do not have permission to access society reports."
        )
        return redirect("dashboard")

    # Reuse existing analytics calculations
    context = get_dashboard_context(request.user)

    return render(
        request,
        "dashboard/reports.html",
        context
    )

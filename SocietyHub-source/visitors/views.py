import csv
from django.http import HttpResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST
from django.utils import timezone
from django import forms
from django.db.models import Q
from django.core.paginator import Paginator

from .models import Visitor


def _can_manage_visitor(user, visitor):
    if user.is_superuser:
        return True
    if user.role == "ADMIN":
        return visitor.flat.society.administrator_id == user.pk
    if user.role == "SECURITY":
        return user.assigned_societies.filter(pk=visitor.flat.society_id).exists()
    return False


class VisitorForm(forms.ModelForm):
    class Meta:
        model = Visitor
        fields = ["visitor_name", "phone", "flat", "purpose"]
        widgets = {
            "visitor_name": forms.TextInput(attrs={"class": "form-control"}),
            "phone": forms.TextInput(attrs={"class": "form-control", "inputmode": "tel"}),
            "flat": forms.Select(attrs={"class": "form-select"}),
            "purpose": forms.TextInput(attrs={"class": "form-control"}),
        }



@login_required
def visitor_list(request):
    visitors = Visitor.objects.select_related(
        "flat", "flat__society", "approved_by"
    ).order_by("-created_at")

    # Role-based access
    if request.user.role == "RESIDENT":
        visitors = visitors.filter(flat__residents=request.user)

    elif request.user.role == "ADMIN" and not request.user.is_superuser:
        visitors = visitors.filter(
            flat__society__administrator=request.user
        )

    elif request.user.role == "SECURITY" and not request.user.is_superuser:
        visitors = visitors.filter(
            flat__society__in=request.user.assigned_societies.all()
        )

    elif request.user.role == "MAINTENANCE":
        visitors = Visitor.objects.none()

    # Search filter
    search = request.GET.get("search", "").strip()

    if search:
        visitors = visitors.filter(
            Q(visitor_name__icontains=search) |
            Q(phone__icontains=search)
        )

    # Status filter
    status = request.GET.get("status", "").strip()

    if status in Visitor.Status.values:
        visitors = visitors.filter(status=status)
    else:
        status = ""

    visitors = visitors.order_by("-created_at")
    page = Paginator(visitors, 10).get_page(request.GET.get("page"))

    return render(request, "visitors/visitor_list.html", {
        "visitors": page.object_list,
        "page_obj": page,
        "visitor_statuses": Visitor.Status.choices,
        "selected_status": status,
        "search_query": search,
    })


@login_required
def export_visitor_report(request):

    if request.user.role != "ADMIN" and not request.user.is_superuser:
        messages.error(
            request,
            "You do not have permission to export visitor reports."
        )
        return redirect("visitors:list")

    visitors = Visitor.objects.select_related(
        "flat",
        "flat__society",
        "approved_by"
    )

    if not request.user.is_superuser:
        visitors = visitors.filter(
            flat__society__administrator=request.user
        )

    visitors = visitors.order_by("-created_at")

    response = HttpResponse(
        content_type="text/csv; charset=utf-8-sig"
    )
    response["Content-Disposition"] = (
        'attachment; filename="society_visitor_report.csv"'
    )

    writer = csv.writer(response)

    writer.writerow([
        "Visitor ID",
        "Visitor Name",
        "Phone",
        "Society",
        "Block",
        "Flat Number",
        "Purpose",
        "Status",
        "Approved By",
        "Entry Time",
        "Exit Time",
        "Registration Date",
    ])

    for visitor in visitors:
        writer.writerow([
            visitor.pk,
            visitor.visitor_name,
            visitor.phone,
            visitor.flat.society.name,
            visitor.flat.block,
            visitor.flat.flat_number,
            visitor.purpose,
            visitor.get_status_display(),
            visitor.approved_by.get_full_name()
            if visitor.approved_by else "",
            visitor.entry_time.strftime("%d-%m-%Y %H:%M")
            if visitor.entry_time else "",
            visitor.exit_time.strftime("%d-%m-%Y %H:%M")
            if visitor.exit_time else "",
            visitor.created_at.strftime("%d-%m-%Y %H:%M"),
        ])

    return response



@login_required
def register_visitor(request):
    if request.user.role == "MAINTENANCE":
        messages.error(request, "Maintenance staff cannot register visitors.")
        return redirect("visitors:list")

    if request.method == "POST":
        form = VisitorForm(request.POST)
        if form.is_valid():
            visitor = form.save(commit=False)

            if request.user.role == "RESIDENT":
                if not visitor.flat.residents.filter(pk=request.user.pk).exists():
                    messages.error(request, "You can register visitors only for your own flat.")
                    return redirect("visitors:register")

            if request.user.role == "ADMIN" and not request.user.is_superuser:
                if visitor.flat.society.administrator_id != request.user.pk:
                    messages.error(request, "You can register visitors only for your managed society.")
                    return redirect("visitors:register")

            if request.user.role == "SECURITY" and not request.user.is_superuser:
                if not request.user.assigned_societies.filter(pk=visitor.flat.society_id).exists():
                    messages.error(request, "You can register visitors only for your assigned societies.")
                    return redirect("visitors:register")

            visitor.save()
            messages.success(request, "Visitor registered successfully.")
            return redirect("visitors:list")
    else:
        form = VisitorForm()

        if request.user.role == "RESIDENT":
            form.fields["flat"].queryset = request.user.society_flats.all()
        elif request.user.role == "ADMIN" and not request.user.is_superuser:
            from society.models import Flat
            form.fields["flat"].queryset = Flat.objects.filter(
                society__administrator=request.user
            )
        elif request.user.role == "SECURITY" and not request.user.is_superuser:
            from society.models import Flat
            form.fields["flat"].queryset = Flat.objects.filter(
                society__in=request.user.assigned_societies.all()
            )

    return render(request, "visitors/visitor_form.html", {"form": form})


@login_required
@require_POST
def approve_visitor(request, pk):
    if request.user.role not in ["ADMIN", "SECURITY"]:
        messages.error(request, "You do not have permission.")
        return redirect("visitors:list")

    visitor = get_object_or_404(Visitor, pk=pk)
    if not _can_manage_visitor(request.user, visitor):
        messages.error(request, "You do not have permission to manage this visitor.")
        return redirect("visitors:list")
    if visitor.status != Visitor.Status.PENDING:
        messages.error(request, "Only pending visitors can be approved.")
        return redirect("visitors:list")
    visitor.status = Visitor.Status.APPROVED
    visitor.approved_by = request.user
    visitor.save(update_fields=["status", "approved_by"])

    messages.success(request, "Visitor approved.")
    return redirect("visitors:list")


@login_required
@require_POST
def reject_visitor(request, pk):
    if request.user.role not in ["ADMIN", "SECURITY"]:
        messages.error(request, "You do not have permission.")
        return redirect("visitors:list")

    visitor = get_object_or_404(Visitor, pk=pk)
    if not _can_manage_visitor(request.user, visitor):
        messages.error(request, "You do not have permission to manage this visitor.")
        return redirect("visitors:list")
    if visitor.status != Visitor.Status.PENDING:
        messages.error(request, "Only pending visitors can be rejected.")
        return redirect("visitors:list")
    visitor.status = Visitor.Status.REJECTED
    visitor.approved_by = request.user
    visitor.save(update_fields=["status", "approved_by"])

    messages.success(request, "Visitor rejected.")
    return redirect("visitors:list")


@login_required
@require_POST
def check_in_visitor(request, pk):
    if request.user.role not in ["ADMIN", "SECURITY"]:
        messages.error(request, "You do not have permission.")
        return redirect("visitors:list")

    visitor = get_object_or_404(Visitor, pk=pk)
    if not _can_manage_visitor(request.user, visitor):
        messages.error(request, "You do not have permission to manage this visitor.")
        return redirect("visitors:list")

    if visitor.status == Visitor.Status.APPROVED:
        visitor.status = Visitor.Status.CHECKED_IN
        visitor.entry_time = timezone.now()
        visitor.save(update_fields=["status", "entry_time"])
        messages.success(request, "Visitor checked in.")
    else:
        messages.error(request, "Only approved visitors can check in.")

    return redirect("visitors:list")


@login_required
@require_POST
def check_out_visitor(request, pk):
    if request.user.role not in ["ADMIN", "SECURITY"]:
        messages.error(request, "You do not have permission.")
        return redirect("visitors:list")

    visitor = get_object_or_404(Visitor, pk=pk)
    if not _can_manage_visitor(request.user, visitor):
        messages.error(request, "You do not have permission to manage this visitor.")
        return redirect("visitors:list")

    if visitor.status == Visitor.Status.CHECKED_IN:
        visitor.status = Visitor.Status.CHECKED_OUT
        visitor.exit_time = timezone.now()
        visitor.save(update_fields=["status", "exit_time"])
        messages.success(request, "Visitor checked out.")
    else:
        messages.error(request, "Visitor is not currently checked in.")

    return redirect("visitors:list")

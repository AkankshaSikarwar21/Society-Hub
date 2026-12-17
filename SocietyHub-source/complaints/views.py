import csv
from django.http import HttpResponse
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from accounts.models import User

from .forms import AdminComplaintForm, ComplaintForm, MaintenanceComplaintForm
from .models import Complaint


def _complaint_queryset_for_user(user):
    complaints = Complaint.objects.select_related(
        "resident", "flat", "flat__society", "assigned_to"
    )

    if user.is_superuser:
        return complaints
    if user.role == "ADMIN":
        society_ids = user.managed_societies.values_list("id", flat=True)
        return complaints.filter(flat__society_id__in=society_ids)
    if user.role == "RESIDENT":
        return complaints.filter(resident=user)
    if user.role == "MAINTENANCE":
        return complaints.filter(assigned_to=user)
    return complaints.none()


def _can_view_complaint(user, complaint):
    if user.is_superuser:
        return True
    if user.role == "ADMIN":
        return complaint.flat.society.administrator_id == user.pk
    if user.role == "RESIDENT":
        return complaint.resident_id == user.pk
    if user.role == "MAINTENANCE":
        return complaint.assigned_to_id == user.pk
    return False


@login_required
def complaint_list(request):
    complaints = _complaint_queryset_for_user(request.user)

    search = request.GET.get("search", "").strip()
    status = request.GET.get("status", "")
    category = request.GET.get("category", "")
    priority = request.GET.get("priority", "")

    if search:
        complaints = complaints.filter(
            Q(title__icontains=search)
            | Q(description__icontains=search)
            | Q(resident__username__icontains=search)
            | Q(flat__block__icontains=search)
            | Q(flat__flat_number__icontains=search)
        )
    if status in Complaint.Status.values:
        complaints = complaints.filter(status=status)
    if category in Complaint.Category.values:
        complaints = complaints.filter(category=category)
    if priority in Complaint.Priority.values:
        complaints = complaints.filter(priority=priority)

    complaints = complaints.order_by("-created_at")
    page = Paginator(complaints, 10).get_page(request.GET.get("page"))

    can_create = request.user.role == "RESIDENT"
    context = {
        "page_obj": page,
        "complaints": page.object_list,
        "search_query": search,
        "selected_status": status,
        "selected_category": category,
        "selected_priority": priority,
        "statuses": Complaint.Status.choices,
        "categories": Complaint.Category.choices,
        "priorities": Complaint.Priority.choices,
        "can_create": can_create,
    }
    return render(request, "complaints/complaint_list.html", context)


@login_required
def complaint_create(request):
    if request.user.role != "RESIDENT":
        messages.error(request, "Only residents can register complaints.")
        return redirect("complaints:list")

    if request.method == "POST":
        form = ComplaintForm(request.POST)
        form.fields["flat"].queryset = request.user.society_flats.all()
        if form.is_valid():
            complaint = form.save(commit=False)
            complaint.resident = request.user
            complaint.save()
            messages.success(request, "Complaint registered successfully.")
            return redirect("complaints:detail", pk=complaint.pk)
    else:
        form = ComplaintForm()
        form.fields["flat"].queryset = request.user.society_flats.all()

    if not request.user.society_flats.exists():
        messages.warning(request, "No flat is assigned to your account. Contact the society administrator.")

    return render(request, "complaints/complaint_form.html", {"form": form})


@login_required
def complaint_detail(request, pk):
    complaint = get_object_or_404(
        Complaint.objects.select_related("resident", "flat", "flat__society", "assigned_to"),
        pk=pk,
    )
    if not _can_view_complaint(request.user, complaint):
        messages.error(request, "You do not have permission to view this complaint.")
        return redirect("complaints:list")

    if request.user.role == "ADMIN" or request.user.is_superuser:
        form = AdminComplaintForm(instance=complaint)
        form.fields["assigned_to"].queryset = User.objects.filter(role="MAINTENANCE", is_active=True)
    elif request.user.role == "MAINTENANCE":
        form = MaintenanceComplaintForm(instance=complaint)
    else:
        form = None

    return render(request, "complaints/complaint_detail.html", {
        "complaint": complaint,
        "management_form": form,
        "can_manage": form is not None,
    })


@login_required
def export_complaints_report(request):
    if request.user.role != "ADMIN" and not request.user.is_superuser:
        messages.error(
            request,
            "You do not have permission to export complaint reports."
        )
        return redirect("complaints:list")

    complaints = _complaint_queryset_for_user(
        request.user
    ).order_by("-created_at")

    response = HttpResponse(
        content_type="text/csv; charset=utf-8-sig"
    )
    response["Content-Disposition"] = (
        'attachment; filename="society_complaints_report.csv"'
    )

    response.write("\ufeff")
    writer = csv.writer(response)

    writer.writerow([
        "Complaint ID",
        "Society",
        "Block",
        "Flat Number",
        "Resident Name",
        "Resident Username",
        "Resident Email",
        "Title",
        "Description",
        "Category",
        "Priority",
        "Status",
        "Assigned To",
        "Admin Remarks",
        "Created At",
        "Updated At",
    ])

    for complaint in complaints:
        resident = complaint.resident
        flat = complaint.flat

        writer.writerow([
            complaint.pk,
            flat.society.name,
            flat.block,
            flat.flat_number,
            resident.get_full_name(),
            resident.username,
            resident.email,
            complaint.title,
            complaint.description,
            complaint.get_category_display(),
            complaint.get_priority_display(),
            complaint.get_status_display(),
            complaint.assigned_to.get_full_name()
            if complaint.assigned_to else "",
            complaint.admin_remarks,
            complaint.created_at.strftime("%d-%m-%Y %H:%M"),
            complaint.updated_at.strftime("%d-%m-%Y %H:%M"),
        ])

    return response


@login_required
@require_POST
def complaint_manage(request, pk):
    complaint = get_object_or_404(Complaint, pk=pk)

    if not (
        request.user.is_superuser
        or (request.user.role == "ADMIN" and complaint.flat.society.administrator_id == request.user.pk)
        or (request.user.role == "MAINTENANCE" and complaint.assigned_to_id == request.user.pk)
    ):
        messages.error(request, "You do not have permission to manage this complaint.")
        return redirect("complaints:detail", pk=pk)

    if request.user.role == "MAINTENANCE" and not request.user.is_superuser:
        form = MaintenanceComplaintForm(request.POST, instance=complaint)
    else:
        form = AdminComplaintForm(request.POST, instance=complaint)
        form.fields["assigned_to"].queryset = User.objects.filter(role="MAINTENANCE", is_active=True)

    if form.is_valid():
        updated = form.save()
        if updated.status == Complaint.Status.RESOLVED:
            messages.success(request, "Complaint resolved and resolution details saved.")
        elif updated.status == Complaint.Status.CLOSED:
            messages.success(request, "Complaint closed successfully.")
        else:
            messages.success(request, "Complaint updated successfully.")
    else:
        messages.error(request, "Please correct the complaint management errors.")

    return redirect("complaints:detail", pk=pk)

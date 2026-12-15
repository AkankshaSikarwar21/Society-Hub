import csv
from django.http import HttpResponse
from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms import SocietyForm, FlatForm, ResidentAssignmentForm
from .models import Society, Flat


def _society_queryset_for_user(user):
    if user.is_superuser:
        return Society.objects.all()
    if user.role == "ADMIN":
        return Society.objects.filter(administrator=user)
    if user.role == "RESIDENT":
        society_ids = user.society_flats.values_list("society_id", flat=True)
        return Society.objects.filter(pk__in=society_ids)
    return Society.objects.none()


def _can_manage_society(user, society=None):
    if user.is_superuser:
        return True
    if user.role != "ADMIN":
        return False
    if society is None:
        return True
    return society.administrator_id == user.pk


def _can_view_flat(user, flat):
    if user.is_superuser:
        return True
    if user.role == "ADMIN":
        return flat.society.administrator_id == user.pk
    if user.role == "RESIDENT":
        return flat.residents.filter(pk=user.pk).exists()
    return False


@login_required
def society_list(request):
    societies = _society_queryset_for_user(request.user).annotate(
        flat_count=Count("flats", distinct=True)
    ).order_by("name")

    search = request.GET.get("search", "").strip()
    city = request.GET.get("city", "").strip()

    if search:
        societies = societies.filter(
            Q(name__icontains=search)
            | Q(address__icontains=search)
            | Q(pincode__icontains=search)
        )
    if city:
        societies = societies.filter(city__icontains=city)

    page = Paginator(societies, 12).get_page(request.GET.get("page"))
    cities = Society.objects.exclude(city="").values_list("city", flat=True).distinct().order_by("city")

    return render(request, "society/society_list.html", {
        "page_obj": page,
        "societies": page.object_list,
        "search_query": search,
        "city_query": city,
        "cities": cities,
        "can_create": request.user.is_superuser,
    })

@login_required
def resident_directory(request):

    # Only administrators can access the directory
    if not _can_manage_society(request.user):
        messages.error(
            request,
            "You do not have permission to view the resident directory."
        )
        return redirect("society:list")

    User = get_user_model()
    societies = _society_queryset_for_user(request.user)

    residents = User.objects.filter(
        society_flats__society__in=societies
    ).distinct().prefetch_related(
        "society_flats__society"
    ).order_by("first_name", "last_name")

    # Search functionality
    search = request.GET.get("search", "").strip()

    if search:
        residents = residents.filter(
            Q(first_name__icontains=search)
            | Q(last_name__icontains=search)
            | Q(username__icontains=search)
            | Q(email__icontains=search)
            | Q(phone__icontains=search)
        ).distinct()

    context = {
        "residents": residents,
        "search": search,
        "total_residents": residents.count(),
    }

    return render(
        request,
        "society/resident_directory.html",
        context
    )

@login_required
def export_resident_report(request):

    # Only administrators can download this report
    if not _can_manage_society(request.user):
        messages.error(
            request,
            "You do not have permission to download this report."
        )
        return redirect("society:list")

    societies = _society_queryset_for_user(request.user)

    flats = Flat.objects.filter(
        society__in=societies
    ).select_related("society").prefetch_related(
        "residents"
    ).order_by("society__name", "block", "flat_number")

    response = HttpResponse(
        content_type="text/csv; charset=utf-8"
    )

    response["Content-Disposition"] = (
        'attachment; filename="society_resident_report.csv"'
    )

    response.write("\ufeff")

    writer = csv.writer(response)

    writer.writerow([
        "Society",
        "Block",
        "Flat Number",
        "Floor",
        "Resident Name",
        "Username",
        "Email",
        "Phone",
    ])

    for flat in flats:
        residents = flat.residents.all()

        if residents.exists():
            for resident in residents:
                resident_name = (
                    resident.get_full_name()
                    or resident.username
                )

                writer.writerow([
                    flat.society.name,
                    flat.block,
                    flat.flat_number,
                    flat.floor,
                    resident_name,
                    resident.username,
                    resident.email,
                    getattr(resident, "phone", ""),
                ])
        else:
            writer.writerow([
                flat.society.name,
                flat.block,
                flat.flat_number,
                flat.floor,
                "No resident assigned",
                "",
                "",
                "",
            ])

    return response

@login_required
def occupancy_analytics(request):

    # Only administrators can access occupancy analytics
    if not _can_manage_society(request.user):
        messages.error(
            request,
            "You do not have permission to view occupancy analytics."
        )
        return redirect("society:list")

    societies = _society_queryset_for_user(request.user)

    # Get flats belonging to the administrator's societies
    flats = Flat.objects.filter(
        society__in=societies
    ).select_related("society").annotate(
        resident_count=Count("residents", distinct=True)
    )

    # Overall statistics
    total_flats = flats.count()
    occupied_flats = flats.filter(resident_count__gt=0).count()
    vacant_flats = total_flats - occupied_flats

    occupancy_percentage = (
        round((occupied_flats / total_flats) * 100, 1)
        if total_flats else 0
    )

    # Block-wise statistics
    block_stats = {}

    for flat in flats:
        key = f"{flat.society.name} - Block {flat.block}"

        if key not in block_stats:
            block_stats[key] = {
                "block": key,
                "total": 0,
                "occupied": 0,
                "vacant": 0,
            }

        block_stats[key]["total"] += 1

        if flat.resident_count > 0:
            block_stats[key]["occupied"] += 1
        else:
            block_stats[key]["vacant"] += 1

    block_data = list(block_stats.values())

    # Resident statistics
    total_residents = sum(
        flat.resident_count for flat in flats
    )

    context = {
        "total_flats": total_flats,
        "occupied_flats": occupied_flats,
        "vacant_flats": vacant_flats,
        "occupancy_percentage": occupancy_percentage,
        "total_residents": total_residents,
        "block_data": block_data,
    }

    return render(
        request,
        "society/occupancy_analytics.html",
        context
    )

@login_required
def export_occupancy_report(request):

    # Only administrators can download this report
    if not _can_manage_society(request.user):
        messages.error(
            request,
            "You do not have permission to download this report."
        )
        return redirect("society:list")

    societies = _society_queryset_for_user(request.user)

    flats = Flat.objects.filter(
        society__in=societies
    ).select_related("society").annotate(
        resident_count=Count("residents", distinct=True)
    ).order_by("society__name", "block", "flat_number")

    response = HttpResponse(
        content_type="text/csv; charset=utf-8"
    )

    response["Content-Disposition"] = (
        'attachment; filename="society_occupancy_report.csv"'
    )

    # Add UTF-8 BOM for better Excel compatibility
    response.write("\ufeff")

    writer = csv.writer(response)

    writer.writerow([
        "Society",
        "Block",
        "Flat Number",
        "Floor",
        "Area (sq. ft.)",
        "Resident Count",
        "Occupancy Status",
    ])

    for flat in flats:
        status = (
            "Occupied"
            if flat.resident_count > 0
            else "Vacant"
        )

        writer.writerow([
            flat.society.name,
            flat.block,
            flat.flat_number,
            flat.floor,
            flat.area_sqft,
            flat.resident_count,
            status,
        ])

    return response

@login_required
def society_create(request):
    if not request.user.is_superuser:
        messages.error(
            request,
            "Only super administrators can create societies."
        )
        return redirect("society:list")

    if request.method == "POST":
        form = SocietyForm(request.POST)

        if form.is_valid():
            society = form.save()
            messages.success(
                request,
                f"Society {society.name} created successfully."
            )
            return redirect("society:detail", pk=society.pk)

    else:
        form = SocietyForm()

    return render(request, "society/society_form.html", {
        "form": form,
        "mode": "Create",
    })



@login_required
def manage_flats(request):
    # Only administrators can manage flats
    if not _can_manage_society(request.user):
        messages.error(
            request,
            "You do not have permission to manage flats."
        )
        return redirect("society:list")

    societies = _society_queryset_for_user(request.user)

    # All flats belonging to the administrator's societies
    all_flats = Flat.objects.filter(
        society__in=societies
    ).annotate(
        resident_count=Count("residents", distinct=True)
    )

    # Statistics
    total_flats = all_flats.count()
    occupied_flats = all_flats.filter(
        resident_count__gt=0
    ).count()
    vacant_flats = total_flats - occupied_flats

    # Search and filtering
    flats = all_flats.select_related("society").prefetch_related(
        "residents"
    ).order_by("block", "flat_number")

    search = request.GET.get("search", "").strip()
    block = request.GET.get("block", "").strip()
    status = request.GET.get("status", "").strip()

    if search:
        flats = flats.filter(
            Q(flat_number__icontains=search)
            | Q(block__icontains=search)
            | Q(society__name__icontains=search)
        )

    if block:
        flats = flats.filter(block=block)

    if status == "occupied":
        flats = flats.filter(resident_count__gt=0)
    elif status == "vacant":
        flats = flats.filter(resident_count=0)

    # Available blocks
    blocks = Flat.objects.filter(
        society__in=societies
    ).values_list(
        "block", flat=True
    ).distinct().order_by("block")

    # Pagination
    page_obj = Paginator(flats, 10).get_page(
        request.GET.get("page")
    )

    return render(request, "society/manage_flats.html", {
        "page_obj": page_obj,
        "flats": page_obj.object_list,
        "total_flats": total_flats,
        "occupied_flats": occupied_flats,
        "vacant_flats": vacant_flats,
        "blocks": blocks,
        "search_query": search,
        "selected_block": block,
        "selected_status": status,
    })


@login_required
def society_detail(request, pk):
    society = get_object_or_404(
        Society.objects.select_related("administrator").annotate(flat_count=Count("flats", distinct=True)),
        pk=pk,
    )

    if not _society_queryset_for_user(request.user).filter(pk=society.pk).exists():
        messages.error(request, "You do not have permission to view this society.")
        return redirect("society:list")

    flats = society.flats.select_related("society").annotate(
        resident_count=Count("residents", distinct=True)
    ).order_by("block", "flat_number")

    return render(request, "society/society_detail.html", {
        "society": society,
        "flats": flats,
        "can_manage": _can_manage_society(request.user, society),
    })


@login_required
def society_edit(request, pk):
    society = get_object_or_404(Society, pk=pk)
    if not _can_manage_society(request.user, society):
        messages.error(request, "You do not have permission to edit this society.")
        return redirect("society:detail", pk=society.pk)

    if request.method == "POST":
        form = SocietyForm(request.POST, instance=society)
        if not request.user.is_superuser:
            form.fields.pop("administrator", None)
        if form.is_valid():
            society = form.save()
            messages.success(request, f"Society {society.name} updated successfully.")
            return redirect("society:detail", pk=society.pk)
    else:
        form = SocietyForm(instance=society)
        if not request.user.is_superuser:
            form.fields.pop("administrator", None)

    return render(request, "society/society_form.html", {
        "form": form,
        "mode": "Edit",
        "society": society,
    })


@login_required
def flat_create(request, pk):
    society = get_object_or_404(Society, pk=pk)
    if not _can_manage_society(request.user, society):
        messages.error(request, "You do not have permission to add flats to this society.")
        return redirect("society:detail", pk=society.pk)

    if request.method == "POST":
        form = FlatForm(request.POST)
        if not request.user.is_superuser:
            form.fields["society"].queryset = Society.objects.filter(administrator=request.user)
            form.fields["society"].initial = society
        if form.is_valid():
            selected_society = form.cleaned_data["society"]
            if selected_society.pk != society.pk:
                form.add_error("society", "The flat must be created in the society shown on this page.")
            else:
                flat = form.save()
                messages.success(request, f"Flat {flat.block}-{flat.flat_number} created successfully.")
                return redirect("society:flat_detail", pk=flat.pk)
    else:
        form = FlatForm(initial={"society": society})
        if not request.user.is_superuser:
            form.fields["society"].queryset = Society.objects.filter(administrator=request.user)

    return render(request, "society/flat_form.html", {
        "form": form,
        "society": society,
        "mode": "Create",
    })


@login_required
def flat_detail(request, pk):
    flat = get_object_or_404(
        Flat.objects.select_related("society", "society__administrator").prefetch_related("residents"),
        pk=pk,
    )
    if not _can_view_flat(request.user, flat):
        messages.error(request, "You do not have permission to view this flat.")
        return redirect("society:list")

    assignment_form = None
    if _can_manage_society(request.user, flat.society):
        assignment_form = ResidentAssignmentForm(initial={"residents": flat.residents.all()})

    return render(request, "society/flat_detail.html", {
        "flat": flat,
        "assignment_form": assignment_form,
        "can_manage": assignment_form is not None,
    })


@login_required
def flat_edit(request, pk):
    flat = get_object_or_404(Flat.objects.select_related("society"), pk=pk)
    if not _can_manage_society(request.user, flat.society):
        messages.error(request, "You do not have permission to edit this flat.")
        return redirect("society:flat_detail", pk=flat.pk)

    if request.method == "POST":
        form = FlatForm(request.POST, instance=flat)
        if not request.user.is_superuser:
            form.fields["society"].queryset = Society.objects.filter(administrator=request.user)
        if form.is_valid():
            flat = form.save()
            messages.success(request, f"Flat {flat.block}-{flat.flat_number} updated successfully.")
            return redirect("society:flat_detail", pk=flat.pk)
    else:
        form = FlatForm(instance=flat)
        if not request.user.is_superuser:
            form.fields["society"].queryset = Society.objects.filter(administrator=request.user)

    return render(request, "society/flat_form.html", {
        "form": form,
        "society": flat.society,
        "mode": "Edit",
        "flat": flat,
    })


@login_required
@require_POST
def resident_assignment(request, pk):
    flat = get_object_or_404(Flat.objects.select_related("society"), pk=pk)
    if not _can_manage_society(request.user, flat.society):
        messages.error(request, "You do not have permission to assign residents to this flat.")
        return redirect("society:flat_detail", pk=flat.pk)

    form = ResidentAssignmentForm(request.POST)
    if form.is_valid():
        flat.residents.set(form.cleaned_data["residents"])
        messages.success(request, "Resident assignment updated successfully.")
    else:
        messages.error(request, "Please select valid resident accounts.")

    return redirect("society:flat_detail", pk=flat.pk)

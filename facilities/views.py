from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from society.models import Society, Flat

from .forms import FacilityForm, BookingForm
from .models import Facility, Booking


def _allowed_societies(user):
    if user.is_superuser:
        return Society.objects.all()
    if user.role == "ADMIN":
        return Society.objects.filter(administrator=user)
    if user.role == "RESIDENT":
        society_ids = user.society_flats.values_list("society_id", flat=True)
        return Society.objects.filter(pk__in=society_ids)
    return Society.objects.none()


def _can_manage_facility(user, facility=None):
    if user.is_superuser:
        return True
    if user.role != "ADMIN":
        return False
    if facility is None:
        return user.managed_societies.exists()
    return facility.society.administrator_id == user.pk


@login_required
def facility_list(request):
    facilities = Facility.objects.select_related("society").filter(
        society__in=_allowed_societies(request.user)
    )
    if not request.user.is_superuser and request.user.role == "RESIDENT":
        facilities = facilities.filter(is_active=True)

    search = request.GET.get("search", "").strip()
    if search:
        facilities = facilities.filter(
            Q(name__icontains=search)
            | Q(description__icontains=search)
            | Q(location__icontains=search)
        )
    facilities = facilities.order_by("society__name", "name")
    page = Paginator(facilities, 12).get_page(request.GET.get("page"))

    return render(request, "facilities/facility_list.html", {
        "page_obj": page,
        "facilities": page.object_list,
        "search_query": search,
        "can_create": _can_manage_facility(request.user),
    })


@login_required
def facility_detail(request, pk):
    facility = get_object_or_404(Facility.objects.select_related("society"), pk=pk)
    if not _allowed_societies(request.user).filter(pk=facility.society_id).exists():
        messages.error(request, "You do not have permission to view this facility.")
        return redirect("facilities:list")

    upcoming = Booking.objects.filter(
        facility=facility,
        status__in=[Booking.Status.PENDING, Booking.Status.APPROVED],
        end_time__gte=timezone.now(),
    ).select_related("resident", "flat").order_by("start_time")[:10]

    return render(request, "facilities/facility_detail.html", {
        "facility": facility,
        "upcoming": upcoming,
        "can_manage": _can_manage_facility(request.user, facility),
        "can_book": request.user.role == "RESIDENT",
    })


@login_required
def facility_create(request):
    if not _can_manage_facility(request.user):
        messages.error(request, "Only administrators can create facilities.")
        return redirect("facilities:list")

    allowed_societies = _allowed_societies(request.user)
    if request.method == "POST":
        form = FacilityForm(request.POST, allowed_societies=allowed_societies)
        if form.is_valid():
            facility = form.save()
            messages.success(request, f"Facility {facility.name} created successfully.")
            return redirect("facilities:detail", pk=facility.pk)
    else:
        form = FacilityForm(allowed_societies=allowed_societies)

    if not allowed_societies.exists():
        messages.warning(request, "No society is assigned to your account.")
    return render(request, "facilities/facility_form.html", {"form": form, "mode": "Create"})


@login_required
def facility_edit(request, pk):
    facility = get_object_or_404(Facility, pk=pk)
    if not _can_manage_facility(request.user, facility):
        messages.error(request, "You do not have permission to edit this facility.")
        return redirect("facilities:detail", pk=facility.pk)

    allowed_societies = _allowed_societies(request.user)
    if request.method == "POST":
        form = FacilityForm(request.POST, instance=facility, allowed_societies=allowed_societies)
        if form.is_valid():
            facility = form.save()
            messages.success(request, f"Facility {facility.name} updated successfully.")
            return redirect("facilities:detail", pk=facility.pk)
    else:
        form = FacilityForm(instance=facility, allowed_societies=allowed_societies)

    return render(request, "facilities/facility_form.html", {
        "form": form,
        "mode": "Edit",
        "facility": facility,
    })


@login_required
def booking_create(request, pk):
    facility = get_object_or_404(Facility.objects.select_related("society"), pk=pk)

    if request.user.role != "RESIDENT":
        messages.error(request, "Only residents can create facility bookings.")
        return redirect("facilities:detail", pk=facility.pk)
    if not facility.is_active:
        messages.error(request, "This facility is not currently available for booking.")
        return redirect("facilities:detail", pk=facility.pk)
    if not request.user.society_flats.filter(society=facility.society).exists():
        messages.error(request, "You do not belong to this society.")
        return redirect("facilities:detail", pk=facility.pk)

    if request.method == "POST":
        form = BookingForm(request.POST)
        form.fields["facility"].queryset = Facility.objects.filter(pk=facility.pk, is_active=True)
        form.fields["flat"].queryset = request.user.society_flats.filter(society=facility.society)
        if form.is_valid():
            booking = form.save(commit=False)
            if booking.facility_id != facility.pk:
                form.add_error("facility", "Please select this facility.")
            elif booking.flat.society_id != facility.society_id:
                form.add_error("flat", "Please select a flat in this society.")
            else:
                booking.resident = request.user
                booking.save()
                messages.success(request, "Facility booking submitted for approval.")
                return redirect("facilities:booking_detail", pk=booking.pk)
    else:
        form = BookingForm(initial={"facility": facility})
        form.fields["facility"].queryset = Facility.objects.filter(pk=facility.pk, is_active=True)
        form.fields["flat"].queryset = request.user.society_flats.filter(society=facility.society)

    return render(request, "facilities/booking_form.html", {
        "form": form,
        "facility": facility,
    })


@login_required
def booking_list(request):
    if request.user.is_superuser:
        bookings = Booking.objects.all()
    elif request.user.role == "ADMIN":
        society_ids = request.user.managed_societies.values_list("id", flat=True)
        bookings = Booking.objects.filter(facility__society_id__in=society_ids)
    elif request.user.role == "RESIDENT":
        bookings = Booking.objects.filter(resident=request.user)
    else:
        bookings = Booking.objects.none()

    bookings = bookings.select_related("facility", "facility__society", "resident", "flat", "reviewed_by")

    search = request.GET.get("search", "").strip()
    status = request.GET.get("status", "")
    if search:
        bookings = bookings.filter(
            Q(purpose__icontains=search)
            | Q(facility__name__icontains=search)
            | Q(resident__username__icontains=search)
        )
    if status in Booking.Status.values:
        bookings = bookings.filter(status=status)

    bookings = bookings.order_by("-created_at")
    page = Paginator(bookings, 10).get_page(request.GET.get("page"))

    return render(request, "facilities/booking_list.html", {
        "page_obj": page,
        "bookings": page.object_list,
        "search_query": search,
        "selected_status": status,
        "statuses": Booking.Status.choices,
    })


@login_required
def booking_detail(request, pk):
    booking = get_object_or_404(
        Booking.objects.select_related("facility", "facility__society", "resident", "flat", "reviewed_by"),
        pk=pk,
    )

    can_manage = (
        request.user.is_superuser
        or (request.user.role == "ADMIN" and booking.facility.society.administrator_id == request.user.pk)
    )
    if not can_manage and not (request.user.role == "RESIDENT" and booking.resident_id == request.user.pk):
        messages.error(request, "You do not have permission to view this booking.")
        return redirect("facilities:booking_list")

    return render(request, "facilities/booking_detail.html", {
        "booking": booking,
        "can_manage": can_manage,
    })


@login_required
@require_POST
def booking_approve(request, pk):
    booking = get_object_or_404(Booking.objects.select_related("facility", "facility__society"), pk=pk)
    if not (request.user.is_superuser or (request.user.role == "ADMIN" and booking.facility.society.administrator_id == request.user.pk)):
        messages.error(request, "You do not have permission to approve this booking.")
        return redirect("facilities:booking_detail", pk=pk)
    if booking.status != Booking.Status.PENDING:
        messages.error(request, "Only pending bookings can be approved.")
        return redirect("facilities:booking_detail", pk=pk)
    if booking.is_overlapping():
        messages.error(request, "This booking overlaps with another pending or approved booking.")
        return redirect("facilities:booking_detail", pk=pk)

    booking.status = Booking.Status.APPROVED
    booking.reviewed_by = request.user
    booking.reviewed_at = timezone.now()
    booking.save(update_fields=["status", "reviewed_by", "reviewed_at", "updated_at"])
    messages.success(request, "Facility booking approved.")
    return redirect("facilities:booking_detail", pk=pk)


@login_required
@require_POST
def booking_reject(request, pk):
    booking = get_object_or_404(Booking.objects.select_related("facility", "facility__society"), pk=pk)
    if not (request.user.is_superuser or (request.user.role == "ADMIN" and booking.facility.society.administrator_id == request.user.pk)):
        messages.error(request, "You do not have permission to reject this booking.")
        return redirect("facilities:booking_detail", pk=pk)
    if booking.status != Booking.Status.PENDING:
        messages.error(request, "Only pending bookings can be rejected.")
        return redirect("facilities:booking_detail", pk=pk)

    booking.status = Booking.Status.REJECTED
    booking.reviewed_by = request.user
    booking.reviewed_at = timezone.now()
    booking.save(update_fields=["status", "reviewed_by", "reviewed_at", "updated_at"])
    messages.success(request, "Facility booking rejected.")
    return redirect("facilities:booking_detail", pk=pk)


@login_required
@require_POST
def booking_cancel(request, pk):
    booking = get_object_or_404(Booking.objects.select_related("facility", "facility__society"), pk=pk)
    can_cancel = (
        request.user.is_superuser
        or (request.user.role == "ADMIN" and booking.facility.society.administrator_id == request.user.pk)
        or (request.user.role == "RESIDENT" and booking.resident_id == request.user.pk)
    )
    if not can_cancel:
        messages.error(request, "You do not have permission to cancel this booking.")
        return redirect("facilities:booking_detail", pk=pk)
    if booking.status in [Booking.Status.CANCELLED, Booking.Status.REJECTED, Booking.Status.COMPLETED]:
        messages.error(request, "This booking cannot be cancelled.")
        return redirect("facilities:booking_detail", pk=pk)

    booking.status = Booking.Status.CANCELLED
    booking.reviewed_by = request.user if request.user.role == "ADMIN" or request.user.is_superuser else None
    booking.reviewed_at = timezone.now() if booking.reviewed_by else booking.reviewed_at
    booking.save(update_fields=["status", "reviewed_by", "reviewed_at", "updated_at"])
    messages.success(request, "Facility booking cancelled.")
    return redirect("facilities:booking_detail", pk=pk)

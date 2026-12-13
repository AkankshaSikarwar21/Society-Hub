from django.contrib import messages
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
def society_create(request):
    if not request.user.is_superuser:
        messages.error(request, "Only super administrators can create societies.")
        return redirect("society:list")

    if request.method == "POST":
        form = SocietyForm(request.POST)
        if form.is_valid():
            society = form.save()
            messages.success(request, f"Society {society.name} created successfully.")
            return redirect("society:detail", pk=society.pk)
    else:
        form = SocietyForm()

    return render(request, "society/society_form.html", {
        "form": form,
        "mode": "Create",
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

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from society.models import Society

from .forms import NoticeForm
from .models import Notice


def _allowed_societies(user):
    if user.is_superuser:
        return Society.objects.all()
    if user.role == "ADMIN":
        return Society.objects.filter(administrator=user)
    if user.role == "RESIDENT":
        society_ids = user.society_flats.values_list("society_id", flat=True)
        return Society.objects.filter(pk__in=society_ids)
    if user.role in {"SECURITY", "MAINTENANCE"}:
        return Society.objects.filter(assigned_staff=user)
    return Society.objects.none()


def _can_manage_notice(user, notice=None):
    if user.is_superuser:
        return True
    if user.role != "ADMIN":
        return False
    if notice is None:
        return user.managed_societies.exists()
    return notice.society.administrator_id == user.pk


@login_required
def notice_list(request):
    allowed_societies = _allowed_societies(request.user)

    if request.user.is_superuser or request.user.role == "ADMIN":
        notices = Notice.objects.select_related("society", "created_by").filter(society__in=allowed_societies)
    else:
        notices = Notice.objects.select_related("society", "created_by").filter(
            society__in=allowed_societies,
            is_published=True,
        ).filter(
            Q(expires_at__isnull=True) | Q(expires_at__gt=timezone.now())
        )

    search = request.GET.get("search", "").strip()
    priority = request.GET.get("priority", "")
    state = request.GET.get("state", "")

    if search:
        notices = notices.filter(Q(title__icontains=search) | Q(content__icontains=search))
    if priority in Notice.Priority.values:
        notices = notices.filter(priority=priority)
    if state == "published":
        notices = notices.filter(is_published=True)
    elif state == "draft":
        notices = notices.filter(is_published=False)
    elif state == "expired":
        notices = notices.filter(expires_at__lte=timezone.now())

    notices = notices.order_by("-is_published", "-published_at", "-created_at")
    page = Paginator(notices, 10).get_page(request.GET.get("page"))

    return render(request, "notices/notice_list.html", {
        "page_obj": page,
        "notices": page.object_list,
        "search_query": search,
        "selected_priority": priority,
        "selected_state": state,
        "priorities": Notice.Priority.choices,
        "can_create": _can_manage_notice(request.user),
    })


@login_required
def notice_detail(request, pk):
    notice = get_object_or_404(Notice.objects.select_related("society", "created_by"), pk=pk)

    allowed_societies = _allowed_societies(request.user)
    if not allowed_societies.filter(pk=notice.society_id).exists():
        messages.error(request, "You do not have permission to view this notice.")
        return redirect("notices:list")

    if request.user.role not in {"ADMIN"} and not request.user.is_superuser:
        if not notice.is_published or notice.is_expired:
            messages.error(request, "This notice is not available.")
            return redirect("notices:list")

    return render(request, "notices/notice_detail.html", {
        "notice": notice,
        "can_manage": _can_manage_notice(request.user, notice),
    })


@login_required
def notice_create(request):
    if not _can_manage_notice(request.user):
        messages.error(request, "Only society administrators can create notices.")
        return redirect("notices:list")

    allowed_societies = _allowed_societies(request.user)
    if request.method == "POST":
        form = NoticeForm(request.POST, allowed_societies=allowed_societies)
        if form.is_valid():
            notice = form.save(commit=False)
            notice.created_by = request.user
            notice.save()
            messages.success(request, "Notice created successfully.")
            return redirect("notices:detail", pk=notice.pk)
    else:
        form = NoticeForm(allowed_societies=allowed_societies)

    if not allowed_societies.exists():
        messages.warning(request, "No society is assigned to your account.")

    return render(request, "notices/notice_form.html", {"form": form, "mode": "Create"})


@login_required
def notice_edit(request, pk):
    notice = get_object_or_404(Notice, pk=pk)
    if not _can_manage_notice(request.user, notice):
        messages.error(request, "You do not have permission to edit this notice.")
        return redirect("notices:detail", pk=notice.pk)

    allowed_societies = _allowed_societies(request.user)
    if request.method == "POST":
        form = NoticeForm(request.POST, instance=notice, allowed_societies=allowed_societies)
        if form.is_valid():
            form.save()
            messages.success(request, "Notice updated successfully.")
            return redirect("notices:detail", pk=notice.pk)
    else:
        form = NoticeForm(instance=notice, allowed_societies=allowed_societies)

    return render(request, "notices/notice_form.html", {
        "form": form,
        "mode": "Edit",
        "notice": notice,
    })


@login_required
@require_POST
def notice_delete(request, pk):
    notice = get_object_or_404(Notice, pk=pk)
    if not _can_manage_notice(request.user, notice):
        messages.error(request, "You do not have permission to delete this notice.")
        return redirect("notices:detail", pk=notice.pk)

    title = notice.title
    notice.delete()
    messages.success(request, f"Notice '{title}' deleted successfully.")
    return redirect("notices:list")

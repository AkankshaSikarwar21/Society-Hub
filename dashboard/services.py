from django.db.models import Sum, Q
from django.utils import timezone

from society.models import Flat
from billing.models import MaintenanceBill, PaymentTransaction
from complaints.models import Complaint
from visitors.models import Visitor
from notices.models import Notice


# Automatically get the Society model from Flat's foreign key.
Block = Flat._meta.get_field("block").remote_field.model
Society = Block._meta.get_field("society").remote_field.model


def _monthly_chart(
    queryset,
    date_field="payment_date",
    amount_field="amount",
    months=6
):
    today = timezone.localdate()
    labels = []
    values = []

    for offset in range(months - 1, -1, -1):
        month_index = today.month - offset
        chart_year = today.year

        while month_index <= 0:
            month_index += 12
            chart_year -= 1

        total = queryset.filter(
            **{
                f"{date_field}__year": chart_year,
                f"{date_field}__month": month_index,
            }
        ).aggregate(total=Sum(amount_field))["total"] or 0

        label = timezone.datetime(
            chart_year, month_index, 1
        ).strftime("%b")

        labels.append(label)
        values.append(float(total))

    return {
        "labels": labels,
        "values": values,
        "points": [
            {"label": label, "value": value}
            for label, value in zip(labels, values)
        ],
    }


def _complaint_distribution(queryset):
    return [
        queryset.filter(
            status=Complaint.Status.OPEN
        ).count(),

        queryset.filter(
            status=Complaint.Status.ASSIGNED
        ).count(),

        queryset.filter(
            status=Complaint.Status.IN_PROGRESS
        ).count(),

        queryset.filter(
            status=Complaint.Status.RESOLVED
        ).count(),

        queryset.filter(
            status=Complaint.Status.CLOSED
        ).count(),
    ]


def _occupancy_context(society_ids=None):

    society_queryset = Society.objects.all()

    if society_ids is not None:
        society_queryset = society_queryset.filter(
            pk__in=society_ids
        )

    societies = society_queryset.order_by("name")
    primary = societies.first()
    society_count = societies.count()

    flat_queryset = Flat.objects.all()

    if society_ids is not None:
        flat_queryset = flat_queryset.filter(
            block_society_id__in=society_ids
        )

    total = flat_queryset.count()

    occupied = flat_queryset.filter(
        residents__isnull=False
    ).distinct().count()

    available = max(total - occupied, 0)

    percentage = (
        round((occupied / total) * 100)
        if total else 0
    )

    if society_count == 1:
        society_summary = {
            "name": primary.name,
            "city": getattr(primary, "city", ""),
            "state": getattr(primary, "state", ""),
            "address": getattr(primary, "address", ""),
        }

    else:
        society_summary = {
            "name": "Multiple societies",
            "city": "",
            "state": "",
            "address": f"{society_count} society portfolios",
        }

    return {
        "society_summary": society_summary,
        "occupancy_total": total,
        "occupancy_occupied": occupied,
        "occupancy_available": available,
        "occupancy_percentage": percentage,
    }


def _visitor_activity(queryset, months=6):

    today = timezone.localdate()
    labels = []
    values = []

    for offset in range(months - 1, -1, -1):

        month_index = today.month - offset
        chart_year = today.year

        while month_index <= 0:
            month_index += 12
            chart_year -= 1

        count = queryset.filter(
            created_at__year=chart_year,
            created_at__month=month_index
        ).count()

        label = timezone.datetime(
            chart_year, month_index, 1
        ).strftime("%b")

        labels.append(label)
        values.append(count)

    return {
        "labels": labels,
        "values": values,
        "points": [
            {"label": label, "value": value}
            for label, value in zip(labels, values)
        ],
    }


def get_dashboard_context(user):

    today = timezone.localdate()

    # RESIDENT DASHBOARD
    if user.role == "RESIDENT":

        flats = Flat.objects.filter(
            residents=user
        ).select_related("society")

        flat_ids = flats.values_list("id", flat=True)

        complaint_queryset = Complaint.objects.filter(
            flat_id__in=flat_ids
        )

        visitor_queryset = Visitor.objects.filter(
            flat_id__in=flat_ids
        )

        payment_queryset = PaymentTransaction.objects.filter(
            bill__flat_id__in=flat_ids,
            status=PaymentTransaction.Status.COMPLETED
        )

        society_ids = flats.values_list(
            "society_id", flat=True
        )

        return {
            "flats": flats,

            "pending_bills": MaintenanceBill.objects.filter(
                flat_id__in=flat_ids,
                status__in=[
                    MaintenanceBill.Status.PENDING,
                    MaintenanceBill.Status.OVERDUE,
                ]
            ).count(),

            "open_complaints": complaint_queryset.exclude(
                status__in=[
                    Complaint.Status.RESOLVED,
                    Complaint.Status.CLOSED,
                ]
            ).count(),

            "visitors_today": visitor_queryset.filter(
                created_at__date=today
            ).count(),

            "recent_complaints": complaint_queryset.select_related(
                "flat", "assigned_to"
            ).order_by("-created_at")[:5],

            "recent_visitors": visitor_queryset.select_related(
                "flat"
            ).order_by("-created_at")[:5],

            "recent_notices": Notice.objects.filter(
                society_id__in=society_ids,
                is_published=True
            ).filter(
                Q(expires_at__isnull=True) |
                Q(expires_at__gt=timezone.now())
            ).order_by("-published_at")[:3],

            "collection_chart": _monthly_chart(
                payment_queryset
            ),

            "complaint_chart": _complaint_distribution(
                complaint_queryset
            ),

            "visitor_chart": _visitor_activity(
                visitor_queryset
            ),

            **_occupancy_context(society_ids),
        }

    # SECURITY DASHBOARD
    if user.role == "SECURITY":

        society_ids = list(
            user.assigned_societies.values_list(
                "id", flat=True
            )
        )

        visitor_queryset = Visitor.objects.filter(
            flat__society_id__in=society_ids
        )

        return {
            "pending_visitors": visitor_queryset.filter(
                status=Visitor.Status.PENDING
            ).count(),

            "approved_visitors": visitor_queryset.filter(
                status=Visitor.Status.APPROVED
            ).count(),

            "checked_in_visitors": visitor_queryset.filter(
                status=Visitor.Status.CHECKED_IN
            ).count(),

            "visitors_today": visitor_queryset.filter(
                created_at__date=today
            ).count(),

            "recent_visitors": visitor_queryset.select_related(
                "flat", "flat__society"
            ).order_by("-created_at")[:8],

            "visitor_chart": _visitor_activity(
                visitor_queryset
            ),

            **_occupancy_context(society_ids),
        }

    # MAINTENANCE DASHBOARD
    if user.role == "MAINTENANCE":

        society_ids = list(
            user.assigned_societies.values_list(
                "id", flat=True
            )
        )

        complaint_queryset = Complaint.objects.filter(
            assigned_to=user
        )

        if society_ids:
            complaint_queryset = complaint_queryset.filter(
                flat__society_id__in=society_ids
            )

        open_complaints = complaint_queryset.filter(
            status__in=[
                Complaint.Status.OPEN,
                Complaint.Status.ASSIGNED,
                Complaint.Status.IN_PROGRESS,
            ]
        )

        return {
            "assigned_complaints": complaint_queryset.exclude(
                status__in=[
                    Complaint.Status.RESOLVED,
                    Complaint.Status.CLOSED,
                ]
            ).count(),

            "open_complaints": open_complaints.count(),

            "recent_complaints": complaint_queryset.select_related(
                "resident", "flat"
            ).order_by("-created_at")[:8],

            "complaint_chart": _complaint_distribution(
                complaint_queryset
            ),

            **_occupancy_context(society_ids),
        }

    # ADMIN / SUPERUSER DASHBOARD

    society_ids = None

    if not user.is_superuser:
        society_ids = list(
            user.managed_societies.values_list(
                "id", flat=True
            )
        )

    flat_filter = (
        Q(society_id__in=society_ids)
        if society_ids is not None else Q()
    )

    bill_filter = (
        Q(flat__society_id__in=society_ids)
        if society_ids is not None else Q()
    )

    complaint_filter = (
        Q(flat__society_id__in=society_ids)
        if society_ids is not None else Q()
    )

    visitor_filter = (
        Q(flat__society_id__in=society_ids)
        if society_ids is not None else Q()
    )

    complaint_queryset = Complaint.objects.filter(
        complaint_filter
    )

    visitor_queryset = Visitor.objects.filter(
        visitor_filter
    )

    payment_filter = (
        Q(bill__flat__society_id__in=society_ids)
        if society_ids is not None else Q()
    )

    payment_queryset = PaymentTransaction.objects.filter(
        payment_filter,
        status=PaymentTransaction.Status.COMPLETED
    )

    notice_queryset = Notice.objects.filter(
        is_published=True
    )

    if society_ids is not None:
        notice_queryset = notice_queryset.filter(
            society_id__in=society_ids
        )

    resident_queryset = Flat.objects.filter(
        flat_filter,
        residents__isnull=False
    ).values(
        "residents"
    ).distinct()

    return {

        "society_count": (
            user.managed_societies.count()
            if not user.is_superuser
            else Flat.objects.values(
                "society_id"
            ).distinct().count()
        ),

        "flat_count": Flat.objects.filter(
            flat_filter
        ).count(),

        "resident_count": resident_queryset.count(),

        "pending_visitors": Visitor.objects.filter(
            visitor_filter,
            status=Visitor.Status.PENDING
        ).count(),

        "overdue_bills": MaintenanceBill.objects.filter(
            bill_filter,
            status=MaintenanceBill.Status.OVERDUE
        ).count(),

        "open_complaints": complaint_queryset.exclude(
            status__in=[
                Complaint.Status.RESOLVED,
                Complaint.Status.CLOSED,
            ]
        ).count(),

        "recent_complaints": complaint_queryset.select_related(
            "resident", "flat", "assigned_to"
        ).order_by("-created_at")[:8],

        "recent_visitors": visitor_queryset.select_related(
            "flat", "flat__society"
        ).order_by("-created_at")[:8],

        "recent_notices": notice_queryset.filter(
            Q(expires_at__isnull=True) |
            Q(expires_at__gt=timezone.now())
        ).order_by("-published_at")[:4],

        "collection_chart": _monthly_chart(
            payment_queryset
        ),

        "complaint_chart": _complaint_distribution(
            complaint_queryset
        ),

        "visitor_chart": _visitor_activity(
            visitor_queryset
        ),

        **_occupancy_context(society_ids),
    }
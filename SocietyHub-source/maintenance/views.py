
from django.shortcuts import render
from django.db.models import Count, Q
from django.core.paginator import Paginator

from .models import MaintenanceTicket


def maintenance_dashboard(request):
    tickets = MaintenanceTicket.objects.all()

    # Read filter values
    selected_category = request.GET.get("category", "")
    selected_urgency = request.GET.get("urgency", "")
    selected_location = request.GET.get("location", "")
    search_query = request.GET.get("q", "").strip()

    # Apply filters
    if selected_category:
        tickets = tickets.filter(category=selected_category)

    if selected_urgency:
        tickets = tickets.filter(urgency=selected_urgency)

    if selected_location:
        tickets = tickets.filter(location=selected_location)

    if search_query:
        tickets = tickets.filter(
            Q(ticket_text__icontains=search_query)
            | Q(category__icontains=search_query)
            | Q(location__icontains=search_query)
            | Q(vendor_type__icontains=search_query)
        )

    # Dashboard statistics
    total_tickets = tickets.count()

    category_data = list(
        tickets.values("category")
        .annotate(total=Count("id"))
        .order_by("-total")
    )

    urgency_data = list(
        tickets.values("urgency")
        .annotate(total=Count("id"))
        .order_by("-total")
    )

    vendor_data = list(
        tickets.values("vendor_type")
        .annotate(total=Count("id"))
        .order_by("-total")[:10]
    )

    location_data = list(
        tickets.values("location")
        .annotate(total=Count("id"))
        .order_by("-total")[:10]
    )

    # Available filter options
    categories = (
        MaintenanceTicket.objects
        .values_list("category", flat=True)
        .distinct()
        .order_by("category")
    )

    locations = (
        MaintenanceTicket.objects
        .exclude(location="")
        .values_list("location", flat=True)
        .distinct()
        .order_by("location")
    )

    # Paginated ticket records
    paginator = Paginator(tickets.order_by("-created_at"), 20)
    page_obj = paginator.get_page(request.GET.get("page"))

    context = {
        "total_tickets": total_tickets,
        "category_data": category_data,
        "urgency_data": urgency_data,
        "vendor_data": vendor_data,
        "location_data": location_data,
        "categories": categories,
        "locations": locations,
        "selected_category": selected_category,
        "selected_urgency": selected_urgency,
        "selected_location": selected_location,
        "search_query": search_query,
        "page_obj": page_obj,
    }

    return render(request, "maintenance/dashboard.html", context)

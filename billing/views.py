
import csv
import uuid

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Q, Sum
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from society.models import Flat

from .forms import MaintenanceBillForm, PaymentTransactionForm
from .models import MaintenanceBill, PaymentTransaction


def _bill_queryset_for_user(user):
    bills = MaintenanceBill.objects.select_related(
        "flat",
        "flat__society",
    )

    if user.is_superuser:
        return bills

    if user.role == "RESIDENT":
        return bills.filter(flat__residents=user)

    if user.role == "ADMIN":
        society_ids = user.managed_societies.values_list(
            "id",
            flat=True,
        )
        return bills.filter(flat__society_id__in=society_ids)

    return bills.none()


def _can_manage(user, bill=None):
    if user.is_superuser:
        return True

    if user.role != "ADMIN":
        return False

    if bill is None:
        return user.managed_societies.exists()

    return bill.flat.society.administrator_id == user.pk


@login_required
def bill_list(request):
    bills = _bill_queryset_for_user(request.user)

    search = request.GET.get("search", "").strip()
    status = request.GET.get("status", "")
    month = request.GET.get("month", "")

    if search:
        bills = bills.filter(
            Q(bill_number__icontains=search)
            | Q(flat__block__icontains=search)
            | Q(flat__flat_number__icontains=search)
            | Q(description__icontains=search)
        )

    if status in MaintenanceBill.Status.values:
        bills = bills.filter(status=status)

    if month:
        bills = bills.filter(billing_month__startswith=month)

    bills = bills.order_by("-billing_month", "-created_at")

    page = Paginator(bills, 10).get_page(
        request.GET.get("page")
    )

    totals = bills.aggregate(
        total=Sum("maintenance_amount")
        + Sum("additional_charges")
    )

    context = {
        "page_obj": page,
        "bills": page.object_list,
        "search_query": search,
        "selected_status": status,
        "selected_month": month,
        "statuses": MaintenanceBill.Status.choices,
        "can_create": _can_manage(request.user),
        "total_filtered": totals.get("total") or 0,
        "bill_status_pending": bills.filter(
            status=MaintenanceBill.Status.PENDING
        ).count(),
        "bill_status_overdue": bills.filter(
            status=MaintenanceBill.Status.OVERDUE
        ).count(),
        "bill_status_paid": bills.filter(
            status=MaintenanceBill.Status.PAID
        ).count(),
    }

    return render(
        request,
        "billing/bill_list.html",
        context,
    )


# =====================================================
# FINANCIAL REPORT EXPORTS
# =====================================================

@login_required
def export_bills_report(request):
    if not _can_manage(request.user):
        messages.error(
            request,
            "Only administrators can export maintenance bill reports."
        )
        return redirect("billing:list")

    bills = _bill_queryset_for_user(request.user).select_related(
        "flat__society"
    ).order_by("-billing_month", "-created_at")

    response = HttpResponse(
        content_type="text/csv; charset=utf-8-sig"
    )

    response["Content-Disposition"] = (
        'attachment; filename="society_maintenance_bills_report.csv"'
    )

    writer = csv.writer(response)

    writer.writerow([
        "Bill ID",
        "Bill Number",
        "Society",
        "Block",
        "Flat Number",
        "Billing Month",
        "Maintenance Amount",
        "Additional Charges",
        "Total Amount",
        "Due Date",
        "Status",
        "Description",
        "Created At",
    ])

    for bill in bills:
        writer.writerow([
            bill.pk,
            bill.bill_number,
            bill.flat.society.name,
            bill.flat.block,
            bill.flat.flat_number,
            bill.billing_month.strftime("%B %Y"),
            bill.maintenance_amount,
            bill.additional_charges,
            bill.total_amount,
            bill.due_date.strftime("%d-%m-%Y"),
            bill.get_status_display(),
            bill.description,
            bill.created_at.strftime("%d-%m-%Y %H:%M"),
        ])

    return response


@login_required
def export_payments_report(request):
    if not _can_manage(request.user):
        messages.error(
            request,
            "Only administrators can export payment reports."
        )
        return redirect("billing:payment_list")

    payments = PaymentTransaction.objects.select_related(
        "bill",
        "bill__flat",
        "bill__flat__society",
        "payer",
        "recorded_by",
    )

    if not request.user.is_superuser:
        society_ids = request.user.managed_societies.values_list(
            "id",
            flat=True,
        )

        payments = payments.filter(
            bill__flat__society_id__in=society_ids
        )

    payments = payments.order_by("-payment_date")

    response = HttpResponse(
        content_type="text/csv; charset=utf-8-sig"
    )

    response["Content-Disposition"] = (
        'attachment; filename="society_payment_transactions_report.csv"'
    )

    writer = csv.writer(response)

    writer.writerow([
        "Payment ID",
        "Receipt Number",
        "Bill Number",
        "Society",
        "Block",
        "Flat Number",
        "Payer Name",
        "Payer Username",
        "Amount",
        "Payment Method",
        "Transaction Reference",
        "Payment Status",
        "Payment Date",
        "Recorded By",
        "Created At",
    ])

    for payment in payments:
        writer.writerow([
            payment.pk,
            payment.receipt_number or "",
            payment.bill.bill_number,
            payment.bill.flat.society.name,
            payment.bill.flat.block,
            payment.bill.flat.flat_number,
            payment.payer.get_full_name(),
            payment.payer.username,
            payment.amount,
            payment.get_payment_method_display(),
            payment.transaction_reference,
            payment.get_status_display(),
            payment.payment_date.strftime("%d-%m-%Y %H:%M"),
            payment.recorded_by.get_full_name()
            or payment.recorded_by.username,
            payment.created_at.strftime("%d-%m-%Y %H:%M"),
        ])

    return response


# =====================================================
# BILL DETAILS AND MANAGEMENT
# =====================================================

@login_required
def bill_detail(request, pk):
    bill = get_object_or_404(
        MaintenanceBill.objects.select_related(
            "flat",
            "flat__society",
        ),
        pk=pk,
    )

    visible_bills = _bill_queryset_for_user(request.user)

    if not visible_bills.filter(pk=bill.pk).exists():
        messages.error(
            request,
            "You do not have permission to view this bill."
        )
        return redirect("billing:list")

    management_form = None

    if _can_manage(request.user, bill):
        management_form = MaintenanceBillForm(instance=bill)

        if not request.user.is_superuser:
            management_form.fields["flat"].queryset = Flat.objects.filter(
                society__administrator=request.user
            )

    payment = getattr(
        bill,
        "payment_transaction",
        None,
    )

    can_record_payment = (
        bill.status != MaintenanceBill.Status.PAID
        and payment is None
        and (
            request.user.is_superuser
            or (
                request.user.role == "ADMIN"
                and _can_manage(request.user, bill)
            )
            or (
                request.user.role == "RESIDENT"
                and bill.flat.residents.filter(
                    pk=request.user.pk
                ).exists()
            )
        )
    )

    return render(
        request,
        "billing/bill_detail.html",
        {
            "bill": bill,
            "management_form": management_form,
            "can_manage": management_form is not None,
            "payment": payment,
            "can_record_payment": can_record_payment,
        },
    )


@login_required
def bill_create(request):
    if not _can_manage(request.user):
        messages.error(
            request,
            "Only administrators can create maintenance bills."
        )
        return redirect("billing:list")

    if request.method == "POST":
        form = MaintenanceBillForm(request.POST)

        if not request.user.is_superuser:
            form.fields["flat"].queryset = Flat.objects.filter(
                society__administrator=request.user
            )

        if form.is_valid():
            bill = form.save()

            messages.success(
                request,
                f"Bill {bill.bill_number} created successfully."
            )

            return redirect(
                "billing:detail",
                pk=bill.pk,
            )

    else:
        form = MaintenanceBillForm()

        if not request.user.is_superuser:
            form.fields["flat"].queryset = Flat.objects.filter(
                society__administrator=request.user
            )

    if not form.fields["flat"].queryset.exists():
        messages.warning(
            request,
            "No flats are available for bill creation."
        )

    return render(
        request,
        "billing/bill_form.html",
        {"form": form},
    )


@login_required
@require_POST
def bill_manage(request, pk):
    bill = get_object_or_404(
        MaintenanceBill,
        pk=pk,
    )

    if not _can_manage(request.user, bill):
        messages.error(
            request,
            "You do not have permission to manage this bill."
        )
        return redirect(
            "billing:detail",
            pk=pk,
        )

    form = MaintenanceBillForm(
        request.POST,
        instance=bill,
    )

    if not request.user.is_superuser:
        form.fields["flat"].queryset = Flat.objects.filter(
            society__administrator=request.user
        )

    if form.is_valid():
        updated = form.save()

        if updated.status == MaintenanceBill.Status.PAID:
            messages.error(
                request,
                "Bill status cannot be changed directly. "
                "Record and complete a payment transaction instead."
            )
            return redirect(
                "billing:detail",
                pk=bill.pk,
            )

        messages.success(
            request,
            f"Bill {updated.bill_number} updated successfully."
        )

    else:
        messages.error(
            request,
            "Please correct the errors before saving the bill."
        )

    return redirect(
        "billing:detail",
        pk=bill.pk,
    )


# =====================================================
# PAYMENT LIST AND MANAGEMENT
# =====================================================

@login_required
def payment_list(request):
    payments = PaymentTransaction.objects.select_related(
        "bill",
        "bill__flat",
        "bill__flat__society",
        "payer",
        "recorded_by",
    )

    if request.user.is_superuser:
        pass

    elif request.user.role == "ADMIN":
        society_ids = request.user.managed_societies.values_list(
            "id",
            flat=True,
        )

        payments = payments.filter(
            bill__flat__society_id__in=society_ids
        )

    elif request.user.role == "RESIDENT":
        payments = payments.filter(
            payer=request.user
        )

    else:
        payments = payments.none()

    search = request.GET.get("search", "").strip()
    status = request.GET.get("status", "")

    if search:
        payments = payments.filter(
            Q(bill__bill_number__icontains=search)
            | Q(transaction_reference__icontains=search)
            | Q(receipt_number__icontains=search)
        )

    if status in PaymentTransaction.Status.values:
        payments = payments.filter(status=status)

    payments = payments.order_by("-payment_date")

    page = Paginator(
        payments,
        10,
    ).get_page(request.GET.get("page"))

    return render(
        request,
        "billing/payment_list.html",
        {
            "page_obj": page,
            "payments": page.object_list,
            "search_query": search,
            "selected_status": status,
            "statuses": PaymentTransaction.Status.choices,
        },
    )


@login_required
def payment_create(request, bill_pk):
    bill = get_object_or_404(
        MaintenanceBill.objects.select_related(
            "flat",
            "flat__society",
        ),
        pk=bill_pk,
    )

    visible = _bill_queryset_for_user(request.user).filter(
        pk=bill.pk
    ).exists()

    if not visible:
        messages.error(
            request,
            "You do not have permission to record a payment for this bill."
        )
        return redirect("billing:list")

    if bill.status == MaintenanceBill.Status.PAID:
        messages.error(
            request,
            "This bill is already paid."
        )
        return redirect(
            "billing:detail",
            pk=bill.pk,
        )

    try:
        bill.payment_transaction

        messages.error(
            request,
            "A payment record already exists for this bill."
        )

        return redirect(
            "billing:detail",
            pk=bill.pk,
        )

    except PaymentTransaction.DoesNotExist:
        pass

    if request.method == "POST":
        form = PaymentTransactionForm(request.POST)

        if request.user.role == "RESIDENT":
            form.fields.pop("payer", None)
            payer = request.user

        else:
            form.fields["payer"].queryset = bill.flat.residents.all()
            payer = None

        if form.is_valid():

            if request.user.role != "RESIDENT":
                payer = form.cleaned_data["payer"]

            amount = form.cleaned_data["amount"]

            if amount != bill.total_amount:
                form.add_error(
                    "amount",
                    f"Payment amount must equal the bill total of "
                    f"Rs. {bill.total_amount:.2f}."
                )

            else:
                try:
                    with transaction.atomic():

                        locked_bill = (
                            MaintenanceBill.objects
                            .select_for_update()
                            .get(pk=bill.pk)
                        )

                        if locked_bill.status == MaintenanceBill.Status.PAID:
                            raise ValueError(
                                "This bill is already paid."
                            )

                        if hasattr(
                            locked_bill,
                            "payment_transaction",
                        ):
                            raise ValueError(
                                "A payment record already exists for this bill."
                            )

                        payment = PaymentTransaction(
                            bill=locked_bill,
                            payer=payer,
                            amount=amount,
                            payment_date=form.cleaned_data["payment_date"],
                            payment_method=form.cleaned_data["payment_method"],
                            transaction_reference=form.cleaned_data[
                                "transaction_reference"
                            ],
                            status=PaymentTransaction.Status.PENDING,
                            recorded_by=request.user,
                        )

                        payment.full_clean()
                        payment.save()

                except ValueError as exc:
                    messages.error(
                        request,
                        str(exc),
                    )

                    return redirect(
                        "billing:detail",
                        pk=bill.pk,
                    )

                except Exception:
                    messages.error(
                        request,
                        "Could not create the payment record. "
                        "Check the transaction reference and try again."
                    )

                    return redirect(
                        "billing:detail",
                        pk=bill.pk,
                    )

                messages.success(
                    request,
                    "Manual/simulated payment record submitted. "
                    "It is pending administrator confirmation."
                )

                return redirect(
                    "billing:payment_detail",
                    pk=payment.pk,
                )

    else:
        form = PaymentTransactionForm(
            initial={
                "amount": bill.total_amount,
                "payment_date": timezone.now(),
            }
        )

        if request.user.role == "RESIDENT":
            form.fields.pop("payer", None)

        else:
            form.fields["payer"].queryset = bill.flat.residents.all()

    return render(
        request,
        "billing/payment_form.html",
        {
            "form": form,
            "bill": bill,
        },
    )


@login_required
def payment_detail(request, pk):
    payment = get_object_or_404(
        PaymentTransaction.objects.select_related(
            "bill",
            "bill__flat",
            "bill__flat__society",
            "payer",
            "recorded_by",
        ),
        pk=pk,
    )

    can_view = (
        request.user.is_superuser
        or (
            request.user.role == "ADMIN"
            and payment.bill.flat.society.administrator_id == request.user.pk
        )
        or (
            request.user.role == "RESIDENT"
            and payment.payer_id == request.user.pk
        )
    )

    if not can_view:
        messages.error(
            request,
            "You do not have permission to view this payment record."
        )

        return redirect("billing:payment_list")

    can_manage = (
        request.user.is_superuser
        or (
            request.user.role == "ADMIN"
            and payment.bill.flat.society.administrator_id == request.user.pk
        )
    )

    return render(
        request,
        "billing/payment_detail.html",
        {
            "payment": payment,
            "can_manage": can_manage,
        },
    )


@login_required
@require_POST
def payment_manage(request, pk):
    payment = get_object_or_404(
        PaymentTransaction.objects.select_related(
            "bill",
            "bill__flat",
            "bill__flat__society",
        ),
        pk=pk,
    )

    authorized = (
        request.user.is_superuser
        or (
            request.user.role == "ADMIN"
            and payment.bill.flat.society.administrator_id == request.user.pk
        )
    )

    if not authorized:
        messages.error(
            request,
            "You do not have permission to manage this payment record."
        )

        return redirect(
            "billing:payment_detail",
            pk=pk,
        )

    action = request.POST.get("action")

    if payment.status != PaymentTransaction.Status.PENDING:
        messages.error(
            request,
            "Only pending payment records can be updated."
        )

        return redirect(
            "billing:payment_detail",
            pk=pk,
        )

    try:
        with transaction.atomic():

            locked_payment = (
                PaymentTransaction.objects
                .select_for_update()
                .select_related("bill")
                .get(pk=payment.pk)
            )

            locked_bill = (
                MaintenanceBill.objects
                .select_for_update()
                .get(pk=locked_payment.bill_id)
            )

            if action == "complete":

                if locked_payment.amount != locked_bill.total_amount:
                    raise ValueError(
                        "Payment amount does not match the bill total."
                    )

                if locked_bill.status == MaintenanceBill.Status.PAID:
                    raise ValueError(
                        "This bill is already paid."
                    )

                locked_payment.status = PaymentTransaction.Status.COMPLETED

                if not locked_payment.receipt_number:
                    while True:
                        receipt_number = (
                            f"RCPT-{timezone.now():%Y%m%d}-"
                            f"{uuid.uuid4().hex[:8].upper()}"
                        )

                        if not PaymentTransaction.objects.filter(
                            receipt_number=receipt_number
                        ).exists():
                            locked_payment.receipt_number = receipt_number
                            break

                locked_payment.save(
                    update_fields=[
                        "status",
                        "receipt_number",
                        "updated_at",
                    ]
                )

                locked_bill.status = MaintenanceBill.Status.PAID

                locked_bill.save(
                    update_fields=[
                        "status",
                        "updated_at",
                    ]
                )

                messages.success(
                    request,
                    f"Payment completed. Receipt "
                    f"{locked_payment.receipt_number} generated."
                )

            elif action == "fail":

                locked_payment.status = PaymentTransaction.Status.FAILED

                locked_payment.save(
                    update_fields=[
                        "status",
                        "updated_at",
                    ]
                )

                messages.success(
                    request,
                    "Payment record marked as failed."
                )

            else:
                raise ValueError(
                    "Invalid payment action."
                )

    except ValueError as exc:
        messages.error(
            request,
            str(exc),
        )

    return redirect(
        "billing:payment_detail",
        pk=pk,
    )


@login_required
def payment_receipt(request, pk):
    payment = get_object_or_404(
        PaymentTransaction.objects.select_related(
            "bill",
            "bill__flat",
            "bill__flat__society",
            "payer",
            "recorded_by",
        ),
        pk=pk,
        status=PaymentTransaction.Status.COMPLETED,
    )

    can_view = (
        request.user.is_superuser
        or (
            request.user.role == "ADMIN"
            and payment.bill.flat.society.administrator_id == request.user.pk
        )
        or (
            request.user.role == "RESIDENT"
            and payment.payer_id == request.user.pk
        )
    )

    if not can_view:
        messages.error(
            request,
            "You do not have permission to view this receipt."
        )

        return redirect("billing:payment_list")

    return render(
        request,
        "billing/payment_receipt.html",
        {
            "payment": payment,
        },
    )

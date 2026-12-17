"""Customer-facing invoice and receipt pages."""

from django.shortcuts import get_object_or_404, render

from apps.accounts.decorators import customer_required

from .models import Invoice, Payment
from .pdf import invoice_pdf, receipt_pdf


@customer_required
def invoice_list(request):
    invoices = (Invoice.objects
                .filter(job_card__appointment__vehicle__owner=
                        request.user.customer_profile)
                .select_related("job_card__appointment__vehicle",
                                "job_card__appointment__service")
                .prefetch_related("payments"))
    return render(request, "billing/list.html", {"invoices": invoices})


@customer_required
def invoice_document(request, pk):
    invoice = get_object_or_404(
        Invoice, pk=pk,
        job_card__appointment__vehicle__owner=request.user.customer_profile,
    )
    return invoice_pdf(invoice)


@customer_required
def receipt_document(request, pk):
    payment = get_object_or_404(
        Payment, pk=pk,
        invoice__job_card__appointment__vehicle__owner=
        request.user.customer_profile,
    )
    return receipt_pdf(payment)

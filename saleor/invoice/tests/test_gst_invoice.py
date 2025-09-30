import pytest
from decimal import Decimal

from saleor.account.models import Address
from saleor.invoice.gst import generate_gst_invoice


@pytest.mark.django_db
def test_generate_gst_invoice_intra_state(order_with_lines, site_settings):
    # given: seller and customer in the same Indian state (e.g., Karnataka -> "KA")
    seller_addr = Address.objects.create(country="IN", country_area="KA")
    site_settings.company_address = seller_addr
    site_settings.save(update_fields=["company_address"])

    customer_addr = Address.objects.create(country="IN", country_area="KA")
    order = order_with_lines
    order.billing_address = customer_addr
    order.shipping_address = customer_addr
    order.save(update_fields=["billing_address", "shipping_address"])

    expected_tax = order.total.gross.amount - order.total.net.amount

    # when
    invoice = generate_gst_invoice(order.number, customer_gstin="29ABCDE1234F1Z5")

    # then: CGST and SGST split equally, IGST zero
    assert invoice["supply_type"] == "intra"
    assert invoice["igst"] == Decimal("0.00")

    # Split halves with quantization used inside function
    half = (expected_tax / Decimal("2")).quantize(Decimal("0.01"))
    # One of the parts may contain rounding remainder; ensure sums match
    assert invoice["cgst"] + invoice["sgst"] == invoice["tax_amount"]
    assert invoice["tax_amount"] == expected_tax.quantize(Decimal("0.01"))
    assert invoice["cgst"] in {half, invoice["tax_amount"] - half}
    assert invoice["sgst"] in {half, invoice["tax_amount"] - half}


@pytest.mark.django_db
def test_generate_gst_invoice_inter_state(order_with_lines, site_settings):
    # given: seller in Karnataka ("KA"), customer in Maharashtra ("MH") -> inter-state
    seller_addr = Address.objects.create(country="IN", country_area="KA")
    site_settings.company_address = seller_addr
    site_settings.save(update_fields=["company_address"]) 

    customer_addr = Address.objects.create(country="IN", country_area="MH")
    order = order_with_lines
    order.billing_address = customer_addr
    order.shipping_address = customer_addr
    order.save(update_fields=["billing_address", "shipping_address"]) 

    expected_tax = order.total.gross.amount - order.total.net.amount

    # when
    invoice = generate_gst_invoice(order.number, customer_gstin="27ABCDE1234F1Z5")

    # then: IGST equals full tax, CGST/SGST are zero
    assert invoice["supply_type"] == "inter"
    assert invoice["cgst"] == Decimal("0.00")
    assert invoice["sgst"] == Decimal("0.00")
    assert invoice["igst"] == expected_tax.quantize(Decimal("0.01"))
    assert invoice["tax_amount"] == expected_tax.quantize(Decimal("0.01"))

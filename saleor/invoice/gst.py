from __future__ import annotations

from decimal import Decimal
from typing import Any, Dict, Optional

from django.contrib.sites.models import Site

from ..account.models import Address
from ..core.prices import quantize_price
from ..order.models import Order
from ..site.models import SiteSettings


def _get_state(address: Optional[Address]) -> Optional[str]:
    if not address:
        return None
    # Use `country_area` as the state field per Saleor's Address model
    return (address.country_area or "").strip() or None


def _get_country_code(address: Optional[Address]) -> Optional[str]:
    if not address:
        return None
    return getattr(address.country, "code", None) or str(address.country) or None


def generate_gst_invoice(order_id: int, customer_gstin: str) -> Dict[str, Any]:
    """Generate a GST invoice breakdown for an order in India.

    Logic:
    - Fetch the order by its sequential `number` (int) to align with Saleor's Order model.
    - Determine seller state from `SiteSettings.company_address`.
    - Determine customer state from order's `shipping_address` if present, otherwise `billing_address`.
    - Compute total tax as: total.gross - total.net (includes shipping).
    - If seller and customer are in the same Indian state => intra-state (CGST + SGST split equally).
      Otherwise => inter-state (IGST only).

    Returns a plain dict suitable for serialization and further processing.
    """
    # Look up order by public-facing integer number
    order: Order = Order.objects.get(number=order_id)

    # Seller address from site settings
    current_site = Site.objects.get_current()
    site_settings: SiteSettings = SiteSettings.objects.get(site=current_site)
    seller_address: Optional[Address] = site_settings.company_address

    # Customer address preference: shipping first, then billing
    customer_address: Optional[Address] = order.shipping_address or order.billing_address

    seller_state = _get_state(seller_address)
    customer_state = _get_state(customer_address)

    seller_country = _get_country_code(seller_address)
    customer_country = _get_country_code(customer_address)

    currency = order.currency

    taxable_value: Decimal = order.total.net.amount  # subtotal including shipping net
    total_gst: Decimal = order.total.gross.amount - taxable_value

    cgst = Decimal("0.00")
    sgst = Decimal("0.00")
    igst = Decimal("0.00")
    supply_type = "unknown"

    # Determine intra vs inter state only when both countries are India
    if seller_country == "IN" and customer_country == "IN" and seller_state and customer_state:
        if seller_state.lower() == customer_state.lower():
            # Intra-state: split equally between CGST and SGST
            supply_type = "intra"
            half = quantize_price(total_gst / Decimal("2"), currency)
            # Assign the remainder to SGST to avoid rounding discrepancies
            cgst = half
            sgst = quantize_price(total_gst - half, currency)
            igst = Decimal("0.00")
        else:
            # Inter-state: IGST only
            supply_type = "inter"
            igst = quantize_price(total_gst, currency)
            cgst = Decimal("0.00")
            sgst = Decimal("0.00")
    else:
        # For non-Indian scenarios, default to IGST with the full tax amount
        supply_type = "inter"
        igst = quantize_price(total_gst, currency)

    invoice: Dict[str, Any] = {
        "order_number": order.number,
        "order_id": str(order.id),  # UUID for reference
        "currency": currency,
        "customer_gstin": customer_gstin,
        "seller_state": seller_state,
        "customer_state": customer_state,
        "seller_country": seller_country,
        "customer_country": customer_country,
        "taxable_value": quantize_price(taxable_value, currency),
        "tax_amount": quantize_price(total_gst, currency),
        "cgst": cgst,
        "sgst": sgst,
        "igst": igst,
        "supply_type": supply_type,
    }

    return invoice

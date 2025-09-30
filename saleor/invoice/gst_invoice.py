"""
GST Invoice Generation Module for Indian E-commerce Platform.

This module provides functionality to generate GST-compliant invoices
for orders, calculating CGST, SGST, or IGST based on customer and seller states.
"""
from decimal import Decimal
from typing import Dict, Optional

from django.conf import settings
from django.core.exceptions import ValidationError

from ..order.models import Order


# Indian state codes mapping (GST state codes)
INDIAN_STATES = {
    "AN": "Andaman and Nicobar Islands",
    "AP": "Andhra Pradesh",
    "AR": "Arunachal Pradesh",
    "AS": "Assam",
    "BR": "Bihar",
    "CG": "Chhattisgarh",
    "CH": "Chandigarh",
    "DD": "Daman and Diu",
    "DL": "Delhi",
    "DN": "Dadra and Nagar Haveli",
    "GA": "Goa",
    "GJ": "Gujarat",
    "HP": "Himachal Pradesh",
    "HR": "Haryana",
    "JH": "Jharkhand",
    "JK": "Jammu and Kashmir",
    "KA": "Karnataka",
    "KL": "Kerala",
    "LA": "Ladakh",
    "LD": "Lakshadweep",
    "MH": "Maharashtra",
    "ML": "Meghalaya",
    "MN": "Manipur",
    "MP": "Madhya Pradesh",
    "MZ": "Mizoram",
    "NL": "Nagaland",
    "OD": "Odisha",
    "PB": "Punjab",
    "PY": "Puducherry",
    "RJ": "Rajasthan",
    "SK": "Sikkim",
    "TN": "Tamil Nadu",
    "TR": "Tripura",
    "TS": "Telangana",
    "UK": "Uttarakhand",
    "UP": "Uttar Pradesh",
    "WB": "West Bengal",
}


def validate_gstin(gstin: str) -> bool:
    """
    Validate GSTIN format.
    
    GSTIN format: 15 characters
    - First 2 characters: State code
    - Next 10 characters: PAN
    - 13th character: Entity number
    - 14th character: Z (default)
    - 15th character: Check digit
    
    Args:
        gstin: GSTIN string to validate
        
    Returns:
        True if valid, False otherwise
    """
    if not gstin or len(gstin) != 15:
        return False
    
    # Check if first 2 chars are digits (state code)
    if not gstin[:2].isdigit():
        return False
    
    # Check if next 10 chars are alphanumeric (PAN format)
    if not gstin[2:12].isalnum():
        return False
    
    # Check if 13th char is alphanumeric
    if not gstin[12].isalnum():
        return False
    
    # Check if 14th char is 'Z' (as per standard)
    if gstin[13] not in ['Z', 'z']:
        return False
    
    # Check if 15th char is alphanumeric (check digit)
    if not gstin[14].isalnum():
        return False
    
    return True


def extract_state_from_gstin(gstin: str) -> Optional[str]:
    """
    Extract state code from GSTIN.
    
    Args:
        gstin: Valid GSTIN string
        
    Returns:
        State code (2 digits) or None if invalid
    """
    if not validate_gstin(gstin):
        return None
    
    return gstin[:2]


def get_seller_state() -> str:
    """
    Get seller's state from settings.
    
    Returns:
        Seller state code or default 'MH' (Maharashtra)
    """
    # This can be configured in Django settings
    return getattr(settings, 'SELLER_STATE_CODE', 'MH')


def get_seller_gstin() -> str:
    """
    Get seller's GSTIN from settings.
    
    Returns:
        Seller GSTIN or raises ValueError if not configured
    """
    seller_gstin = getattr(settings, 'SELLER_GSTIN', None)
    if not seller_gstin:
        raise ValueError("SELLER_GSTIN must be configured in settings")
    
    if not validate_gstin(seller_gstin):
        raise ValueError("SELLER_GSTIN in settings is invalid")
    
    return seller_gstin


def calculate_gst_components(
    taxable_amount: Decimal,
    gst_rate: Decimal,
    is_intra_state: bool
) -> Dict[str, Decimal]:
    """
    Calculate GST components (CGST, SGST, or IGST).
    
    Args:
        taxable_amount: Base taxable amount
        gst_rate: Total GST rate (e.g., 0.18 for 18%)
        is_intra_state: True for intra-state transaction, False for inter-state
        
    Returns:
        Dictionary containing tax components
    """
    total_tax = (taxable_amount * gst_rate).quantize(Decimal("0.01"))
    
    if is_intra_state:
        # Intra-state: CGST + SGST (split equally)
        cgst = (total_tax / 2).quantize(Decimal("0.01"))
        sgst = (total_tax / 2).quantize(Decimal("0.01"))
        return {
            "cgst": cgst,
            "sgst": sgst,
            "igst": Decimal("0.00"),
            "total_tax": cgst + sgst,
            "tax_type": "CGST+SGST",
        }
    else:
        # Inter-state: IGST
        return {
            "cgst": Decimal("0.00"),
            "sgst": Decimal("0.00"),
            "igst": total_tax,
            "total_tax": total_tax,
            "tax_type": "IGST",
        }


def generate_gst_invoice(order_id: int, customer_gstin: str) -> Dict:
    """
    Generate GST invoice for an order.
    
    This function calculates CGST, SGST, or IGST based on the customer's
    and seller's states.
    
    - Intra-state transaction: CGST + SGST (when customer and seller in same state)
    - Inter-state transaction: IGST (when customer and seller in different states)
    
    Args:
        order_id: Order ID
        customer_gstin: Customer's GSTIN
        
    Returns:
        Dictionary containing invoice details with GST breakdown
        
    Raises:
        ValidationError: If order not found or validation fails
        ValueError: If GSTIN is invalid or seller configuration missing
    """
    # Validate customer GSTIN
    if not validate_gstin(customer_gstin):
        raise ValueError(f"Invalid customer GSTIN: {customer_gstin}")
    
    # Get order
    try:
        order = Order.objects.select_related(
            'billing_address',
            'shipping_address',
            'channel'
        ).prefetch_related('lines').get(id=order_id)
    except Order.DoesNotExist:
        raise ValidationError(f"Order with id {order_id} not found")
    
    # Get seller GSTIN and state
    seller_gstin = get_seller_gstin()
    seller_state_code = extract_state_from_gstin(seller_gstin)
    
    # Get customer state from GSTIN
    customer_state_code = extract_state_from_gstin(customer_gstin)
    
    # Determine if intra-state or inter-state transaction
    is_intra_state = seller_state_code == customer_state_code
    
    # Get order amounts
    # Using total_net as taxable amount (amount before tax)
    taxable_amount = order.total_net_amount
    
    # Calculate GST rate from order
    # GST rate = (gross - net) / net
    if order.total_net_amount > 0:
        gst_rate = (
            (order.total_gross_amount - order.total_net_amount) / order.total_net_amount
        )
    else:
        gst_rate = Decimal("0.00")
    
    # Calculate GST components
    gst_components = calculate_gst_components(
        taxable_amount=taxable_amount,
        gst_rate=gst_rate,
        is_intra_state=is_intra_state
    )
    
    # Prepare line items with GST breakdown
    line_items = []
    for line in order.lines.all():
        line_taxable = line.total_price_net_amount
        
        # Calculate line GST rate
        if line.total_price_net_amount > 0:
            line_gst_rate = (
                (line.total_price_gross_amount - line.total_price_net_amount) 
                / line.total_price_net_amount
            )
        else:
            line_gst_rate = Decimal("0.00")
        
        line_gst = calculate_gst_components(
            taxable_amount=line_taxable,
            gst_rate=line_gst_rate,
            is_intra_state=is_intra_state
        )
        
        line_items.append({
            "product_name": line.product_name,
            "variant_name": line.variant_name,
            "quantity": line.quantity,
            "unit_price": float(line.unit_price_net_amount),
            "taxable_amount": float(line_taxable),
            "gst_rate": float(line_gst_rate * 100),  # Convert to percentage
            "cgst": float(line_gst["cgst"]),
            "sgst": float(line_gst["sgst"]),
            "igst": float(line_gst["igst"]),
            "total_amount": float(line.total_price_gross_amount),
        })
    
    # Prepare invoice data
    invoice_data = {
        "order_id": str(order.id),
        "order_number": order.number,
        "invoice_date": order.created_at.strftime("%Y-%m-%d"),
        "seller": {
            "gstin": seller_gstin,
            "state_code": seller_state_code,
        },
        "customer": {
            "gstin": customer_gstin,
            "state_code": customer_state_code,
            "name": f"{order.billing_address.first_name} {order.billing_address.last_name}" if order.billing_address else "",
            "address": {
                "street": order.billing_address.street_address_1 if order.billing_address else "",
                "city": order.billing_address.city if order.billing_address else "",
                "state": order.billing_address.country_area if order.billing_address else "",
                "postal_code": order.billing_address.postal_code if order.billing_address else "",
                "country": str(order.billing_address.country) if order.billing_address else "",
            } if order.billing_address else {},
        },
        "transaction_type": "Intra-State" if is_intra_state else "Inter-State",
        "line_items": line_items,
        "totals": {
            "taxable_amount": float(taxable_amount),
            "cgst": float(gst_components["cgst"]),
            "sgst": float(gst_components["sgst"]),
            "igst": float(gst_components["igst"]),
            "total_tax": float(gst_components["total_tax"]),
            "total_amount": float(order.total_gross_amount),
        },
        "currency": order.currency,
    }
    
    return invoice_data

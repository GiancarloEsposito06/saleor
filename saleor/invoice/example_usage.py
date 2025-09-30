"""
Example usage of GST Invoice Generation.

This script demonstrates how to use the generate_gst_invoice function
for different scenarios.
"""
from decimal import Decimal

from django.conf import settings

# Configure Django settings if not already configured
if not settings.configured:
    settings.configure(
        SELLER_GSTIN="27AABCU9603R1ZM",  # Maharashtra
        SELLER_STATE_CODE="MH",
    )

from saleor.invoice.gst_invoice import (
    calculate_gst_components,
    extract_state_from_gstin,
    generate_gst_invoice,
    validate_gstin,
)


def example_validate_gstin():
    """Example: Validate GSTIN."""
    print("=" * 50)
    print("Example 1: GSTIN Validation")
    print("=" * 50)
    
    gstins = [
        "27AABCU9603R1ZM",  # Valid Maharashtra GSTIN
        "29AABCU9603R1ZK",  # Valid Karnataka GSTIN
        "INVALID123",        # Invalid GSTIN
    ]
    
    for gstin in gstins:
        is_valid = validate_gstin(gstin)
        state_code = extract_state_from_gstin(gstin) if is_valid else None
        print(f"GSTIN: {gstin}")
        print(f"  Valid: {is_valid}")
        print(f"  State Code: {state_code}")
        print()


def example_calculate_gst():
    """Example: Calculate GST components."""
    print("=" * 50)
    print("Example 2: GST Calculation")
    print("=" * 50)
    
    # Intra-state transaction
    print("Intra-State (CGST + SGST):")
    result = calculate_gst_components(
        taxable_amount=Decimal("10000.00"),
        gst_rate=Decimal("0.18"),  # 18%
        is_intra_state=True
    )
    print(f"  Taxable Amount: ₹10,000.00")
    print(f"  GST Rate: 18%")
    print(f"  CGST (9%): ₹{result['cgst']}")
    print(f"  SGST (9%): ₹{result['sgst']}")
    print(f"  Total Tax: ₹{result['total_tax']}")
    print()
    
    # Inter-state transaction
    print("Inter-State (IGST):")
    result = calculate_gst_components(
        taxable_amount=Decimal("10000.00"),
        gst_rate=Decimal("0.18"),  # 18%
        is_intra_state=False
    )
    print(f"  Taxable Amount: ₹10,000.00")
    print(f"  GST Rate: 18%")
    print(f"  IGST (18%): ₹{result['igst']}")
    print(f"  Total Tax: ₹{result['total_tax']}")
    print()


def example_invoice_generation():
    """Example: Generate GST invoice (requires actual order in database)."""
    print("=" * 50)
    print("Example 3: Invoice Generation")
    print("=" * 50)
    
    print("To generate an actual invoice, use:")
    print()
    print("from saleor.invoice.gst_invoice import generate_gst_invoice")
    print()
    print("# Intra-state transaction (same state)")
    print('invoice = generate_gst_invoice(')
    print('    order_id=123,')
    print('    customer_gstin="27AABCU9603R1ZM"  # Maharashtra')
    print(')')
    print()
    print("# Inter-state transaction (different states)")
    print('invoice = generate_gst_invoice(')
    print('    order_id=123,')
    print('    customer_gstin="29AABCU9603R1ZK"  # Karnataka')
    print(')')
    print()
    print("Invoice structure:")
    print("""{
    "order_id": "uuid",
    "transaction_type": "Intra-State" or "Inter-State",
    "seller": {
        "gstin": "27AABCU9603R1ZM",
        "state_code": "27"
    },
    "customer": {
        "gstin": "29AABCU9603R1ZK",
        "state_code": "29"
    },
    "totals": {
        "taxable_amount": 10000.0,
        "cgst": 900.0,
        "sgst": 900.0,
        "igst": 0.0,
        "total_tax": 1800.0,
        "total_amount": 11800.0
    }
}""")


def example_different_gst_rates():
    """Example: Different GST rates."""
    print("=" * 50)
    print("Example 4: Different GST Rates")
    print("=" * 50)
    
    rates = [
        (Decimal("0.05"), "5%", "Essential goods"),
        (Decimal("0.12"), "12%", "Processed food"),
        (Decimal("0.18"), "18%", "Most goods"),
        (Decimal("0.28"), "28%", "Luxury items"),
    ]
    
    taxable = Decimal("10000.00")
    
    for rate, percent, category in rates:
        result = calculate_gst_components(taxable, rate, True)
        print(f"{percent} ({category}):")
        print(f"  Taxable: ₹{taxable}")
        print(f"  CGST: ₹{result['cgst']}")
        print(f"  SGST: ₹{result['sgst']}")
        print(f"  Total: ₹{result['total_tax']}")
        print()


def example_api_integration():
    """Example: API integration."""
    print("=" * 50)
    print("Example 5: API Integration")
    print("=" * 50)
    
    print("""
# Django REST Framework View Example:

from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status
from django.core.exceptions import ValidationError
from saleor.invoice.gst_invoice import generate_gst_invoice

@api_view(['POST'])
def generate_invoice_api(request, order_id):
    customer_gstin = request.data.get('customer_gstin')
    
    if not customer_gstin:
        return Response(
            {'error': 'customer_gstin is required'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    try:
        invoice_data = generate_gst_invoice(order_id, customer_gstin)
        return Response(invoice_data, status=status.HTTP_200_OK)
    except ValueError as e:
        return Response(
            {'error': str(e)},
            status=status.HTTP_400_BAD_REQUEST
        )
    except ValidationError as e:
        return Response(
            {'error': str(e)},
            status=status.HTTP_404_NOT_FOUND
        )

# URL Configuration:
urlpatterns = [
    path('api/orders/<int:order_id>/gst-invoice/', generate_invoice_api),
]

# Usage:
# POST /api/orders/123/gst-invoice/
# Body: {"customer_gstin": "27AABCU9603R1ZM"}
""")


if __name__ == "__main__":
    print("\n" + "=" * 50)
    print("GST Invoice Generation - Examples")
    print("=" * 50 + "\n")
    
    example_validate_gstin()
    example_calculate_gst()
    example_different_gst_rates()
    example_invoice_generation()
    example_api_integration()
    
    print("\n" + "=" * 50)
    print("For more details, see: GST_INVOICE_README.md")
    print("=" * 50 + "\n")

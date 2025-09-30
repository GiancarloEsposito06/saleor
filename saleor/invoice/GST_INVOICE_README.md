# GST Invoice Generation for Indian E-commerce

This module provides GST-compliant invoice generation for the Saleor e-commerce platform, specifically designed for the Indian market.

## Features

- **Automatic GST Type Detection**: Calculates CGST+SGST for intra-state transactions and IGST for inter-state transactions
- **GSTIN Validation**: Validates customer and seller GSTIN format
- **State-based Tax Calculation**: Determines transaction type based on state codes extracted from GSTIN
- **Multiple Tax Rates Support**: Works with all GST rates (5%, 12%, 18%, 28%)
- **Line Item Breakdown**: Provides GST breakdown for each order line item

## Configuration

Add the following settings to your Django settings file:

```python
# Seller's GSTIN (required)
SELLER_GSTIN = "27AABCU9603R1ZM"  # Example Maharashtra GSTIN

# Seller's state code (optional, defaults to 'MH')
SELLER_STATE_CODE = "MH"  # Maharashtra
```

## Usage

### Basic Usage

```python
from saleor.invoice.gst_invoice import generate_gst_invoice

# Generate GST invoice for an order
order_id = 123
customer_gstin = "29AABCU9603R1ZK"  # Customer's GSTIN

invoice_data = generate_gst_invoice(order_id, customer_gstin)
```

### Response Structure

The function returns a dictionary with the following structure:

```python
{
    "order_id": "uuid-string",
    "order_number": 12345,
    "invoice_date": "2025-09-30",
    "seller": {
        "gstin": "27AABCU9603R1ZM",
        "state_code": "27"
    },
    "customer": {
        "gstin": "29AABCU9603R1ZK",
        "state_code": "29",
        "name": "Customer Name",
        "address": {
            "street": "Street Address",
            "city": "City",
            "state": "State",
            "postal_code": "560001",
            "country": "IN"
        }
    },
    "transaction_type": "Inter-State",  # or "Intra-State"
    "line_items": [
        {
            "product_name": "Product Name",
            "variant_name": "Variant",
            "quantity": 1,
            "unit_price": 10000.0,
            "taxable_amount": 10000.0,
            "gst_rate": 18.0,
            "cgst": 0.0,
            "sgst": 0.0,
            "igst": 1800.0,
            "total_amount": 11800.0
        }
    ],
    "totals": {
        "taxable_amount": 10000.0,
        "cgst": 0.0,
        "sgst": 0.0,
        "igst": 1800.0,
        "total_tax": 1800.0,
        "total_amount": 11800.0
    },
    "currency": "INR"
}
```

## GST Calculation Rules

### Intra-State Transaction (Same State)
When customer and seller are in the same state:
- **CGST** (Central GST) = GST Rate / 2
- **SGST** (State GST) = GST Rate / 2
- **IGST** = 0

Example: For 18% GST on ₹10,000
- CGST = 9% = ₹900
- SGST = 9% = ₹900
- Total Tax = ₹1,800

### Inter-State Transaction (Different States)
When customer and seller are in different states:
- **CGST** = 0
- **SGST** = 0
- **IGST** (Integrated GST) = Full GST Rate

Example: For 18% GST on ₹10,000
- IGST = 18% = ₹1,800
- Total Tax = ₹1,800

## GSTIN Format

GSTIN (Goods and Services Tax Identification Number) is a 15-character alphanumeric code:

```
27AABCU9603R1ZM
│ │          ││└── Check digit
│ │          │└── Default 'Z'
│ │          └── Entity number
│ └── PAN (10 characters)
└── State code (2 digits)
```

### State Codes
- 27 = Maharashtra
- 29 = Karnataka
- 07 = Delhi
- 33 = Tamil Nadu
- [Full list in `gst_invoice.py`]

## API Integration Example

```python
from django.http import JsonResponse
from saleor.invoice.gst_invoice import generate_gst_invoice

def generate_invoice_api(request, order_id):
    customer_gstin = request.GET.get('customer_gstin')
    
    try:
        invoice_data = generate_gst_invoice(order_id, customer_gstin)
        return JsonResponse(invoice_data)
    except ValueError as e:
        return JsonResponse({'error': str(e)}, status=400)
    except ValidationError as e:
        return JsonResponse({'error': str(e)}, status=404)
```

## Testing

Run the comprehensive test suite:

```bash
# Run all GST invoice tests
pytest saleor/invoice/tests/test_gst_invoice.py -v

# Run with database reuse for faster execution
pytest saleor/invoice/tests/test_gst_invoice.py --reuse-db

# Run specific test
pytest saleor/invoice/tests/test_gst_invoice.py::test_generate_gst_invoice_intra_state -v
```

### Test Coverage

The test suite covers:
- ✅ GSTIN validation (valid/invalid formats)
- ✅ State code extraction from GSTIN
- ✅ Intra-state transactions (CGST+SGST)
- ✅ Inter-state transactions (IGST)
- ✅ Multiple line items
- ✅ Different GST rates (5%, 12%, 18%, 28%)
- ✅ Customer details inclusion
- ✅ Error handling (invalid GSTIN, order not found)

## Utility Functions

### `validate_gstin(gstin: str) -> bool`
Validates GSTIN format.

```python
from saleor.invoice.gst_invoice import validate_gstin

is_valid = validate_gstin("27AABCU9603R1ZM")  # Returns True
```

### `extract_state_from_gstin(gstin: str) -> Optional[str]`
Extracts state code from GSTIN.

```python
from saleor.invoice.gst_invoice import extract_state_from_gstin

state_code = extract_state_from_gstin("29AABCU9603R1ZK")  # Returns "29"
```

### `calculate_gst_components(taxable_amount, gst_rate, is_intra_state) -> Dict`
Calculates GST components.

```python
from decimal import Decimal
from saleor.invoice.gst_invoice import calculate_gst_components

components = calculate_gst_components(
    taxable_amount=Decimal("10000.00"),
    gst_rate=Decimal("0.18"),
    is_intra_state=True
)
# Returns: {"cgst": 900.0, "sgst": 900.0, "igst": 0.0, ...}
```

## Common GST Rates in India

- **5%**: Essential goods (e.g., sugar, tea, edible oil)
- **12%**: Processed food, computers
- **18%**: Most goods and services (default rate)
- **28%**: Luxury items, automobiles, tobacco

## Error Handling

The module raises the following exceptions:

- **`ValueError`**: Invalid GSTIN format or missing seller configuration
- **`ValidationError`**: Order not found or validation errors

Example:
```python
try:
    invoice = generate_gst_invoice(order_id, customer_gstin)
except ValueError as e:
    # Handle invalid GSTIN
    print(f"Invalid GSTIN: {e}")
except ValidationError as e:
    # Handle order not found
    print(f"Order error: {e}")
```

## Integration with Saleor Invoice System

To integrate with Saleor's invoice generation workflow:

```python
from saleor.invoice.gst_invoice import generate_gst_invoice
from saleor.invoice.models import Invoice

def create_gst_invoice_record(order_id, customer_gstin):
    # Generate GST invoice data
    invoice_data = generate_gst_invoice(order_id, customer_gstin)
    
    # Create Invoice record
    invoice = Invoice.objects.create(
        order_id=order_id,
        number=f"INV-{invoice_data['order_number']}",
        metadata=invoice_data  # Store GST data in metadata
    )
    
    return invoice
```

## Compliance Notes

1. **GSTIN Requirement**: Both customer and seller must have valid GSTINs
2. **Invoice Time Limit**: GST invoices must be issued within prescribed time limits
3. **Place of Supply**: Transaction type is determined by customer's state (Place of Supply)
4. **HSN/SAC Codes**: Consider adding HSN codes for products (not included in this implementation)

## Future Enhancements

Potential improvements:
- [ ] HSN/SAC code support for products
- [ ] PDF invoice generation with GST format
- [ ] E-invoice integration (IRN generation)
- [ ] GST return filing data export
- [ ] Reverse charge mechanism support
- [ ] TDS/TCS calculation support

## References

- [GST Portal](https://www.gst.gov.in/)
- [GSTIN Structure](https://tutorial.gst.gov.in/userguide/registration/index.htm)
- GST Council Guidelines on E-commerce

## License

This module is part of the Saleor project and follows the same license.

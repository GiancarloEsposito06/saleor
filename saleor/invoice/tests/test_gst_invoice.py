"""
Tests for GST Invoice Generation Module.

Tests cover various GST scenarios including:
- Intra-state transactions (CGST + SGST)
- Inter-state transactions (IGST)
- GSTIN validation
- Different tax rates
"""
from decimal import Decimal
from unittest.mock import patch

import pytest
from django.core.exceptions import ValidationError
from prices import Money, TaxedMoney

from ...account.models import Address
from ...order.models import Order, OrderLine
from ..gst_invoice import (
    calculate_gst_components,
    extract_state_from_gstin,
    generate_gst_invoice,
    validate_gstin,
)


# Test data - Valid GSTINs for different states
GSTIN_MAHARASHTRA = "27AABCU9603R1ZM"  # Maharashtra (27)
GSTIN_KARNATAKA = "29AABCU9603R1ZK"    # Karnataka (29)
GSTIN_DELHI = "07AABCU9603R1ZD"        # Delhi (07)
GSTIN_TAMIL_NADU = "33AABCU9603R1ZT"   # Tamil Nadu (33)


@pytest.fixture
def indian_address_maharashtra():
    """Create an address in Maharashtra."""
    return Address.objects.create(
        first_name="Rajesh",
        last_name="Kumar",
        company_name="Test Company",
        street_address_1="123 MG Road",
        city="Mumbai",
        country_area="Maharashtra",
        postal_code="400001",
        country="IN",
    )


@pytest.fixture
def indian_address_karnataka():
    """Create an address in Karnataka."""
    return Address.objects.create(
        first_name="Priya",
        last_name="Sharma",
        company_name="Tech Solutions",
        street_address_1="456 Brigade Road",
        city="Bangalore",
        country_area="Karnataka",
        postal_code="560001",
        country="IN",
    )


@pytest.fixture
def indian_address_delhi():
    """Create an address in Delhi."""
    return Address.objects.create(
        first_name="Amit",
        last_name="Singh",
        street_address_1="789 Connaught Place",
        city="New Delhi",
        country_area="Delhi",
        postal_code="110001",
        country="IN",
    )


@pytest.fixture
def order_intra_state(channel_INR, indian_address_maharashtra):
    """Create an order for intra-state transaction (customer and seller in same state)."""
    order = Order.objects.create(
        channel=channel_INR,
        billing_address=indian_address_maharashtra,
        shipping_address=indian_address_maharashtra,
        currency="INR",
        total_net_amount=Decimal("10000.00"),
        total_gross_amount=Decimal("11800.00"),  # 18% GST
        subtotal_net_amount=Decimal("10000.00"),
        subtotal_gross_amount=Decimal("11800.00"),
    )
    
    # Add order line
    OrderLine.objects.create(
        order=order,
        product_name="Laptop",
        variant_name="15 inch",
        quantity=1,
        is_shipping_required=True,
        is_gift_card=False,
        currency="INR",
        unit_price_net_amount=Decimal("10000.00"),
        unit_price_gross_amount=Decimal("11800.00"),
        total_price_net_amount=Decimal("10000.00"),
        total_price_gross_amount=Decimal("11800.00"),
    )
    
    return order


@pytest.fixture
def order_inter_state(channel_INR, indian_address_maharashtra, indian_address_karnataka):
    """Create an order for inter-state transaction."""
    order = Order.objects.create(
        channel=channel_INR,
        billing_address=indian_address_karnataka,  # Customer in Karnataka
        shipping_address=indian_address_karnataka,
        currency="INR",
        total_net_amount=Decimal("5000.00"),
        total_gross_amount=Decimal("5900.00"),  # 18% GST
        subtotal_net_amount=Decimal("5000.00"),
        subtotal_gross_amount=Decimal("5900.00"),
    )
    
    # Add order line
    OrderLine.objects.create(
        order=order,
        product_name="Mobile Phone",
        variant_name="128GB",
        quantity=1,
        is_shipping_required=True,
        is_gift_card=False,
        currency="INR",
        unit_price_net_amount=Decimal("5000.00"),
        unit_price_gross_amount=Decimal("5900.00"),
        total_price_net_amount=Decimal("5000.00"),
        total_price_gross_amount=Decimal("5900.00"),
    )
    
    return order


@pytest.fixture
def order_with_multiple_items(channel_INR, indian_address_delhi):
    """Create an order with multiple line items."""
    order = Order.objects.create(
        channel=channel_INR,
        billing_address=indian_address_delhi,
        shipping_address=indian_address_delhi,
        currency="INR",
        total_net_amount=Decimal("15000.00"),
        total_gross_amount=Decimal("17700.00"),  # 18% GST
        subtotal_net_amount=Decimal("15000.00"),
        subtotal_gross_amount=Decimal("17700.00"),
    )
    
    # Add multiple order lines
    OrderLine.objects.create(
        order=order,
        product_name="Keyboard",
        variant_name="Mechanical",
        quantity=2,
        is_shipping_required=True,
        is_gift_card=False,
        currency="INR",
        unit_price_net_amount=Decimal("5000.00"),
        unit_price_gross_amount=Decimal("5900.00"),
        total_price_net_amount=Decimal("10000.00"),
        total_price_gross_amount=Decimal("11800.00"),
    )
    
    OrderLine.objects.create(
        order=order,
        product_name="Mouse",
        variant_name="Wireless",
        quantity=1,
        is_shipping_required=True,
        is_gift_card=False,
        currency="INR",
        unit_price_net_amount=Decimal("5000.00"),
        unit_price_gross_amount=Decimal("5900.00"),
        total_price_net_amount=Decimal("5000.00"),
        total_price_gross_amount=Decimal("5900.00"),
    )
    
    return order


# GSTIN Validation Tests

def test_validate_gstin_valid():
    """Test validation of valid GSTIN."""
    # given
    valid_gstin = GSTIN_MAHARASHTRA
    
    # when
    result = validate_gstin(valid_gstin)
    
    # then
    assert result is True


def test_validate_gstin_invalid_length():
    """Test validation fails for incorrect length."""
    # given
    invalid_gstin = "27AABCU9603R1Z"  # 14 characters instead of 15
    
    # when
    result = validate_gstin(invalid_gstin)
    
    # then
    assert result is False


def test_validate_gstin_invalid_format():
    """Test validation fails for invalid format."""
    # given
    invalid_gstin = "XXAABCU9603R1ZM"  # Invalid state code
    
    # when
    result = validate_gstin(invalid_gstin)
    
    # then
    assert result is False


def test_validate_gstin_none():
    """Test validation fails for None."""
    # given
    invalid_gstin = None
    
    # when
    result = validate_gstin(invalid_gstin)
    
    # then
    assert result is False


def test_extract_state_from_gstin():
    """Test extracting state code from GSTIN."""
    # given
    gstin = GSTIN_KARNATAKA
    
    # when
    state_code = extract_state_from_gstin(gstin)
    
    # then
    assert state_code == "29"


def test_extract_state_from_invalid_gstin():
    """Test extraction returns None for invalid GSTIN."""
    # given
    invalid_gstin = "INVALID"
    
    # when
    state_code = extract_state_from_gstin(invalid_gstin)
    
    # then
    assert state_code is None


# GST Calculation Tests

def test_calculate_gst_components_intra_state():
    """Test GST calculation for intra-state transaction (CGST + SGST)."""
    # given
    taxable_amount = Decimal("10000.00")
    gst_rate = Decimal("0.18")  # 18%
    is_intra_state = True
    
    # when
    result = calculate_gst_components(taxable_amount, gst_rate, is_intra_state)
    
    # then
    assert result["cgst"] == Decimal("900.00")  # 9%
    assert result["sgst"] == Decimal("900.00")  # 9%
    assert result["igst"] == Decimal("0.00")
    assert result["total_tax"] == Decimal("1800.00")
    assert result["tax_type"] == "CGST+SGST"


def test_calculate_gst_components_inter_state():
    """Test GST calculation for inter-state transaction (IGST)."""
    # given
    taxable_amount = Decimal("10000.00")
    gst_rate = Decimal("0.18")  # 18%
    is_intra_state = False
    
    # when
    result = calculate_gst_components(taxable_amount, gst_rate, is_intra_state)
    
    # then
    assert result["cgst"] == Decimal("0.00")
    assert result["sgst"] == Decimal("0.00")
    assert result["igst"] == Decimal("1800.00")
    assert result["total_tax"] == Decimal("1800.00")
    assert result["tax_type"] == "IGST"


def test_calculate_gst_components_12_percent():
    """Test GST calculation with 12% rate."""
    # given
    taxable_amount = Decimal("5000.00")
    gst_rate = Decimal("0.12")  # 12%
    is_intra_state = True
    
    # when
    result = calculate_gst_components(taxable_amount, gst_rate, is_intra_state)
    
    # then
    assert result["cgst"] == Decimal("300.00")  # 6%
    assert result["sgst"] == Decimal("300.00")  # 6%
    assert result["total_tax"] == Decimal("600.00")


# GST Invoice Generation Tests

@patch('saleor.invoice.gst_invoice.get_seller_gstin')
def test_generate_gst_invoice_intra_state(
    mock_seller_gstin,
    order_intra_state
):
    """Test GST invoice generation for intra-state transaction."""
    # given
    mock_seller_gstin.return_value = GSTIN_MAHARASHTRA
    order = order_intra_state
    customer_gstin = GSTIN_MAHARASHTRA
    
    # when
    invoice = generate_gst_invoice(order.id, customer_gstin)
    
    # then
    assert invoice["order_id"] == str(order.id)
    assert invoice["transaction_type"] == "Intra-State"
    assert invoice["seller"]["state_code"] == "27"
    assert invoice["customer"]["state_code"] == "27"
    assert invoice["totals"]["cgst"] == 900.0
    assert invoice["totals"]["sgst"] == 900.0
    assert invoice["totals"]["igst"] == 0.0
    assert invoice["totals"]["total_tax"] == 1800.0
    assert invoice["totals"]["total_amount"] == 11800.0


@patch('saleor.invoice.gst_invoice.get_seller_gstin')
def test_generate_gst_invoice_inter_state(
    mock_seller_gstin,
    order_inter_state
):
    """Test GST invoice generation for inter-state transaction."""
    # given
    mock_seller_gstin.return_value = GSTIN_MAHARASHTRA  # Seller in Maharashtra
    order = order_inter_state
    customer_gstin = GSTIN_KARNATAKA  # Customer in Karnataka
    
    # when
    invoice = generate_gst_invoice(order.id, customer_gstin)
    
    # then
    assert invoice["order_id"] == str(order.id)
    assert invoice["transaction_type"] == "Inter-State"
    assert invoice["seller"]["state_code"] == "27"  # Maharashtra
    assert invoice["customer"]["state_code"] == "29"  # Karnataka
    assert invoice["totals"]["cgst"] == 0.0
    assert invoice["totals"]["sgst"] == 0.0
    assert invoice["totals"]["igst"] == 900.0
    assert invoice["totals"]["total_tax"] == 900.0
    assert invoice["totals"]["total_amount"] == 5900.0


@patch('saleor.invoice.gst_invoice.get_seller_gstin')
def test_generate_gst_invoice_with_multiple_items(
    mock_seller_gstin,
    order_with_multiple_items
):
    """Test GST invoice generation with multiple line items."""
    # given
    mock_seller_gstin.return_value = GSTIN_DELHI
    order = order_with_multiple_items
    customer_gstin = GSTIN_DELHI
    
    # when
    invoice = generate_gst_invoice(order.id, customer_gstin)
    
    # then
    assert invoice["transaction_type"] == "Intra-State"
    assert len(invoice["line_items"]) == 2
    
    # Check first line item
    line1 = invoice["line_items"][0]
    assert line1["product_name"] == "Keyboard"
    assert line1["quantity"] == 2
    assert line1["cgst"] == 900.0
    assert line1["sgst"] == 900.0
    
    # Check second line item
    line2 = invoice["line_items"][1]
    assert line2["product_name"] == "Mouse"
    assert line2["quantity"] == 1
    assert line2["cgst"] == 450.0
    assert line2["sgst"] == 450.0


@patch('saleor.invoice.gst_invoice.get_seller_gstin')
def test_generate_gst_invoice_invalid_customer_gstin(
    mock_seller_gstin,
    order_intra_state
):
    """Test GST invoice generation fails with invalid customer GSTIN."""
    # given
    mock_seller_gstin.return_value = GSTIN_MAHARASHTRA
    invalid_gstin = "INVALID_GSTIN"
    
    # when/then
    with pytest.raises(ValueError) as exc:
        generate_gst_invoice(order_intra_state.id, invalid_gstin)
    
    assert "Invalid customer GSTIN" in str(exc.value)


@patch('saleor.invoice.gst_invoice.get_seller_gstin')
def test_generate_gst_invoice_order_not_found(mock_seller_gstin):
    """Test GST invoice generation fails when order doesn't exist."""
    # given
    mock_seller_gstin.return_value = GSTIN_MAHARASHTRA
    non_existent_order_id = 99999
    
    # when/then
    with pytest.raises(ValidationError) as exc:
        generate_gst_invoice(non_existent_order_id, GSTIN_MAHARASHTRA)
    
    assert "not found" in str(exc.value)


@patch('saleor.invoice.gst_invoice.get_seller_gstin')
def test_generate_gst_invoice_includes_customer_details(
    mock_seller_gstin,
    order_intra_state
):
    """Test that generated invoice includes customer details."""
    # given
    mock_seller_gstin.return_value = GSTIN_MAHARASHTRA
    order = order_intra_state
    
    # when
    invoice = generate_gst_invoice(order.id, GSTIN_MAHARASHTRA)
    
    # then
    assert invoice["customer"]["name"] == "Rajesh Kumar"
    assert invoice["customer"]["address"]["city"] == "Mumbai"
    assert invoice["customer"]["address"]["state"] == "Maharashtra"
    assert invoice["customer"]["address"]["postal_code"] == "400001"
    assert invoice["customer"]["address"]["country"] == "IN"


@patch('saleor.invoice.gst_invoice.get_seller_gstin')
def test_generate_gst_invoice_different_gst_rates(
    mock_seller_gstin,
    channel_INR,
    indian_address_maharashtra
):
    """Test GST invoice with different tax rates (5%, 12%, 18%, 28%)."""
    # given
    mock_seller_gstin.return_value = GSTIN_MAHARASHTRA
    
    # Create order with 5% GST rate
    order = Order.objects.create(
        channel=channel_INR,
        billing_address=indian_address_maharashtra,
        currency="INR",
        total_net_amount=Decimal("1000.00"),
        total_gross_amount=Decimal("1050.00"),  # 5% GST
        subtotal_net_amount=Decimal("1000.00"),
        subtotal_gross_amount=Decimal("1050.00"),
    )
    
    OrderLine.objects.create(
        order=order,
        product_name="Essential Item",
        variant_name="Standard",
        quantity=1,
        is_shipping_required=True,
        is_gift_card=False,
        currency="INR",
        unit_price_net_amount=Decimal("1000.00"),
        unit_price_gross_amount=Decimal("1050.00"),
        total_price_net_amount=Decimal("1000.00"),
        total_price_gross_amount=Decimal("1050.00"),
    )
    
    # when
    invoice = generate_gst_invoice(order.id, GSTIN_MAHARASHTRA)
    
    # then
    assert invoice["totals"]["cgst"] == 25.0  # 2.5%
    assert invoice["totals"]["sgst"] == 25.0  # 2.5%
    assert invoice["totals"]["total_tax"] == 50.0  # 5%
    assert invoice["line_items"][0]["gst_rate"] == 5.0


@patch('saleor.invoice.gst_invoice.get_seller_gstin')
def test_generate_gst_invoice_delhi_to_tamil_nadu(
    mock_seller_gstin,
    channel_INR,
    indian_address_delhi
):
    """Test inter-state GST between Delhi and Tamil Nadu."""
    # given
    mock_seller_gstin.return_value = GSTIN_DELHI  # Seller in Delhi
    
    # Create Tamil Nadu address
    tn_address = Address.objects.create(
        first_name="Venkat",
        last_name="Raman",
        street_address_1="100 Anna Salai",
        city="Chennai",
        country_area="Tamil Nadu",
        postal_code="600001",
        country="IN",
    )
    
    order = Order.objects.create(
        channel=channel_INR,
        billing_address=tn_address,
        currency="INR",
        total_net_amount=Decimal("20000.00"),
        total_gross_amount=Decimal("23600.00"),  # 18% GST
        subtotal_net_amount=Decimal("20000.00"),
        subtotal_gross_amount=Decimal("23600.00"),
    )
    
    OrderLine.objects.create(
        order=order,
        product_name="Electronics",
        variant_name="Premium",
        quantity=1,
        is_shipping_required=True,
        is_gift_card=False,
        currency="INR",
        unit_price_net_amount=Decimal("20000.00"),
        unit_price_gross_amount=Decimal("23600.00"),
        total_price_net_amount=Decimal("20000.00"),
        total_price_gross_amount=Decimal("23600.00"),
    )
    
    customer_gstin = GSTIN_TAMIL_NADU
    
    # when
    invoice = generate_gst_invoice(order.id, customer_gstin)
    
    # then
    assert invoice["transaction_type"] == "Inter-State"
    assert invoice["seller"]["state_code"] == "07"  # Delhi
    assert invoice["customer"]["state_code"] == "33"  # Tamil Nadu
    assert invoice["totals"]["cgst"] == 0.0
    assert invoice["totals"]["sgst"] == 0.0
    assert invoice["totals"]["igst"] == 3600.0
    assert invoice["totals"]["total_tax"] == 3600.0

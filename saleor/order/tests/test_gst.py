import pytest
from unittest.mock import MagicMock, patch
from decimal import Decimal

from ...order.gst import generate_gst_invoice, calculate_gst
from ...order.models import Order
from ...account.models import Address
from ...warehouse.models import Warehouse

@pytest.fixture
def mock_order():
    """Fixture to create a mock order with necessary attributes."""
    order = MagicMock(spec=Order)
    order.id = 1
    order.total.gross.amount = Decimal('1000.00')

    billing_address = MagicMock(spec=Address)
    billing_address.country_area = 'MAHARASHTRA'
    order.billing_address = billing_address

    shipping_address = MagicMock(spec=Address)
    shipping_address.country_area = 'MAHARASHTRA'
    order.shipping_address = shipping_address

    warehouse = MagicMock(spec=Warehouse)
    warehouse_address = MagicMock(spec=Address)
    warehouse_address.country_area = 'MAHARASHTRA'
    warehouse.address = warehouse_address
    order.collection_point = warehouse

    return order

@patch('saleor.order.gst.Order.objects.get')
def test_generate_gst_invoice_intra_state(mock_get_order, mock_order):
    """Test GST calculation for an intra-state transaction."""
    mock_get_order.return_value = mock_order

    invoice = generate_gst_invoice(order_id=1, customer_gstin='27ABCDE1234F1Z5')

    assert 'error' not in invoice
    assert invoice['gst']['cgst'] == 90.00
    assert invoice['gst']['sgst'] == 90.00
    assert invoice['gst']['igst'] == 0
    assert invoice['gst']['total_tax'] == 180.00

@patch('saleor.order.gst.Order.objects.get')
def test_generate_gst_invoice_inter_state(mock_get_order, mock_order):
    """Test GST calculation for an inter-state transaction."""
    # Change customer state to simulate inter-state transaction
    mock_order.shipping_address.country_area = 'KARNATAKA'
    mock_get_order.return_value = mock_order

    invoice = generate_gst_invoice(order_id=1, customer_gstin='29ABCDE1234F1Z5')

    assert 'error' not in invoice
    assert invoice['gst']['cgst'] == 0
    assert invoice['gst']['sgst'] == 0
    assert invoice['gst']['igst'] == 180.00
    assert invoice['gst']['total_tax'] == 180.00

@patch('saleor.order.gst.Order.objects.get')
def test_generate_gst_invoice_missing_customer_state(mock_get_order, mock_order):
    """Test error handling when the customer's state is missing."""
    mock_order.shipping_address.country_area = None
    mock_order.billing_address.country_area = None
    mock_get_order.return_value = mock_order

    invoice = generate_gst_invoice(order_id=1, customer_gstin='27ABCDE1234F1Z5')

    assert 'error' in invoice
    assert invoice['error'] == 'Customer state cannot be determined from the order address.'

@patch('saleor.order.gst.Order.objects.get')
def test_generate_gst_invoice_missing_seller_state(mock_get_order, mock_order):
    """Test error handling when the seller's state is missing."""
    mock_order.collection_point.address.country_area = None
    mock_get_order.return_value = mock_order

    invoice = generate_gst_invoice(order_id=1, customer_gstin='27ABCDE1234F1Z5')

    assert 'error' in invoice
    assert invoice['error'] == 'State not found for the warehouse address.'

@patch('saleor.order.gst.Order.objects.get')
def test_generate_gst_invoice_order_not_found(mock_get_order):
    """Test error handling when the order is not found."""
    mock_get_order.side_effect = Order.DoesNotExist

    invoice = generate_gst_invoice(order_id=999, customer_gstin='27ABCDE1234F1Z5')

    assert 'error' in invoice
    assert invoice['error'] == 'Order with ID 999 not found.'


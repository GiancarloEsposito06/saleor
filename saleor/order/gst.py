from .models import Order

def get_order_state(order: Order) -> str:
    """Retrieves the state from the order's shipping or billing address."""
    address = order.shipping_address or order.billing_address
    if not address or not address.country_area:
        raise ValueError("Customer state cannot be determined from the order address.")
    return address.country_area.upper()

def get_seller_state(order: Order) -> str:
    """Retrieves the state from the warehouse address."""
    if not order.collection_point or not order.collection_point.address:
        raise ValueError("Seller state cannot be determined from the warehouse address.")
    warehouse_address = order.collection_point.address
    if not warehouse_address.country_area:
        raise ValueError("State not found for the warehouse address.")
    return warehouse_address.country_area.upper()

def calculate_gst(order: Order):
    """Calculates CGST, SGST, or IGST based on customer and seller states."""
    customer_state = get_order_state(order)
    seller_state = get_seller_state(order)

    total_amount = order.total.gross.amount
    gst_rate = 0.18  # Assuming a standard 18% GST rate for now

    if customer_state == seller_state:
        # Intra-state transaction
        cgst = total_amount * (gst_rate / 2)
        sgst = total_amount * (gst_rate / 2)
        igst = 0
    else:
        # Inter-state transaction
        cgst = 0
        sgst = 0
        igst = total_amount * gst_rate

    return {
        "cgst": round(cgst, 2),
        "sgst": round(sgst, 2),
        "igst": round(igst, 2),
        "total_tax": round(cgst + sgst + igst, 2),
    }

def generate_gst_invoice(order_id: int, customer_gstin: str):
    """
    Generates a GST invoice for a given order.

    :param order_id: The ID of the order.
    :param customer_gstin: The GSTIN of the customer.
    :return: A dictionary representing the GST invoice.
    """
    try:
        order = Order.objects.get(pk=order_id)
    except Order.DoesNotExist:
        return {"error": f"Order with ID {order_id} not found."}

    if not customer_gstin:
        return {"error": "Customer GSTIN is required."}

    try:
        gst_details = calculate_gst(order)
    except ValueError as e:
        return {"error": str(e)}

    invoice_data = {
        "order_id": order.id,
        "customer_gstin": customer_gstin,
        "billing_address": str(order.billing_address),
        "shipping_address": str(order.shipping_address),
        "total_amount": order.total.gross.amount,
        "gst": gst_details,
    }

    return invoice_data

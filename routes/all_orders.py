from flask import Blueprint, render_template, redirect, url_for, flash, make_response
from config import Config
from flask_login import login_required
import shopify
from flask_login import current_user
from io import BytesIO
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter
from datetime import datetime


all_orders = Blueprint('all_orders', __name__)

# Set up Shopify API credentials
shopify.ShopifyResource.set_site(f"https://{Config.SHOP_NAME}/admin/api/{Config.API_VERSION}")
shopify.ShopifyResource.set_user(Config.SHOPIFY_API_KEY)
shopify.ShopifyResource.set_password(Config.ACCESS_TOKEN)

@all_orders.route('/get_orders', methods=['GET'])
@login_required
def get_orders():
    

    # Example: Retrieve the shop details
    shop = shopify.Shop.current()
    shop_currency = shop.currency

    orders = shopify.Order.find()

    return render_template('all-orders.html', shop=shop, orders=orders, shop_currency=shop_currency)



@all_orders.route('/get_invoice/<int:order_id>', methods=['GET'])
@login_required
def get_invoice(order_id):
    try:
        # Retrieve the order based on the order_id
        order = shopify.Order.find(order_id)
        
        # Retrieve the shop details
        shop = shopify.Shop.current()
        shop_name = shop.name
        shop_address = f"{shop.address1}, {shop.city}, {shop.province_code}, {shop.zip}, {shop.country}"
        shop_email = shop.email
        
        # Format date
        current_date = datetime.now().strftime('%Y-%m-%d')

        # Retrieve customer address (shipping address) and email
        shipping_address = order.shipping_address
        customer_email = order.customer.email
        customer_address = (
            f"{shipping_address.address1}, "
            f"{shipping_address.city}, "
            f"{shipping_address.province_code}, "
            f"{shipping_address.zip}, "
            f"{shipping_address.country}"
        )

        # Calculate subtotal, taxes, and shipping details
        subtotal = sum(float(item.price) * item.quantity for item in order.line_items)
        shipping_cost = order.total_shipping_price_set.shop_money.amount
        total_weight = order.total_weight / 1000  # Convert grams to kg (assuming weight is in grams)
        tax_total = order.total_tax_set.shop_money.amount

        # Create a PDF in memory
        buffer = BytesIO()
        pdf = canvas.Canvas(buffer, pagesize=letter)
        width, height = letter

        # Shop Details and Date
        pdf.setFont("Helvetica-Bold", 16)
        pdf.drawString(30, height - 50, f"Invoce - Order #{order_id}")

        pdf.setFont("Helvetica", 12)
        pdf.drawString(30, height - 80, f"Shop Name: {shop_name}")
        pdf.drawString(30, height - 100, f"Shop Address: {shop_address}")
        pdf.drawString(30, height - 120, f"Email: {shop_email}")
        pdf.drawString(30, height - 140, f"Date: {current_date}")
        
        # Customer Details
        pdf.setFont("Helvetica-Bold", 12)
        pdf.drawString(30, height - 180, "Customer Information:")
        pdf.setFont("Helvetica", 12)
        pdf.drawString(30, height - 200, f"Customer: {order.customer.first_name} {order.customer.last_name}")
        pdf.drawString(30, height - 220, f"Customer Email: {customer_email}")
        pdf.drawString(30, height - 240, f"Customer Address: {customer_address}")
        pdf.drawString(30, height - 260, f"Order Date: {order.created_at}")
        pdf.drawString(30, height - 280, f"Order Status: {order.financial_status}")

        # Table header for line items
        pdf.setFont("Helvetica-Bold", 12)
        pdf.drawString(30, height - 320, "Item")
        pdf.drawString(300, height - 320, "Quantity")
        pdf.drawString(400, height - 320, "Price")
        pdf.drawString(500, height - 320, "Total")

        y_position = height - 340
        pdf.setFont("Helvetica", 12)

        # Draw each line item in the order
        for line_item in order.line_items:
            item_name = line_item.name
            quantity = line_item.quantity
            price = line_item.price
            total = float(price) * quantity

            pdf.drawString(30, y_position, item_name)
            pdf.drawString(300, y_position, f"{quantity} x {price}")  # Quantity x price
            pdf.drawString(400, y_position, f"{order.currency} {price}")
            pdf.drawString(500, y_position, f"{order.currency} {total}")

            y_position -= 20  # Move to the next line

            # Add space between items and check for page overflow
            if y_position < 100:
                pdf.showPage()  # Add new page if necessary
                y_position = height - 50

        # Order Summary (Subtotal, Shipping, Taxes, and Total)
        pdf.setFont("Helvetica-Bold", 12)
        y_position -= 40  # Additional spacing before the summary
        pdf.drawString(30, y_position, f"Subtotal: {order.currency} {subtotal}")
        y_position -= 20
        pdf.drawString(30, y_position, f"Shipping: {order.currency} {shipping_cost}")
        y_position -= 20
        pdf.drawString(30, y_position, f"Taxes: {order.currency} {tax_total}")
        y_position -= 20
        pdf.drawString(30, y_position, f"Total: {order.currency} {order.total_price}")
        y_position -= 40  # Additional spacing before weight info
        pdf.setFont("Helvetica", 10)
        pdf.drawString(30, y_position, f"Standard ({total_weight} kg: Items {total_weight} kg, Package 0.0 kg)")

        # Save the PDF to the buffer
        pdf.save()
        buffer.seek(0)

        # Return the PDF as a response
        response = make_response(buffer.getvalue())
        response.headers['Content-Type'] = 'application/pdf'
        response.headers['Content-Disposition'] = f'attachment; filename=packing_slip_order_{order_id}.pdf'

        return response

    except Exception as e:
        flash('An error occurred while generating the packing slip.', 'danger')
        return redirect(url_for('all_orders.get_orders'))
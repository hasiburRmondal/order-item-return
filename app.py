from flask import Flask, render_template, request, jsonify, redirect, session, url_for, flash
from flask_cors import CORS  # Import CORS
import requests
import os  # Import os for generating a random secret key
from flask_migrate import Migrate
from urllib.parse import quote
from sqlalchemy import create_engine, text
from sqlalchemy.exc import OperationalError
from models import db, OrderReturn, LineItemStatus

app = Flask(__name__)

app.config['SQLALCHEMY_DATABASE_URI'] = 'mysql+pymysql://root:@localhost/order_return_request'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

app.secret_key = os.urandom(24)  # Set a random secret key

migrate = Migrate(app, db)

db.init_app(app)

# CORS(app)  # Allow all origins by default
CORS(app, resources={r"/*": {"origins": "*"}})  # Allow all origins

# Function to create the database if it doesn't exist
def create_database_if_not_exists():
    engine = create_engine(app.config['SQLALCHEMY_DATABASE_URI'].replace('order_return_request', ''))
    db_name = app.config['SQLALCHEMY_DATABASE_URI'].split('/')[-1]
    
    # Connect to the MySQL server
    with engine.connect() as connection:
        connection.execute(text(f"CREATE DATABASE IF NOT EXISTS {db_name}"))

# Create the database and tables
# with app.app_context():
#     create_database_if_not_exists()
#     db.create_all()


# Shopify API credentials
SHOP_URL = "shopiyplus.myshopify.com"
API_VERSION = "2024-01"  # Ensure to use the appropriate version
SHOPIFY_API_KEY = "8924636b322242b3b3886288822242b3"
ACCESS_TOKEN = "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"  # Shopify access token

# Helper function to fetch orders from Shopify
def get_shopify_orders(user_email=None):
    try:
        url = f"https://{SHOP_URL}/admin/api/{API_VERSION}/orders.json"
        headers = {"X-Shopify-Access-Token": ACCESS_TOKEN}
        params = {}  # Add filters if necessary

        if user_email:
            params["email"] = user_email  # Filter orders by customer email

        response = requests.get(url, headers=headers, params=params)
        response.raise_for_status()  # Raises HTTPError for bad responses
        return response.json().get('orders', [])
    except requests.RequestException as e:
        print(f"Error fetching orders: {e}")
        return []

# Helper function to fetch variant or product image
def get_variant_image(variant_id, product_id):
    # Fetch variant details to get the image ID
    url = f"https://{SHOP_URL}/admin/api/{API_VERSION}/variants/{variant_id}.json"
    headers = {"X-Shopify-Access-Token": ACCESS_TOKEN}
    response = requests.get(url, headers=headers)

    if response.status_code == 200:
        variant_data = response.json()
        image_id = variant_data.get('variant', {}).get('image_id')

        if image_id:
            # Fetch the product image by image ID
            image_url = f"https://{SHOP_URL}/admin/api/{API_VERSION}/products/{product_id}/images/{image_id}.json"
            image_response = requests.get(image_url, headers=headers)
            if image_response.status_code == 200:
                image_data = image_response.json()
                return image_data.get('image', {}).get('src')  # Return the image URL
        
    # If no specific image is found, fetch the first product image
    return get_first_product_image(product_id)

def get_first_product_image(product_id):
    # Fetch all images for the product
    url = f"https://{SHOP_URL}/admin/api/{API_VERSION}/products/{product_id}/images.json"
    headers = {"X-Shopify-Access-Token": ACCESS_TOKEN}
    response = requests.get(url, headers=headers)

    if response.status_code == 200:
        image_data = response.json().get('images', [])
        if image_data:
            return image_data[0].get('src')  # Return the first image URL
    return None  # Return None if no images are found


# Helper function to fetch specific order line items
def get_order_line_items(order_id):
    url = f"https://{SHOP_URL}/admin/api/{API_VERSION}/orders/{order_id}.json"
    headers = {
        "X-Shopify-Access-Token": ACCESS_TOKEN
    }
    response = requests.get(url, headers=headers)
    if response.status_code == 200:
        return response.json().get('order', {}).get('line_items', [])
    else:
        return []

@app.route('/', methods=['GET', 'POST'])
def dynamic_form():
    orders = get_shopify_orders()  # Fetch orders from Shopify

    selected_order = None
    selected_line_item = None

    if request.method == 'POST':
        # Get the selected order ID and line item ID from form submission
        selected_order_id = request.form.get('order')
        selected_line_item_id = request.form.get('line_item')

        # Find the selected order
        if selected_order_id:
            selected_order = next((order for order in orders if str(order['id']) == selected_order_id), None)
            if selected_order:
                # Get line items of selected order
                line_items = get_order_line_items(selected_order_id)
                selected_line_item = next((item for item in line_items if str(item['id']) == selected_line_item_id), None)
    
    return render_template('form.html', orders=orders, selected_order=selected_order, selected_line_item=selected_line_item)

# Modified /orders route to filter by user email
@app.route('/orders', methods=['GET'])
def orders():
    user_email = request.args.get('email')  # Get email parameter from request
    if user_email:
        orders = get_shopify_orders(user_email=user_email)  # Fetch only user-specific orders
    else:
        orders = get_shopify_orders()  # Fetch all orders if no email is provided

    return jsonify({'orders': orders})

# ------------------- Store Form Data = Start --------------------------------------------#
# Store submitted orders in session for this example
@app.route('/orders-return-list', methods=['GET', 'POST'])
def orders_return_list():
    if request.method == 'POST':
        customer_email = request.form.get('customer_email')
        order_numbers = request.form.getlist('order[]')
        line_items = request.form.getlist('line_item[]')
        quantities = request.form.getlist('quantity[]')
        reasons = request.form.getlist('reason[]')

        for order_number, line_item, quantity, reason in zip(order_numbers, line_items, quantities, reasons):
            existing_order = OrderReturn.query.filter_by(order_number=order_number).first()

            if existing_order:
                existing_line_items = existing_order.line_items.split(', ')
                existing_quantities = existing_order.quantity.split(', ')

                # Check if the line item and quantity already exist
                if line_item in existing_line_items and quantity in existing_quantities:
                    message = f"Error: Line item '{line_item}' with quantity '{quantity}' already exists. Could not approve or reject yet."
                    return redirect(f"https://{SHOP_URL}/pages/multiple-item-return?error_message={quote(message)}")
                else:
                    existing_order.line_items += f", {line_item}"
                    existing_order.quantity += f", {quantity}"
                    existing_order.reason += f", {reason}"
            else:
                new_order = OrderReturn(
                    customer_email=customer_email,
                    order_number=order_number,
                    line_items=line_item,
                    quantity=quantity,
                    reason=reason
                )
                db.session.add(new_order)

        db.session.commit()

        # Redirect with success message
        message = 'Order successfully submitted!'
        return redirect(f"https://{SHOP_URL}/pages/multiple-item-return?message={quote(message)}")

    # Retrieve all orders for GET request
    orders = OrderReturn.query.all()
    return render_template('orders_return_list.html', orders=orders)

@app.route('/orders-return-list/<order_number>', methods=['GET'])
def return_order_details(order_number):
    # Fetch the order by its order number from the local database
    order = OrderReturn.query.filter_by(order_number=order_number).first()
    
    if order:
        # Split the line items, quantities, and reasons into lists
        line_items = order.line_items.split(', ')
        quantities = order.quantity.split(', ')
        reasons = order.reason.split(', ')

        # Fetch Shopify order by the order number to get more details (line item names, images, etc.)
        shopify_order = next((order for order in get_shopify_orders() if str(order['order_number']) == order_number), None)
        
        if not shopify_order:
            return "Shopify order not found", 404

        # Get the currency code from the Shopify order
        currency_code = shopify_order.get('currency', 'USD')  # Default to USD if not found

        # Combine line items, quantities, and reasons into a list of dictionaries
        order_details = []
        for item, quantity, reason in zip(line_items, quantities, reasons):
            # Match line item in Shopify order
            shopify_line_item = next((li for li in shopify_order['line_items'] if str(li['id']) == item), None)
            if shopify_line_item:
                # Get the image URL for the product or variant
                product_id = shopify_line_item['product_id']
                variant_id = shopify_line_item['variant_id']

                # Fetch variant or product image
                image_url = get_variant_image(variant_id, product_id)

                # Get the price of the line item and convert it to float
                price = float(shopify_line_item['price'])  # Convert price to float
                quantity = int(quantity)  # Convert quantity to int

                # Calculate total price for the line item
                total_price = price * quantity  # Total price calculation

                order_details.append({
                    'line_item_name': shopify_line_item['name'],
                    'line_item': item,
                    'quantity': quantity,
                    'reason': reason,
                    'image_url': image_url,
                    'total_price': total_price,  # Include total price
                    'currency_code': currency_code,  # Include currency code
                })

        # Render the order details page with line item names, images, and total prices
        return render_template('return_order_details.html', order=order, order_details=order_details)
    else:
        return "Order not found", 404

# ------------------- Store Form Data = End --------------------------------------------#

# ------------------- Form Data Return & Refund = Start --------------------------------------------#

def refund_price(order, quantity, total_price):
    """Process a refund for the specified order."""
    refund_data = {
        "order_id": order.shopify_order_id,  # Ensure your order model has this field
        "transactions": [{
            "amount": total_price,
            "kind": "refund",
            "gateway": "your_gateway"  # Adjust according to your payment gateway
        }]
    }

    url = f"https://{SHOPIFY_API_KEY}:{ACCESS_TOKEN}@{SHOP_URL}.myshopify.com/admin/api/{API_VERSION}/orders/{order.shopify_order_id}/refunds.json"
    
    # Make the request to refund the order
    response = requests.post(url, json=refund_data)
    
    if response.status_code != 201:
        raise Exception(f"Failed to process refund: {response.text}")

def restock_product(line_items, restock_quantity):
    """Restock the specified line items in Shopify."""
    for item in line_items:
        variant_id = item['variant_id']
        
        # Prepare the inventory update data
        inventory_data = {
            "inventory_item": {
                "id": variant_id,
                "available": restock_quantity  # Set the new available quantity
            }
        }

        # Update the inventory level for the product variant
        url = f"https://{SHOPIFY_API_KEY}:{ACCESS_TOKEN}@{SHOP_URL}.myshopify.com/admin/api/{API_VERSION}/inventory_items/{variant_id}.json"
        
        response = requests.put(url, json=inventory_data)

        if response.status_code != 200:
            raise Exception(f"Failed to restock product variant {variant_id}: {response.text}")


@app.route('/approve-item/<order_number>', methods=['POST'])
def approve_item(order_number):
    line_item_id = request.form.get('line_item')
    restock_quantity = int(request.form.get('restock_quantity'))

    order = OrderReturn.query.filter_by(order_number=order_number).first()
    if not order:
        return jsonify(message="Order not found."), 404

    shopify_order = get_shopify_orders(order_number)
    shopify_line_item = next((li for li in shopify_order['line_items'] if str(li['id']) == line_item_id), None)

    if not shopify_line_item:
        return jsonify(message="Line item not found in Shopify order."), 404

    price = float(shopify_line_item['price'])
    total_price = price * restock_quantity

    try:
        # Refund the total price
        refund_price(order, restock_quantity, total_price)
        # Restock the quantities for the line item
        restock_product([shopify_line_item], restock_quantity)

        # Store the line item approval status in the database
        line_item_status = LineItemStatus(
            order_return_id=order.id,
            line_item=line_item_id,
            status='approved',
            restock_quantity=restock_quantity
        )
        db.session.add(line_item_status)
        db.session.commit()

        return jsonify(message="Line item approved and processed successfully.")
    except Exception as e:
        db.session.rollback()
        return jsonify(message=str(e)), 500

@app.route('/reject-item/<order_number>', methods=['POST'])
def reject_item(order_number):
    line_item_id = request.form.get('line_item')
    order = OrderReturn.query.filter_by(order_number=order_number).first()
    if not order:
        return jsonify(message="Order not found."), 404

    # Store the line item rejection status in the database
    line_item_status = LineItemStatus(
        order_return_id=order.id,
        line_item=line_item_id,
        status='rejected',
        restock_quantity=None,
    )

    db.session.add(line_item_status)
    db.session.commit()

    return jsonify(message=f"Line item {line_item_id} rejected successfully.")

# ------------------- Form Data Return & Refund = End --------------------------------------------#


if __name__ == '__main__':
    app.run(debug=True)

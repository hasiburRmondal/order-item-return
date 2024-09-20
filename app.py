from flask import Flask, render_template, request, jsonify, redirect
from flask_cors import CORS  # Import CORS
import requests

app = Flask(__name__)
# CORS(app)  # Allow all origins by default
CORS(app, resources={r"/*": {"origins": "*"}})  # Allow all origins


# Shopify API credentials
SHOP_URL = "shopiyplus.myshopify.com"
API_VERSION = "2024-01"  # Ensure to use the appropriate version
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

# ------------------- Return & Refund process = Start --------------------------------------------#
def get_order_id_by_number(order_number):
    """Fetch the order ID using the order number."""
    url = f"https://{SHOP_URL}/admin/api/{API_VERSION}/orders.json?name={order_number}"
    headers = {
        "X-Shopify-Access-Token": ACCESS_TOKEN,
        "Content-Type": "application/json"
    }

    response = requests.get(url, headers=headers)
    
    if response.status_code == 200:
        orders = response.json().get('orders', [])
        if orders:
            return orders[0]['id']  # Get the first matching order's ID
        else:
            return None  # No matching order found
    else:
        print(f"Error fetching order by number {order_number}: {response.json()}")
        return None

def update_order_status(order_id, new_status, reason=None):
    """Update the order's fulfillment or financial status with an optional reason."""
    update_url = f"https://{SHOP_URL}/admin/api/{API_VERSION}/orders/{order_id}.json"
    headers = {
        "X-Shopify-Access-Token": ACCESS_TOKEN,
        "Content-Type": "application/json"
    }

    # Define the update data for the order
    update_data = {
        "order": {
            "id": order_id,
            "financial_status": new_status,  # Example: "refunded", "partially_refunded"
            "note": reason  # Add the reason as a note if provided
        }
    }

    response = requests.put(update_url, headers=headers, json=update_data)

    if response.status_code == 200:
        print(f"Order {order_id} status updated to {new_status} with reason: {reason}")
        return True
    else:
        print(f"Error updating order {order_id} status: {response.json()}")
        return False

@app.route('/update_order', methods=['POST'])
def update_order():
    # Extract data from form submission
    data = request.form.to_dict(flat=False)
    order_numbers = data.get('order[]', [])
    line_item_ids = data.get('line_item[]', [])
    quantities = data.get('quantity[]', [])
    reasons = data.get('reason[]', [])

    if not (len(order_numbers) == len(line_item_ids) == len(quantities)):
        return "Mismatched order data", 400

    # Process each order based on the submitted data
    for i in range(len(order_numbers)):
        order_number = order_numbers[i]
        line_item_id = line_item_ids[i]
        quantity = quantities[i]
        reason = reasons[i] if i < len(reasons) else "No reason provided"

        # Get the actual Shopify order ID from the order number
        order_id = get_order_id_by_number(order_number)

        if not order_id:
            print(f"Order number {order_number} not found.")
            return f"Order number {order_number} not found", 404

        # Prepare refund data
        refund_data = {
            "refund": {
                "refund_line_items": [
                    {
                        "line_item_id": int(line_item_id),
                        "quantity": int(quantity)
                    }
                ],
                "note": reason  # Attach the reason to the refund note
            }
        }

        # Refund URL for Shopify API
        refund_url = f"https://{SHOP_URL}/admin/api/{API_VERSION}/orders/{order_id}/refunds.json"
        headers = {
            "X-Shopify-Access-Token": ACCESS_TOKEN,
            "Content-Type": "application/json"
        }

        # Make the API call to create the refund
        try:
            refund_response = requests.post(refund_url, headers=headers, json=refund_data)
            refund_response.raise_for_status()  # Raise an error for bad responses
            print(f"Refund processed for order {order_number} (ID: {order_id})")

            # After refund is processed, update the order status to "refunded" or "partially_refunded"
            if update_order_status(order_id, "refunded", reason):  # Pass the reason to status update
                print(f"Order {order_number} status updated to refunded with reason: {reason}.")
            else:
                print(f"Failed to update status for order {order_number}.")

        except requests.exceptions.RequestException as e:
            print(f"Error processing refund for order {order_number}: {e}")
            return f"Error processing refund for order {order_number}", 500

    # After all refunds are processed, redirect to success page
    return redirect(f"https://{SHOP_URL}/pages/multiple-item-return")

# ------------------- Return & Refund process = End --------------------------------------------#

if __name__ == '__main__':
    app.run(debug=True)

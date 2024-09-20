from flask import Flask, render_template, request, jsonify
from flask_cors import CORS  # Import CORS
import requests

app = Flask(__name__)
# CORS(app)  # Allow all origins by default
CORS(app, resources={r"/*": {"origins": "*"}})  # Allow all origins


# Shopify API credentials
SHOP_URL = "https://shopiyplus.myshopify.com"
API_VERSION = "2024-01"  # Ensure to use the appropriate version
ACCESS_TOKEN = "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"  # Shopify access token

# Helper function to fetch orders from Shopify
def get_shopify_orders(user_email=None):
    try:
        url = f"{SHOP_URL}/admin/api/{API_VERSION}/orders.json"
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
    url = f"{SHOP_URL}/admin/api/{API_VERSION}/orders/{order_id}.json"
    headers = {
        "X-Shopify-Access-Token": ACCESS_TOKEN
    }
    response = requests.get(url, headers=headers)
    if response.status_code == 200:
        return response.json().get('order', {}).get('line_items', [])
    else:
        return []

# Helper function to update the order's line item quantity
def update_order_quantity(order_id, line_item_id, quantity):
    try:
        url = f'{SHOP_URL}/admin/api/{API_VERSION}/orders/{order_id}.json'
        headers = {'X-Shopify-Access-Token': ACCESS_TOKEN, 'Content-Type': 'application/json'}
        payload = {
            'order': {
                'id': order_id,
                'line_items': [
                    {
                        'id': line_item_id,
                        'quantity': int(quantity)  # Ensure quantity is an integer
                    }
                ]
            }
        }
        response = requests.put(url, json=payload, headers=headers)
        response.raise_for_status()
        return True, response.json()
    except requests.RequestException as e:
        return False, str(e)

def add_custom_tag_to_order(order_id, tag):
    try:
        url = f'{SHOP_URL}/admin/api/{API_VERSION}/orders/{order_id}.json'
        headers = {'X-Shopify-Access-Token': ACCESS_TOKEN, 'Content-Type': 'application/json'}
        payload = {
            'order': {
                'id': order_id,
                'tags': tag
            }
        }
        response = requests.put(url, json=payload, headers=headers)
        response.raise_for_status()
        return True, response.json()
    except requests.RequestException as e:
        return False, str(e)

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

# Endpoint to update an order's line item quantity and status
@app.route('/update_order', methods=['POST'])
def update_order():
    try:
        data = request.get_json()
        if not data:
            return jsonify({'message': 'No data provided'}), 400
        
        order_ids = data.get('order[]', [])
        line_item_ids = data.get('line_item[]', [])
        quantities = data.get('quantity[]', [])
        reasons = data.get('reason[]', [])

        if len(order_ids) != len(line_item_ids) or len(line_item_ids) != len(quantities) or len(quantities) != len(reasons):
            return jsonify({'message': 'Mismatch in the number of orders, line items, quantities, and reasons'}), 400

        responses = []
        for i in range(len(order_ids)):
            order_id = order_ids[i]
            line_item_id = line_item_ids[i]
            quantity = int(quantities[i])
            reason = reasons[i]

            if order_id and line_item_id and quantity is not None:
                success, update_response = update_order_quantity(order_id, line_item_id, quantity)
                if success:
                    success_status, status_response = add_custom_tag_to_order(order_id, "Line item return")
                    if success_status:
                        responses.append({
                            'order_id': order_id,
                            'line_item_id': line_item_id,
                            'quantity': quantity,
                            'reason': reason,
                            'message': 'Order and line item updated successfully',
                            'order': update_response,
                            'status_update': status_response
                        })
                    else:
                        responses.append({
                            'order_id': order_id,
                            'line_item_id': line_item_id,
                            'quantity': quantity,
                            'reason': reason,
                            'message': 'Failed to update order status',
                            'error': status_response
                        })
                else:
                    responses.append({
                        'order_id': order_id,
                        'line_item_id': line_item_id,
                        'quantity': quantity,
                        'reason': reason,
                        'message': 'Failed to update line item quantity',
                        'error': update_response
                    })
            else:
                responses.append({
                    'order_id': order_id,
                    'line_item_id': line_item_id,
                    'quantity': quantity,
                    'reason': reason,
                    'message': 'Invalid request data'
                })

        return jsonify(responses)

    except Exception as e:
        return jsonify({'message': 'An error occurred', 'error': str(e)}), 500


if __name__ == '__main__':
    app.run(debug=True)

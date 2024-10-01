from flask import Blueprint, request, jsonify, redirect, url_for, render_template, abort
from models import ReturnRequest, db
from flask_login import login_required
from flask_mail import Message
from mail_extensions import mail
import shopify
from config import Config
from datetime import datetime
from sqlalchemy import or_
from setup_shopify_session import shopify_api_session
import requests
import json



refund_process_bp = Blueprint('refund_process', __name__)




@refund_process_bp.route('/order-refund-process', methods=['POST'])
# @login_required
def order_refund_process():
    try:



        tracking_number = request.form.get('tracking_number')
        line_item_id = request.form.get('line_item_id')
        order_id = request.form.get('order_id')
        quantity = int(request.form.get('quantity'))
        price = float(request.form.get('price'))
        comments = request.form.get('comments')

        url = "https://{Config.SHOP_NAME}/admin/api/{Confi.API_VERSION}/orders/{order_id}/refunds.json"
        headers = {
            'Content-Type': 'application/json',
            'Accept': 'application/json',
            'X-Shopify-Access-Token': '{Confi.ACCESS_TOKEN}'  # Your access token
        }


        if not tracking_number or not line_item_id or not order_id or not quantity or not price:
            return jsonify({'error': 'Missing required fields'}), 400

        return_requests = ReturnRequest.query.filter_by(tracking_number=tracking_number).all()

        if not return_requests:
            return jsonify({'error': 'No return requests found for the given tracking number'}), 404

        order = shopify.Order.find(order_id)
        if not order:
            return jsonify({'error': 'Order not found'}), 404

        # Find the line item in the order
        line_item = next((item for item in order.line_items if item.id == int(line_item_id)), None)

        if not line_item:
            return jsonify({'error': 'Line item not found in the order'}), 404

        total_refund_amount = price * quantity  # Calculate total refund amount based on quantity
        gateway = 'bogus'

        # Create the refund object without nesting inside another dictionary
        refund_data = {
            "note": f"Customer requested a refund. Comments: {comments}",
            "refund_line_items": [
                {
                    "line_item_id": line_item_id,
                    "quantity": quantity,
                    "restock_type": "return"
                }
            ],
            "transactions": [
                {
                    "kind": "refund",
                    "gateway": gateway,
                    "amount": str(total_refund_amount)  # Ensure amount is a string
                }
            ]
        }

        # Call the create method
        refund = shopify.Refund.create(refund_data)  # Pass refund_data directly

        if refund.errors:
            return jsonify({'error': refund.errors.full_messages()}), 400
        
        response = requests.post(url, headers=headers, data=json.dumps(refund))
        print(response.json())

        return jsonify({'message': 'Refund created successfully', 'refund_id': refund.id}), 200

    except Exception as e:
        return jsonify({'error': str(e)}), 500

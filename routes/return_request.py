from flask import Blueprint, request, redirect, url_for, render_template, abort
from models import ReturnRequest, db
from flask_login import login_required
from flask_mail import Message
from mail_extensions import mail
from urllib.parse import quote
from config import Config
import shopify
from datetime import datetime
from sqlalchemy import or_
from decimal import Decimal
import re
from setup_shopify_session import shopify_api_session
from shopify_image_service import get_line_item_images
from cache_config import cache



return_request_bp = Blueprint('return_request', __name__)


# get form data from shopify form
@return_request_bp.route('/return-request', methods=['POST'])
def return_request():
    customer_email = request.form.get('customer_email')
    line_item_names = request.form.getlist('line_item_name[]')
    line_item_ids = request.form.getlist('line_item_id[]')
    order_ids = request.form.getlist('order_id[]')
    line_item_prices = request.form.getlist('line_item_price[]')
    quantities = request.form.getlist('quantity[]')
    reasons = request.form.getlist('reason[]')
    tracking_number = request.form.get('tracking_number')
    shipping_carrier = request.form.get('shipping_carrier')

    # Get shop details
    shop = shopify.Shop.current()
    shop_currency = shop.currency

    return_requests = []  # Collect all return requests for email

    # Loop through each line item and save it to the database
    for line_item_name, line_item_id, order_id, line_item_price, quantity, reason in zip(
        line_item_names, line_item_ids, order_ids, line_item_prices, quantities, reasons
    ):
        try:
            # Extract numeric part of line item price
            price_match = re.search(r'(\d+(\.\d{1,2})?)', line_item_price)
            if price_match:
                numeric_price = Decimal(price_match.group(1))  # Convert to Decimal
            else:
                numeric_price = Decimal('0.00')  # Default to 0.00 if the price cannot be parsed

            # Create a new ReturnRequest instance
            return_request = ReturnRequest(
                customer_email=customer_email,
                line_item_name=line_item_name,
                line_item_id=line_item_id,
                order_id=order_id,
                line_item_price=numeric_price,  # Store as Decimal
                quantity=int(quantity),  # Convert quantity to int
                reason=reason,
                tracking_number=tracking_number,
                shipping_carrier=shipping_carrier
            )
            db.session.add(return_request)  # Add to session
            return_requests.append(return_request)  # Add to list for email

        except Exception as e:
            print(f"Error processing line item: {line_item_name}. Error: {e}")

    # Commit the transaction
    try:
        db.session.commit()  # Commit all items to the database
    except Exception as e:
        db.session.rollback()  # Rollback if there is an error
        print(f"Error saving return requests to database: {e}")
        message = 'An error occurred while submitting your return request. Please try again later.'
        return redirect(f"https://{Config.SHOP_NAME}/pages/return-form-page/?message={quote(message)}")

    # Render the invoice template
    rendered_html = render_template(
        'email/return_request_invoice.html',
        return_requests=return_requests,
        shop_currency = shop_currency,
        tracking_number=tracking_number,
        shipping_carrier=shipping_carrier
    )

    # Send email to customer
    msg = Message('Return Request Submitted', recipients=[customer_email])
    msg.html = rendered_html
    mail.send(msg)

    # Send email to admin
    admin_email = Config.MAIL_DEFAULT_SENDER
    msg_admin = Message('New Return Request Submitted', recipients=[admin_email])
    msg_admin.html = rendered_html
    mail.send(msg_admin)

    # Redirect with success message
    message = 'Return request successfully submitted!'
    return redirect(f"https://{Config.SHOP_NAME}/pages/return-form-page/?message={quote(message)}")



# Admin view return requests
@return_request_bp.route('/view-return-requests', methods=['GET'])
# @login_required
def view_return_requests():
    # Get all return requests, ordered by created_at descending
    all_return_requests = ReturnRequest.query.order_by(ReturnRequest.created_at.desc()).all()

    # Create a dictionary to hold unique return requests by tracking number
    unique_return_requests = {}
    for return_request in all_return_requests:
        if return_request.tracking_number not in unique_return_requests:
            unique_return_requests[return_request.tracking_number] = return_request

    # Convert the dictionary values back to a list
    unique_return_requests_list = list(unique_return_requests.values())

    # Get shop details
    shop = shopify.Shop.current()
    shop_currency = shop.currency

    # Check if there are no results found
    no_results = len(unique_return_requests_list) == 0

    # Render the template with return requests and product details
    return render_template(
        'view-return-requests.html', 
        return_requests=unique_return_requests_list, 
        shop_currency=shop_currency, 
        no_results=no_results
    )

# New route for viewing details by tracking ID
@return_request_bp.route('/view-return-requests/<tracking_id>', methods=['GET'])
# @login_required
def view_return_request_details(tracking_id):
    # Fetch all return requests by tracking ID
    return_requests = ReturnRequest.query.filter_by(tracking_number=tracking_id).all()

    # Get shop details
    shop = shopify.Shop.current()
    shop_currency = shop.currency

    if not return_requests:
        # If no return request is found, return a 404 error
        abort(404)

    # Prepare a dictionary to hold order images for each return request
    order_images = {}

    # Fetch line item images for each return request
    for request in return_requests:
        images_result = get_line_item_images(request.order_id)  # Use the order ID from the request
        if 'error' not in images_result:
            order_images[request.order_id] = images_result['images']  # Store images by order ID
        else:
            order_images[request.order_id] = []  # No images found or error occurred



    # Render the template with return request details
    return render_template('view-return-request-details.html',
                            return_requests=return_requests,
                            shop_currency=shop_currency,
                            order_images=order_images
                           )

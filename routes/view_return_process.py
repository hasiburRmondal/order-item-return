from flask import Blueprint, request, redirect, url_for, render_template, abort
from models import ReturnRequest, db
from flask_login import login_required
from flask_mail import Message
from mail_extensions import mail
import shopify
from datetime import datetime
from sqlalchemy import or_
from shopify_image_service import get_line_item_images
from cache_config import cache



return_process_bp = Blueprint('return_process', __name__)


@return_process_bp.route('/view-return-process', methods=['GET'])
# @login_required
def view_return_process():
    # Base query for ReturnRequest
    query = ReturnRequest.query.order_by(ReturnRequest.created_at.desc())

    # Get all return requests without pagination or filtering
    all_return_requests = query.all()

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
        'view-return-process.html', 
        return_requests=unique_return_requests_list,  # Pass all unique return requests
        shop_currency=shop_currency, 
        no_results=no_results  # Pass no_results to the template
    )


# New route for viewing details by tracking ID
@return_process_bp.route('/view-return-processs/<tracking_id>', methods=['GET'])
# @login_required
def view_return_process_details(tracking_id):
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
    return render_template('view-return-process-details.html',
                            return_requests=return_requests,
                            shop_currency=shop_currency,
                            order_images=order_images
                           )

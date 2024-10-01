from flask import Blueprint, request, redirect, url_for, flash
from models import ReturnRequest, db
from flask_login import login_required
from flask_mail import Message
from mail_extensions import mail  # Ensure this is correctly set up to use Flask-Mail
from config import Config

return_status_bp = Blueprint('return_status', __name__)

#================= Approve Request - Start ======================
@return_status_bp.route('/approve_return_request', methods=['POST'])
@login_required  # Optional: Add this if you want to restrict this to logged-in users
def approve_return_request():
    line_item_id = request.form.get('line_item_id')
    tracking_number = request.form.get('tracking_number')
    comments = request.form.get('comments')
    print("tracking_number", tracking_number)

    # Logic to match line item ID with ticket number
    # Assume you have a function get_return_request_by_ticket that retrieves the line item by ticket number
    return_request = ReturnRequest.query.filter_by(tracking_number=tracking_number).first()

    if return_request and return_request.line_item_id == line_item_id:
        # Update the status and add comments
        return_request.status = 'Approved'
        return_request.comments = comments
        db.session.commit()  # Commit the changes to the database
        # Send email notification (add your email logic here)
        # Create email content in HTML format
        html_content = f"""
        <p>Dear Customer,</p>
        <p>Your return request has been <strong>approved</strong>. Below are the details of your return request:</p>
        <table border="1" cellpadding="5" cellspacing="0">
            <thead>
                <tr>
                    <th>Line Item Name</th>
                    <th>Line Item ID</th>
                    <th>Order ID</th>
                    <th>Quantity</th>
                    <th>Price</th>
                    <th>Reason</th>
                    <th>Status</th>
                </tr>
            </thead>
            <tbody>
                <tr>
                    <td>{return_request.line_item_name}</td>
                    <td>{return_request.line_item_id}</td>
                    <td>{return_request.order_id}</td>
                    <td>{return_request.quantity}</td>
                    <td>{return_request.line_item_price}</td>
                    <td>{return_request.reason}</td>
                    <td>{return_request.status}</td>
                </tr>
            </tbody>
        </table>
        <p>Comments: {comments}</p>
        <p>Thank you for your patience.</p>
        <p>Best regards,<br>Your Company</p>
        """

        # Send email notification to the customer
        msg = Message("Return Request Approved",
            sender= Config.MAIL_DEFAULT_SENDER,
            recipients=[return_request.customer_email]
        )
        msg.html = html_content
        mail.send(msg)

        flash('Return request approved successfully.', 'success')
    else:
        flash('No matching return request found for the provided ticket number.', 'danger')


    return redirect(url_for('return_request.view_return_request_details', tracking_id=tracking_number))
#================= Approve Request - End ======================

#================= Reject Request - Start ======================
@return_status_bp.route('/reject_return_request', methods=['POST'])
@login_required  # Optional: Add this if you want to restrict this to logged-in users
def reject_return_request():
    line_item_id = request.form.get('line_item_id')
    tracking_number = request.form.get('tracking_number')
    comments = request.form.get('comments')

    # Logic to match line item ID with ticket number
    return_request = ReturnRequest.query.filter_by(tracking_number=tracking_number).first()

    if return_request and return_request.line_item_id == line_item_id:
        # Update the status and add comments
        return_request.status = 'Rejected'
        return_request.comments = comments
        db.session.commit()  # Commit the changes to the database
        # Send email notification (add your email logic here)
         # Create email content in HTML format
        html_content = f"""
        <p>Dear Customer,</p>
        <p>Your return request has been <strong>rejected</strong>. Below are the details of your return request:</p>
        <table border="1" cellpadding="5" cellspacing="0">
            <thead>
                <tr>
                    <th>Line Item Name</th>
                    <th>Line Item ID</th>
                    <th>Order ID</th>
                    <th>Quantity</th>
                    <th>Price</th>
                    <th>Reason</th>
                    <th>Status</th>
                </tr>
            </thead>
            <tbody>
                <tr>
                    <td>{return_request.line_item_name}</td>
                    <td>{return_request.line_item_id}</td>
                    <td>{return_request.order_id}</td>
                    <td>{return_request.quantity}</td>
                    <td>{return_request.line_item_price}</td>
                    <td>{return_request.reason}</td>
                    <td>{return_request.status}</td>
                </tr>
            </tbody>
        </table>
        <p>Comments: {comments}</p>
        <p>If you have any questions, please contact us.</p>
        <p>Best regards,<br>Your Company</p>
        """

        # Send email notification to the customer
        msg = Message("Return Request Rejected",
            sender= Config.MAIL_DEFAULT_SENDER,
            recipients=[return_request.customer_email]
        )
        msg.html = html_content
        mail.send(msg)

        flash('Return request rejected successfully.', 'success')
    else:
        flash('No matching return request found for the provided ticket number.', 'danger')

    return redirect(url_for('return_request.view_return_request_details', tracking_id=tracking_number))
#================= Reject Request - End ======================

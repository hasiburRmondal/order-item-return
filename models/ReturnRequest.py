from . import db
from datetime import datetime
import uuid

class ReturnRequest(db.Model):
    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()), unique=True, nullable=False)
    customer_email = db.Column(db.String(120), nullable=False)
    line_item_name = db.Column(db.String(255), nullable=False)
    line_item_id = db.Column(db.String(50), nullable=False)  # Field for line item ID
    order_id = db.Column(db.String(50), nullable=False)  # Field for order ID
    line_item_price = db.Column(db.Numeric(10, 2), nullable=False)  # New field for line item price
    quantity = db.Column(db.Integer, nullable=False)
    reason = db.Column(db.String(50), nullable=False)
    comments = db.Column(db.Text)  # New column for comments
    tracking_number = db.Column(db.String(100))
    shipping_carrier = db.Column(db.String(100))
    status = db.Column(db.String(20), default='Pending')  # Field for return request status
    created_at = db.Column(db.DateTime, default=datetime.now)

    def __repr__(self):
        return f'<ReturnRequest {self.id}>'

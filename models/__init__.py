import uuid
from datetime import datetime
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

class OrderReturn(db.Model):
    __tablename__ = 'order_return'  # Explicitly define the table name
    
    # Define the columns
    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    customer_email = db.Column(db.String(255), nullable=False)
    order_number = db.Column(db.String(100), nullable=False)
    shopify_order_id = db.Column(db.String(255), nullable=True)  # Specify length
    line_items = db.Column(db.Text, nullable=False)
    quantity = db.Column(db.Text, nullable=False)
    reason = db.Column(db.String(255), nullable=False)
    submitted_request = db.Column(db.DateTime, default=datetime.now)

    # Define relationship to LineItemStatus
    line_item_status = db.relationship('LineItemStatus', backref='order_return', lazy=True, cascade="all, delete")

    def __repr__(self):
        return f'<OrderReturn {self.order_number}>'


class LineItemStatus(db.Model):
    __tablename__ = 'line_item_status'  # Explicitly define the table name

    # Define the columns
    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    order_return_id = db.Column(db.String(36), db.ForeignKey('order_return.id'), nullable=False)  # Correct ForeignKey
    line_item = db.Column(db.String(255), nullable=False)  # Specify length
    status = db.Column(db.String(50), nullable=False)  # Specify length
    restock_quantity = db.Column(db.Integer, nullable=True)
    updated_at = db.Column(db.DateTime, default=datetime.now)

    def __repr__(self):
        return f'<LineItemStatus {self.line_item}>'

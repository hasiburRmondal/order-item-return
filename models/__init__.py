import uuid
from datetime import datetime
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

class OrderReturn(db.Model):
    __tablename__ = 'order_returns'  # Explicitly define the table name
    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    customer_email = db.Column(db.String(255), nullable=False)
    order_number = db.Column(db.String(100), nullable=False)
    shopify_order_id = db.Column(db.String(255), nullable=False)  # Specify length here
    line_items = db.Column(db.Text, nullable=False)
    quantity = db.Column(db.Text, nullable=False)
    reason = db.Column(db.String(255), nullable=False)
    submitted_request = db.Column(db.DateTime, default=datetime.now)

    def __repr__(self):
        return f'<OrderReturn {self.order_number}>'

class LineItemStatus(db.Model):
    __tablename__ = 'line_item_status'  # Explicitly define the table name
    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    order_return_id = db.Column(db.String(36), db.ForeignKey('order_returns.id'), nullable=False)  # Match the correct table name
    line_item = db.Column(db.String(255), nullable=False)  # Specify length here
    status = db.Column(db.String(50), nullable=False)  # Specify length here
    restock_quantity = db.Column(db.Integer, nullable=True)
    updated_at = db.Column(db.DateTime, default=datetime.now)

    order_return = db.relationship('OrderReturn', backref='line_items')


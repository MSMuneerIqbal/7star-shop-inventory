from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime
from database.db import Base


class Product(Base):
    """Battery product in inventory"""
    __tablename__ = "products"

    id = Column(Integer, primary_key=True)
    model = Column(String, nullable=False)  # Battery model name
    brand = Column(String)  # Brand name
    type = Column(String, default="New")  # New/Branded
    placement = Column(String, default="INT")  # INT/EXT
    location = Column(String)  # Physical location in shop (e.g., "Shelf A", "Counter 1")
    price = Column(Float, default=0)  # Selling price
    date_added = Column(DateTime, default=datetime.now)

    stocks = relationship("Stock", back_populates="product", cascade="all, delete-orphan")


class Stock(Base):
    """Stock quantity for each product"""
    __tablename__ = "stock"

    id = Column(Integer, primary_key=True)
    product_id = Column(Integer, ForeignKey('products.id'), nullable=False)
    quantity = Column(Integer, default=0)
    low_stock_threshold = Column(Integer, default=5)
    last_updated = Column(DateTime, default=datetime.now, onupdate=datetime.now)

    product = relationship("Product", back_populates="stocks")


class Bill(Base):
    """Sales bill/invoice for customer"""
    __tablename__ = "bills"
    
    id = Column(Integer, primary_key=True)
    bill_number = Column(String, unique=True, nullable=False)
    customer_name = Column(String, default="Walk-in Customer")
    customer_phone = Column(String)
    user_name = Column(String, default="Admin")  # User who created the bill
    total_amount = Column(Float, default=0)
    discount = Column(Float, default=0)
    net_amount = Column(Float, default=0)
    payment_method = Column(String, default="Cash")  # Cash/Card/Online
    created_date = Column(DateTime, default=datetime.now)
    
    items = relationship("BillItem", back_populates="bill", cascade="all, delete-orphan")


class BillItem(Base):
    """Individual item in a bill"""
    __tablename__ = "bill_items"

    id = Column(Integer, primary_key=True)
    bill_id = Column(Integer, ForeignKey('bills.id'), nullable=False)
    product_id = Column(Integer, ForeignKey('products.id'), nullable=True)  # Nullable for custom items
    model = Column(String)
    brand = Column(String)
    placement = Column(String)  # INT/EXT
    quantity = Column(Integer)
    price = Column(Float)  # Price at time of sale
    total = Column(Float)
    is_custom = Column(Integer, default=0)  # 1 for custom items, 0 for battery products
    description = Column(String)  # Description for custom items

    bill = relationship("Bill", back_populates="items")
    product = relationship("Product")


class BillBack(Base):
    """Returned/refunded products"""
    __tablename__ = "bill_backs"

    id = Column(Integer, primary_key=True)
    model = Column(String, nullable=False)
    brand = Column(String)
    type = Column(String, default="New")  # New/Branded
    placement = Column(String, default="INT")  # INT/EXT
    quantity = Column(Integer, default=1)
    price = Column(Float, default=0)
    total = Column(Float, default=0)
    description = Column(String)  # Reason for return
    return_date = Column(DateTime, default=datetime.now)
    customer_name = Column(String)
    customer_phone = Column(String)
    original_bill_number = Column(String)  # Reference to original bill if any


# ============== KHATA SYSTEM MODELS ==============

class PermanentCustomer(Base):
    """Permanent customer for Khata (credit account) system"""
    __tablename__ = "permanent_customers"
    
    id = Column(Integer, primary_key=True)
    name = Column(String(100), nullable=False)
    phone = Column(String(20), nullable=False, unique=True)
    address = Column(String(200))
    created_date = Column(DateTime, default=datetime.now)
    
    # Relationships
    khata_bills = relationship("KhataBill", back_populates="customer", cascade="all, delete-orphan")
    payments = relationship("KhataPayment", back_populates="customer", cascade="all, delete-orphan")


class KhataBill(Base):
    """Bills for permanent customers (separate from regular bills)"""
    __tablename__ = "khata_bills"
    
    id = Column(Integer, primary_key=True)
    bill_number = Column(String(50), unique=True, nullable=False)
    customer_id = Column(Integer, ForeignKey('permanent_customers.id'), nullable=False)
    total_amount = Column(Float, default=0)
    discount = Column(Float, default=0)
    net_amount = Column(Float, default=0)
    paid_amount = Column(Float, default=0)  # Amount paid towards this invoice
    status = Column(String(20), default="Due")  # Due / Partial / Paid
    created_date = Column(DateTime, default=datetime.now)
    
    customer = relationship("PermanentCustomer", back_populates="khata_bills")
    items = relationship("KhataBillItem", back_populates="khata_bill", cascade="all, delete-orphan")
    payments = relationship("KhataPayment", back_populates="invoice", cascade="all, delete-orphan")


class KhataBillItem(Base):
    """Individual items in a khata bill"""
    __tablename__ = "khata_bill_items"
    
    id = Column(Integer, primary_key=True)
    khata_bill_id = Column(Integer, ForeignKey('khata_bills.id'), nullable=False)
    product_id = Column(Integer, ForeignKey('products.id'), nullable=True)
    model = Column(String(100))
    brand = Column(String(50))
    placement = Column(String(20))
    quantity = Column(Integer)
    price = Column(Float)
    total = Column(Float)
    is_custom = Column(Integer, default=0)
    description = Column(String(200))
    created_date = Column(DateTime, default=datetime.now)  # Date item was added
    
    khata_bill = relationship("KhataBill", back_populates="items")
    product = relationship("Product")


class KhataPayment(Base):
    """Payment records for permanent customers"""
    __tablename__ = "khata_payments"
    
    id = Column(Integer, primary_key=True)
    customer_id = Column(Integer, ForeignKey('permanent_customers.id'), nullable=False)
    invoice_id = Column(Integer, ForeignKey('khata_bills.id'), nullable=True)  # Linked invoice (null for advance)
    amount = Column(Float, nullable=False)
    description = Column(String(200))  # e.g., "Weekly payment", "Partial payment"
    payment_date = Column(DateTime, default=datetime.now)
    
    customer = relationship("PermanentCustomer", back_populates="payments")
    invoice = relationship("KhataBill", back_populates="payments")


# ============== EXPENSE SYSTEM ==============

class Expense(Base):
    """Daily shop expenses"""
    __tablename__ = "expenses"

    id = Column(Integer, primary_key=True)
    date = Column(DateTime, nullable=False)
    description = Column(String(300), nullable=False)
    amount = Column(Float, nullable=False, default=0)
    created_date = Column(DateTime, default=datetime.now)


# ============== PRODUCT HISTORY ==============

class ProductHistory(Base):
    """History log for product add/update actions"""
    __tablename__ = "product_history"

    id = Column(Integer, primary_key=True)
    product_id = Column(Integer, ForeignKey('products.id'), nullable=False)
    action = Column(String(50), nullable=False)  # "Added", "Updated"
    details = Column(String(500))  # Human-readable summary of change
    timestamp = Column(DateTime, default=datetime.now)

    product = relationship("Product")


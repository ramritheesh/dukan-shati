from datetime import datetime
from sqlalchemy import (
    Column,
    Integer,
    String,
    Text,
    DateTime,
    ForeignKey,
    CheckConstraint,
    Index,
)
from sqlalchemy.orm import relationship
from app.database import Base


class Customer(Base):
    """
    Kirana shop customer with tracked credit balance.
    All balances are tracked in integer paise to avoid float errors.
    Positive balance = customer owes money to the shop (Udhar).
    Negative balance = advance paid by customer.
    Zero balance = account settled.
    """
    __tablename__ = "customers"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False, index=True)
    normalized_name = Column(String(100), nullable=False, index=True, unique=True)
    phone = Column(String(20), nullable=True)
    
    # Cached balance in integer paise, updated atomically on transactions & payments
    cached_balance_paise = Column(Integer, nullable=False, default=0)
    
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    transactions = relationship("Transaction", back_populates="customer", cascade="all, delete-orphan")
    payment_records = relationship("PaymentRecord", back_populates="customer", cascade="all, delete-orphan")


class Transaction(Base):
    """
    Shop transaction record:
    - CREDIT: Udhar / Credit given to customer (increases customer debt)
    - PAYMENT: General repayment recorded as transaction
    - CASH_SALE: Immediate cash sale (completely separate from customer credit; 0 debt)
    """
    __tablename__ = "transactions"

    id = Column(Integer, primary_key=True, index=True)
    customer_id = Column(Integer, ForeignKey("customers.id"), nullable=True, index=True)
    customer_name_raw = Column(String(100), nullable=False)
    
    # Transaction type: 'CREDIT', 'PAYMENT', 'CASH_SALE'
    type = Column(String(20), nullable=False)
    
    # Financial amount in integer paise (e.g., 50000 = ₹500.00). Must be strictly positive.
    amount_paise = Column(Integer, nullable=False)
    
    items = Column(String(255), nullable=True)
    original_transcript = Column(Text, nullable=True)
    language = Column(String(10), default="te")
    
    # Status: 'CONFIRMED', 'PENDING_CONFIRMATION', 'CANCELLED'
    status = Column(String(20), default="CONFIRMED", nullable=False)
    notes = Column(Text, nullable=True)
    
    # Idempotency token to prevent duplicate submissions
    idempotency_key = Column(String(64), nullable=True, unique=True, index=True)

    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    customer = relationship("Customer", back_populates="transactions")
    payment_records = relationship("PaymentRecord", back_populates="transaction")

    __table_args__ = (
        CheckConstraint("amount_paise > 0", name="check_positive_amount"),
    )


class PaymentRecord(Base):
    """
    Records confirmed partial or full repayments against customer debt or specific credit transaction.
    """
    __tablename__ = "payment_records"

    id = Column(Integer, primary_key=True, index=True)
    customer_id = Column(Integer, ForeignKey("customers.id"), nullable=False, index=True)
    transaction_id = Column(Integer, ForeignKey("transactions.id"), nullable=True, index=True)
    
    # Payment amount in integer paise
    amount_paise = Column(Integer, nullable=False)
    payment_method = Column(String(20), default="CASH")  # CASH, UPI, OTHER
    notes = Column(Text, nullable=True)
    
    # Idempotency token to prevent duplicate submissions
    idempotency_key = Column(String(64), nullable=True, unique=True, index=True)

    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    customer = relationship("Customer", back_populates="payment_records")
    transaction = relationship("Transaction", back_populates="payment_records")

    __table_args__ = (
        CheckConstraint("amount_paise > 0", name="check_positive_payment"),
    )

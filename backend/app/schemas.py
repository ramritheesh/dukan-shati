from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field, field_validator


class HealthResponse(BaseModel):
    status: str = Field(..., example="ok")
    database: str = Field(..., example="connected")
    app_name: str = Field(..., example="Dukan Shati")
    version: str = Field(..., example="1.0.0")
    timestamp: str


class ParseRequest(BaseModel):
    transcript: str = Field(..., min_length=1, max_length=500)
    language: str = Field("te", example="te-IN")


class ParseResponse(BaseModel):
    status: str = Field(..., example="SUCCESS")  # SUCCESS, NEEDS_CLARIFICATION, INVALID
    intent: Optional[str] = None  # CREDIT, PAYMENT, CASH_SALE
    customer_name: Optional[str] = None
    amount_paise: Optional[int] = None
    amount_inr: Optional[str] = None
    items: Optional[str] = None
    original_transcript: str
    detected_language: str
    confirmation_message_te: Optional[str] = None
    confirmation_message_en: Optional[str] = None
    clarification_prompt_te: Optional[str] = None
    clarification_prompt_en: Optional[str] = None


class CustomerBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    phone: Optional[str] = Field(None, max_length=20)


class CustomerCreate(CustomerBase):
    pass


class CustomerResponse(CustomerBase):
    id: int
    cached_balance_paise: int
    balance_inr: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class TransactionBase(BaseModel):
    customer_name_raw: str
    type: str  # CREDIT, PAYMENT, CASH_SALE
    amount_paise: int
    items: Optional[str] = None
    original_transcript: Optional[str] = None
    language: str = "te"
    notes: Optional[str] = None

    @field_validator("amount_paise")
    @classmethod
    def validate_positive_paise(cls, v: int) -> int:
        if v <= 0:
            raise ValueError("Amount in paise must be strictly positive (> 0)")
        return v

    @field_validator("type")
    @classmethod
    def validate_type(cls, v: str) -> str:
        allowed = {"CREDIT", "PAYMENT", "CASH_SALE"}
        if v.upper() not in allowed:
            raise ValueError(f"Transaction type must be one of {allowed}")
        return v.upper()


class TransactionCreate(TransactionBase):
    customer_id: Optional[int] = None


class TransactionResponse(TransactionBase):
    id: int
    customer_id: Optional[int]
    status: str
    amount_inr: str
    created_at: datetime

    class Config:
        from_attributes = True


class PaymentRecordCreate(BaseModel):
    customer_id: int
    transaction_id: Optional[int] = None
    amount_paise: int
    payment_method: str = "CASH"
    notes: Optional[str] = None
    idempotency_key: Optional[str] = None

    @field_validator("amount_paise")
    @classmethod
    def validate_positive_paise(cls, v: int) -> int:
        if v <= 0:
            raise ValueError("Payment amount in paise must be strictly positive (> 0)")
        return v


class PaymentRecordResponse(BaseModel):
    id: int
    customer_id: int
    transaction_id: Optional[int]
    amount_paise: int
    amount_inr: str
    payment_method: str
    notes: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True


# --- Gate 3 Confirmation & Ledger Schemas ---

class TransactionConfirmRequest(BaseModel):
    customer_name: str = Field(..., min_length=1, max_length=100)
    type: str  # CREDIT, PAYMENT, CASH_SALE
    amount_paise: int = Field(..., gt=0, description="Gross transaction amount in integer paise")
    paid_now_paise: int = Field(0, ge=0, description="Immediate payment paid upfront in integer paise")
    items: Optional[str] = None
    original_transcript: Optional[str] = None
    language: str = "te"
    notes: Optional[str] = None
    idempotency_key: Optional[str] = None

    @field_validator("type")
    @classmethod
    def validate_confirm_type(cls, v: str) -> str:
        allowed = {"CREDIT", "PAYMENT", "CASH_SALE"}
        if v.upper() not in allowed:
            raise ValueError(f"Type must be one of {allowed}")
        return v.upper()


class TransactionConfirmResponse(BaseModel):
    transaction: TransactionResponse
    payment_record: Optional[PaymentRecordResponse] = None
    customer: Optional[CustomerResponse] = None
    updated_balance_paise: Optional[int] = None
    updated_balance_inr: Optional[str] = None
    message: str


class CustomerLedgerResponse(BaseModel):
    customer: CustomerResponse
    total_credit_paise: int
    total_credit_inr: str
    total_payments_paise: int
    total_payments_inr: str
    outstanding_balance_paise: int
    outstanding_balance_inr: str
    transactions: List[TransactionResponse]
    payments: List[PaymentRecordResponse]


class CustomerBalanceResponse(BaseModel):
    customer_id: int
    customer_name: str
    outstanding_balance_paise: int
    outstanding_balance_inr: str
    status_label_te: str
    status_label_en: str


class SummaryStatsResponse(BaseModel):
    total_credit_paise: int
    total_credit_inr: str
    total_payments_paise: int
    total_payments_inr: str
    total_cash_sales_paise: int
    total_cash_sales_inr: str
    active_customers_count: int
    total_transactions_count: int


class VoiceQueryRequest(BaseModel):
    query: str = Field(..., min_length=1)
    language: str = "te"


class VoiceQueryResponse(BaseModel):
    customer_name: Optional[str] = None
    customer_found: bool
    outstanding_balance_paise: int
    outstanding_balance_inr: str
    total_credit_inr: str
    total_payments_inr: str
    spoken_response_te: str
    spoken_response_en: str

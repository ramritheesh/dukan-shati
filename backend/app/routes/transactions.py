from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import Transaction, Customer, PaymentRecord
from app.schemas import (
    TransactionConfirmRequest,
    TransactionConfirmResponse,
    TransactionResponse,
    PaymentRecordResponse,
    CustomerResponse,
    SummaryStatsResponse,
)
from app.ledger import (
    record_confirmed_transaction,
    format_inr,
    get_summary_stats,
)

router = APIRouter(prefix="/api", tags=["Transactions & Ledger"])


@router.post("/transactions/confirm", response_model=TransactionConfirmResponse)
def confirm_transaction(
    req: TransactionConfirmRequest,
    db: Session = Depends(get_db)
):
    """
    Step 3/4 Core Flow:
    Explicitly confirms and saves a reviewed transaction to SQLite.
    Atomically updates customer debt and records any immediate partial payments.
    """
    try:
        tx, payment_record, customer, updated_balance = record_confirmed_transaction(db, req)
    except ValueError as val_err:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(val_err)
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to record transaction: {str(exc)}"
        )

    tx_resp = TransactionResponse(
        id=tx.id,
        customer_id=tx.customer_id,
        customer_name_raw=tx.customer_name_raw,
        type=tx.type,
        amount_paise=tx.amount_paise,
        items=tx.items,
        original_transcript=tx.original_transcript,
        language=tx.language,
        status=tx.status,
        notes=tx.notes,
        amount_inr=format_inr(tx.amount_paise),
        created_at=tx.created_at,
    )

    pay_resp = None
    if payment_record:
        pay_resp = PaymentRecordResponse(
            id=payment_record.id,
            customer_id=payment_record.customer_id,
            transaction_id=payment_record.transaction_id,
            amount_paise=payment_record.amount_paise,
            payment_method=payment_record.payment_method,
            notes=payment_record.notes,
            amount_inr=format_inr(payment_record.amount_paise),
            created_at=payment_record.created_at,
        )

    cust_resp = None
    if customer:
        cust_resp = CustomerResponse(
            id=customer.id,
            name=customer.name,
            phone=customer.phone,
            cached_balance_paise=customer.cached_balance_paise,
            balance_inr=format_inr(customer.cached_balance_paise),
            created_at=customer.created_at,
            updated_at=customer.updated_at,
        )

    if req.type == "CASH_SALE":
        msg = f"Cash sale of {format_inr(req.amount_paise)} recorded successfully."
    elif req.type == "CREDIT":
        msg = f"Credit of {format_inr(req.amount_paise)} recorded for {req.customer_name}."
        if req.paid_now_paise > 0:
            msg += f" Immediate payment of {format_inr(req.paid_now_paise)} applied."
    else:
        msg = f"Payment of {format_inr(req.amount_paise)} recorded from {req.customer_name}."

    return TransactionConfirmResponse(
        transaction=tx_resp,
        payment_record=pay_resp,
        customer=cust_resp,
        updated_balance_paise=updated_balance if customer else None,
        updated_balance_inr=format_inr(updated_balance) if customer else None,
        message=msg,
    )


@router.get("/transactions", response_model=List[TransactionResponse])
def list_transactions(
    limit: int = 50,
    type_filter: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """
    Lists recorded transactions in reverse chronological order.
    """
    query = db.query(Transaction).order_by(Transaction.created_at.desc())
    if type_filter:
        query = query.filter(Transaction.type == type_filter.upper())
    
    transactions = query.limit(limit).all()
    
    return [
        TransactionResponse(
            id=t.id,
            customer_id=t.customer_id,
            customer_name_raw=t.customer_name_raw,
            type=t.type,
            amount_paise=t.amount_paise,
            items=t.items,
            original_transcript=t.original_transcript,
            language=t.language,
            status=t.status,
            notes=t.notes,
            amount_inr=format_inr(t.amount_paise),
            created_at=t.created_at,
        )
        for t in transactions
    ]


@router.get("/summary", response_model=SummaryStatsResponse)
def get_dashboard_summary(db: Session = Depends(get_db)):
    """
    Returns real-time aggregated metrics for the shopkeeper dashboard.
    """
    stats = get_summary_stats(db)
    return SummaryStatsResponse(**stats)

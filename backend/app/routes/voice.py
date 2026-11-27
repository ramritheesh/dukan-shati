import re
from typing import Optional
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import Customer, Transaction, PaymentRecord
from app.schemas import ParseRequest, ParseResponse, VoiceQueryRequest, VoiceQueryResponse
from app.parser import parse_kirana_transaction
from app.ledger import calculate_customer_balance, format_inr

router = APIRouter(prefix="/api/voice", tags=["Voice Parser & Queries"])


def extract_customer_from_query(query: str) -> Optional[str]:
    """
    Extracts the customer name from balance inquiry questions in Telugu, Telugish, or English.
    Examples:
    - 'Ramesh entha balance unnadu?' -> 'Ramesh'
    - 'రమేష్ ఎంత ఇవ్వాలి?' -> 'రమేష్'
    - 'సురేష్ బాకీ ఎంత?' -> 'సురేష్'
    - 'How much does Ramesh owe?' -> 'Ramesh'
    - 'What is the balance of Suresh?' -> 'Suresh'
    """
    clean_query = query.strip()
    
    # 1. Telugish patterns (e.g. "Ramesh entha balance", "Ramesh ki entha baaki")
    telugish_match = re.search(r'\b([A-Za-z]+)(?:ki|ku|garu)?\s+(?:entha|baaki|baki|ivvali|balance)\b', clean_query, re.IGNORECASE)
    if telugish_match:
        cand = telugish_match.group(1).title()
        if cand.lower() not in {"entha", "baaki", "baki", "balance", "how", "what", "is"}:
            return cand

    # 2. English patterns
    en_patterns = [
        r'(?:how\s+much\s+does|how\s+much\s+is)\s+([A-Za-z]+)(?:\'?s)?\s+(?:owe|due|balance|have to pay)?',
        r'(?:what\s+is\s+(?:the\s+)?balance\s+(?:of|for))\s+([A-Za-z]+)',
        r'\b(?!entha|how|what|is)([A-Za-z]+)(?:\'?s)?\s+(?:balance|due|account)',
    ]
    for pattern in en_patterns:
        match = re.search(pattern, clean_query, re.IGNORECASE)
        if match:
            cand = match.group(1).title()
            if cand.lower() not in {"entha", "how", "what", "is", "the"}:
                return cand

    # 2. Telugu Unicode patterns
    # Stopwords/keywords in balance queries
    te_stopwords = {
        "ఎంత", "ఇవ్వాలి", "బాకీ", "బాకి", "బ్యాలెన్స్", "ఖాతా", "ఉన్నారు", "ఉంది", "చెల్లించాలి", "గారు", "గారికి", "కి", "కు"
    }
    # Look for name before query words
    te_match = re.search(r'([\u0C00-\u0C7F]+)(?:కి|కు|గారు|గారికి)?\s*(?:ఎంత|బాకీ|బ్యాలెన్స్|ఖాతా|ఇవ్వాలి)', clean_query)
    if te_match:
        cand = te_match.group(1).strip()
        cand_clean = re.sub(r'(?:[కి|కు|గారు])$', '', cand)
        if cand_clean and cand_clean not in te_stopwords:
            return cand_clean

    # 3. Romanized Telugu patterns
    roman_match = re.search(r'([A-Za-z]+)(?:ki|ku|garu)?\s*(?:entha|balance|baaki|baki|ivvali|unnadu)', clean_query, re.IGNORECASE)
    if roman_match:
        cand = roman_match.group(1).strip().title()
        if cand.lower() not in {"entha", "balance", "baaki", "baki", "how", "what", "is"}:
            return cand

    # Fallback: extract first word if capitalized or non-stopword
    words = clean_query.split()
    if words:
        first = words[0].strip("?,.!'\"")
        first_clean = re.sub(r'(?:[కి|కు|గారు]|ki|ku|garu)$', '', first, flags=re.IGNORECASE)
        if len(first_clean) > 1 and first_clean.lower() not in {"how", "what", "is", "entha", "who"}:
            return first_clean.title() if first_clean.isascii() else first_clean

    return None


@router.post("/parse", response_model=ParseResponse)
def parse_voice_transcript(req: ParseRequest):
    """
    Step 1 Core Flow:
    Parses a spoken or typed transaction transcript into structured fields.
    Does NOT write or save anything to SQLite (Gate 2 restriction preserved).
    """
    lang_code = "te" if "te" in req.language.lower() else "en"
    result = parse_kirana_transaction(req.transcript, language=lang_code)
    return ParseResponse(**result)


COMMON_NAME_ALIASES = {
    "రమేష్": "ramesh",
    "సురేష్": "suresh",
    "కిరణ్": "kiran",
    "వెంకట్": "venkat",
    "రాము": "ramu",
    "రాజు": "raju",
    "అనిల్": "anil",
    "నరేష్": "naresh",
    "కృష్ణ": "krishna",
    "మహేష్": "mahesh",
}
# Reverse lookup
REVERSE_ALIASES = {v: k for k, v in COMMON_NAME_ALIASES.items()}


@router.post("/query", response_model=VoiceQueryResponse)
def voice_balance_query(req: VoiceQueryRequest, db: Session = Depends(get_db)):
    """
    Answers voice balance queries using actual live SQLite database records.
    Examples:
    - 'Ramesh entha balance unnadu?'
    - 'How much does Ramesh owe?'
    - 'రమేష్ ఎంత ఇవ్వాలి?'
    """
    customer_name = extract_customer_from_query(req.query)
    
    if not customer_name:
        return VoiceQueryResponse(
            customer_name=None,
            customer_found=False,
            outstanding_balance_paise=0,
            outstanding_balance_inr="₹0.00",
            total_credit_inr="₹0.00",
            total_payments_inr="₹0.00",
            spoken_response_te="కస్టమర్ పేరు గుర్తించలేకపోయాము. దయచేసి పేరు స్పష్టంగా చెప్పండి.",
            spoken_response_en="Could not detect customer name. Please specify customer name clearly.",
        )

    norm_name = customer_name.lower()
    
    # Generate potential name variants (cross-script Telugu <-> English matching)
    search_names = [norm_name]
    if norm_name in COMMON_NAME_ALIASES:
        search_names.append(COMMON_NAME_ALIASES[norm_name])
    if norm_name in REVERSE_ALIASES:
        search_names.append(REVERSE_ALIASES[norm_name])

    customer = db.query(Customer).filter(Customer.normalized_name.in_(search_names)).first()

    if not customer:
        return VoiceQueryResponse(
            customer_name=customer_name,
            customer_found=False,
            outstanding_balance_paise=0,
            outstanding_balance_inr="₹0.00",
            total_credit_inr="₹0.00",
            total_payments_inr="₹0.00",
            spoken_response_te=f"{customer_name} అనే కస్టమర్ ఖాతా రికార్డులలో కనబడలేదు.",
            spoken_response_en=f"Customer {customer_name} was not found in your khata records.",
        )

    # Actual live calculation from SQLite confirmed records
    balance_paise = calculate_customer_balance(db, customer.id)
    balance_inr_str = format_inr(balance_paise)

    total_credit = (
        db.query(Transaction)
        .filter(Transaction.customer_id == customer.id, Transaction.type == "CREDIT", Transaction.status == "CONFIRMED")
        .all()
    )
    total_credit_paise = sum(t.amount_paise for t in total_credit)

    total_payments = (
        db.query(PaymentRecord)
        .filter(PaymentRecord.customer_id == customer.id)
        .all()
    )
    total_payments_paise = sum(p.amount_paise for p in total_payments)

    if balance_paise > 0:
        spoken_te = f"{customer.name} దుకాణానికి {balance_inr_str} బాకీ ఉన్నారు."
        spoken_en = f"{customer.name} owes {balance_inr_str} to the shop."
    elif balance_paise == 0:
        spoken_te = f"{customer.name} ఖాతా పూర్తిగా సమానంగా ఉంది, ఎటువంటి బాకీ లేదు."
        spoken_en = f"{customer.name}'s account is fully settled with zero balance."
    else:
        abs_inr = format_inr(abs(balance_paise))
        spoken_te = f"{customer.name} {abs_inr} అడ్వాన్స్ చెల్లించారు."
        spoken_en = f"{customer.name} has an advance credit of {abs_inr}."

    return VoiceQueryResponse(
        customer_name=customer.name,
        customer_found=True,
        outstanding_balance_paise=balance_paise,
        outstanding_balance_inr=balance_inr_str,
        total_credit_inr=format_inr(total_credit_paise),
        total_payments_inr=format_inr(total_payments_paise),
        spoken_response_te=spoken_te,
        spoken_response_en=spoken_en,
    )

"""
Deterministic Telugu-English Kirana Transaction Parser for Dukan Shati.
Extracts transaction intent, customer name, amount in paise, and items without external AI APIs.
Handles Telugu Unicode, Romanized Telugu, and Indian English.
"""

import re
from typing import Optional, Dict, Any, Tuple
from app.ledger import rupees_to_paise, format_inr


# Telugu number word maps
TELUGU_NUMBER_WORDS = {
  "ఒకటి": 1, "ఒక": 1, "ఒక్క": 1, "ఒకటి వంద": 100,
  "రెండు": 2, "మూడు": 3, "నాలుగు": 4, "ఐదు": 5,
  "ఆరు": 6, "ఏడు": 7, "ఎనిమిది": 8, "తొమ్మిది": 9, "పది": 10,
  "ఇరవై": 20, "ముప్పై": 30, "నలభై": 40, "యాభై": 50,
  "అరవై": 60, "డెబ్బై": 70, "ఎనభై": 80, "తొంభై": 90,
  "వంద": 100, "రెండు వందలు": 200, "మూడు వందలు": 300, "నాలుగు వందలు": 400, "ఐదు వందలు": 500,
  "ఆరు వందలు": 600, "ఏడు వందలు": 700, "ఎనిమిది వందలు": 800, "తొమ్మిది వందలు": 900,
  "వెయ్యి": 1000, "రెండు వేలు": 2000, "మూడు వేలు": 3000, "నాలుగు వేలు": 4000, "ఐదు వేలు": 5000,
  "పది వేలు": 10000,
}

ROMANIZED_TELUGU_NUMBERS = {
  "vanda": 100, "vandalu": 100, "rendu vandalu": 200, "moodu vandalu": 300,
  "naalugu vandalu": 400, "aidu vandalu": 500, "aaru vandalu": 600,
  "veyyi": 1000, "rendu velu": 2000, "moodu velu": 3000, "aidu velu": 5000,
  "padi velu": 10000,
}

# Telugu script digits
TELUGU_DIGITS = {
  '౦': '0', '౧': '1', '౨': '2', '౩': '3', '౪': '4',
  '౫': '5', '౬': '6', '౭': '7', '౮': '8', '౯': '9'
}

# Intent keywords
CREDIT_KEYWORDS = {
  # Telugu Unicode
  "అప్పు", "బాకీ", "బాకి", "ఉధార్", "ఉధారు", "ఇవ్వాలి", "రాసుకో", "రాయి", "ఖాతా",
  # Romanized Telugu
  "appu", "baaki", "baki", "udhar", "udhari", "ivvali", "raasuko", "rasuko", "raayi", "rayi", "khata",
  # English
  "credit", "due", "owes", "borrowed", "loan", "debt", "on credit"
}

PAYMENT_KEYWORDS = {
  # Telugu Unicode
  "జమ", "ఇచ్చాడు", "ఇచ్చారు", "ఇచ్చింది", "కట్టాడు", "కట్టారు", "చెల్లించాడు", "చెల్లించారు", "వచ్చింది", "వసూలు",
  # Romanized Telugu
  "jama", "icchaadu", "iccharu", "ichadu", "icharu", "kattaadu", "kattaru", "kattadu", "chellinchaadu", "vachindi", "vasool", "vasulu",
  # English
  "paid", "payment", "received", "cleared", "settled", "gave", "deposit", "deposited"
}

CASH_SALE_KEYWORDS = {
  # Telugu Unicode
  "నగదు", "నగదు అమ్మకం", "క్యాష్",
  # Romanized Telugu
  "nagadu", "nagadu ammakam", "cash ammakam",
  # English
  "cash sale", "cash transaction", "cash sale made", "direct cash"
}

# Stopwords to clean from customer name
COMMON_STOPWORDS = {
  "కు", "కి", "గారు", "నుండి", "నుంచి", "తో", "రూపాయలు", "రూపాయల", "రూ.", "రూ", "వంద", "వేలు", "అప్పు", "బాకీ", "జమ", "నగదు",
  "ki", "ku", "garu", "rupees", "rupee", "rs", "inr", "for", "to", "from", "paid", "gave", "owes", "credit", "udhar", "jama", "cash",
  "అమ్మకం", "ammakam", "and", "the", "a", "of", "ఖాతాలో", "khata"
}


def normalize_telugu_digits(text: str) -> str:
    """Convert Telugu script digits to standard ASCII digits."""
    for te_char, ascii_char in TELUGU_DIGITS.items():
        text = text.replace(te_char, ascii_char)
    return text


def extract_amount_paise(text: str) -> Tuple[Optional[int], str]:
    """
    Extracts monetary amount in integer paise and returns cleaned text with amount removed.
    Supports numerals (₹500, 500/-, 500 rupees) and Telugu number words.
    """
    clean_text = normalize_telugu_digits(text)

    # 1. Look for numeric patterns: ₹500, 500.50, rs 500, 500 rupees, 500/-, or bare 500
    # Matches amounts like 500, 500.50, 1,000
    num_pattern = re.compile(
        r'(?:₹|rs\.?|inr|రూ\.?|రూపాయలు)?\s*([0-9]+(?:,[0-9]{2,3})*(?:\.[0-9]{1,2})?)\s*(?:/-|రూపాయలు|రూపాయల|rupees|rupee|rs|inr)?',
        re.IGNORECASE
    )

    for match in num_pattern.finditer(clean_text):
        num_str = match.group(1).replace(',', '')
        try:
            val = float(num_str)
            if val > 0:
                paise = rupees_to_paise(val)
                # Remove matched segment from text
                start, end = match.span()
                remaining_text = clean_text[:start] + " " + clean_text[end:]
                return paise, remaining_text.strip()
        except ValueError:
            continue

    # 2. Look for Telugu number words - check longer multi-word phrases first
    sorted_te_words = sorted(TELUGU_NUMBER_WORDS.items(), key=lambda x: len(x[0]), reverse=True)
    for word_phrase, num_val in sorted_te_words:
        if word_phrase in clean_text:
            paise = rupees_to_paise(num_val)
            remaining_text = clean_text.replace(word_phrase, " ")
            return paise, remaining_text.strip()

    # 3. Look for Romanized Telugu words - check longer multi-word phrases first
    sorted_roman_words = sorted(ROMANIZED_TELUGU_NUMBERS.items(), key=lambda x: len(x[0]), reverse=True)
    for word_phrase, num_val in sorted_roman_words:
        pattern = r'\b' + re.escape(word_phrase) + r'\b'
        if re.search(pattern, clean_text, re.IGNORECASE):
            paise = rupees_to_paise(num_val)
            remaining_text = re.sub(pattern, " ", clean_text, flags=re.IGNORECASE)
            return paise, remaining_text.strip()

    return None, clean_text


def detect_intent(text: str) -> Optional[str]:
    """
    Detects whether the transaction intent is:
    - CREDIT (Udhar / Customer debt)
    - PAYMENT (Jama / Repayment)
    - CASH_SALE (Direct cash sale)
    Returns None if ambiguous or unspecified.
    """
    lower = text.lower()
    
    # Check CASH_SALE first
    for kw in CASH_SALE_KEYWORDS:
        if kw in lower:
            return "CASH_SALE"

    has_credit = any(kw in lower for kw in CREDIT_KEYWORDS)
    has_payment = any(kw in lower for kw in PAYMENT_KEYWORDS)

    if has_credit and has_payment:
        # Ambiguous statement mentioning both credit and payment without clear context
        return None
    elif has_credit:
        return "CREDIT"
    elif has_payment:
        return "PAYMENT"
    
    return None


def extract_customer_name(text: str, intent: Optional[str]) -> Optional[str]:
    """
    Extracts the customer's name from remaining tokens after removing amounts and keywords.
    """
    # Tokenize words
    words = re.findall(r'[\w\u0C00-\u0C7F]+', text)
    candidate_tokens = []

    for w in words:
        w_lower = w.lower()
        # Clean trailing Telugu case markers (-ki, -ku, -garu, etc.)
        clean_w = re.sub(r'(?:[కి|కు|గారు|గారికి|తో])$', '', w)
        clean_w_lower = clean_w.lower()
        clean_w_lower = re.sub(r'(?:ki|ku|garu)$', '', clean_w_lower)

        if (clean_w_lower in COMMON_STOPWORDS or 
            w_lower in COMMON_STOPWORDS or 
            clean_w_lower in CREDIT_KEYWORDS or 
            clean_w_lower in PAYMENT_KEYWORDS or 
            clean_w_lower in CASH_SALE_KEYWORDS):
            continue

        if len(clean_w) > 1 and not clean_w.isdigit():
            candidate_tokens.append(clean_w)

    if not candidate_tokens:
        return None

    # Return the first 1-2 words as customer name
    extracted = " ".join(candidate_tokens[:2])
    # Capitalize for English
    if extracted.isascii():
        extracted = extracted.title()
    return extracted


def extract_items(text: str) -> Optional[str]:
    """
    Extract common grocery items if mentioned (e.g., rice, dal, sugar, oil).
    """
    grocery_keywords = [
        "బియ్యం", "పప్పు", "నూనె", "పంచదార", "చక్కెర", "సబ్బు", "టీ పొడి", "గోధుమ పిండి",
        "rice", "dal", "oil", "sugar", "soap", "tea", "atta", "milk", "biscuit", "packet", "kg"
    ]
    found = []
    lower = text.lower()
    for item in grocery_keywords:
        if item in lower:
            found.append(item)
    return ", ".join(found) if found else None


def parse_kirana_transaction(raw_text: str, language: str = "te") -> Dict[str, Any]:
    """
    Deterministic rule-based transaction parser for Dukan Shati.
    
    Returns structured dict:
    - status: 'SUCCESS' | 'NEEDS_CLARIFICATION' | 'INVALID'
    - intent: 'CREDIT' | 'PAYMENT' | 'CASH_SALE' | None
    - customer_name: str | None
    - amount_paise: int | None
    - amount_inr: str | None
    - items: str | None
    - clarification_prompt_te: str | None
    - clarification_prompt_en: str | None
    - confirmation_message_te: str | None
    - confirmation_message_en: str | None
    """
    if not raw_text or not raw_text.strip():
        return {
            "status": "INVALID",
            "intent": None,
            "customer_name": None,
            "amount_paise": None,
            "amount_inr": None,
            "items": None,
            "original_transcript": "",
            "detected_language": language,
            "clarification_prompt_te": "దయచేసి లావాదేవీ వివరాలు మాట్లాడండి లేదా టైప్ చేయండి.",
            "clarification_prompt_en": "Please speak or type transaction details.",
        }

    transcript = raw_text.strip()
    
    # 1. Extract monetary amount
    amount_paise, text_without_amount = extract_amount_paise(transcript)

    # 2. Detect transaction intent
    intent = detect_intent(transcript)

    # 3. Extract items
    items = extract_items(transcript)

    # 4. Extract customer name
    customer_name = None
    if intent != "CASH_SALE":
        customer_name = extract_customer_name(text_without_amount, intent)
    else:
        # Cash sale might not have a specific customer name
        customer_name = extract_customer_name(text_without_amount, intent) or "Cash Customer (నగదు కొనుగోలు)"

    # Validate mandatory components and handle clarification
    # Rule A: Missing or invalid amount
    if amount_paise is None or amount_paise <= 0:
        return {
            "status": "NEEDS_CLARIFICATION",
            "intent": intent,
            "customer_name": customer_name,
            "amount_paise": None,
            "amount_inr": None,
            "items": items,
            "original_transcript": transcript,
            "detected_language": language,
            "clarification_prompt_te": f"{customer_name or 'కస్టమర్'} కోసం మొత్తం ఎంత రూపాయలో చెప్పండి.",
            "clarification_prompt_en": f"Please specify the amount in rupees for {customer_name or 'the customer'}.",
        }

    # Rule B: Missing customer name for credit or payment
    if not customer_name and intent in ("CREDIT", "PAYMENT"):
        return {
            "status": "NEEDS_CLARIFICATION",
            "intent": intent,
            "customer_name": None,
            "amount_paise": amount_paise,
            "amount_inr": format_inr(amount_paise),
            "items": items,
            "original_transcript": transcript,
            "detected_language": language,
            "clarification_prompt_te": "దయచేసి కస్టమర్ పేరు చెప్పండి.",
            "clarification_prompt_en": "Please specify the customer name.",
        }

    # Rule C: Ambiguous or missing intent
    if not intent:
        return {
            "status": "NEEDS_CLARIFICATION",
            "intent": None,
            "customer_name": customer_name,
            "amount_paise": amount_paise,
            "amount_inr": format_inr(amount_paise),
            "items": items,
            "original_transcript": transcript,
            "detected_language": language,
            "clarification_prompt_te": f"{customer_name or 'ఈ లావాదేవీ'} ఇచ్చిన అప్పా (ఉధార్) లేదా వచ్చిన జమా? స్పష్టంగా చెప్పండి.",
            "clarification_prompt_en": f"Is this credit given (udhar) or payment received (jama) for {customer_name or 'this transaction'}?",
        }

    # SUCCESS: Build localized confirmation messages
    amount_inr_str = format_inr(amount_paise)
    
    if intent == "CREDIT":
        conf_te = f"{customer_name} ఖాతాలో {amount_inr_str} అప్పు (బాకీ) నమోదు చేయాలా?"
        conf_en = f"Record {amount_inr_str} credit (udhar) for {customer_name}?"
    elif intent == "PAYMENT":
        conf_te = f"{customer_name} నుండి {amount_inr_str} వసూలు (జమ) నమోదు చేయాలా?"
        conf_en = f"Record {amount_inr_str} payment received (jama) from {customer_name}?"
    else:  # CASH_SALE
        conf_te = f"{amount_inr_str} నగదు అమ్మకం నమోదు చేయాలా?"
        conf_en = f"Record {amount_inr_str} cash sale?"

    return {
        "status": "SUCCESS",
        "intent": intent,
        "customer_name": customer_name,
        "amount_paise": amount_paise,
        "amount_inr": amount_inr_str,
        "items": items,
        "original_transcript": transcript,
        "detected_language": language,
        "confirmation_message_te": conf_te,
        "confirmation_message_en": conf_en,
        "clarification_prompt_te": None,
        "clarification_prompt_en": None,
    }

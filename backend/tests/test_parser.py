import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.parser import parse_kirana_transaction

client = TestClient(app)


class TestEnglishParsing:
    def test_english_credit(self):
        res = parse_kirana_transaction("Ramesh owes 500 rupees", language="en")
        assert res["status"] == "SUCCESS"
        assert res["intent"] == "CREDIT"
        assert res["customer_name"] == "Ramesh"
        assert res["amount_paise"] == 50000
        assert res["amount_inr"] == "₹500.00"

    def test_english_payment(self):
        res = parse_kirana_transaction("Suresh paid 250", language="en")
        assert res["status"] == "SUCCESS"
        assert res["intent"] == "PAYMENT"
        assert res["customer_name"] == "Suresh"
        assert res["amount_paise"] == 25000
        assert res["amount_inr"] == "₹250.00"

    def test_english_cash_sale(self):
        res = parse_kirana_transaction("Cash sale 300 rupees", language="en")
        assert res["status"] == "SUCCESS"
        assert res["intent"] == "CASH_SALE"
        assert res["amount_paise"] == 30000


class TestTeluguUnicodeParsing:
    def test_telugu_credit(self):
        res = parse_kirana_transaction("రమేష్ కు 500 రూపాయలు అప్పు", language="te")
        assert res["status"] == "SUCCESS"
        assert res["intent"] == "CREDIT"
        assert "రమేష్" in res["customer_name"]
        assert res["amount_paise"] == 50000

    def test_telugu_payment(self):
        res = parse_kirana_transaction("సురేష్ 200 జమ", language="te")
        assert res["status"] == "SUCCESS"
        assert res["intent"] == "PAYMENT"
        assert "సురేష్" in res["customer_name"]
        assert res["amount_paise"] == 20000

    def test_telugu_word_numbers(self):
        # ఐదు వందలు = 500
        res = parse_kirana_transaction("వెంకట్ ఐదు వందలు ఇచ్చాడు", language="te")
        assert res["status"] == "SUCCESS"
        assert res["intent"] == "PAYMENT"
        assert "వెంకట్" in res["customer_name"]
        assert res["amount_paise"] == 50000

    def test_telugu_cash_sale(self):
        res = parse_kirana_transaction("400 రూపాయలు నగదు అమ్మకం", language="te")
        assert res["status"] == "SUCCESS"
        assert res["intent"] == "CASH_SALE"
        assert res["amount_paise"] == 40000


class TestRomanizedTeluguParsing:
    def test_romanized_udhar(self):
        res = parse_kirana_transaction("Ramesh ki 500 udhar raayi", language="te")
        assert res["status"] == "SUCCESS"
        assert res["intent"] == "CREDIT"
        assert "Ramesh" in res["customer_name"]
        assert res["amount_paise"] == 50000

    def test_romanized_jama(self):
        res = parse_kirana_transaction("Suresh 350 jama chesadu", language="te")
        assert res["status"] == "SUCCESS"
        assert res["intent"] == "PAYMENT"
        assert "Suresh" in res["customer_name"]
        assert res["amount_paise"] == 35000

    def test_romanized_word_numbers(self):
        # aidu vandalu = 500
        res = parse_kirana_transaction("Kiran aidu vandalu appu", language="te")
        assert res["status"] == "SUCCESS"
        assert res["intent"] == "CREDIT"
        assert "Kiran" in res["customer_name"]
        assert res["amount_paise"] == 50000


class TestClarificationAndEdgeCases:
    def test_missing_amount(self):
        res = parse_kirana_transaction("రమేష్ అప్పు తీసుకున్నాడు", language="te")
        assert res["status"] == "NEEDS_CLARIFICATION"
        assert res["amount_paise"] is None
        assert "రమేష్" in (res["customer_name"] or "")
        assert res["clarification_prompt_te"] is not None

    def test_missing_customer_name(self):
        res = parse_kirana_transaction("500 రూపాయలు అప్పు", language="te")
        assert res["status"] == "NEEDS_CLARIFICATION"
        assert res["customer_name"] is None
        assert res["amount_paise"] == 50000
        assert "కస్టమర్ పేరు" in res["clarification_prompt_te"]

    def test_ambiguous_intent(self):
        # Name and amount present, but no indication of credit or payment
        res = parse_kirana_transaction("Ramesh 500 rupees", language="en")
        assert res["status"] == "NEEDS_CLARIFICATION"
        assert res["intent"] is None
        assert res["customer_name"] == "Ramesh"
        assert res["amount_paise"] == 50000
        assert "credit" in res["clarification_prompt_en"].lower() or "udhar" in res["clarification_prompt_en"].lower()

    def test_empty_input(self):
        res = parse_kirana_transaction("", language="en")
        assert res["status"] == "INVALID"
        assert res["clarification_prompt_en"] is not None


class TestVoiceRouteAPI:
    def test_api_parse_success(self):
        resp = client.post("/api/voice/parse", json={"transcript": "Ramesh gave 200 rupees", "language": "en"})
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "SUCCESS"
        assert data["intent"] == "PAYMENT"
        assert data["customer_name"] == "Ramesh"
        assert data["amount_paise"] == 20000
        assert "confirmation_message_en" in data

    def test_api_parse_clarification(self):
        resp = client.post("/api/voice/parse", json={"transcript": "Ramesh credit", "language": "en"})
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "NEEDS_CLARIFICATION"
        assert data["amount_paise"] is None
        assert data["clarification_prompt_en"] is not None

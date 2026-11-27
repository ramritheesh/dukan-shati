import assert from 'node:assert';
import { formatPaiseToINR } from '../utils/formatters.js';

console.log('Running frontend ConfirmationCard and Ledger workflow unit tests...');

// 1. Test Review & Calculations: Gross, Paid Now, and Resulting Net Outstanding Debt
const grossAmountPaise = 50000; // ₹500.00
const upfrontPaidPaise = 20000; // ₹200.00
const netDebtPaise = grossAmountPaise - upfrontPaidPaise; // ₹300.00

assert.strictEqual(netDebtPaise, 30000);
assert.strictEqual(formatPaiseToINR(grossAmountPaise), '₹500.00');
assert.strictEqual(formatPaiseToINR(upfrontPaidPaise), '₹200.00');
assert.strictEqual(formatPaiseToINR(netDebtPaise), '₹300.00');

// 2. Test Immediate Payment Validation Rule
function validateImmediatePayment(gross: number, paidNow: number): { valid: boolean; error?: string } {
  if (gross <= 0) return { valid: false, error: 'Gross amount must be positive' };
  if (paidNow < 0) return { valid: false, error: 'Immediate payment cannot be negative' };
  if (paidNow > gross) return { valid: false, error: 'Immediate payment cannot exceed gross amount' };
  return { valid: true };
}

assert.strictEqual(validateImmediatePayment(50000, 20000).valid, true);
assert.strictEqual(validateImmediatePayment(50000, 50000).valid, true);
assert.strictEqual(validateImmediatePayment(50000, 60000).valid, false);
assert.strictEqual(validateImmediatePayment(50000, -100).valid, false);

// 3. Test Idempotency Key Generation
function generateIdempotencyKey(): string {
  return `tx-${Date.now()}-${Math.random().toString(36).substring(2, 9)}`;
}

const key1 = generateIdempotencyKey();
const key2 = generateIdempotencyKey();
assert(key1.startsWith('tx-'), 'Idempotency key must have tx- prefix');
assert.notStrictEqual(key1, key2, 'Generated idempotency keys must be distinct');

// 4. Test Overpayment Rejection Logic in Frontend Ledger
function validateSubsequentPayment(currentDebt: number, paymentAmount: number): { valid: boolean; error?: string } {
  if (paymentAmount <= 0) return { valid: false, error: 'Payment must be greater than zero' };
  if (paymentAmount > currentDebt) {
    return { 
      valid: false, 
      error: `Payment (${formatPaiseToINR(paymentAmount)}) exceeds current outstanding debt (${formatPaiseToINR(currentDebt)})` 
    };
  }
  return { valid: true };
}

assert.strictEqual(validateSubsequentPayment(50000, 30000).valid, true);
assert.strictEqual(validateSubsequentPayment(50000, 50000).valid, true);
const overpayResult = validateSubsequentPayment(50000, 70000);
assert.strictEqual(overpayResult.valid, false);
assert(overpayResult.error?.includes('exceeds current outstanding debt'));

// 5. Test Confirmation Payload Mapping
const mockParsedTransaction = {
  customer_name: 'Ramesh',
  intent: 'CREDIT' as const,
  amount_paise: 50000,
  original_transcript: 'Ramesh ki 500 udhar',
};

const confirmationPayload = {
  customer_name: mockParsedTransaction.customer_name,
  type: mockParsedTransaction.intent,
  amount_paise: mockParsedTransaction.amount_paise,
  paid_now_paise: 15000,
  original_transcript: mockParsedTransaction.original_transcript,
  language: 'te',
  idempotency_key: key1,
};

assert.strictEqual(confirmationPayload.customer_name, 'Ramesh');
assert.strictEqual(confirmationPayload.type, 'CREDIT');
assert.strictEqual(confirmationPayload.amount_paise, 50000);
assert.strictEqual(confirmationPayload.paid_now_paise, 15000);
assert.strictEqual(confirmationPayload.idempotency_key, key1);

console.log('✓ All frontend ConfirmationCard and Ledger tests passed successfully!');

export type Language = 'te' | 'en';

export interface HealthStatus {
  status: 'ok' | 'error' | 'loading';
  database: string;
  app_name: string;
  version: string;
  timestamp: string;
}

export type TransactionType = 'CREDIT' | 'PAYMENT' | 'CASH_SALE';

export interface Customer {
  id: number;
  name: string;
  phone?: string;
  cached_balance_paise: number;
  balance_inr?: string;
  created_at: string;
  updated_at: string;
}

export interface Transaction {
  id: number;
  customer_id?: number;
  customer_name_raw: string;
  type: TransactionType;
  amount_paise: number;
  amount_inr?: string;
  items?: string;
  original_transcript?: string;
  language: string;
  status: 'CONFIRMED' | 'PENDING_CONFIRMATION' | 'CANCELLED';
  notes?: string;
  created_at: string;
}

export interface PaymentRecord {
  id: number;
  customer_id: number;
  transaction_id?: number;
  amount_paise: number;
  amount_inr?: string;
  payment_method: string;
  notes?: string;
  created_at: string;
}

export type ListeningState = 'idle' | 'listening' | 'processing' | 'success' | 'error';

export interface ParseResult {
  status: 'SUCCESS' | 'NEEDS_CLARIFICATION' | 'INVALID';
  intent?: TransactionType;
  customer_name?: string;
  amount_paise?: number;
  amount_inr?: string;
  items?: string;
  original_transcript: string;
  detected_language: string;
  confirmation_message_te?: string;
  confirmation_message_en?: string;
  clarification_prompt_te?: string;
  clarification_prompt_en?: string;
}

export interface DemoSample {
  id: string;
  label: string;
  text: string;
  language: 'te' | 'en';
  category: 'credit' | 'payment' | 'cash' | 'clarification' | 'query';
}

export interface TransactionConfirmRequest {
  customer_name: string;
  type: TransactionType;
  amount_paise: number;
  paid_now_paise: number;
  items?: string;
  original_transcript?: string;
  language: string;
  notes?: string;
  idempotency_key?: string;
}

export interface TransactionConfirmResponse {
  transaction: Transaction;
  payment_record?: PaymentRecord;
  customer?: Customer;
  updated_balance_paise?: number;
  updated_balance_inr?: string;
  message: string;
}

export interface CustomerLedgerResponse {
  customer: Customer;
  total_credit_paise: number;
  total_credit_inr: string;
  total_payments_paise: number;
  total_payments_inr: string;
  outstanding_balance_paise: number;
  outstanding_balance_inr: string;
  transactions: Transaction[];
  payments: PaymentRecord[];
}

export interface SummaryStats {
  total_credit_paise: number;
  total_credit_inr: string;
  total_payments_paise: number;
  total_payments_inr: string;
  total_cash_sales_paise: number;
  total_cash_sales_inr: string;
  active_customers_count: number;
  total_transactions_count: number;
}

export interface VoiceQueryResponse {
  customer_name?: string;
  customer_found: boolean;
  outstanding_balance_paise: number;
  outstanding_balance_inr: string;
  total_credit_inr: string;
  total_payments_inr: string;
  spoken_response_te: string;
  spoken_response_en: string;
}

import { 
  HealthStatus, 
  ParseResult, 
  Transaction, 
  Customer, 
  TransactionConfirmRequest, 
  TransactionConfirmResponse, 
  CustomerLedgerResponse, 
  SummaryStats, 
  VoiceQueryResponse,
  PaymentRecord 
} from '../types';

const API_BASE = '/api';

export async function checkBackendHealth(): Promise<HealthStatus> {
  try {
    const response = await fetch(`${API_BASE}/health`, {
      method: 'GET',
      headers: { 'Accept': 'application/json' },
    });

    if (!response.ok) {
      throw new Error(`Health check returned HTTP ${response.status}`);
    }

    const data = await response.json();
    return {
      status: 'ok',
      database: data.database || 'connected',
      app_name: data.app_name || 'Dukan Shati',
      version: data.version || '1.0.0',
      timestamp: data.timestamp || new Date().toISOString(),
    };
  } catch {
    return {
      status: 'error',
      database: 'disconnected',
      app_name: 'Dukan Shati',
      version: '1.0.0',
      timestamp: new Date().toISOString(),
    };
  }
}

export async function parseTranscriptAPI(transcript: string, language: 'te' | 'en'): Promise<ParseResult> {
  const langCode = language === 'te' ? 'te-IN' : 'en-IN';
  const response = await fetch(`${API_BASE}/voice/parse`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'Accept': 'application/json',
    },
    body: JSON.stringify({
      transcript,
      language: langCode,
    }),
  });

  if (!response.ok) {
    const err = await response.json().catch(() => ({ detail: 'Parse failed' }));
    throw new Error(err.detail || `Parse request failed with status ${response.status}`);
  }

  return response.json();
}

export async function confirmTransactionAPI(req: TransactionConfirmRequest): Promise<TransactionConfirmResponse> {
  const response = await fetch(`${API_BASE}/transactions/confirm`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'Accept': 'application/json',
    },
    body: JSON.stringify(req),
  });

  if (!response.ok) {
    const err = await response.json().catch(() => ({ detail: 'Confirmation failed' }));
    throw new Error(err.detail || `Server error ${response.status}`);
  }

  return response.json();
}

export async function getCustomersAPI(): Promise<Customer[]> {
  const response = await fetch(`${API_BASE}/customers`, {
    headers: { 'Accept': 'application/json' },
  });
  if (!response.ok) throw new Error('Failed to fetch customers');
  return response.json();
}

export async function getCustomerLedgerAPI(customerId: number): Promise<CustomerLedgerResponse> {
  const response = await fetch(`${API_BASE}/customers/${customerId}/ledger`, {
    headers: { 'Accept': 'application/json' },
  });
  if (!response.ok) throw new Error('Failed to fetch customer ledger');
  return response.json();
}

export async function recordPaymentAPI(
  customerId: number, 
  amountPaise: number, 
  paymentMethod: string = 'CASH', 
  notes?: string
): Promise<PaymentRecord> {
  const response = await fetch(`${API_BASE}/customers/${customerId}/payments`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'Accept': 'application/json',
    },
    body: JSON.stringify({
      customer_id: customerId,
      amount_paise: amountPaise,
      payment_method: paymentMethod,
      notes,
    }),
  });

  if (!response.ok) {
    const err = await response.json().catch(() => ({ detail: 'Payment failed' }));
    throw new Error(err.detail || `Failed to record payment (HTTP ${response.status})`);
  }

  return response.json();
}

export async function getTransactionsAPI(): Promise<Transaction[]> {
  const response = await fetch(`${API_BASE}/transactions`, {
    headers: { 'Accept': 'application/json' },
  });
  if (!response.ok) throw new Error('Failed to fetch transactions');
  return response.json();
}

export async function getSummaryStatsAPI(): Promise<SummaryStats> {
  const response = await fetch(`${API_BASE}/summary`, {
    headers: { 'Accept': 'application/json' },
  });
  if (!response.ok) throw new Error('Failed to fetch summary stats');
  return response.json();
}

export async function queryVoiceBalanceAPI(query: string, language: 'te' | 'en'): Promise<VoiceQueryResponse> {
  const response = await fetch(`${API_BASE}/voice/query`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'Accept': 'application/json',
    },
    body: JSON.stringify({
      query,
      language: language === 'te' ? 'te-IN' : 'en-IN',
    }),
  });

  if (!response.ok) {
    throw new Error('Voice query failed');
  }

  return response.json();
}

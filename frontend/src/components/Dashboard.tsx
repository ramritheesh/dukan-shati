import React, { useState, useEffect, useCallback } from 'react';
import { 
  ArrowUpRight, 
  ArrowDownLeft, 
  Banknote, 
  Database, 
  Users, 
  CheckCircle2, 
  AlertCircle,
  RefreshCw,
  ChevronRight
} from 'lucide-react';
import { useLanguage } from '../context/LanguageContext';
import { HealthStatus, Customer, Transaction, SummaryStats } from '../types';
import { formatPaiseToINR } from '../utils/formatters';
import { VoiceAssistant } from './VoiceAssistant';
import { CustomerLedgerModal } from './CustomerLedgerModal';
import { getCustomersAPI, getTransactionsAPI, getSummaryStatsAPI } from '../services/api';

interface DashboardProps {
  health: HealthStatus;
  onRefreshHealth: () => void;
}

export const Dashboard: React.FC<DashboardProps> = ({ health, onRefreshHealth }) => {
  const { language, strings } = useLanguage();

  const [summary, setSummary] = useState<SummaryStats>({
    total_credit_paise: 0,
    total_credit_inr: '₹0.00',
    total_payments_paise: 0,
    total_payments_inr: '₹0.00',
    total_cash_sales_paise: 0,
    total_cash_sales_inr: '₹0.00',
    active_customers_count: 0,
    total_transactions_count: 0,
  });

  const [customers, setCustomers] = useState<Customer[]>([]);
  const [transactions, setTransactions] = useState<Transaction[]>([]);
  const [selectedCustomerId, setSelectedCustomerId] = useState<number | null>(null);
  const [isLoadingData, setIsLoadingData] = useState<boolean>(false);

  const loadDashboardData = useCallback(async () => {
    try {
      setIsLoadingData(true);
      const [sumData, custList, txList] = await Promise.all([
        getSummaryStatsAPI(),
        getCustomersAPI(),
        getTransactionsAPI(),
      ]);
      setSummary(sumData);
      setCustomers(custList);
      setTransactions(txList);
    } catch (err) {
      console.error('Failed to load dashboard data:', err);
    } finally {
      setIsLoadingData(false);
    }
  }, []);

  useEffect(() => {
    loadDashboardData();
  }, [loadDashboardData]);

  return (
    <div className="max-w-4xl mx-auto px-4 py-5 space-y-6">
      {/* Real-time Backend & SQLite Verification Banner */}
      <section className="bg-white rounded-2xl p-4 shadow-sm border border-amber-200/80">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div className="flex items-start gap-3">
            <div className={`p-2.5 rounded-xl ${health.status === 'ok' ? 'bg-emerald-50 text-emerald-600' : 'bg-rose-50 text-rose-600'}`}>
              <Database className="w-5 h-5" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h3 className="font-semibold text-slate-800 text-sm sm:text-base">
                  {language === 'te' ? 'సిస్టమ్ & SQLite డేటాబేస్ స్థితి' : 'System & SQLite Database Status'}
                </h3>
                {health.status === 'ok' ? (
                  <span className="inline-flex items-center gap-1 text-xs font-medium text-emerald-700 bg-emerald-100 px-2 py-0.5 rounded-full">
                    <CheckCircle2 className="w-3.5 h-3.5" />
                    {health.database === 'connected' ? (language === 'te' ? 'కనెక్ట్ అయ్యింది' : 'Connected') : health.database}
                  </span>
                ) : (
                  <span className="inline-flex items-center gap-1 text-xs font-medium text-rose-700 bg-rose-100 px-2 py-0.5 rounded-full">
                    <AlertCircle className="w-3.5 h-3.5" />
                    {language === 'te' ? 'కనెక్షన్ విఫలమైంది' : 'Offline'}
                  </span>
                )}
              </div>
              <p className="text-xs text-slate-500 mt-0.5">
                {language === 'te' 
                  ? 'పూర్ణాంక పైసలలో (integer paise) ఖచ్చితమైన స్థిరమైన రికార్డింగ్.' 
                  : 'All financial balances calculated & persisted atomically in SQLite.'}
              </p>
            </div>
          </div>
          <div className="flex items-center gap-2 self-end sm:self-center">
            <button
              onClick={() => {
                onRefreshHealth();
                loadDashboardData();
              }}
              disabled={isLoadingData}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 text-xs font-medium text-amber-800 bg-amber-100/70 hover:bg-amber-200/70 rounded-lg transition"
            >
              <RefreshCw className={`w-3.5 h-3.5 ${isLoadingData ? 'animate-spin' : ''}`} />
              <span>{language === 'te' ? 'తాజా చేయి' : 'Refresh Data'}</span>
            </button>
          </div>
        </div>
      </section>

      {/* Financial Metric Cards (Real-time SQLite Aggregations) */}
      <section className="grid grid-cols-1 sm:grid-cols-3 gap-3.5">
        {/* Udhar / Credit Given */}
        <div className="bg-white rounded-2xl p-4 shadow-sm border border-rose-100 hover:shadow-md transition">
          <div className="flex items-center justify-between text-rose-600 mb-2">
            <span className="text-xs font-semibold uppercase tracking-wider">
              {strings.totalUdhar}
            </span>
            <div className="p-1.5 bg-rose-50 rounded-lg">
              <ArrowUpRight className="w-4 h-4" />
            </div>
          </div>
          <div className="text-2xl font-black text-slate-900 tracking-tight">
            {summary.total_credit_inr}
          </div>
          <p className="text-[11px] text-slate-400 mt-1">
            {summary.active_customers_count} {language === 'te' ? 'కస్టమర్ల నుండి రావాల్సిన బాకీ' : 'customers with active debt'}
          </p>
        </div>

        {/* Jama / Payment Received */}
        <div className="bg-white rounded-2xl p-4 shadow-sm border border-emerald-100 hover:shadow-md transition">
          <div className="flex items-center justify-between text-emerald-600 mb-2">
            <span className="text-xs font-semibold uppercase tracking-wider">
              {strings.totalJama}
            </span>
            <div className="p-1.5 bg-emerald-50 rounded-lg">
              <ArrowDownLeft className="w-4 h-4" />
            </div>
          </div>
          <div className="text-2xl font-black text-slate-900 tracking-tight">
            {summary.total_payments_inr}
          </div>
          <p className="text-[11px] text-slate-400 mt-1">
            {language === 'te' ? 'వసూలైన మొత్తం పైకం' : 'Total payments collected'}
          </p>
        </div>

        {/* Cash Sales (Strictly isolated from customer credit) */}
        <div className="bg-white rounded-2xl p-4 shadow-sm border border-amber-200 hover:shadow-md transition">
          <div className="flex items-center justify-between text-amber-700 mb-2">
            <span className="text-xs font-semibold uppercase tracking-wider">
              {strings.cashSales}
            </span>
            <div className="p-1.5 bg-amber-50 rounded-lg">
              <Banknote className="w-4 h-4" />
            </div>
          </div>
          <div className="text-2xl font-black text-slate-900 tracking-tight">
            {summary.total_cash_sales_inr}
          </div>
          <p className="text-[11px] text-amber-800/80 mt-1 font-semibold">
            {language === 'te' ? 'ప్రత్యేక నగదు అమ్మకాలు (బాకీ కాదు)' : 'Direct cash (zero customer debt)'}
          </p>
        </div>
      </section>

      {/* Voice Assistant Centerpiece (Parse, Review, Confirm, Persist Flow) */}
      <section>
        <VoiceAssistant onTransactionSaved={loadDashboardData} />
      </section>

      {/* Customer Khata & Recent Transactions */}
      <section className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {/* Customer Khata Balances */}
        <div className="bg-white rounded-2xl p-5 shadow-sm border border-slate-200/80 flex flex-col justify-between">
          <div>
            <div className="flex items-center justify-between mb-4">
              <div className="flex items-center gap-2">
                <div className="p-2 bg-amber-50 text-amber-600 rounded-lg">
                  <Users className="w-4 h-4" />
                </div>
                <h3 className="font-bold text-slate-800 text-sm sm:text-base">
                  {strings.khataBalances}
                </h3>
              </div>
              <span className="text-xs bg-slate-100 text-slate-600 px-2 py-0.5 rounded-full font-semibold">
                {customers.length} {language === 'te' ? 'ఖాతాలు' : 'Customers'}
              </span>
            </div>

            {customers.length === 0 ? (
              <div className="text-center py-8 text-slate-400 text-xs">
                <p>{language === 'te' ? 'ఇంకా ఖాతాలు నమోదు కాలేదు.' : 'No customers in Khata yet.'}</p>
                <p className="mt-1 text-[11px] text-slate-400">
                  {language === 'te' ? 'వాయిస్ లేదా డెమో ద్వారా లావాదేవీని ఖాయం చేయండి.' : 'Confirm a voice transaction above to create customers.'}
                </p>
              </div>
            ) : (
              <div className="divide-y divide-slate-100 max-h-72 overflow-y-auto">
                {customers.map((c) => (
                  <button
                    key={c.id}
                    onClick={() => setSelectedCustomerId(c.id)}
                    className="w-full flex items-center justify-between py-2.5 px-1 hover:bg-slate-50/80 rounded-xl transition text-left group"
                  >
                    <div>
                      <div className="font-bold text-slate-900 text-sm group-hover:text-amber-700">
                        {c.name}
                      </div>
                      <div className="text-[11px] text-slate-400">
                        {c.cached_balance_paise > 0 
                          ? (language === 'te' ? 'బాకీ ఉన్నారు' : 'Owes shop')
                          : (language === 'te' ? 'సమానం' : 'Settled')}
                      </div>
                    </div>

                    <div className="flex items-center gap-1.5">
                      <span className={`text-sm font-black ${c.cached_balance_paise > 0 ? 'text-rose-600' : 'text-slate-500'}`}>
                        {formatPaiseToINR(c.cached_balance_paise)}
                      </span>
                      <ChevronRight className="w-4 h-4 text-slate-300 group-hover:text-slate-500" />
                    </div>
                  </button>
                ))}
              </div>
            )}
          </div>
        </div>

        {/* Recent Transactions List */}
        <div className="bg-white rounded-2xl p-5 shadow-sm border border-slate-200/80 flex flex-col justify-between">
          <div>
            <div className="flex items-center justify-between mb-4">
              <div className="flex items-center gap-2">
                <div className="p-2 bg-emerald-50 text-emerald-600 rounded-lg">
                  <Banknote className="w-4 h-4" />
                </div>
                <h3 className="font-bold text-slate-800 text-sm sm:text-base">
                  {strings.recentTransactions}
                </h3>
              </div>
              <span className="text-xs bg-slate-100 text-slate-600 px-2 py-0.5 rounded-full font-semibold">
                {transactions.length} {language === 'te' ? 'నమోదులు' : 'Entries'}
              </span>
            </div>

            {transactions.length === 0 ? (
              <div className="text-center py-8 text-slate-400 text-xs">
                <p>{language === 'te' ? 'ఎటువంటి లావాదేవీలు నమోదు కాలేదు.' : 'No transactions recorded yet.'}</p>
                <p className="mt-1 text-[11px] text-slate-400">
                  {language === 'te' ? 'నిర్ధారించబడిన లావాదేవీలు ఇక్కడ కనిపిస్తాయి.' : 'Confirmed transactions will appear here.'}
                </p>
              </div>
            ) : (
              <div className="divide-y divide-slate-100 max-h-72 overflow-y-auto space-y-1">
                {transactions.slice(0, 10).map((t) => (
                  <div key={t.id} className="py-2.5 px-1 flex items-center justify-between">
                    <div className="flex items-center gap-2">
                      <div className={`p-1.5 rounded-lg ${
                        t.type === 'CREDIT' 
                          ? 'bg-rose-50 text-rose-600' 
                          : t.type === 'PAYMENT' 
                          ? 'bg-emerald-50 text-emerald-600' 
                          : 'bg-amber-50 text-amber-700'
                      }`}>
                        {t.type === 'CREDIT' ? <ArrowUpRight className="w-3.5 h-3.5" /> : <ArrowDownLeft className="w-3.5 h-3.5" />}
                      </div>
                      <div>
                        <div className="font-semibold text-slate-800 text-xs">
                          {t.customer_name_raw}
                        </div>
                        <div className="text-[10px] text-slate-400">
                          {t.type} {t.items ? `• ${t.items}` : ''}
                        </div>
                      </div>
                    </div>

                    <div className="text-right">
                      <div className={`text-xs font-black ${
                        t.type === 'CREDIT' ? 'text-rose-600' : t.type === 'PAYMENT' ? 'text-emerald-600' : 'text-amber-700'
                      }`}>
                        {formatPaiseToINR(t.amount_paise)}
                      </div>
                      <div className="text-[9px] text-slate-400">
                        {new Date(t.created_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      </section>

      {/* Customer Audit Ledger Modal */}
      {selectedCustomerId && (
        <CustomerLedgerModal
          customerId={selectedCustomerId}
          onClose={() => setSelectedCustomerId(null)}
          onPaymentSuccess={() => {
            loadDashboardData();
          }}
        />
      )}
    </div>
  );
};

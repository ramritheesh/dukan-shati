import React, { useState, useEffect } from 'react';
import { 
  X, 
  User, 
  ArrowUpRight, 
  ArrowDownLeft, 
  PlusCircle, 
  Loader2, 
  AlertCircle, 
  CheckCircle2,
  Calendar
} from 'lucide-react';
import { useLanguage } from '../context/LanguageContext';
import { CustomerLedgerResponse } from '../types';
import { parseRupeesToPaise } from '../utils/formatters';
import { getCustomerLedgerAPI, recordPaymentAPI } from '../services/api';

interface CustomerLedgerModalProps {
  customerId: number;
  onClose: () => void;
  onPaymentSuccess: () => void;
}

export const CustomerLedgerModal: React.FC<CustomerLedgerModalProps> = ({
  customerId,
  onClose,
  onPaymentSuccess,
}) => {
  const { language } = useLanguage();
  
  const [ledger, setLedger] = useState<CustomerLedgerResponse | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  // Payment form state
  const [showPaymentForm, setShowPaymentForm] = useState<boolean>(false);
  const [payAmountRupees, setPayAmountRupees] = useState<string>('');
  const [paymentMethod, setPaymentMethod] = useState<string>('CASH');
  const [paymentNotes, setPaymentNotes] = useState<string>('');
  const [isSubmittingPay, setIsSubmittingPay] = useState<boolean>(false);
  const [payError, setPayError] = useState<string | null>(null);

  const fetchLedger = async () => {
    try {
      setLoading(true);
      setError(null);
      const data = await getCustomerLedgerAPI(customerId);
      setLedger(data);
    } catch (err: any) {
      setError(err.message || 'Failed to load ledger');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchLedger();
  }, [customerId]);

  const handleMakePayment = async (e: React.FormEvent) => {
    e.preventDefault();
    const paise = parseRupeesToPaise(payAmountRupees);
    if (paise <= 0) {
      setPayError(language === 'te' ? 'దయచేసి సరైన మొత్తం నమోదు చేయండి' : 'Enter a valid payment amount');
      return;
    }

    if (ledger && paise > ledger.outstanding_balance_paise) {
      setPayError(
        language === 'te'
          ? `చెల్లింపు ప్రస్తుత బాకీ (${ledger.outstanding_balance_inr}) కంటే ఎక్కువ ఉండకూడదు.`
          : `Payment cannot exceed current outstanding balance of ${ledger.outstanding_balance_inr}.`
      );
      return;
    }

    setIsSubmittingPay(true);
    setPayError(null);

    try {
      await recordPaymentAPI(customerId, paise, paymentMethod, paymentNotes);
      setShowPaymentForm(false);
      setPayAmountRupees('');
      setPaymentNotes('');
      await fetchLedger();
      onPaymentSuccess();
    } catch (err: any) {
      setPayError(err.message || 'Payment submission failed');
    } finally {
      setIsSubmittingPay(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-3 sm:p-4 bg-slate-900/60 backdrop-blur-sm">
      <div className="bg-white w-full max-w-2xl rounded-3xl shadow-2xl overflow-hidden flex flex-col max-h-[90vh]">
        {/* Header */}
        <div className="bg-amber-600 text-white p-4 sm:p-5 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="p-2.5 bg-white/10 rounded-2xl">
              <User className="w-6 h-6" />
            </div>
            <div>
              <h2 className="text-lg sm:text-xl font-bold">
                {ledger?.customer.name || 'Customer Ledger'}
              </h2>
              <p className="text-xs text-amber-100">
                {language === 'te' ? 'ఖాతా వివరాలు & లావాదేవీల చరిత్ర' : 'Khata Details & Audit History'}
              </p>
            </div>
          </div>
          <button
            onClick={onClose}
            className="p-2 rounded-xl bg-white/10 hover:bg-white/20 transition"
            aria-label="Close"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Content Body */}
        <div className="flex-1 overflow-y-auto p-4 sm:p-6 space-y-5">
          {loading ? (
            <div className="flex flex-col items-center justify-center py-12 text-slate-400">
              <Loader2 className="w-8 h-8 animate-spin text-amber-600 mb-2" />
              <p className="text-xs">{language === 'te' ? 'లోడ్ అవుతోంది...' : 'Loading ledger...'}</p>
            </div>
          ) : error ? (
            <div className="bg-rose-50 text-rose-700 p-4 rounded-xl text-xs flex items-center gap-2">
              <AlertCircle className="w-4 h-4 shrink-0" />
              <p>{error}</p>
            </div>
          ) : ledger ? (
            <>
              {/* Balances Summary Banner */}
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                {/* Outstanding balance */}
                <div className="bg-rose-50 border border-rose-200 p-4 rounded-2xl">
                  <span className="text-[10px] font-bold text-rose-700 uppercase tracking-wider block">
                    {language === 'te' ? 'ప్రస్తుత బాకీ' : 'Current Balance'}
                  </span>
                  <div className="text-2xl font-black text-rose-700 mt-0.5">
                    {ledger.outstanding_balance_inr}
                  </div>
                  <span className="text-[10px] text-rose-500 font-medium">
                    {ledger.outstanding_balance_paise > 0 
                      ? (language === 'te' ? 'దుకాణానికి రావాల్సింది' : 'Customer owes shop')
                      : (language === 'te' ? 'సమానంగా ఉంది' : 'Settled')}
                  </span>
                </div>

                {/* Total Credit Given */}
                <div className="bg-slate-50 border border-slate-200 p-4 rounded-2xl">
                  <span className="text-[10px] font-bold text-slate-500 uppercase tracking-wider block">
                    {language === 'te' ? 'మొత్తం ఇచ్చిన అప్పు' : 'Total Credit Given'}
                  </span>
                  <div className="text-xl font-bold text-slate-800 mt-0.5">
                    {ledger.total_credit_inr}
                  </div>
                  <span className="text-[10px] text-slate-400">
                    {ledger.transactions.filter(t => t.type === 'CREDIT').length} {language === 'te' ? 'కొనుగోళ్లు' : 'purchases'}
                  </span>
                </div>

                {/* Total Payments Received */}
                <div className="bg-emerald-50 border border-emerald-200 p-4 rounded-2xl">
                  <span className="text-[10px] font-bold text-emerald-700 uppercase tracking-wider block">
                    {language === 'te' ? 'మొత్తం వసూలైనది' : 'Total Paid'}
                  </span>
                  <div className="text-xl font-bold text-emerald-800 mt-0.5">
                    {ledger.total_payments_inr}
                  </div>
                  <span className="text-[10px] text-emerald-600">
                    {ledger.payments.length} {language === 'te' ? 'చెల్లింపులు' : 'payments'}
                  </span>
                </div>
              </div>

              {/* Record Subsequent Payment Action */}
              {ledger.outstanding_balance_paise > 0 && (
                <div>
                  {!showPaymentForm ? (
                    <button
                      onClick={() => setShowPaymentForm(true)}
                      className="w-full inline-flex items-center justify-center gap-2 bg-emerald-600 hover:bg-emerald-700 text-white font-bold py-3 px-4 rounded-2xl shadow transition active:scale-95 text-xs sm:text-sm"
                    >
                      <PlusCircle className="w-4 h-4" />
                      <span>{language === 'te' ? 'జమ కట్టండి (Record Repayment)' : 'Record Payment from Customer'}</span>
                    </button>
                  ) : (
                    <form onSubmit={handleMakePayment} className="bg-emerald-50/70 border border-emerald-200 rounded-2xl p-4 space-y-3">
                      <div className="flex items-center justify-between">
                        <h4 className="font-bold text-emerald-900 text-xs sm:text-sm">
                          {language === 'te' ? 'సొమ్ము జమ నమోదు చేయండి' : 'Record Customer Payment'}
                        </h4>
                        <button
                          type="button"
                          onClick={() => setShowPaymentForm(false)}
                          className="text-xs text-slate-400 hover:text-slate-600"
                        >
                          {language === 'te' ? 'రద్దు' : 'Cancel'}
                        </button>
                      </div>

                      <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                        <div>
                          <label className="text-[10px] font-bold text-slate-500 uppercase block mb-1">
                            {language === 'te' ? 'చెల్లించిన సొమ్ము (₹)' : 'Payment Amount (₹)'}
                          </label>
                          <input
                            type="number"
                            step="0.01"
                            max={ledger.outstanding_balance_paise / 100}
                            value={payAmountRupees}
                            onChange={(e) => setPayAmountRupees(e.target.value)}
                            placeholder="0.00"
                            required
                            className="w-full bg-white border border-emerald-300 rounded-xl px-3 py-2 text-sm font-bold text-slate-900 focus:outline-none focus:ring-2 focus:ring-emerald-500"
                          />
                        </div>

                        <div>
                          <label className="text-[10px] font-bold text-slate-500 uppercase block mb-1">
                            {language === 'te' ? 'చెల్లింపు విధానం' : 'Payment Mode'}
                          </label>
                          <select
                            value={paymentMethod}
                            onChange={(e) => setPaymentMethod(e.target.value)}
                            className="w-full bg-white border border-emerald-300 rounded-xl px-3 py-2 text-xs font-semibold text-slate-900 focus:outline-none focus:ring-2 focus:ring-emerald-500"
                          >
                            <option value="CASH">నగదు (Cash)</option>
                            <option value="UPI">UPI / PhonePe / GPay</option>
                            <option value="OTHER">ఇతర (Other)</option>
                          </select>
                        </div>
                      </div>

                      {payError && (
                        <div className="text-xs text-rose-700 bg-rose-50 p-2.5 rounded-lg flex items-center gap-1.5">
                          <AlertCircle className="w-3.5 h-3.5 shrink-0" />
                          <span>{payError}</span>
                        </div>
                      )}

                      <button
                        type="submit"
                        disabled={isSubmittingPay}
                        className="w-full inline-flex items-center justify-center gap-1.5 bg-emerald-600 hover:bg-emerald-700 disabled:opacity-60 text-white font-bold py-2.5 rounded-xl text-xs transition"
                      >
                        {isSubmittingPay ? (
                          <Loader2 className="w-4 h-4 animate-spin" />
                        ) : (
                          <CheckCircle2 className="w-4 h-4" />
                        )}
                        <span>{language === 'te' ? 'జమను ఖాయం చేయండి' : 'Confirm Repayment'}</span>
                      </button>
                    </form>
                  )}
                </div>
              )}

              {/* Transactions Timeline */}
              <div className="space-y-3 pt-2">
                <h4 className="font-bold text-slate-800 text-xs sm:text-sm tracking-tight flex items-center gap-1.5">
                  <Calendar className="w-4 h-4 text-amber-600" />
                  <span>{language === 'te' ? 'లావాదేవీల జాబితా' : 'Audit Timeline'}</span>
                </h4>

                {ledger.transactions.length === 0 ? (
                  <div className="text-center py-6 text-slate-400 text-xs">
                    {language === 'te' ? 'లావాదేవీలు లేవు.' : 'No transactions recorded.'}
                  </div>
                ) : (
                  <div className="space-y-2">
                    {ledger.transactions.map((tx) => (
                      <div
                        key={tx.id}
                        className="flex items-center justify-between p-3 rounded-2xl border border-slate-200/80 bg-white hover:bg-slate-50/50 transition"
                      >
                        <div className="flex items-center gap-2.5">
                          <div className={`p-2 rounded-xl ${tx.type === 'CREDIT' ? 'bg-rose-50 text-rose-600' : 'bg-emerald-50 text-emerald-600'}`}>
                            {tx.type === 'CREDIT' ? <ArrowUpRight className="w-4 h-4" /> : <ArrowDownLeft className="w-4 h-4" />}
                          </div>
                          <div>
                            <div className="font-semibold text-slate-800 text-xs sm:text-sm">
                              {tx.type === 'CREDIT' 
                                ? (language === 'te' ? 'అప్పు కొనుగోలు' : 'Credit Purchase') 
                                : (language === 'te' ? 'జమ చెల్లింపు' : 'Payment')}
                            </div>
                            <div className="text-[11px] text-slate-400">
                              {new Date(tx.created_at).toLocaleDateString()} {tx.items ? `• ${tx.items}` : ''}
                            </div>
                          </div>
                        </div>

                        <div className={`font-black text-xs sm:text-sm ${tx.type === 'CREDIT' ? 'text-rose-600' : 'text-emerald-600'}`}>
                          {tx.type === 'CREDIT' ? '+' : '-'}{tx.amount_inr}
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </>
          ) : null}
        </div>
      </div>
    </div>
  );
};

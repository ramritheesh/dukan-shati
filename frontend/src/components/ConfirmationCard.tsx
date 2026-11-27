import React, { useState } from 'react';
import { 
  CheckCircle, 
  X, 
  Edit3, 
  Loader2, 
  ShieldCheck, 
  AlertCircle 
} from 'lucide-react';
import { useLanguage } from '../context/LanguageContext';
import { ParseResult, TransactionConfirmResponse, TransactionType } from '../types';
import { formatPaiseToINR, parseRupeesToPaise } from '../utils/formatters';
import { confirmTransactionAPI } from '../services/api';
import { speakText } from '../services/speech';

interface ConfirmationCardProps {
  parseResult: ParseResult;
  onSuccess: (res: TransactionConfirmResponse) => void;
  onCancel: () => void;
}

export const ConfirmationCard: React.FC<ConfirmationCardProps> = ({
  parseResult,
  onSuccess,
  onCancel,
}) => {
  const { language } = useLanguage();

  // Review & Edit states
  const [isEditing, setIsEditing] = useState<boolean>(false);
  const [customerName, setCustomerName] = useState<string>(parseResult.customer_name || 'Cash Customer');
  const [grossAmountPaise, setGrossAmountPaise] = useState<number>(parseResult.amount_paise || 0);
  const [paidNowPaise, setPaidNowPaise] = useState<number>(0);
  const [txType, setTxType] = useState<TransactionType>(parseResult.intent || 'CREDIT');

  // Submission state
  const [isSubmitting, setIsSubmitting] = useState<boolean>(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [idempotencyKey] = useState<string>(() => `tx-${Date.now()}-${Math.random().toString(36).substring(2, 9)}`);

  // Net outstanding debt for credit transactions
  const netOutstandingPaise = txType === 'CREDIT' 
    ? Math.max(0, grossAmountPaise - paidNowPaise)
    : 0;

  const handleConfirm = async () => {
    if (grossAmountPaise <= 0) {
      setErrorMessage(language === 'te' ? 'మొత్తం సొమ్ము 0 కంటే ఎక్కువ ఉండాలి.' : 'Amount must be greater than zero.');
      return;
    }

    if (txType === 'CREDIT' && paidNowPaise > grossAmountPaise) {
      setErrorMessage(
        language === 'te' 
          ? 'ఇచ్చిన పైకం మొత్తం కొనుగోలు సొమ్ము కంటే ఎక్కువ ఉండకూడదు.' 
          : 'Immediate payment cannot exceed total purchase amount.'
      );
      return;
    }

    setIsSubmitting(true);
    setErrorMessage(null);

    try {
      const response = await confirmTransactionAPI({
        customer_name: customerName,
        type: txType,
        amount_paise: grossAmountPaise,
        paid_now_paise: paidNowPaise,
        items: parseResult.items,
        original_transcript: parseResult.original_transcript,
        language,
        idempotency_key: idempotencyKey,
      });

      // Spoken confirmation
      const speechText = language === 'te'
        ? (txType === 'CREDIT'
            ? `${customerName} ఖాతాలో ${formatPaiseToINR(grossAmountPaise)} నమోదు చేయబడింది.`
            : txType === 'PAYMENT'
            ? `${customerName} నుండి ${formatPaiseToINR(grossAmountPaise)} జమ నమోదు చేయబడింది.`
            : `${formatPaiseToINR(grossAmountPaise)} నగదు అమ్మకం నమోదు చేయబడింది.`)
        : response.message;

      speakText(speechText, language);
      onSuccess(response);
    } catch (err: any) {
      setErrorMessage(err.message || 'Confirmation failed');
      setIsSubmitting(false);
    }
  };

  return (
    <div className="bg-white rounded-3xl p-5 sm:p-6 shadow-xl border-2 border-amber-300 relative overflow-hidden transition-all duration-300">
      {/* Step Header */}
      <div className="flex items-center justify-between pb-3 border-b border-slate-100 mb-4">
        <div className="flex items-center gap-2">
          <div className="p-2 bg-amber-500 text-white rounded-xl shadow-sm">
            <ShieldCheck className="w-5 h-5" />
          </div>
          <div>
            <span className="text-[10px] font-bold tracking-wider text-amber-700 uppercase bg-amber-100 px-2 py-0.5 rounded-full">
              {language === 'te' ? 'దశ 2 & 3: సమీక్ష & నిర్ధారణ' : 'Step 2 & 3: Review & Confirm'}
            </span>
            <h3 className="font-bold text-slate-800 text-base sm:text-lg mt-0.5">
              {language === 'te' ? 'లావాదేవీని సమీక్షించి నిర్ధారించండి' : 'Review & Confirm Transaction'}
            </h3>
          </div>
        </div>

        <button
          onClick={() => setIsEditing(!isEditing)}
          className="inline-flex items-center gap-1 text-xs font-semibold text-slate-600 hover:text-amber-700 bg-slate-100 hover:bg-amber-100/60 px-3 py-1.5 rounded-xl transition"
        >
          <Edit3 className="w-3.5 h-3.5" />
          <span>{isEditing ? (language === 'te' ? 'పూర్తయ్యింది' : 'Done') : (language === 'te' ? 'సవరించు' : 'Edit')}</span>
        </button>
      </div>

      {/* Review Details Form */}
      <div className="space-y-4">
        {/* Customer & Type */}
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3.5">
          <div className="bg-slate-50 p-3.5 rounded-2xl border border-slate-200/80">
            <label className="text-[11px] font-bold text-slate-500 uppercase tracking-wider block mb-1">
              {language === 'te' ? 'కస్టమర్ పేరు' : 'Customer Name'}
            </label>
            {isEditing ? (
              <input
                type="text"
                value={customerName}
                onChange={(e) => setCustomerName(e.target.value)}
                className="w-full bg-white border border-amber-300 rounded-lg px-3 py-1.5 text-sm font-semibold text-slate-900 focus:outline-none focus:ring-2 focus:ring-amber-500"
              />
            ) : (
              <div className="text-base font-bold text-slate-900">
                {customerName}
              </div>
            )}
          </div>

          <div className="bg-slate-50 p-3.5 rounded-2xl border border-slate-200/80">
            <label className="text-[11px] font-bold text-slate-500 uppercase tracking-wider block mb-1">
              {language === 'te' ? 'లావాదేవీ రకం' : 'Transaction Type'}
            </label>
            {isEditing ? (
              <select
                value={txType}
                onChange={(e) => setTxType(e.target.value as TransactionType)}
                className="w-full bg-white border border-amber-300 rounded-lg px-2.5 py-1.5 text-xs font-bold text-slate-900 focus:outline-none focus:ring-2 focus:ring-amber-500"
              >
                <option value="CREDIT">అప్పు / బాకీ (CREDIT / Udhar)</option>
                <option value="PAYMENT">జమ / చెల్లింపు (PAYMENT / Jama)</option>
                <option value="CASH_SALE">నగదు అమ్మకం (CASH SALE)</option>
              </select>
            ) : (
              <div className="mt-0.5">
                {txType === 'CREDIT' ? (
                  <span className="inline-block bg-rose-100 text-rose-800 text-xs font-bold px-2.5 py-1 rounded-lg">
                    {language === 'te' ? 'ఇచ్చిన అప్పు (ఉధార్)' : 'Credit Given (Udhar)'}
                  </span>
                ) : txType === 'PAYMENT' ? (
                  <span className="inline-block bg-emerald-100 text-emerald-800 text-xs font-bold px-2.5 py-1 rounded-lg">
                    {language === 'te' ? 'వసూలైన సొమ్ము (జమ)' : 'Payment Received (Jama)'}
                  </span>
                ) : (
                  <span className="inline-block bg-amber-100 text-amber-800 text-xs font-bold px-2.5 py-1 rounded-lg">
                    {language === 'te' ? 'నగదు అమ్మకం' : 'Cash Sale'}
                  </span>
                )}
              </div>
            )}
          </div>
        </div>

        {/* Financial Numbers Box */}
        <div className="bg-amber-50/70 p-4 rounded-2xl border border-amber-200 space-y-3">
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
            {/* Purchase Amount */}
            <div>
              <span className="text-[11px] font-bold text-slate-500 uppercase tracking-wider block">
                {language === 'te' ? 'మొత్తం కొనుగోలు' : 'Purchase Amount'}
              </span>
              {isEditing ? (
                <div className="flex items-center gap-1 mt-1">
                  <span className="text-slate-500 font-bold">₹</span>
                  <input
                    type="number"
                    value={grossAmountPaise / 100}
                    onChange={(e) => setGrossAmountPaise(parseRupeesToPaise(e.target.value))}
                    className="w-24 bg-white border border-amber-300 rounded px-2 py-1 text-sm font-bold"
                  />
                </div>
              ) : (
                <div className="text-xl font-black text-slate-900 mt-0.5">
                  {formatPaiseToINR(grossAmountPaise)}
                </div>
              )}
            </div>

            {/* Immediate Payment Paid Now (For Credit Transactions) */}
            {txType === 'CREDIT' && (
              <div>
                <span className="text-[11px] font-bold text-slate-500 uppercase tracking-wider block">
                  {language === 'te' ? 'ఇప్పుడే చెల్లించినది' : 'Paid Now (Upfront)'}
                </span>
                <div className="flex items-center gap-1 mt-1">
                  <span className="text-slate-500 font-bold">₹</span>
                  <input
                    type="number"
                    min="0"
                    max={grossAmountPaise / 100}
                    value={paidNowPaise ? paidNowPaise / 100 : ''}
                    placeholder="0"
                    onChange={(e) => setPaidNowPaise(parseRupeesToPaise(e.target.value))}
                    className="w-24 bg-white border border-amber-300 rounded-lg px-2 py-1 text-sm font-bold text-emerald-700 focus:outline-none focus:ring-2 focus:ring-emerald-500"
                  />
                </div>
                <span className="text-[10px] text-slate-400">
                  {language === 'te' ? 'పాక్షిక చెల్లింపు ఉంటే రాయండి' : 'Optional partial payment'}
                </span>
              </div>
            )}

            {/* Resulting Outstanding Debt */}
            {txType === 'CREDIT' && (
              <div>
                <span className="text-[11px] font-bold text-rose-600 uppercase tracking-wider block">
                  {language === 'te' ? 'మిగిలిన బాకీ (ఖాతాలోకి)' : 'Net Debt Added'}
                </span>
                <div className="text-xl font-black text-rose-700 mt-0.5">
                  {formatPaiseToINR(netOutstandingPaise)}
                </div>
                <span className="text-[10px] text-rose-500 font-medium">
                  {language === 'te' ? 'ఖాతాలో పెరుగుతుంది' : 'Added to customer balance'}
                </span>
              </div>
            )}
          </div>
        </div>

        {/* Original Transcript Display */}
        {parseResult.original_transcript && (
          <div className="text-xs text-slate-500 bg-slate-50 p-3 rounded-xl border border-slate-200/60">
            <span className="font-semibold text-slate-700">
              {language === 'te' ? 'రికార్డ్ అయిన అసలు వాక్యం: ' : 'Original transcript: '}
            </span>
            <span className="italic">"{parseResult.original_transcript}"</span>
          </div>
        )}

        {/* Error notification */}
        {errorMessage && (
          <div className="bg-rose-50 border border-rose-200 text-rose-700 text-xs rounded-xl p-3 flex items-start gap-2">
            <AlertCircle className="w-4 h-4 shrink-0 mt-0.5" />
            <p className="font-semibold">{errorMessage}</p>
          </div>
        )}

        {/* Action Buttons: Confirm vs Cancel */}
        <div className="flex flex-col sm:flex-row gap-2.5 pt-2">
          <button
            onClick={handleConfirm}
            disabled={isSubmitting}
            className="flex-1 inline-flex items-center justify-center gap-2 bg-emerald-600 hover:bg-emerald-700 active:scale-95 disabled:opacity-60 text-white font-bold py-3.5 px-6 rounded-2xl shadow-lg transition"
          >
            {isSubmitting ? (
              <>
                <Loader2 className="w-5 h-5 animate-spin" />
                <span>{language === 'te' ? 'ఖాతాలో నమోదు చేస్తున్నాము...' : 'Saving to SQLite...'}</span>
              </>
            ) : (
              <>
                <CheckCircle className="w-5 h-5" />
                <span>{language === 'te' ? 'ఖాతాలో ఖాయం చేయండి (Confirm)' : 'Confirm & Save to Khata'}</span>
              </>
            )}
          </button>

          <button
            onClick={onCancel}
            disabled={isSubmitting}
            className="inline-flex items-center justify-center gap-1.5 bg-slate-100 hover:bg-slate-200 text-slate-700 font-semibold py-3 px-5 rounded-2xl transition"
          >
            <X className="w-4 h-4" />
            <span>{language === 'te' ? 'రద్దు చేయి' : 'Cancel'}</span>
          </button>
        </div>
      </div>
    </div>
  );
};

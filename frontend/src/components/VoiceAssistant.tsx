import React, { useState, useEffect, useRef } from 'react';
import { 
  Mic, 
  MicOff, 
  Volume2, 
  VolumeX, 
  Play, 
  Send, 
  AlertTriangle, 
  Sparkles, 
  RotateCcw,
  Info,
  Layers,
  HelpCircle,
  CheckCircle2,
  UserCheck
} from 'lucide-react';
import { useLanguage } from '../context/LanguageContext';
import { ListeningState, ParseResult, DemoSample, VoiceQueryResponse, TransactionConfirmResponse } from '../types';
import { 
  isSpeechRecognitionSupported, 
  isSpeechSynthesisSupported, 
  startListening, 
  speakText, 
  DEMO_SAMPLES 
} from '../services/speech';
import { parseTranscriptAPI, queryVoiceBalanceAPI } from '../services/api';
import { ConfirmationCard } from './ConfirmationCard';

interface VoiceAssistantProps {
  onTransactionSaved?: () => void;
}

export const VoiceAssistant: React.FC<VoiceAssistantProps> = ({ onTransactionSaved }) => {
  const { language } = useLanguage();
  
  const [listeningState, setListeningState] = useState<ListeningState>('idle');
  const [transcript, setTranscript] = useState<string>('');
  const [parseResult, setParseResult] = useState<ParseResult | null>(null);
  const [queryResult, setQueryResult] = useState<VoiceQueryResponse | null>(null);
  const [successMessage, setSuccessMessage] = useState<string | null>(null);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [speechSupported, setSpeechSupported] = useState<boolean>(true);
  const [ttsSupported, setTtsSupported] = useState<boolean>(true);
  const [isSpeaking, setIsSpeaking] = useState<boolean>(false);

  const activeListenerRef = useRef<{ stop: () => void } | null>(null);

  useEffect(() => {
    setSpeechSupported(isSpeechRecognitionSupported());
    setTtsSupported(isSpeechSynthesisSupported());
  }, []);

  useEffect(() => {
    return () => {
      activeListenerRef.current?.stop();
    };
  }, []);

  const isBalanceQuery = (text: string) => {
    const lower = text.toLowerCase();
    const queryMarkers = [
      'ఎంత ఇవ్వాలి', 'బాకీ ఎంత', 'బాకి ఎంత', 'బ్యాలెన్స్ ఎంత', 'ఎంత బాకీ',
      'entha balance', 'entha ivvali', 'baaki entha', 'baki entha',
      'how much', 'balance of', 'owe', 'does ramesh owe', 'does suresh owe'
    ];
    return queryMarkers.some(m => lower.includes(m));
  };

  const handleStartListening = () => {
    setErrorMessage(null);
    setParseResult(null);
    setQueryResult(null);
    setSuccessMessage(null);

    if (!speechSupported) {
      setErrorMessage(
        language === 'te'
          ? 'ఈ బ్రౌజర్‌లో మైక్ రికగ్నిషన్ లభ్యం కాలేదు. దయచేసి క్రింద ఉన్న టెక్స్ట్ బాక్స్ లేదా డెమో బటన్లను వాడండి.'
          : 'Speech recognition is not supported in this browser. Please type or use Demo buttons.'
      );
      return;
    }

    setListeningState('listening');

    const listener = startListening({
      language,
      onStart: () => setListeningState('listening'),
      onResult: (text, isFinal) => {
        setTranscript(text);
        if (isFinal) {
          processInput(text);
        }
      },
      onError: (err) => {
        setListeningState('error');
        setErrorMessage(err);
      },
      onEnd: () => {
        if (listeningState === 'listening') {
          setListeningState('idle');
        }
      },
    });

    activeListenerRef.current = listener;
  };

  const handleStopListening = () => {
    activeListenerRef.current?.stop();
    setListeningState('idle');
  };

  const processInput = async (textToProcess: string) => {
    if (!textToProcess.trim()) return;

    setListeningState('processing');
    setErrorMessage(null);
    setSuccessMessage(null);

    // 1. Check if this is a live voice balance inquiry
    if (isBalanceQuery(textToProcess)) {
      try {
        const queryResp = await queryVoiceBalanceAPI(textToProcess, language);
        setQueryResult(queryResp);
        setParseResult(null);
        setListeningState('success');

        const spoken = language === 'te' 
          ? queryResp.spoken_response_te 
          : queryResp.spoken_response_en;
        playAudioPrompt(spoken);
      } catch (err: any) {
        setListeningState('error');
        setErrorMessage(err.message || 'Balance query failed');
      }
      return;
    }

    // 2. Otherwise, treat as transaction parse request
    try {
      const result = await parseTranscriptAPI(textToProcess, language);
      setParseResult(result);
      setQueryResult(null);
      setListeningState('success');

      if (result.status === 'NEEDS_CLARIFICATION') {
        const speechMsg = language === 'te' 
          ? (result.clarification_prompt_te || '') 
          : (result.clarification_prompt_en || '');
        if (speechMsg) playAudioPrompt(speechMsg);
      }
    } catch (err: any) {
      setListeningState('error');
      setErrorMessage(err.message || 'Parse error');
    }
  };

  const playAudioPrompt = async (text: string) => {
    if (!ttsSupported || !text) return;
    setIsSpeaking(true);
    await speakText(text, language);
    setIsSpeaking(false);
  };

  const handleDemoClick = (sample: DemoSample) => {
    setTranscript(sample.text);
    processInput(sample.text);
  };

  const handleTransactionConfirmed = (res: TransactionConfirmResponse) => {
    setSuccessMessage(
      language === 'te'
        ? `ఖాతాలో విజయవంతంగా నమోదు చేయబడింది! (${res.message})`
        : `Transaction persisted to SQLite! (${res.message})`
    );
    setParseResult(null);
    setTranscript('');
    setListeningState('idle');
    onTransactionSaved?.();
  };

  const handleReset = () => {
    handleStopListening();
    setTranscript('');
    setParseResult(null);
    setQueryResult(null);
    setErrorMessage(null);
    setSuccessMessage(null);
    setListeningState('idle');
  };

  return (
    <div className="space-y-6">
      {/* Voice Centerpiece Card */}
      <div className="bg-gradient-to-br from-amber-500 via-amber-600 to-amber-700 rounded-3xl p-5 sm:p-7 text-white shadow-xl relative overflow-hidden">
        {/* Header Badges */}
        <div className="flex flex-wrap items-center justify-between gap-2 mb-4 relative z-10">
          <div className="inline-flex items-center gap-1.5 bg-white/20 backdrop-blur-md px-3 py-1 rounded-full text-xs font-semibold text-amber-50">
            <Sparkles className="w-3.5 h-3.5 text-amber-200" />
            <span>
              {language === 'te' ? 'వాయిస్ బుక్‌కీపింగ్ అసిస్టెంట్' : 'Voice Bookkeeping Assistant'}
            </span>
          </div>

          <div className="flex items-center gap-2">
            {speechSupported ? (
              <span className="inline-flex items-center gap-1 text-[11px] bg-emerald-500/30 text-emerald-100 px-2.5 py-0.5 rounded-full font-medium border border-emerald-400/30">
                <Mic className="w-3 h-3" />
                {language === 'te' ? 'మైక్ సిద్ధంగా ఉంది' : 'Live Speech Ready'}
              </span>
            ) : (
              <span className="inline-flex items-center gap-1 text-[11px] bg-rose-500/30 text-rose-100 px-2.5 py-0.5 rounded-full font-medium border border-rose-400/30">
                <MicOff className="w-3 h-3" />
                {language === 'te' ? 'టెక్స్ట్/డెమో ఫాల్‌బ్యాక్' : 'Fallback Mode'}
              </span>
            )}
          </div>
        </div>

        {/* Browser capability warning banner if unsupported */}
        {!speechSupported && (
          <div className="mb-4 bg-amber-800/60 border border-amber-400/40 rounded-xl p-3 text-xs text-amber-100 flex items-start gap-2">
            <Info className="w-4 h-4 shrink-0 text-amber-300 mt-0.5" />
            <p>
              {language === 'te'
                ? 'గమనిక: ఈ బ్రౌజర్‌లో Web Speech API అందుబాటులో లేదు. దయచేసి క్రింద టైప్ చేయండి లేదా 1-క్లిక్ డెమో శాంపిల్స్ నొక్కండి.'
                : 'Note: Web Speech API is not available in this browser. Please use manual typing or 1-click Demo samples below.'}
            </p>
          </div>
        )}

        {/* Spoken Prompt Instruction */}
        <div className="text-center space-y-1.5 mb-6 relative z-10">
          <h2 className="text-xl sm:text-2xl font-black tracking-tight text-white drop-shadow-sm">
            {listeningState === 'listening'
              ? (language === 'te' ? 'వింటున్నాము... స్పష్టంగా మాట్లాడండి' : 'Listening... Speak clearly now')
              : listeningState === 'processing'
              ? (language === 'te' ? 'విశ్లేషిస్తున్నాము...' : 'Processing...')
              : (language === 'te' ? 'లావాదేవీ లేదా బాకీ ప్రశ్న మాట్లాడటానికి మైక్ నొక్కండి' : 'Tap mic and speak transaction or balance inquiry')}
          </h2>
          <p className="text-xs sm:text-sm text-amber-100/90 max-w-md mx-auto">
            {language === 'te'
              ? 'లావాదేవీ: "రమేష్ కు ₹500 అప్పు" • బాకీ ప్రశ్న: "రమేష్ ఎంత ఇవ్వాలి?"'
              : 'Transaction: "Ramesh owes 500" • Query: "How much does Ramesh owe?"'}
          </p>
        </div>

        {/* Big Animated Microphone Button */}
        <div className="flex flex-col items-center justify-center relative z-10 mb-6">
          <div className="relative">
            {listeningState === 'listening' && (
              <>
                <div className="absolute -inset-4 rounded-full bg-amber-300/30 animate-ping opacity-75" />
                <div className="absolute -inset-8 rounded-full bg-rose-400/20 animate-pulse" />
              </>
            )}

            <button
              onClick={listeningState === 'listening' ? handleStopListening : handleStartListening}
              className={`relative flex items-center justify-center w-24 h-24 sm:w-28 sm:h-28 rounded-full shadow-2xl transition-all duration-300 active:scale-95 border-4 ${
                listeningState === 'listening'
                  ? 'bg-rose-600 text-white border-rose-200 ring-4 ring-rose-400/50 animate-bounce'
                  : 'bg-white text-amber-700 hover:text-amber-800 border-amber-200 hover:shadow-amber-900/30'
              }`}
              aria-label={listeningState === 'listening' ? 'Stop listening' : 'Start voice recognition'}
            >
              {listeningState === 'listening' ? (
                <MicOff className="w-10 h-10 sm:w-12 sm:h-12" />
              ) : (
                <Mic className="w-10 h-10 sm:w-12 sm:h-12" />
              )}
            </button>
          </div>

          <span className="mt-3 text-xs font-semibold uppercase tracking-wider text-amber-100">
            {listeningState === 'listening'
              ? (language === 'te' ? 'ఆపడానికి నొక్కండి' : 'Tap to Stop')
              : (language === 'te' ? 'మాట్లాడటానికి నొక్కండి' : 'Tap to Speak')}
          </span>
        </div>

        {/* Editable Transcript Input Fallback */}
        <div className="bg-white/10 backdrop-blur-md rounded-2xl p-3.5 border border-white/20 relative z-10 space-y-2">
          <div className="flex items-center justify-between text-xs text-amber-100 font-medium">
            <span>
              {language === 'te' ? 'రికార్డ్ అయిన వాక్యం (సవరించవచ్చు):' : 'Spoken / Editable Transcript:'}
            </span>
            {transcript && (
              <button
                onClick={handleReset}
                className="inline-flex items-center gap-1 text-[11px] text-amber-200 hover:text-white"
              >
                <RotateCcw className="w-3 h-3" />
                <span>{language === 'te' ? 'క్లియర్' : 'Clear'}</span>
              </button>
            )}
          </div>

          <div className="flex gap-2">
            <input
              type="text"
              value={transcript}
              onChange={(e) => setTranscript(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === 'Enter') {
                  processInput(transcript);
                }
              }}
              placeholder={
                language === 'te' 
                  ? 'ఇక్కడ టైప్ చేయండి లేదా పై మైక్ నొక్కండి...' 
                  : 'Type transaction or question here...'
              }
              className="flex-1 bg-white text-slate-900 px-3.5 py-2.5 rounded-xl text-sm font-medium placeholder:text-slate-400 focus:outline-none focus:ring-2 focus:ring-amber-300 shadow-inner"
            />
            <button
              onClick={() => processInput(transcript)}
              disabled={!transcript.trim() || listeningState === 'processing'}
              className="inline-flex items-center gap-1.5 bg-amber-900 hover:bg-black disabled:opacity-50 text-white px-4 py-2.5 rounded-xl text-xs font-bold transition shadow"
            >
              <Send className="w-3.5 h-3.5" />
              <span>{language === 'te' ? 'విశ్లేషించు' : 'Parse'}</span>
            </button>
          </div>
        </div>

        {/* Success Alert */}
        {successMessage && (
          <div className="mt-3 bg-emerald-600/95 text-white text-xs rounded-xl p-3 flex items-start gap-2 border border-emerald-300/40">
            <CheckCircle2 className="w-4 h-4 shrink-0 mt-0.5" />
            <p className="font-semibold">{successMessage}</p>
          </div>
        )}

        {/* Error Alert */}
        {errorMessage && (
          <div className="mt-3 bg-rose-600/90 text-white text-xs rounded-xl p-3 flex items-start gap-2 border border-rose-300/40">
            <AlertTriangle className="w-4 h-4 shrink-0 mt-0.5" />
            <p className="font-semibold">{errorMessage}</p>
          </div>
        )}
      </div>

      {/* Voice Balance Inquiry Card (Live SQLite Records) */}
      {queryResult && (
        <div className="bg-white rounded-3xl p-5 sm:p-6 shadow-xl border-2 border-amber-300 space-y-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <div className="p-2 bg-amber-50 text-amber-600 rounded-xl">
                <UserCheck className="w-5 h-5" />
              </div>
              <div>
                <span className="text-[10px] font-bold text-amber-700 uppercase tracking-wider bg-amber-100 px-2 py-0.5 rounded-full">
                  {language === 'te' ? 'లైవ్ బ్యాలెన్స్ విచారణ' : 'Live SQLite Balance Query'}
                </span>
                <h3 className="font-bold text-slate-800 text-base sm:text-lg mt-0.5">
                  {queryResult.customer_name || 'Customer'}
                </h3>
              </div>
            </div>

            {ttsSupported && (
              <button
                onClick={() => {
                  const msg = language === 'te' ? queryResult.spoken_response_te : queryResult.spoken_response_en;
                  playAudioPrompt(msg);
                }}
                className="p-2 bg-slate-100 hover:bg-slate-200 rounded-xl text-slate-700 transition"
                title="Play voice response"
              >
                {isSpeaking ? <VolumeX className="w-4 h-4 animate-pulse text-amber-600" /> : <Volume2 className="w-4 h-4" />}
              </button>
            )}
          </div>

          {queryResult.customer_found ? (
            <div className="space-y-3">
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 bg-amber-50/60 p-4 rounded-2xl border border-amber-200">
                <div>
                  <span className="text-[10px] font-bold text-slate-500 uppercase">
                    {language === 'te' ? 'ప్రస్తుత బాకీ' : 'Current Balance'}
                  </span>
                  <div className="text-2xl font-black text-rose-700 mt-0.5">
                    {queryResult.outstanding_balance_inr}
                  </div>
                </div>

                <div>
                  <span className="text-[10px] font-bold text-slate-500 uppercase">
                    {language === 'te' ? 'మొత్తం అప్పు' : 'Total Credit'}
                  </span>
                  <div className="text-base font-bold text-slate-800 mt-0.5">
                    {queryResult.total_credit_inr}
                  </div>
                </div>

                <div>
                  <span className="text-[10px] font-bold text-slate-500 uppercase">
                    {language === 'te' ? 'మొత్తం జమ' : 'Total Paid'}
                  </span>
                  <div className="text-base font-bold text-emerald-700 mt-0.5">
                    {queryResult.total_payments_inr}
                  </div>
                </div>
              </div>

              {/* Spoken Answer Banner */}
              <div className="p-3 bg-emerald-50 border border-emerald-200 rounded-xl text-xs text-emerald-900 font-semibold flex items-center gap-2">
                <Volume2 className="w-4 h-4 text-emerald-600 shrink-0" />
                <span>
                  {language === 'te' ? queryResult.spoken_response_te : queryResult.spoken_response_en}
                </span>
              </div>
            </div>
          ) : (
            <div className="p-4 bg-slate-50 rounded-2xl border border-slate-200 text-xs text-slate-600">
              {language === 'te' ? queryResult.spoken_response_te : queryResult.spoken_response_en}
            </div>
          )}

          <div className="flex justify-end">
            <button
              onClick={() => setQueryResult(null)}
              className="text-xs text-slate-500 hover:text-slate-800 font-semibold px-3 py-1.5"
            >
              {language === 'te' ? 'మూసివేయి' : 'Dismiss'}
            </button>
          </div>
        </div>
      )}

      {/* Step 2 & 3: Financial Confirmation Card (Prevents Auto-saving) */}
      {parseResult && parseResult.status === 'SUCCESS' && (
        <ConfirmationCard
          parseResult={parseResult}
          onSuccess={handleTransactionConfirmed}
          onCancel={() => setParseResult(null)}
        />
      )}

      {/* Clarification prompt card */}
      {parseResult && parseResult.status === 'NEEDS_CLARIFICATION' && (
        <div className="bg-amber-50 border border-amber-300 rounded-2xl p-4 space-y-2">
          <div className="flex items-center gap-2 text-amber-900 font-bold text-sm">
            <HelpCircle className="w-4 h-4 text-amber-700" />
            <span>{language === 'te' ? 'స్పష్టత అవసరం (Clarification Required)' : 'Clarification Required'}</span>
          </div>
          <p className="text-xs text-amber-800">
            {language === 'te' ? parseResult.clarification_prompt_te : parseResult.clarification_prompt_en}
          </p>
          <div className="flex justify-end">
            <button
              onClick={() => setParseResult(null)}
              className="text-xs text-amber-700 hover:text-amber-900 font-semibold"
            >
              {language === 'te' ? 'రద్దు చేయి' : 'Cancel'}
            </button>
          </div>
        </div>
      )}

      {/* Interactive Demo Mode (Judges can test both transactions & balance queries) */}
      <div className="bg-white rounded-2xl p-5 shadow-sm border border-slate-200/80 space-y-4">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <div className="p-2 bg-amber-50 text-amber-700 rounded-lg">
              <Layers className="w-4 h-4" />
            </div>
            <div>
              <h3 className="font-bold text-slate-800 text-sm sm:text-base">
                {language === 'te' ? 'డెమో శాంపిల్స్ (మైక్ లేకుండా పరీక్షించండి)' : 'Interactive Demo Samples'}
              </h3>
              <p className="text-xs text-slate-500">
                {language === 'te'
                  ? 'లావాదేవీలు మరియు లైవ్ బాకీ విచారణలను 1-క్లిక్‌తో పరీక్షించండి'
                  : 'Test real transaction parsing, confirmations, and live SQLite balance queries'}
              </p>
            </div>
          </div>
        </div>

        {/* Demo Phrase Chips */}
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
          {DEMO_SAMPLES.map((sample) => (
            <button
              key={sample.id}
              onClick={() => handleDemoClick(sample)}
              className="flex items-center justify-between text-left p-3 rounded-xl border border-slate-200 hover:border-amber-400 hover:bg-amber-50/50 active:scale-[0.99] transition group"
            >
              <div className="space-y-0.5">
                <span className="text-[11px] font-bold text-amber-800 block">
                  {sample.label}
                </span>
                <span className="text-xs text-slate-600 group-hover:text-slate-900">
                  "{sample.text}"
                </span>
              </div>
              <Play className="w-4 h-4 text-slate-400 group-hover:text-amber-600 shrink-0 ml-2" />
            </button>
          ))}
        </div>
      </div>
    </div>
  );
};

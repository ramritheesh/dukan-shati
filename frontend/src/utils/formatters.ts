/**
 * Converts integer paise to standard Indian Rupee string.
 * Example: 50000 -> "₹500.00"
 */
export function formatPaiseToINR(paise: number): string {
  const isNegative = paise < 0;
  const absolutePaise = Math.abs(paise);
  const rupees = (absolutePaise / 100).toFixed(2);
  
  // Format with Indian numbering format (e.g., ₹1,23,456.00)
  const [whole, decimal] = rupees.split('.');
  const lastThree = whole.slice(-3);
  const otherNumbers = whole.slice(0, -3);
  const formattedWhole = otherNumbers !== '' 
    ? otherNumbers.replace(/\B(?=(\d{2})+(?!\d))/g, ",") + "," + lastThree 
    : lastThree;

  return `${isNegative ? '-' : ''}₹${formattedWhole}.${decimal}`;
}

/**
 * Converts rupee input string or number to integer paise safely.
 * Example: 500.50 -> 50050
 */
export function parseRupeesToPaise(rupeesInput: string | number): number {
  if (typeof rupeesInput === 'number') {
    return Math.round(rupeesInput * 100);
  }
  const clean = rupeesInput.replace(/[^0-9.]/g, '');
  const parsed = parseFloat(clean);
  if (isNaN(parsed)) return 0;
  return Math.round(parsed * 100);
}

/**
 * Localized labels for kirana accounting terms in Telugu & English
 */
export const UI_STRINGS = {
  te: {
    appTitle: 'దుకాణ్ సాథీ',
    tagline: 'కిరాణా వాయిస్ బుక్‌కీపింగ్ అసిస్టెంట్',
    dashboard: 'డాష్‌బోర్డ్',
    todaySummary: 'ఈ రోజు సారాంశం',
    totalUdhar: 'ఇచ్చిన అప్పు (ఉధార్)',
    totalJama: 'వసూలైన సొమ్ము (జమ)',
    cashSales: 'నగదు అమ్మకాలు',
    recentTransactions: 'ఇటీవలి లావాదేవీలు',
    khataBalances: 'ఖాతా బ్యాలెన్స్‌లు',
    speakPrompt: 'లావాదేవీ మాట్లాడటానికి మైక్ నొక్కండి',
    listening: 'వింటున్నాము... మాట్లాడండి',
    connecting: 'కనెక్ట్ అవుతోంది...',
    connected: 'సర్వర్ ఆన్‌లైన్',
    disconnected: 'సర్వర్ కనెక్ట్ కాలేదు',
    demoModeNotice: 'డెమో మోడ్ / టెక్స్ట్ ఫాల్‌బ్యాక్ సిద్ధంగా ఉంది',
    speechUnsupportedNotice: 'ఈ బ్రౌజర్‌లో మైక్ రికగ్నిషన్ లభ్యం కాకపోతే టెక్స్ట్ లేదా డెమో నొక్కండి',
    confirmTransaction: 'లావాదేవీని నిర్ధారించండి',
    save: 'ఖాతాలో నమోదు చేయండి',
    cancel: 'రద్దు చేయండి',
    customerOwes: 'బాకీ ఉన్నారు',
    customerSettled: 'లెక్క సమానం',
    customerAdvance: 'అడ్వాన్స్ ఉంది',
  },
  en: {
    appTitle: 'Dukan Shati',
    tagline: 'Kirana Voice Bookkeeping Assistant',
    dashboard: 'Dashboard',
    todaySummary: "Today's Summary",
    totalUdhar: 'Credit Given (Udhar)',
    totalJama: 'Payment Received (Jama)',
    cashSales: 'Cash Sales',
    recentTransactions: 'Recent Transactions',
    khataBalances: 'Customer Khata Balances',
    speakPrompt: 'Tap microphone and speak transaction',
    listening: 'Listening... speak now',
    connecting: 'Connecting...',
    connected: 'Server Online',
    disconnected: 'Server Disconnected',
    demoModeNotice: 'Demo Mode / Text Fallback Active',
    speechUnsupportedNotice: 'If voice recognition is unsupported in this browser, use text or demo buttons',
    confirmTransaction: 'Confirm Transaction',
    save: 'Save to Khata',
    cancel: 'Cancel',
    customerOwes: 'Owes Shop',
    customerSettled: 'Settled',
    customerAdvance: 'Advance Paid',
  },
};

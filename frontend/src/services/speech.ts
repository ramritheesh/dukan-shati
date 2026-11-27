import { DemoSample } from '../types';

// Web Speech API interfaces
interface IWindow extends Window {
  SpeechRecognition?: any;
  webkitSpeechRecognition?: any;
}

export function isSpeechRecognitionSupported(): boolean {
  if (typeof window === 'undefined') return false;
  const win = window as unknown as IWindow;
  return !!(win.SpeechRecognition || win.webkitSpeechRecognition);
}

export function isSpeechSynthesisSupported(): boolean {
  return typeof window !== 'undefined' && 'speechSynthesis' in window;
}

export interface SpeechListenOptions {
  language: 'te' | 'en';
  onStart?: () => void;
  onResult: (transcript: string, isFinal: boolean) => void;
  onError: (errorMessage: string) => void;
  onEnd?: () => void;
}

export function startListening(options: SpeechListenOptions): { stop: () => void } {
  if (typeof window === 'undefined') {
    options.onError('Browser does not support SpeechRecognition API');
    return { stop: () => {} };
  }

  const win = window as unknown as IWindow;
  const SpeechRecognitionClass = win.SpeechRecognition || win.webkitSpeechRecognition;

  if (!SpeechRecognitionClass) {
    options.onError('Browser does not support SpeechRecognition API');
    return { stop: () => {} };
  }

  const recognition = new SpeechRecognitionClass();
  recognition.continuous = false;
  recognition.interimResults = true;
  recognition.maxAlternatives = 1;

  // Language mapping: Telugu or Indian English
  recognition.lang = options.language === 'te' ? 'te-IN' : 'en-IN';

  recognition.onstart = () => {
    options.onStart?.();
  };

  recognition.onresult = (event: any) => {
    let interimTranscript = '';
    let finalTranscript = '';

    for (let i = event.resultIndex; i < event.results.length; ++i) {
      if (event.results[i].isFinal) {
        finalTranscript += event.results[i][0].transcript;
      } else {
        interimTranscript += event.results[i][0].transcript;
      }
    }

    if (finalTranscript.trim()) {
      options.onResult(finalTranscript.trim(), true);
    } else if (interimTranscript.trim()) {
      options.onResult(interimTranscript.trim(), false);
    }
  };

  recognition.onerror = (event: any) => {
    let message = 'Speech recognition error';
    switch (event.error) {
      case 'not-allowed':
        message = 'Microphone permission denied. Please allow microphone access in your browser.';
        break;
      case 'no-speech':
        message = 'No speech detected. Please speak clearly into the microphone.';
        break;
      case 'network':
        message = 'Network error during speech recognition. Telugu speech recognition requires internet connectivity in Chrome.';
        break;
      case 'audio-capture':
        message = 'No microphone was found or audio capture failed.';
        break;
      default:
        message = `Speech error: ${event.error || 'unknown'}`;
    }
    options.onError(message);
  };

  recognition.onend = () => {
    options.onEnd?.();
  };

  try {
    recognition.start();
  } catch (err: any) {
    options.onError(`Failed to start recognition: ${err.message || 'unknown'}`);
  }

  return {
    stop: () => {
      try {
        recognition.stop();
      } catch {
        // Ignore if already stopped
      }
    },
  };
}

export function speakText(text: string, language: 'te' | 'en'): Promise<boolean> {
  return new Promise((resolve) => {
    if (!isSpeechSynthesisSupported()) {
      resolve(false);
      return;
    }

    try {
      window.speechSynthesis.cancel(); // Cancel any ongoing speech

      const utterance = new SpeechSynthesisUtterance(text);
      utterance.lang = language === 'te' ? 'te-IN' : 'en-IN';
      utterance.rate = 0.95; // Slightly slower for clear kirana numbers

      // Try to find a matching voice
      const voices = window.speechSynthesis.getVoices();
      const targetLang = language === 'te' ? 'te' : 'en';
      const matchedVoice = voices.find(v => v.lang.startsWith(targetLang));
      if (matchedVoice) {
        utterance.voice = matchedVoice;
      }

      utterance.onend = () => resolve(true);
      utterance.onerror = () => resolve(false);

      window.speechSynthesis.speak(utterance);
    } catch {
      resolve(false);
    }
  });
}

export const DEMO_SAMPLES: DemoSample[] = [
  {
    id: 'te-credit-1',
    label: 'రమేష్ కు ₹500 అప్పు (Telugu Udhar)',
    text: 'రమేష్ కు 500 రూపాయలు అప్పు',
    language: 'te',
    category: 'credit',
  },
  {
    id: 'te-payment-1',
    label: 'సురేష్ ₹200 జమ (Telugu Payment)',
    text: 'సురేష్ 200 జమ',
    language: 'te',
    category: 'payment',
  },
  {
    id: 'roman-udhar',
    label: 'Ramesh ki 500 udhar (Romanized Telugu)',
    text: 'Ramesh ki 500 udhar raayi',
    language: 'te',
    category: 'credit',
  },
  {
    id: 'te-cash-1',
    label: 'నగదు అమ్మకం ₹300 (Cash Sale)',
    text: '300 రూపాయలు నగదు అమ్మకం',
    language: 'te',
    category: 'cash',
  },
  {
    id: 'en-credit-1',
    label: 'Ramesh owes 500 rupees (English Credit)',
    text: 'Ramesh owes 500 rupees',
    language: 'en',
    category: 'credit',
  },
  {
    id: 'query-te-1',
    label: 'రమేష్ ఎంత ఇవ్వాలి? (Telugu Balance Query)',
    text: 'రమేష్ ఎంత ఇవ్వాలి?',
    language: 'te',
    category: 'query',
  },
  {
    id: 'query-en-1',
    label: 'How much does Ramesh owe? (English Query)',
    text: 'How much does Ramesh owe?',
    language: 'en',
    category: 'query',
  },
  {
    id: 'query-roman-1',
    label: 'Ramesh entha balance? (Telugish Query)',
    text: 'Ramesh entha balance unnadu?',
    language: 'te',
    category: 'query',
  },
  {
    id: 'clarify-intent',
    label: 'రమేష్ 500 (Ambiguous Intent)',
    text: 'రమేష్ 500 రూపాయలు',
    language: 'te',
    category: 'clarification',
  },
];

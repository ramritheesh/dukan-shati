import assert from 'node:assert';
import { 
  isSpeechRecognitionSupported, 
  isSpeechSynthesisSupported, 
  startListening, 
  DEMO_SAMPLES 
} from './speech.js';

console.log('Running frontend speech detection and fallback tests...');

// 1. In Node.js environment (no window.SpeechRecognition), detection must accurately report false
assert.strictEqual(
  isSpeechRecognitionSupported(), 
  false, 
  'Should detect unsupported speech recognition in non-browser/node environment'
);

// 2. Test fallback error callback when recognition is called in unsupported environment
let receivedError = '';
const listener = startListening({
  language: 'te',
  onResult: () => {},
  onError: (err) => {
    receivedError = err;
  },
});

assert(
  receivedError.includes('does not support SpeechRecognition'),
  `Expected unsupported browser error message, got: ${receivedError}`
);
assert.strictEqual(typeof listener.stop, 'function');

// 3. Test with simulated window.webkitSpeechRecognition
(global as any).window = {
  webkitSpeechRecognition: class MockRecognition {
    lang = '';
    continuous = false;
    interimResults = false;
    start() {}
    stop() {}
  },
  speechSynthesis: {
    speak() {},
    cancel() {},
    getVoices() { return []; }
  }
};

assert.strictEqual(
  isSpeechRecognitionSupported(),
  true,
  'Should detect speech recognition when webkitSpeechRecognition is available'
);

assert.strictEqual(
  isSpeechSynthesisSupported(),
  true,
  'Should detect speech synthesis when window.speechSynthesis is available'
);

// 4. Verify Demo Samples completeness
assert(DEMO_SAMPLES.length >= 6, 'Should provide at least 6 demo samples for judges');

const categories = new Set(DEMO_SAMPLES.map(s => s.category));
assert(categories.has('credit'), 'Demo samples must contain credit category');
assert(categories.has('payment'), 'Demo samples must contain payment category');
assert(categories.has('cash'), 'Demo samples must contain cash category');
assert(categories.has('clarification'), 'Demo samples must contain clarification category');

const languages = new Set(DEMO_SAMPLES.map(s => s.language));
assert(languages.has('te'), 'Demo samples must contain Telugu');
assert(languages.has('en'), 'Demo samples must contain English');

console.log('✓ All frontend speech and fallback tests passed successfully!');

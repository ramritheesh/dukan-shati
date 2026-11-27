import assert from 'node:assert';
import { formatPaiseToINR, parseRupeesToPaise } from './formatters.js';

console.log('Running frontend formatter unit tests...');

// 1. Exact paise to INR tests
assert.strictEqual(formatPaiseToINR(50000), '₹500.00');
assert.strictEqual(formatPaiseToINR(1250), '₹12.50');
assert.strictEqual(formatPaiseToINR(0), '₹0.00');
assert.strictEqual(formatPaiseToINR(10000000), '₹1,00,000.00');
assert.strictEqual(formatPaiseToINR(-25000), '-₹250.00');

// 2. Rupee to paise parser tests
assert.strictEqual(parseRupeesToPaise(500), 50000);
assert.strictEqual(parseRupeesToPaise('500'), 50000);
assert.strictEqual(parseRupeesToPaise('12.50'), 1250);
assert.strictEqual(parseRupeesToPaise('₹ 1,250.75'), 125075);
assert.strictEqual(parseRupeesToPaise('invalid'), 0);

console.log('✓ All frontend formatter tests passed successfully!');

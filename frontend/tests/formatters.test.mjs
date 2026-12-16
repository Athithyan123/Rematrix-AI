import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import test from 'node:test';
import { fileURLToPath } from 'node:url';

import { DEFAULT_USD_TO_INR_RATE, env } from '../src/config/env.js';
import { convertUsdToInr, formatCurrency, formatINR } from '../src/utils/formatters.js';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const SRC_ROOT = path.resolve(__dirname, '../src');

test('exchange rate defaults to configured positive USD->INR rate', () => {
  assert.equal(DEFAULT_USD_TO_INR_RATE, 85);
  assert.equal(env.usdToInrRate, 85);
});

test('convertUsdToInr converts USD amounts accurately and preserves decimals', () => {
  assert.equal(convertUsdToInr(10), 850);
  assert.equal(convertUsdToInr(12.5), 1062.5);
  assert.equal(convertUsdToInr(8.5), 722.5);
  assert.equal(convertUsdToInr(0.04), 3.4);
  assert.equal(convertUsdToInr(1764.71), 150000.35);
  assert.equal(convertUsdToInr(10, 84.25), 842.5);
});

test('formatINR applies Indian numbering grouping and currency symbol', () => {
  assert.equal(formatINR(1000), '₹1,000.00');
  assert.equal(formatINR(25000), '₹25,000.00');
  assert.equal(formatINR(150000), '₹1,50,000.00');
  assert.equal(formatINR(1250000), '₹12,50,000.00');
  assert.equal(formatINR(1250000.75), '₹12,50,000.75');
});

test('formatCurrency converts USD recovery values to INR with Indian formatting', () => {
  assert.equal(formatCurrency(100), '₹8,500.00');
  assert.equal(formatCurrency(294.12), '₹25,000.20');
  assert.equal(formatCurrency(1764.71), '₹1,50,000.35');
  assert.equal(formatCurrency(14705.89), '₹12,50,000.65');
  assert.equal(formatCurrency(1000, { sourceCurrency: 'INR' }), '₹1,000.00');
});

test('formatCurrency safely handles missing, zero, and invalid inputs', () => {
  assert.equal(formatCurrency(0), '₹0.00');
  assert.equal(formatCurrency(null), '₹0.00');
  assert.equal(formatCurrency(undefined), '₹0.00');
  assert.equal(formatCurrency(''), '₹0.00');
  assert.equal(formatCurrency(Number.NaN), '₹0.00');
  assert.equal(formatCurrency('invalid'), '₹0.00');
});

test('all four specified UI locations use formatCurrency without USD DollarSign icon', () => {
  const adminDashboard = fs.readFileSync(
    path.join(SRC_ROOT, 'pages/portals/AdminDashboardPage.jsx'),
    'utf8'
  );
  const customerDashboard = fs.readFileSync(
    path.join(SRC_ROOT, 'pages/DashboardPage.jsx'),
    'utf8'
  );
  const analysisHistory = fs.readFileSync(
    path.join(SRC_ROOT, 'pages/customer/AnalysisHistoryPage.jsx'),
    'utf8'
  );

  // 1. Admin Dashboard Estimated Recovery Value card & embedded Analysis Records view
  assert.match(adminDashboard, /title:\s*'Estimated Recovery Value'[\s\S]*?formatCurrency\(overview\.estimated_recovery_value_usd\)/);
  assert.match(adminDashboard, /case 'analyses':\s*return <AnalysisHistoryPage \/>;/);

  // 2 & 4. Admin Analysis Records & Customer Analysis History table Recovery value column
  assert.match(analysisHistory, /label="Recovery value"[\s\S]*?formatCurrency\(row\.estimated_value_usd\)/);
  assert.match(analysisHistory, /formatCurrency\(report\.reusability_summary\?\.estimated_recovery_value_usd\)/);

  // 3. Customer Dashboard Estimated Recovery Value card uses formatCurrency and IndianRupee icon
  assert.match(customerDashboard, /title="Estimated Recovery Value"[\s\S]*?value=\{formatCurrency\(summary\.estimated_recovery_value_usd\)\}[\s\S]*?icon=\{IndianRupee\}/);
  assert.doesNotMatch(customerDashboard, /DollarSign/);
});

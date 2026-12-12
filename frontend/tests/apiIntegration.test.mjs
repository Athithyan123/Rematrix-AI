import assert from 'node:assert/strict';
import axios from 'axios';

const API_BASE_URL = process.env.API_BASE_URL || 'http://127.0.0.1:18000/api';

function makePngBuffer() {
  // Valid minimal 1x1 RGB PNG binary
  return Buffer.from(
    '89504e470d0a1a0a0000000d4948445200000001000000010802000000907753de0000000c4944415408d763f8cfc000000301010018dd8db00000000049454e44ae426082',
    'hex'
  );
}

async function runIntegrationChecks() {
  const client = axios.create({
    baseURL: API_BASE_URL,
    timeout: 10000,
  });

  // 1. MongoDB Connectivity & Health Check
  const health = await client.get('/health');
  assert.equal(health.status, 200);
  assert.equal(health.data.database_connected, true);
  assert.ok(health.data.database_detail.startsWith('mongodb_connected:'));
  console.log('[PASS] GET /api/health -> MongoDB connected:', health.data.database_detail);

  // 2. Customer Registration & Login + JWT Auth
  const email = `e2e_${Date.now()}@circuitrevive.org`;
  const regRes = await client.post('/auth/register', {
    full_name: 'Frontend E2E Tester',
    email,
    mobile_number: '+1 555 410 8888',
    password: 'FrontendPass123',
    confirm_password: 'FrontendPass123',
  });
  assert.equal(regRes.status, 201);
  const token = regRes.data.access_token;
  assert.ok(token);

  const authHeaders = { Authorization: `Bearer ${token}` };
  const meRes = await client.get('/auth/me', { headers: authHeaders });
  assert.equal(meRes.status, 200);
  assert.equal(meRes.data.email, email);
  console.log('[PASS] POST /api/auth/register & GET /api/auth/me');

  // 3. Customer Dashboard Summary & Recent Activity
  const summaryRes = await client.get('/dashboard/summary', { headers: authHeaders });
  assert.equal(summaryRes.status, 200);
  assert.equal(summaryRes.data.summary.total_analyses, 0);
  const recentRes = await client.get('/dashboard/recent-activity', { headers: authHeaders });
  assert.equal(recentRes.status, 200);
  console.log('[PASS] GET /api/dashboard/summary & /api/dashboard/recent-activity');

  // 4. E-Waste Image Upload & Retrieval
  const form = new FormData();
  form.append('board_name', 'E2E Test PCB');
  form.append('board_type', 'Motherboards');
  form.append('file', new Blob([makePngBuffer()], { type: 'image/png' }), 'e2e_pcb.png');

  const upRes = await client.post('/uploads', form, {
    headers: { ...authHeaders, 'Content-Type': 'multipart/form-data' },
  });
  assert.equal(upRes.status, 201);
  const imageId = upRes.data.id;
  const analysisId = upRes.data.analysis_id;
  assert.ok(imageId && analysisId);

  const listUp = await client.get('/uploads?page=1&page_size=5', { headers: authHeaders });
  assert.equal(listUp.status, 200);
  assert.equal(listUp.data.total, 1);
  console.log('[PASS] POST /api/uploads & GET /api/uploads');

  // 5. AI Analysis (verifies honest pending-model state when weights absent)
  const anaPost = await client.post(`/analysis/${imageId}`, null, { headers: authHeaders });
  assert.equal(anaPost.status, 200);
  assert.equal(anaPost.data.ai_available, false);
  assert.equal(anaPost.data.detected_count, 0);
  const anaGet = await client.get(`/analysis/${analysisId}`, { headers: authHeaders });
  assert.equal(anaGet.status, 200);
  console.log('[PASS] POST /api/analysis/{image_id} & GET /api/analysis/{analysis_id}');

  // 6. Condition Assessment
  const assessForm = new FormData();
  assessForm.append('component_name', 'DDR4 16GB Stick');
  assessForm.append('component_category', 'RAM');
  assessForm.append('visible_damage_indicators', '[]');
  assessForm.append('physical_inspection', JSON.stringify({ pin_condition: 'INTACT' }));
  assessForm.append('functional_test_info', JSON.stringify({ test_performed: false }));
  const assessRes = await client.post('/assessments/predict', assessForm, {
    headers: { ...authHeaders, 'Content-Type': 'multipart/form-data' },
  });
  assert.equal(assessRes.status, 201);
  assert.equal(assessRes.data.electrical_status, 'NOT_VERIFIED_PHOTO_ONLY');
  console.log('[PASS] POST /api/assessments/predict');

  // 7. Recovery Valuation Estimation & Demonstration Price Catalog
  const refsRes = await client.get('/valuation/references', { headers: authHeaders });
  assert.equal(refsRes.status, 200);
  assert.equal(refsRes.data.length, 10);

  const valRes = await client.post(
    '/valuation/estimate',
    {
      persist: true,
      items: [
        {
          component_name: 'DDR4 16GB Stick',
          component_category: 'RAM',
          quantity: 2,
          physical_condition: 'Good / Intact',
          reusability_assessment: 'Potentially Reusable',
          functional_verification_status: 'TEST_PASSED',
        },
      ],
    },
    { headers: authHeaders }
  );
  assert.equal(valRes.status, 201);
  assert.ok(valRes.data.total_reuse_value_usd > 0);
  assert.equal(valRes.data.is_demonstration_data, true);
  console.log('[PASS] GET /api/valuation/references & POST /api/valuation/estimate');

  // 8. Explainable AI Recommendations
  const recRes = await client.post(`/recommendations/${analysisId}`, {}, { headers: authHeaders });
  assert.equal(recRes.status, 201);
  assert.ok(recRes.data.length >= 1);
  assert.ok(recRes.data[0].shap_feature_importance.length >= 5);
  assert.ok(recRes.data[0].lime_local_explanation.length >= 4);
  const recGet = await client.get(`/recommendations/${analysisId}`, { headers: authHeaders });
  assert.equal(recGet.status, 200);
  console.log('[PASS] POST/GET /api/recommendations/{analysis_id}');

  // 9. Recycler Directory & Paginated History
  const recyclersRes = await client.get('/recyclers?page=1&page_size=10', { headers: authHeaders });
  assert.equal(recyclersRes.status, 200);
  const historyRes = await client.get('/history?page=1&page_size=10', { headers: authHeaders });
  assert.equal(historyRes.status, 200);
  assert.ok(historyRes.data.total >= 3);
  console.log('[PASS] GET /api/recyclers & GET /api/history');

  console.log('ALL FRONTEND-TO-BACKEND LIVE HTTP + MONGODB CHECKS PASSED.');
}

runIntegrationChecks().catch((err) => {
  console.error('Frontend integration check failed:', err?.response?.data || err.message);
  process.exit(1);
});

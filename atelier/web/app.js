const state = {
  niches: [],
  runs: [],
  stats: [],
  nicheFilter: 'all',
  activeRunId: null,
  workbenchRun: null,
  editorTags: [],
  nextUploadIndex: 0,
  nextUploadCandidates: [],
};

const FORMAT_LABELS = {
  printable_planner: 'Printable Planner',
  wall_art: 'Gallery Wall Art',
  spreadsheet: 'Spreadsheet',
  canva_template: 'Canva Template',
};

const STATUS_LABELS = {
  pending_review: 'Pending Review',
  approved: 'Approved',
  draft_pushed: 'Draft Pushed',
  rejected: 'Rejected',
};

function $(id) {
  return document.getElementById(id);
}

function showToast(msg) {
  const el = $('toast');
  el.textContent = msg;
  el.classList.add('show');
  clearTimeout(showToast._timer);
  showToast._timer = setTimeout(() => el.classList.remove('show'), 3200);
}

async function api(path, options = {}) {
  const res = await fetch(path, {
    headers: { 'Content-Type': 'application/json', ...(options.headers || {}) },
    ...options,
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    throw new Error(data.error || `HTTP ${res.status}`);
  }
  return data;
}

function switchView(viewName) {
  document.querySelectorAll('.nav-item').forEach((btn) => {
    btn.classList.toggle('active', btn.dataset.view === viewName);
  });
  document.querySelectorAll('.view').forEach((sec) => {
    sec.classList.toggle('active', sec.id === `view-${viewName}`);
  });
}

function formatBytes(bytes) {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

function escapeHtml(str) {
  return String(str)
    .replaceAll('&', '&amp;')
    .replaceAll('<', '&lt;')
    .replaceAll('>', '&gt;')
    .replaceAll('"', '&quot;');
}

/* ---------- Boot & Health ---------- */
async function refreshAll() {
  const [health, nicheRes, runRes, statRes] = await Promise.all([
    api('/api/health'),
    api('/api/niches'),
    api('/api/runs'),
    api('/api/stats').catch(() => ({ stats: [] })),
  ]);

  $('nav-niche-count').textContent = health.niche_count;
  $('nav-run-count').textContent = health.run_count;
  if ($('nav-stat-count')) $('nav-stat-count').textContent = (statRes.stats || []).length;

  $('status-etsy').innerHTML = health.etsy_configured
    ? '<i class="dot ok"></i>Connected'
    : '<i class="dot muted"></i>Dry-Run';
  $('status-canva').innerHTML = health.canva_configured
    ? '<i class="dot ok"></i>Connected'
    : '<i class="dot muted"></i>Dry-Run';

  const m = health.models || {};
  $('status-openrouter').innerHTML = m.openrouter_configured
    ? '<i class="dot ok"></i>Connected'
    : '<i class="dot muted"></i>Add Key';
  const shortModel = (id) => (id || '').split('/').pop();
  $('label-niche-model').textContent = shortModel(m.niche_model || 'deepseek-chat');
  $('label-copy-model').textContent = shortModel(m.copy_model || 'claude-sonnet-5.5');
  $('label-image-model').textContent = shortModel(m.image_model || 'gemini-image');

  state.niches = nicheRes.niches || [];
  state.runs = runRes.runs || [];
  state.stats = statRes.stats || [];

  renderNiches();
  populateWorkbenchSelect();
  renderQueue();
  renderStats();

  if (!state.activeRunId && state.runs.length > 0) {
    selectRunInReview(state.runs[0].run_id);
  }
}

/* ---------- 01 / Research Desk ---------- */
function newShopVerdict(n) {
  const listings = Number(n.competing_listings_est || 0);
  const price = Number(n.avg_price_usd || 0);
  if (listings <= 5000 && price >= 8.0) {
    return { label: 'Strong First Listing', cls: 'strong', rankBoost: 2.0 };
  }
  if (listings <= 12000) {
    return { label: 'Narrow Further', cls: 'medium', rankBoost: 0.5 };
  }
  return { label: 'Crowded for 0 Rev', cls: 'crowded', rankBoost: -1.5 };
}

function getUploadedKeywordSet() {
  const set = new Set();
  for (const r of state.runs) {
    if (r.status === 'rejected') continue;
    if (r.niche?.keyword) set.add(r.niche.keyword.toLowerCase().trim());
    if (r.brief?.title_concept) set.add(r.brief.title_concept.toLowerCase().trim());
  }
  return set;
}

function computeNextUploadSuggestion() {
  const card = $('next-upload-card');
  if (!card) return;

  const uploadedKeywords = getUploadedKeywordSet();
  const formatCounts = {};
  for (const r of state.runs) {
    if (r.status === 'rejected') continue;
    const pt = r.brief?.product_type || r.niche?.product_type;
    if (pt) formatCounts[pt] = (formatCounts[pt] || 0) + 1;
  }

  const newShopMode = $('chk-new-shop-mode')?.checked ?? true;
  const month = new Date().getMonth() + 1; // 1-12
  const untried = state.niches.filter((n) => !uploadedKeywords.has((n.keyword || '').toLowerCase().trim()));

  if (untried.length === 0) {
    card.classList.add('hidden');
    state.nextUploadCandidates = [];
    return;
  }

  const scored = untried.map((n) => {
    const verdict = newShopVerdict(n);
    const reasons = [];
    let priority = Number(n.opportunity_score || 0);

    if (newShopMode) {
      priority += verdict.rankBoost;
      if (Number(n.competing_listings_est) <= 5000) {
        reasons.push(`low competition (~${Number(n.competing_listings_est).toLocaleString()} listings)`);
      }
    }

    const usedCount = formatCounts[n.product_type] || 0;
    if (usedCount === 0 && state.runs.length > 0) {
      priority += 0.9;
      reasons.push(`diversifies your shop into ${FORMAT_LABELS[n.product_type] || n.product_type}`);
    }

    if (Number(n.avg_price_usd) >= 12) {
      priority += 0.6;
      reasons.push(`healthy $${Number(n.avg_price_usd).toFixed(2)} price point`);
    }

    const seas = (n.seasonality || '').toLowerCase();
    if ((month === 11 || month === 12 || month === 1) && (seas.includes('q1') || seas.includes('tax') || seas.includes('jan'))) {
      priority += 0.8;
      reasons.push('timed right ahead of the Q1 demand surge');
    } else if ((month >= 3 && month <= 5) && (seas.includes('spring') || seas.includes('wedding'))) {
      priority += 0.7;
      reasons.push('aligns with upcoming spring/summer buying');
    }

    if (reasons.length === 0) {
      reasons.push(`highest untouched opportunity score (${Number(n.opportunity_score).toFixed(2)}/10)`);
    }

    const reasonText = `Recommended for Listing #${state.runs.filter((r) => r.status !== 'rejected').length + 1}: ${reasons.join(', ')}.`;
    return { niche: n, priority, reasonText, verdict };
  });

  scored.sort((a, b) => b.priority - a.priority);
  state.nextUploadCandidates = scored;
  if (state.nextUploadIndex >= scored.length) state.nextUploadIndex = 0;

  const pick = scored[state.nextUploadIndex];
  const n = pick.niche;
  const listingNum = state.runs.filter((r) => r.status !== 'rejected').length + 1;

  $('next-upload-eyebrow').textContent =
    `RECOMMENDED NEXT UPLOAD · LISTING #${listingNum} (${state.nextUploadIndex + 1} of ${scored.length})`;
  $('next-upload-title').textContent = n.keyword;
  $('next-upload-reason').textContent = pick.reasonText;
  const fcBadge = n.sales_forecast
    ? `<span>Mo 3 Net: $${n.sales_forecast.month3_net_min_usd}–$${n.sales_forecast.month3_net_max_usd}/mo (${n.sales_forecast.month3_sales_min}–${n.sales_forecast.month3_sales_max} sales)</span>`
    : '';

  $('next-upload-stats').innerHTML = `
    <span class="format-tag">${FORMAT_LABELS[n.product_type] || n.product_type}</span>
    <span class="fit-pill ${pick.verdict.cls}">${pick.verdict.label}</span>
    <span>Price: $${Number(n.avg_price_usd).toFixed(2)}</span>
    <span>Comp: ~${Number(n.competing_listings_est).toLocaleString()}</span>
    <span>Score: ${Number(n.opportunity_score).toFixed(2)}</span>
    ${fcBadge}
  `;

  $('btn-next-cycle').disabled = scored.length <= 1;
  card.classList.remove('hidden');
}

function renderNiches() {
  const tbody = $('niche-tbody');
  const newShopMode = $('chk-new-shop-mode')?.checked ?? true;
  const uploadedKeywords = getUploadedKeywordSet();
  $('new-shop-banner')?.classList.toggle('hidden', !newShopMode);
  computeNextUploadSuggestion();

  let filtered =
    state.nicheFilter === 'all'
      ? [...state.niches]
      : state.niches.filter((n) => n.product_type === state.nicheFilter);

  if (newShopMode) {
    filtered.sort((a, b) => {
      const sa = Number(a.opportunity_score) + newShopVerdict(a).rankBoost;
      const sb = Number(b.opportunity_score) + newShopVerdict(b).rankBoost;
      return sb - sa;
    });
  }

  $('niche-summary-meta').textContent = newShopMode
    ? `${filtered.length} niches ranked for 0-review shop viability`
    : `${filtered.length} niches ranked by composite score`;

  tbody.innerHTML = filtered
    .map((n) => {
      const verdict = newShopVerdict(n);
      const isCreated = uploadedKeywords.has((n.keyword || '').toLowerCase().trim());
      return `
        <tr>
          <td>
            <div class="niche-title">${escapeHtml(n.keyword)}${isCreated ? '<span class="created-badge">In Press</span>' : ''}</div>
            <div class="niche-sub">${escapeHtml(n.notes || n.target_audience)}</div>
          </td>
          <td><span class="format-tag">${FORMAT_LABELS[n.product_type] || n.product_type}</span></td>
          <td class="num">${Number(n.monthly_searches_est).toLocaleString()}</td>
          <td class="num">${Number(n.competing_listings_est).toLocaleString()}</td>
          <td class="num">$${Number(n.avg_price_usd).toFixed(2)}</td>
          <td><span class="fit-pill ${verdict.cls}">${verdict.label}</span></td>
          <td class="num">${
            n.sales_forecast
              ? `<button class="btn-link" style="margin:0;font-family:var(--mono);font-size:12px" data-forecast-niche="${escapeHtml(n.id)}" title="Click to view or refresh DeepSeek forecast">$${Math.round(n.sales_forecast.month3_net_min_usd)}–$${Math.round(n.sales_forecast.month3_net_max_usd)}</button>`
              : `<button class="btn-table" data-forecast-niche="${escapeHtml(n.id)}" title="Estimate Month 1 & Month 3 sales with DeepSeek">Forecast</button>`
          }</td>
          <td class="num"><span class="score-num">${Number(n.opportunity_score).toFixed(2)}</span></td>
          <td>
            <div class="row-actions">
              <button class="btn-table" data-verify-etsy="${escapeHtml(n.keyword)}" title="Verify real competition & Bestseller badges on Etsy.com">Verify ↗</button>
              <button class="btn-table" data-design-niche="${escapeHtml(n.id)}">Press →</button>
              <button class="btn-table-danger" data-delete-niche="${escapeHtml(n.id)}" title="Delete idea" aria-label="Delete idea">×</button>
            </div>
          </td>
        </tr>
      `;
    })
    .join('');

  tbody.querySelectorAll('[data-forecast-niche]').forEach((btn) => {
    btn.addEventListener('click', () => runSalesForecast(btn.dataset.forecastNiche, btn));
  });

  tbody.querySelectorAll('[data-verify-etsy]').forEach((btn) => {
    btn.addEventListener('click', async () => {
      try {
        await api('/api/desktop/open-etsy-search', {
          method: 'POST',
          body: JSON.stringify({ keyword: btn.dataset.verifyEtsy }),
        });
      } catch (err) {
        showToast(err.message);
      }
    });
  });

  tbody.querySelectorAll('[data-design-niche]').forEach((btn) => {
    btn.addEventListener('click', () => {
      const niche = state.niches.find((n) => n.id === btn.dataset.designNiche);
      if (!niche) return;
      $('wb-niche-select').value = niche.id;
      $('wb-type').value = niche.product_type;
      $('wb-title').value = '';
      switchView('workbench');
    });
  });

  tbody.querySelectorAll('[data-delete-niche]').forEach((btn) => {
    btn.addEventListener('click', async () => {
      const id = btn.dataset.deleteNiche;
      try {
        const res = await api(`/api/niches/${encodeURIComponent(id)}`, { method: 'DELETE' });
        state.niches = res.niches || [];
        $('nav-niche-count').textContent = state.niches.length;
        renderNiches();
        populateWorkbenchSelect();
        showToast('Removed idea.');
      } catch (err) {
        showToast(err.message);
      }
    });
  });
}

/* ---------- 02 / Design Press ---------- */
function populateWorkbenchSelect() {
  const sel = $('wb-niche-select');
  const prev = sel.value;
  sel.innerHTML = state.niches
    .map(
      (n) =>
        `<option value="${escapeHtml(n.id)}">${escapeHtml(n.keyword)} (${Number(n.opportunity_score).toFixed(2)})</option>`
    )
    .join('');
  if (prev && state.niches.some((n) => n.id === prev)) {
    sel.value = prev;
  } else if (state.niches[0]) {
    $('wb-type').value = state.niches[0].product_type;
  }
}

function renderWorkbenchProof(run) {
  state.workbenchRun = run;
  $('proof-empty').classList.add('hidden');
  $('proof-loaded').classList.remove('hidden');

  $('proof-edition-code').textContent = run.brief.edition_code;
  $('proof-title').textContent = run.brief.title_concept;

  const mockups = run.assets.filter((a) => a.kind === 'mockup');
  const files = run.assets.filter((a) => a.kind !== 'mockup');

  if (mockups.length > 0) {
    $('proof-main-img').src = `/files/${mockups[0].relative_path}`;
    $('proof-main-img').classList.remove('hidden');
  } else {
    $('proof-main-img').removeAttribute('src');
    $('proof-main-img').classList.add('hidden');
  }

  const thumbs = $('proof-thumbs');
  thumbs.innerHTML = mockups
    .map(
      (m, idx) => `
      <button type="button" class="thumb-btn ${idx === 0 ? 'active' : ''}" data-src="/files/${escapeHtml(m.relative_path)}">
        <img src="/files/${escapeHtml(m.relative_path)}" alt="${escapeHtml(m.name)}" />
      </button>
    `
    )
    .join('');

  thumbs.querySelectorAll('.thumb-btn').forEach((btn) => {
    btn.addEventListener('click', () => {
      thumbs.querySelectorAll('.thumb-btn').forEach((b) => b.classList.remove('active'));
      btn.classList.add('active');
      $('proof-main-img').src = btn.dataset.src;
    });
  });

  $('proof-files').innerHTML = renderFileListItems(files, run.run_id);
  bindNativeFileButtons($('proof-files'));
}

function renderFileListItems(files, runId) {
  return files
    .map(
      (f) => `
      <li>
        <span>${escapeHtml(f.name)}</span>
        <span style="display:inline-flex;align-items:center;gap:6px">
          <span class="mono-meta" style="margin-right:4px">${formatBytes(f.bytes)}</span>
          <button type="button" class="btn-table" data-open-native="${escapeHtml(f.relative_path)}">Open</button>
          <button type="button" class="btn-table-danger" data-delete-asset="${escapeHtml(f.relative_path)}" data-asset-run="${escapeHtml(runId || '')}" title="Delete file" aria-label="Delete file">×</button>
        </span>
      </li>
    `
    )
    .join('');
}

function bindNativeFileButtons(container) {
  container.querySelectorAll('[data-open-native]').forEach((btn) => {
    btn.addEventListener('click', async () => {
      try {
        await api('/api/desktop/open-file', {
          method: 'POST',
          body: JSON.stringify({ relative_path: btn.dataset.openNative }),
        });
      } catch (err) {
        showToast(err.message);
      }
    });
  });

  container.querySelectorAll('[data-delete-asset]').forEach((btn) => {
    btn.addEventListener('click', async () => {
      const runId = btn.dataset.assetRun;
      const rel = btn.dataset.deleteAsset;
      if (!runId || !rel) return;
      await deleteAssetFromRun(runId, rel);
    });
  });
}

async function deleteAssetFromRun(runId, relPath) {
  try {
    const res = await api(`/api/runs/${encodeURIComponent(runId)}/assets?path=${encodeURIComponent(relPath)}`, {
      method: 'DELETE',
    });
    if (res.run) {
      replaceRun(res.run);
      if (state.workbenchRun && state.workbenchRun.run_id === res.run.run_id) {
        renderWorkbenchProof(res.run);
      }
    }
    showToast('Deleted file from edition.');
  } catch (err) {
    showToast(err.message);
  }
}

async function deleteRunById(runId) {
  if (!runId) return;
  try {
    const res = await api(`/api/runs/${encodeURIComponent(runId)}`, { method: 'DELETE' });
    state.runs = res.runs || [];
    $('nav-run-count').textContent = state.runs.length;
    if (state.workbenchRun && state.workbenchRun.run_id === runId) {
      state.workbenchRun = null;
      $('proof-loaded').classList.add('hidden');
      $('proof-empty').classList.remove('hidden');
    }
    if (state.activeRunId === runId) {
      state.activeRunId = state.runs[0]?.run_id || null;
    }
    renderQueue();
    renderNiches();
    if (state.activeRunId) {
      selectRunInReview(state.activeRunId);
    } else {
      $('editor-loaded').classList.add('hidden');
      $('editor-empty').classList.remove('hidden');
    }
    showToast('Deleted edition and its output files.');
  } catch (err) {
    showToast(err.message);
  }
}

async function openBundleFolder(bundleSlug) {
  if (!bundleSlug) return;
  try {
    await api('/api/desktop/open-folder', {
      method: 'POST',
      body: JSON.stringify({ relative_path: bundleSlug }),
    });
  } catch (err) {
    showToast(err.message);
  }
}

/* ---------- 03 / Review & Etsy Desk ---------- */
function renderQueue() {
  const container = $('queue-list');
  if (state.runs.length === 0) {
    container.innerHTML = `<div class="mono-meta" style="padding:12px 4px">No editions generated yet.</div>`;
    return;
  }

  container.innerHTML = state.runs
    .map(
      (r) => `
      <div class="queue-item-wrap">
        <button type="button" class="queue-item ${r.run_id === state.activeRunId ? 'active' : ''}" data-run-id="${escapeHtml(r.run_id)}">
          <div class="queue-item-title">${escapeHtml(r.brief.title_concept)}</div>
          <div class="queue-item-meta">
            <span>${STATUS_LABELS[r.status] || r.status}</span>
            <span>$${Number(r.listing.price_usd).toFixed(2)}</span>
          </div>
        </button>
        <button type="button" class="btn-table-danger" data-delete-run="${escapeHtml(r.run_id)}" title="Delete edition" aria-label="Delete edition">×</button>
      </div>
    `
    )
    .join('');

  container.querySelectorAll('.queue-item').forEach((btn) => {
    btn.addEventListener('click', () => selectRunInReview(btn.dataset.runId));
  });

  container.querySelectorAll('[data-delete-run]').forEach((btn) => {
    btn.addEventListener('click', () => deleteRunById(btn.dataset.deleteRun));
  });
}

function selectRunInReview(runId) {
  const run = state.runs.find((r) => r.run_id === runId);
  if (!run) return;
  state.activeRunId = runId;
  renderQueue();

  $('editor-empty').classList.add('hidden');
  $('editor-loaded').classList.remove('hidden');

  const pill = $('ed-status');
  pill.textContent = STATUS_LABELS[run.status] || run.status;
  pill.className = `status-pill ${run.status}`;
  $('ed-run-id').textContent = `${run.brief.edition_code} · Run ${run.run_id}`;

  const mockups = run.assets.filter((a) => a.kind === 'mockup');
  const files = run.assets.filter((a) => a.kind !== 'mockup');

  $('ed-gallery').innerHTML = mockups
    .map(
      (m) => `
      <div class="gallery-card">
        <a href="/files/${escapeHtml(m.relative_path)}" target="_blank" rel="noopener" title="Open full-size mockup">
          <img src="/files/${escapeHtml(m.relative_path)}" alt="${escapeHtml(m.name)}" />
        </a>
        <button type="button" class="gallery-del" data-delete-mockup="${escapeHtml(m.relative_path)}" title="Delete mockup" aria-label="Delete mockup">×</button>
      </div>
    `
    )
    .join('');

  $('ed-gallery').querySelectorAll('[data-delete-mockup]').forEach((btn) => {
    btn.addEventListener('click', () => deleteAssetFromRun(run.run_id, btn.dataset.deleteMockup));
  });

  $('ed-title').value = run.listing.title;
  $('ed-price').value = Number(run.listing.price_usd).toFixed(2);
  $('ed-description').value = run.listing.description;
  $('ed-ai-disclosure').checked = Boolean(run.listing.include_ai_disclosure);
  state.editorTags = [...run.listing.tags];

  updateTitleCounter();
  updateMarginHint();
  renderTagChips();
  $('ed-files').innerHTML = renderFileListItems(files, run.run_id);
  bindNativeFileButtons($('ed-files'));

  if (run.listing.etsy_listing_id) {
    $('ed-api-output').textContent = `Etsy Draft ID: ${run.listing.etsy_listing_id}\nURL: ${run.listing.etsy_draft_url || ''}`;
  } else {
    $('ed-api-output').textContent = 'Push a draft or create a Canva doc to inspect the exact API payload here.';
  }
}

async function runSalesForecast(nicheId, triggerBtn) {
  if (!nicheId) return;
  const orig = triggerBtn ? triggerBtn.textContent : '';
  if (triggerBtn) {
    triggerBtn.disabled = true;
    triggerBtn.textContent = 'Forecasting...';
  }
  try {
    const new_shop_mode = $('chk-new-shop-mode')?.checked ?? true;
    const res = await api(`/api/niches/${encodeURIComponent(nicheId)}/forecast`, {
      method: 'POST',
      body: JSON.stringify({ new_shop_mode }),
    });
    state.niches = res.niches || state.niches;
    renderNiches();
    showForecastModal(res.niche, res.forecast);
  } catch (err) {
    showToast(err.message);
  } finally {
    if (triggerBtn) {
      triggerBtn.disabled = false;
      triggerBtn.textContent = orig;
    }
  }
}

function showForecastModal(niche, fc) {
  $('fc-source-label').textContent = `EXPECTED SELLING · ${fc.source.toUpperCase()} · CONFIDENCE: ${fc.confidence.toUpperCase()}`;
  $('fc-title').textContent = niche.keyword;
  $('fc-metrics').innerHTML = `
    <div class="fc-stat">
      <div class="fc-stat-label">Month 1 (0-Review Ramp)</div>
      <div class="fc-stat-val">${fc.month1_sales_min}–${fc.month1_sales_max} sales</div>
      <div class="fc-stat-sub">$${fc.month1_net_min_usd.toFixed(0)}–$${fc.month1_net_max_usd.toFixed(0)} net</div>
    </div>
    <div class="fc-stat">
      <div class="fc-stat-label">Month 3 (Indexed)</div>
      <div class="fc-stat-val">${fc.month3_sales_min}–${fc.month3_sales_max} sales/mo</div>
      <div class="fc-stat-sub">$${fc.month3_net_min_usd.toFixed(0)}–$${fc.month3_net_max_usd.toFixed(0)} net/mo</div>
    </div>
    <div class="fc-stat">
      <div class="fc-stat-label">Net Profit / Sale</div>
      <div class="fc-stat-val">$${fc.fees.net_per_sale_usd.toFixed(2)}</div>
      <div class="fc-stat-sub">After $${fc.fees.etsy_fees_usd.toFixed(2)} Etsy fees</div>
    </div>
    <div class="fc-stat">
      <div class="fc-stat-label">Est. Conversion Rate</div>
      <div class="fc-stat-val">${fc.conversion_rate_pct}%</div>
      <div class="fc-stat-sub">First sale: ${escapeHtml(fc.days_to_first_sale)}</div>
    </div>
    <div class="fc-stat">
      <div class="fc-stat-label">Intro Launch Price</div>
      <div class="fc-stat-val">$${fc.launch_price_usd.toFixed(2)}</div>
      <div class="fc-stat-sub">First 5 sales for reviews</div>
    </div>
    <div class="fc-stat">
      <div class="fc-stat-label">Steady-State Price</div>
      <div class="fc-stat-val">$${fc.full_price_usd.toFixed(2)}</div>
      <div class="fc-stat-sub">After 5+ reviews</div>
    </div>
  `;
  $('fc-summary').textContent = fc.summary || '';
  $('fc-tip').textContent = fc.action_tip || '';
  $('fc-risks').innerHTML = (fc.key_risks || [])
    .map((r) => `<li>${escapeHtml(r)}</li>`)
    .join('');
  $('forecast-modal').classList.remove('hidden');
}

/* ---------- 04 / Shop Stats & Feedback Loop ---------- */
function renderStats() {
  const tbody = $('stats-tbody');
  const kpi = $('stats-kpi-strip');
  if (!tbody || !kpi) return;

  const list = state.stats || [];
  if ($('nav-stat-count')) $('nav-stat-count').textContent = list.length;

  const totViews = list.reduce((s, r) => s + Number(r.views || 0), 0);
  const totOrders = list.reduce((s, r) => s + Number(r.orders || 0), 0);
  const totNet = list.reduce((s, r) => s + Number(r.net_profit_usd || 0), 0);
  const avgConv = totViews > 0 ? ((totOrders / totViews) * 100).toFixed(2) : '0.00';

  kpi.innerHTML = `
    <div class="fc-stat">
      <div class="fc-stat-label">Tracked Listings</div>
      <div class="fc-stat-val">${list.length}</div>
      <div class="fc-stat-sub">${totViews.toLocaleString()} total views</div>
    </div>
    <div class="fc-stat">
      <div class="fc-stat-label">Total Orders</div>
      <div class="fc-stat-val">${totOrders}</div>
      <div class="fc-stat-sub">${avgConv}% avg conversion</div>
    </div>
    <div class="fc-stat">
      <div class="fc-stat-label">Est. Net Profit</div>
      <div class="fc-stat-val">$${totNet.toFixed(2)}</div>
      <div class="fc-stat-sub">${totOrders > 0 ? 'Feeding winners into DeepSeek' : 'Log first sales to train DeepSeek'}</div>
    </div>
  `;

  if (list.length === 0) {
    tbody.innerHTML = `<tr><td colspan="8" style="text-align:center;color:var(--muted);padding:32px">No shop stats logged yet. Enter weekly Etsy views/orders above or import your Etsy Shop Stats CSV.</td></tr>`;
    return;
  }

  tbody.innerHTML = list
    .map(
      (s) => `
      <tr>
        <td><div class="niche-title">${escapeHtml(s.title)}</div></td>
        <td class="num">${Number(s.views).toLocaleString()}</td>
        <td class="num">${Number(s.favorites).toLocaleString()} <span class="mono-meta">(${s.fav_rate_pct}%)</span></td>
        <td class="num">${Number(s.orders)}</td>
        <td class="num">${Number(s.conversion_pct).toFixed(2)}%</td>
        <td class="num">$${Number(s.net_profit_usd).toFixed(2)}</td>
        <td><span class="fit-pill ${escapeHtml(s.diagnosis_cls || 'medium')}">${escapeHtml(s.diagnosis)}</span></td>
        <td><button class="btn-table-danger" data-delete-stat="${escapeHtml(s.id)}" title="Delete stat row" aria-label="Delete stat row">×</button></td>
      </tr>
    `
    )
    .join('');

  tbody.querySelectorAll('[data-delete-stat]').forEach((btn) => {
    btn.addEventListener('click', async () => {
      try {
        const res = await api(`/api/stats/${encodeURIComponent(btn.dataset.deleteStat)}`, { method: 'DELETE' });
        state.stats = res.stats || [];
        renderStats();
        showToast('Removed stat row.');
      } catch (err) {
        showToast(err.message);
      }
    });
  });
}

function updateMarginHint() {
  const price = parseFloat($('ed-price')?.value || '0');
  const el = $('ed-margin-hint');
  if (!el || isNaN(price) || price <= 0) return;
  const fees = price * 0.095 + 0.45;
  const net = Math.max(0, price - fees);
  el.textContent = `Est. Etsy fees: $${fees.toFixed(2)} · Net profit: $${net.toFixed(2)}/sale (10/mo = $${(net * 10).toFixed(0)})`;
}

async function copyText(text, label) {
  if (!text) {
    showToast(`Nothing to copy for ${label}.`);
    return;
  }
  try {
    await navigator.clipboard.writeText(text);
    showToast(`Copied ${label} to clipboard.`);
  } catch (_) {
    const ta = document.createElement('textarea');
    ta.value = text;
    document.body.appendChild(ta);
    ta.select();
    document.execCommand('copy');
    ta.remove();
    showToast(`Copied ${label} to clipboard.`);
  }
}

function updateTitleCounter() {
  const len = $('ed-title').value.length;
  $('ed-title-count').textContent = `${len} / 140`;
}

function renderTagChips() {
  $('ed-tag-count').textContent = `${state.editorTags.length} / 13`;
  const box = $('ed-tag-chips');
  box.innerHTML = state.editorTags
    .map(
      (tag, idx) => `
      <span class="tag-chip">
        ${escapeHtml(tag)}
        <button type="button" data-remove-tag="${idx}" aria-label="Remove tag">×</button>
      </span>
    `
    )
    .join('');

  box.querySelectorAll('[data-remove-tag]').forEach((btn) => {
    btn.addEventListener('click', () => {
      state.editorTags.splice(Number(btn.dataset.removeTag), 1);
      renderTagChips();
    });
  });
}

/* ---------- Event Listeners ---------- */
function syncThemeButton() {
  const isDark = document.documentElement.getAttribute('data-theme') === 'dark';
  const btn = $('btn-theme-toggle');
  if (btn) btn.textContent = isDark ? 'Light' : 'Dark';
}

function bindEvents() {
  syncThemeButton();
  $('btn-theme-toggle').addEventListener('click', () => {
    const isDark = document.documentElement.getAttribute('data-theme') === 'dark';
    const next = isDark ? 'light' : 'dark';
    if (next === 'dark') {
      document.documentElement.setAttribute('data-theme', 'dark');
    } else {
      document.documentElement.removeAttribute('data-theme');
    }
    localStorage.setItem('atelier-theme', next);
    syncThemeButton();
  });

  document.querySelectorAll('.nav-item').forEach((btn) => {
    btn.addEventListener('click', () => switchView(btn.dataset.view));
  });

  document.querySelectorAll('#niche-filter .seg').forEach((btn) => {
    btn.addEventListener('click', () => {
      document.querySelectorAll('#niche-filter .seg').forEach((b) => b.classList.remove('active'));
      btn.classList.add('active');
      state.nicheFilter = btn.dataset.type;
      renderNiches();
    });
  });

  $('form-research').addEventListener('submit', async (e) => {
    e.preventDefault();
    const keyword = $('research-keyword').value.trim();
    const product_type = $('research-type').value || null;
    if (!keyword) return;
    try {
      const res = await api('/api/niches/research', {
        method: 'POST',
        body: JSON.stringify({ keyword, product_type }),
      });
      state.niches = res.niches;
      $('nav-niche-count').textContent = state.niches.length;
      $('research-keyword').value = '';
      renderNiches();
      populateWorkbenchSelect();
      showToast(`Scored "${res.idea.keyword}" (${res.idea.opportunity_score}/10)`);
    } catch (err) {
      showToast(err.message);
    }
  });

  $('btn-toggle-csv').addEventListener('click', () => $('csv-drawer').classList.toggle('hidden'));
  $('btn-close-csv').addEventListener('click', () => $('csv-drawer').classList.add('hidden'));
  $('btn-load-sample-csv').addEventListener('click', () => {
    $('csv-input').value =
      'Keyword,Searches,Competition,Price,Type\n' +
      'minimalist habit tracker pdf,15400,6200,6.50,planner\n' +
      'rental property bookkeeping excel,13200,4800,17.90,spreadsheet\n' +
      'nordic line art botanical set,11800,9100,10.00,wall_art';
  });

  $('btn-submit-csv').addEventListener('click', async () => {
    const csv_text = $('csv-input').value.trim();
    if (!csv_text) return;
    try {
      const res = await api('/api/niches/import-csv', {
        method: 'POST',
        body: JSON.stringify({ csv_text }),
      });
      state.niches = res.niches;
      $('nav-niche-count').textContent = state.niches.length;
      $('csv-drawer').classList.add('hidden');
      renderNiches();
      populateWorkbenchSelect();
      showToast(`Imported ${res.imported_count} niche rows.`);
    } catch (err) {
      showToast(err.message);
    }
  });

  // Swatch card selection styling
  document.querySelectorAll('#palette-grid .swatch-card').forEach((card) => {
    card.addEventListener('click', () => {
      document.querySelectorAll('#palette-grid .swatch-card').forEach((c) => c.classList.remove('active'));
      card.classList.add('active');
    });
  });

  $('wb-niche-select').addEventListener('change', () => {
    const niche = state.niches.find((n) => n.id === $('wb-niche-select').value);
    if (niche) $('wb-type').value = niche.product_type;
  });

  $('form-generate').addEventListener('submit', async (e) => {
    e.preventDefault();
    const btn = $('btn-generate');
    btn.disabled = true;
    btn.textContent = 'Pressing Multi-Page Bundle & 2400px PNGs...';
    try {
      const palette = document.querySelector('input[name="palette"]:checked')?.value || 'warm_linen';
      const run = await api('/api/runs/generate', {
        method: 'POST',
        body: JSON.stringify({
          niche_id: $('wb-niche-select').value || null,
          product_type: $('wb-type').value,
          palette,
          custom_title: $('wb-title').value.trim() || null,
          canva_template_url: $('wb-canva-url').value.trim() || null,
          use_ai_blueprint: $('wb-ai-blueprint').checked,
        }),
      });
      state.runs.unshift(run);
      $('nav-run-count').textContent = state.runs.length;
      state.nextUploadIndex = 0;
      renderNiches();
      renderWorkbenchProof(run);
      renderQueue();
      showToast(`Generated ${run.assets.length} files for "${run.brief.title_concept}".`);
    } catch (err) {
      showToast(err.message);
    } finally {
      btn.disabled = false;
      btn.textContent = 'Generate Edition & Mockups';
    }
  });

  $('btn-open-in-review').addEventListener('click', () => {
    if (!state.workbenchRun) return;
    selectRunInReview(state.workbenchRun.run_id);
    switchView('review');
  });

  $('btn-wb-open-folder').addEventListener('click', () => {
    if (state.workbenchRun) openBundleFolder(state.workbenchRun.bundle_slug);
  });

  $('btn-wb-delete-run').addEventListener('click', () => {
    if (state.workbenchRun) deleteRunById(state.workbenchRun.run_id);
  });

  $('btn-ed-open-folder').addEventListener('click', () => {
    const run = state.runs.find((r) => r.run_id === state.activeRunId);
    if (run) openBundleFolder(run.bundle_slug);
  });

  $('btn-delete-run').addEventListener('click', () => {
    if (state.activeRunId) deleteRunById(state.activeRunId);
  });

  $('btn-clear-niches').addEventListener('click', async () => {
    if (state.niches.length === 0) return;
    if (!window.confirm(`Delete all ${state.niches.length} niche ideas from the Research Desk?`)) return;
    try {
      await api('/api/niches', { method: 'DELETE' });
      state.niches = [];
      $('nav-niche-count').textContent = '0';
      renderNiches();
      populateWorkbenchSelect();
      showToast('Cleared all niche ideas.');
    } catch (err) {
      showToast(err.message);
    }
  });

  $('btn-clear-openrouter-key').addEventListener('click', async () => {
    try {
      await api('/api/settings/models', { method: 'DELETE' });
      $('cfg-openrouter-key').value = '';
      await refreshAll();
      showToast('Deleted saved OpenRouter API key.');
    } catch (err) {
      showToast(err.message);
    }
  });

  $('ed-title').addEventListener('input', updateTitleCounter);

  $('btn-copy-title').addEventListener('click', () => copyText($('ed-title').value, 'Etsy Title'));
  $('btn-copy-tags').addEventListener('click', () => copyText(state.editorTags.join(', '), `${state.editorTags.length} Etsy Tags`));
  $('btn-copy-desc').addEventListener('click', () => copyText($('ed-description').value, 'Listing Description'));
  $('btn-copy-pin').addEventListener('click', () => {
    const run = state.runs.find((r) => r.run_id === state.activeRunId);
    if (!run) return;
    const pinTitle = run.listing.pinterest_title || run.brief.title_concept;
    const pinDesc = run.listing.pinterest_description || `${run.brief.title_concept} — Instant Digital Download on Etsy.`;
    const board = run.listing.pinterest_board || 'Etsy Digital Downloads';
    copyText(`TITLE: ${pinTitle}\nBOARD: ${board}\n\n${pinDesc}`, 'Pinterest Pin Copy');
  });

  $('ed-tag-input').addEventListener('keydown', (e) => {
    if (e.key !== 'Enter') return;
    e.preventDefault();
    const val = $('ed-tag-input').value.trim().toLowerCase().slice(0, 20);
    if (!val) return;
    if (state.editorTags.length >= 13) {
      showToast('Etsy allows a maximum of 13 tags.');
      return;
    }
    if (!state.editorTags.includes(val)) {
      state.editorTags.push(val);
      renderTagChips();
    }
    $('ed-tag-input').value = '';
  });

  $('form-listing').addEventListener('submit', async (e) => {
    e.preventDefault();
    if (!state.activeRunId) return;
    try {
      const updated = await api(`/api/runs/${state.activeRunId}/listing`, {
        method: 'PUT',
        body: JSON.stringify({
          title: $('ed-title').value,
          description: $('ed-description').value,
          tags: state.editorTags,
          price_usd: parseFloat($('ed-price').value),
          include_ai_disclosure: $('ed-ai-disclosure').checked,
        }),
      });
      replaceRun(updated);
      showToast('Listing copy saved.');
    } catch (err) {
      showToast(err.message);
    }
  });

  $('btn-approve-run').addEventListener('click', async () => {
    if (!state.activeRunId) return;
    const updated = await api(`/api/runs/${state.activeRunId}/status`, {
      method: 'POST',
      body: JSON.stringify({ status: 'approved' }),
    });
    replaceRun(updated);
    showToast('Edition marked Approved.');
  });

  $('btn-reject-run').addEventListener('click', async () => {
    if (!state.activeRunId) return;
    const updated = await api(`/api/runs/${state.activeRunId}/status`, {
      method: 'POST',
      body: JSON.stringify({ status: 'rejected' }),
    });
    replaceRun(updated);
    showToast('Edition marked Rejected.');
  });

  $('btn-push-etsy').addEventListener('click', async () => {
    if (!state.activeRunId) return;
    const dry_run = $('ed-dry-run').checked;
    try {
      const res = await api(`/api/runs/${state.activeRunId}/push-etsy`, {
        method: 'POST',
        body: JSON.stringify({ dry_run }),
      });
      if (res.run) replaceRun(res.run);
      $('ed-api-output').textContent = JSON.stringify(res.outcome, null, 2);
      showToast(res.outcome.message);
    } catch (err) {
      showToast(err.message);
    }
  });

  $('btn-create-canva').addEventListener('click', async () => {
    if (!state.activeRunId) return;
    try {
      const res = await api(`/api/runs/${state.activeRunId}/create-canva`, {
        method: 'POST',
      });
      if (res.run) replaceRun(res.run);
      $('ed-api-output').textContent = JSON.stringify(res.outcome, null, 2);
      showToast(res.outcome.message);
    } catch (err) {
      showToast(err.message);
    }
  });

  $('chk-new-shop-mode').addEventListener('change', () => {
    state.nextUploadIndex = 0;
    renderNiches();
  });

  $('btn-next-press').addEventListener('click', () => {
    const pick = state.nextUploadCandidates[state.nextUploadIndex];
    if (!pick) return;
    const n = pick.niche;
    $('wb-niche-select').value = n.id;
    $('wb-type').value = n.product_type;
    $('wb-title').value = '';
    const paletteMap = {
      spreadsheet: 'forest_sage',
      wall_art: 'terracotta_clay',
      canva_template: 'warm_linen',
      printable_planner: 'charcoal_editorial',
    };
    const idealPalette = paletteMap[n.product_type] || 'warm_linen';
    const radio = document.querySelector(`input[name="palette"][value="${idealPalette}"]`);
    if (radio) {
      radio.checked = true;
      document.querySelectorAll('#palette-grid .swatch-card').forEach((c) => {
        c.classList.toggle('active', c.contains(radio));
      });
    }
    switchView('workbench');
  });

  $('btn-next-forecast').addEventListener('click', () => {
    const pick = state.nextUploadCandidates[state.nextUploadIndex];
    if (pick) runSalesForecast(pick.niche.id, $('btn-next-forecast'));
  });

  $('btn-close-forecast').addEventListener('click', () => $('forecast-modal').classList.add('hidden'));
  $('ed-price').addEventListener('input', updateMarginHint);

  $('btn-next-verify').addEventListener('click', async () => {
    const pick = state.nextUploadCandidates[state.nextUploadIndex];
    if (!pick) return;
    try {
      await api('/api/desktop/open-etsy-search', {
        method: 'POST',
        body: JSON.stringify({ keyword: pick.niche.keyword }),
      });
    } catch (err) {
      showToast(err.message);
    }
  });

  $('btn-next-cycle').addEventListener('click', () => {
    if (state.nextUploadCandidates.length <= 1) return;
    state.nextUploadIndex = (state.nextUploadIndex + 1) % state.nextUploadCandidates.length;
    computeNextUploadSuggestion();
  });

  $('btn-brainstorm-niches').addEventListener('click', async () => {
    const topic = $('research-keyword').value.trim() || 'small business';
    const product_type = $('research-type').value || null;
    const new_shop_mode = $('chk-new-shop-mode').checked;
    const btn = $('btn-brainstorm-niches');
    btn.disabled = true;
    btn.textContent = 'Brainstorming...';
    try {
      const res = await api('/api/niches/brainstorm', {
        method: 'POST',
        body: JSON.stringify({ topic, product_type, count: 5, new_shop_mode }),
      });
      state.niches = res.niches;
      $('nav-niche-count').textContent = state.niches.length;
      renderNiches();
      populateWorkbenchSelect();
      showToast(`Generated ${res.generated_count} ideas via ${res.provider}.`);
    } catch (err) {
      showToast(err.message);
    } finally {
      btn.disabled = false;
      btn.textContent = 'Brainstorm 5 Ideas (DeepSeek)';
    }
  });

  $('btn-ai-rewrite').addEventListener('click', async () => {
    if (!state.activeRunId) return;
    const btn = $('btn-ai-rewrite');
    btn.disabled = true;
    btn.textContent = 'Rewriting...';
    try {
      const res = await api(`/api/runs/${state.activeRunId}/rewrite-copy`, { method: 'POST', body: '{}' });
      if (res.run) replaceRun(res.run);
      showToast(`Updated listing copy via ${res.models_used.join(' + ')}.`);
    } catch (err) {
      showToast(err.message);
    } finally {
      btn.disabled = false;
      btn.textContent = 'Rewrite (Claude + DeepSeek)';
    }
  });

  async function runImageGen(mode, btn, idleLabel) {
    if (!state.activeRunId) return;
    btn.disabled = true;
    btn.textContent = 'Generating PNG...';
    try {
      const res = await api(`/api/runs/${state.activeRunId}/generate-artwork`, {
        method: 'POST',
        body: JSON.stringify({ mode }),
      });
      if (res.run) replaceRun(res.run);
      $('ed-api-output').textContent = JSON.stringify(res.meta, null, 2);
      showToast(`Added ${mode} generated by ${res.meta.model}.`);
    } catch (err) {
      showToast(err.message);
    } finally {
      btn.disabled = false;
      btn.textContent = idleLabel;
    }
  }

  $('btn-ai-mockup').addEventListener('click', () => runImageGen('mockup', $('btn-ai-mockup'), 'AI Room Mockup'));
  $('btn-ai-art').addEventListener('click', () => runImageGen('illustration', $('btn-ai-art'), 'AI Artwork'));

  $('btn-open-brand').addEventListener('click', async () => {
    const info = await api('/api/settings/brand');
    const b = info.brand || {};
    $('cfg-shop-name').value = b.shop_name || '';
    $('cfg-shop-tagline').value = b.shop_tagline || '';
    $('cfg-shop-url').value = b.shop_url || '';
    $('cfg-shop-email').value = b.shop_email || '';
    $('cfg-shop-coupon').value = b.shop_coupon || 'THANKYOU15';
    $('brand-modal').classList.remove('hidden');
  });
  $('btn-close-brand').addEventListener('click', () => $('brand-modal').classList.add('hidden'));

  $('form-brand').addEventListener('submit', async (e) => {
    e.preventDefault();
    try {
      await api('/api/settings/brand', {
        method: 'POST',
        body: JSON.stringify({
          SHOP_NAME: $('cfg-shop-name').value,
          SHOP_TAGLINE: $('cfg-shop-tagline').value,
          SHOP_URL: $('cfg-shop-url').value,
          SHOP_EMAIL: $('cfg-shop-email').value,
          SHOP_COUPON: $('cfg-shop-coupon').value,
        }),
      });
      $('brand-modal').classList.add('hidden');
      showToast('Shop Brand Kit saved — future PDFs, Canva Access sheets & Pins will use your brand.');
    } catch (err) {
      showToast(err.message);
    }
  });

  $('form-add-stat').addEventListener('submit', async (e) => {
    e.preventDefault();
    try {
      const res = await api('/api/stats', {
        method: 'POST',
        body: JSON.stringify({
          title: $('st-title').value,
          views: parseInt($('st-views').value, 10) || 0,
          favorites: parseInt($('st-favs').value, 10) || 0,
          orders: parseInt($('st-orders').value, 10) || 0,
          revenue_usd: parseFloat($('st-rev').value) || 0,
        }),
      });
      state.stats = res.stats || [];
      $('st-title').value = '';
      renderStats();
      showToast(`Saved stats — diagnosis: ${res.record.diagnosis}`);
    } catch (err) {
      showToast(err.message);
    }
  });

  $('btn-toggle-stats-csv').addEventListener('click', () => $('stats-csv-drawer').classList.toggle('hidden'));
  $('btn-close-stats-csv').addEventListener('click', () => $('stats-csv-drawer').classList.add('hidden'));
  $('btn-submit-stats-csv').addEventListener('click', async () => {
    const csv_text = $('stats-csv-input').value.trim();
    if (!csv_text) return;
    try {
      const res = await api('/api/stats/import-csv', {
        method: 'POST',
        body: JSON.stringify({ csv_text }),
      });
      state.stats = res.stats || [];
      $('stats-csv-drawer').classList.add('hidden');
      renderStats();
      showToast(`Imported ${res.imported_count} listing stat rows.`);
    } catch (err) {
      showToast(err.message);
    }
  });

  $('btn-clear-stats').addEventListener('click', async () => {
    if (state.stats.length === 0) return;
    if (!window.confirm(`Delete all ${state.stats.length} shop stat records?`)) return;
    try {
      await api('/api/stats', { method: 'DELETE' });
      state.stats = [];
      renderStats();
      showToast('Cleared all shop stats.');
    } catch (err) {
      showToast(err.message);
    }
  });

  $('btn-open-models').addEventListener('click', async () => {
    const info = await api('/api/settings/models');
    const m = info.models || {};
    $('cfg-niche-model').value = m.niche_model || 'deepseek/deepseek-chat';
    $('cfg-copy-model').value = m.copy_model || 'anthropic/claude-sonnet-5.5';
    $('cfg-image-model').value = m.image_model || 'google/gemini-2.5-flash-image-preview';
    $('models-modal').classList.remove('hidden');
  });
  $('btn-close-models').addEventListener('click', () => $('models-modal').classList.add('hidden'));

  $('form-models').addEventListener('submit', async (e) => {
    e.preventDefault();
    try {
      await api('/api/settings/models', {
        method: 'POST',
        body: JSON.stringify({
          OPENROUTER_API_KEY: $('cfg-openrouter-key').value,
          OPENROUTER_NICHE_MODEL: $('cfg-niche-model').value,
          OPENROUTER_COPY_MODEL: $('cfg-copy-model').value,
          OPENROUTER_IMAGE_MODEL: $('cfg-image-model').value,
        }),
      });
      $('cfg-openrouter-key').value = '';
      $('models-modal').classList.add('hidden');
      await refreshAll();
      showToast('OpenRouter API key & model routing saved.');
    } catch (err) {
      showToast(err.message);
    }
  });

  $('btn-quit-app').addEventListener('click', async () => {
    try {
      await api('/api/desktop/quit', { method: 'POST', body: '{}' });
    } catch (_) {}
    window.close();
  });

  $('btn-etsy-connect').addEventListener('click', async () => {
    const info = await api('/api/etsy/auth-url');
    $('modal-oauth-url').value = info.authorize_url;
    $('etsy-modal').classList.remove('hidden');
  });
  $('btn-close-modal').addEventListener('click', () => $('etsy-modal').classList.add('hidden'));
}

function replaceRun(updated) {
  const idx = state.runs.findIndex((r) => r.run_id === updated.run_id);
  if (idx >= 0) state.runs[idx] = updated;
  selectRunInReview(updated.run_id);
}

bindEvents();
refreshAll().catch((err) => showToast(`Startup error: ${err.message}`));

const $ = (s) => document.querySelector(s);
const $$ = (s) => [...document.querySelectorAll(s)];
const state = { data: null, period: 10, page: 'overview', map: null };

const num = (v) => (v === null || v === undefined || v === '') ? NaN : Number(v);
const fmt = (v, d = 1) => {
  const n = num(v);
  return Number.isFinite(n) ? n.toFixed(d) : '—';
};
const safe = (v) => String(v ?? '—').replace(/[&<>"']/g, (c) => ({
  '&': '&amp;',
  '<': '&lt;',
  '>': '&gt;',
  '"': '&quot;',
  "'": '&#39;',
}[c]));

function toast(msg) {
  const el = $('#toast');
  if (!el) return;
  el.textContent = msg;
  el.classList.add('show');
  setTimeout(() => el.classList.remove('show'), 2200);
}

function latest() {
  const rows = state.data?.monthly || [];
  return rows.filter((r) => r.date).at(-1) || {};
}

function latestWith(key) {
  const rows = state.data?.monthly || [];
  for (let i = rows.length - 1; i >= 0; i -= 1) {
    if (Number.isFinite(num(rows[i][key]))) return { row: rows[i], prev: rows[i - 1] || {} };
  }
  return { row: {}, prev: {} };
}

function sparkline(values, color) {
  const a = values.filter(Number.isFinite);
  if (a.length < 2) return '';
  const lo = Math.min(...a);
  const hi = Math.max(...a);
  const span = hi - lo || 1;
  const pts = a.map((v, i) => `${i * 72 / (a.length - 1)},${24 - (v - lo) / span * 20}`).join(' ');
  return `<svg class="spark" viewBox="0 0 72 26"><polyline points="${pts}" fill="none" stroke="${color}" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"/></svg>`;
}

function renderKpis() {
  const rows = state.data.monthly || [];
  const cur = latest();
  const { row: cpiRow, prev: cpiPrev } = latestWith('food_cpi_yoy_pct');
  const cpi = num(cpiRow.food_cpi_yoy_pct);
  const delta = cpi - num(cpiPrev.food_cpi_yoy_pct);
  const rain = (state.data.rainfall || []).find((r) => r.region === 'Pakistan' && r.season === 'Rabi');
  const omnibus = state.data.omnibus || [];
  const sig = omnibus.filter((r) => num(r.pvalue_bh) < 0.05).length;
  const vsSarima = (state.data.forecasts || []).filter(
    (r) => r.comparison === 'sarimax_climate_controls_vs_sarima',
  );
  const wins = vsSarima.filter((r) => num(r.p_fdr_bh) < 0.05).length;

  const items = [
    [
      'Food CPI · YoY',
      `${fmt(cpi, 1)}%`,
      Number.isFinite(delta) ? `${delta >= 0 ? '+' : ''}${fmt(delta, 1)} pp` : '—',
      delta <= 0,
      'PBS monthly',
    ],
    [
      'Rabi rainfall response',
      `${fmt(rain?.effect_mm_per_roni_c, 1)} mm`,
      `BH q ${fmt(rain?.pvalue_bh, 3)}`,
      num(rain?.effect_mm_per_roni_c) >= 0,
      'Pakistan · seasonal',
    ],
    [
      'Rainfall signals',
      `${sig}/${omnibus.length}`,
      `${omnibus.length ? Math.round((sig / omnibus.length) * 100) : 0}% significant`,
      sig > 0,
      'BH adjusted · global',
    ],
    [
      'Forecast edge',
      `${wins}/${vsSarima.length}`,
      `${vsSarima.length ? Math.round((wins / vsSarima.length) * 100) : 0}% horizons`,
      wins > 0,
      'vs. SARIMA (BH q < 0.05)',
    ],
  ];

  $('#kpis').innerHTML = items.map((x, i) => `
    <article class="kpi">
      <div class="kpi-label">${x[0]}</div>
      <div class="kpi-row">
        <strong class="kpi-value">${x[1]}</strong>
        <span class="kpi-delta ${x[3] ? 'good' : 'bad'}">${x[2]}</span>
        ${i === 0 ? sparkline(rows.slice(-25).map((r) => num(r.food_cpi_yoy_pct)).filter(Number.isFinite), delta <= 0 ? '#48ae79' : '#d26065') : ''}
      </div>
      <div class="kpi-foot">${x[4]}</div>
    </article>`).join('');

  if (cur.date) {
    $('#latest-date').textContent = new Date(`${cur.date}T00:00:00`).toLocaleDateString('en', { year: 'numeric', month: 'short' });
    $('#footer-date').textContent = cur.date;
  }
}

function filterByPeriod(rows, period) {
  if (!period || !rows.length) return rows;
  const endDate = latest().date || rows.at(-1)?.date;
  if (!endDate) return rows;
  const cutoff = new Date(`${endDate}T00:00:00`);
  cutoff.setFullYear(cutoff.getFullYear() - period);
  return rows.filter((r) => r.date && new Date(`${r.date}T00:00:00`) >= cutoff);
}

function seriesFor(period = state.period) {
  const rows = (state.data?.monthly || []).filter(
    (r) => Number.isFinite(num(r.food_cpi_yoy_pct)) || Number.isFinite(num(r.roni)),
  );
  const cpiRows = rows.filter((r) => Number.isFinite(num(r.food_cpi_yoy_pct)));
  return filterByPeriod(cpiRows, period);
}

function drawChart(svg, rows, keys = [['food_cpi_yoy_pct', '#d26065'], ['roni', '#5488b8']], height = 220) {
  if (!svg) return;
  const w = Math.max(svg.clientWidth || svg.parentElement?.clientWidth || 600, 300);
  const h = height;
  const p = { l: 37, r: keys.length > 1 ? 34 : 12, t: 12, b: 25 };
  const iw = w - p.l - p.r;
  const ih = h - p.t - p.b;
  svg.setAttribute('viewBox', `0 0 ${w} ${h}`);

  if (!rows || !rows.length) {
    svg.innerHTML = `<text x="${w / 2}" y="${h / 2}" text-anchor="middle" fill="#818996" font-size="11" font-family="DM Sans">No observations available for this window.</text>`;
    return;
  }

  let out = '';
  for (let i = 0; i < 4; i += 1) {
    const y = p.t + (ih * i) / 3;
    out += `<line x1="${p.l}" x2="${w - p.r}" y1="${y}" y2="${y}" stroke="#edf0f1"/>`;
  }

  keys.forEach(([key, color], idx) => {
    const valid = rows.map((r, i) => ({ i, v: num(r[key]) })).filter((a) => Number.isFinite(a.v));
    if (!valid.length) return;
    const lo = Math.min(...valid.map((a) => a.v));
    const hi = Math.max(...valid.map((a) => a.v));
    const range = hi - lo || 1;
    const coords = valid.map((a) => ({
      x: p.l + (a.i / Math.max(1, rows.length - 1)) * iw,
      y: p.t + ih - ((a.v - lo) / range) * ih,
    }));
    if (coords.length === 1) {
      out += `<circle cx="${coords[0].x}" cy="${coords[0].y}" r="3" fill="${color}"/>`;
    } else {
      const pts = coords.map((c) => `${c.x},${c.y}`).join(' ');
      out += `<polyline points="${pts}" fill="none" stroke="${color}" stroke-width="1.8" stroke-linejoin="round" stroke-linecap="round"/>`;
    }
    if (idx < 2) {
      for (let i = 0; i < 4; i += 1) {
        const y = p.t + (ih * i) / 3;
        const label = fmt(hi - (range * i) / 3, idx === 1 ? 1 : 0);
        const x = idx === 1 ? w - p.r + 6 : p.l - 7;
        const anchor = idx === 1 ? 'start' : 'end';
        out += `<text x="${x}" y="${y + 3}" text-anchor="${anchor}" fill="#9ba3a8" font-size="9" font-family="IBM Plex Mono">${label}</text>`;
      }
    }
  });

  [0, 0.33, 0.66, 1].forEach((f) => {
    const ix = Math.round(f * (rows.length - 1));
    const r = rows[ix];
    if (r && r.date) {
      out += `<text x="${p.l + f * iw}" y="${h - 5}" text-anchor="middle" fill="#9ba3a8" font-size="9" font-family="IBM Plex Mono">${safe(r.date.slice(0, 4))}</text>`;
    }
  });
  svg.innerHTML = out;
}

function renderChain() {
  const items = [
    ['01', 'Ocean signal', 'RONI · monthly', 'DRIVER', ''],
    ['02', 'Rainfall response', 'Rabi · regional', 'SELECTED', 'green'],
    ['03', 'Agricultural output', 'Yield · production', 'NOT FOUND', 'red'],
    ['04', 'Food prices', 'Commodity · CPI', 'MIXED', 'yellow'],
    ['05', 'Inflation & policy', 'CPI · SBP rate', 'INCONCLUSIVE', 'yellow'],
  ];
  $('#chain').innerHTML = items.map((x) => `
    <div class="chain-item">
      <span class="chain-no">${x[0]}</span>
      <div><div class="chain-title">${x[1]}</div><div class="chain-sub">${x[2]}</div></div>
      <span class="pill ${x[4]}">${x[3]}</span>
    </div>`).join('');
}

function renderPreviews() {
  const rows = (state.data.global || [])
    .filter((r) => r.phase === 'El_Nino' && Number.isFinite(num(r.median_difference_mm)))
    .sort((a, b) => Math.abs(num(b.median_difference_mm)) - Math.abs(num(a.median_difference_mm)))
    .slice(0, 5);

  $('#region-preview').innerHTML = rows.length
    ? rows.map((r) => {
      const v = num(r.median_difference_mm) || 0;
      const w = Math.min(48, Math.abs(v) / 5);
      return `<div class="region-row"><span>${safe(String(r.region).replaceAll('_', ' '))} <small>(${safe(r.season)})</small></span><div class="region-track"><i class="region-bar ${v >= 0 ? 'pos' : 'neg'}" style="width:${w}%"></i></div><span class="region-value">${v >= 0 ? '+' : ''}${fmt(v, 1)} mm</span></div>`;
    }).join('')
    : '<div class="empty">Regional comparisons are not available.</div>';

  const markets = [
    ['Wheat', 'wheat_usd_mt', 'USD / mt'],
    ['Rice', 'rice_usd_mt', 'USD / mt'],
    ['Food CPI', 'food_cpi_yoy_pct', 'YoY %'],
    ['Brent crude', 'brent_oil_usd_bbl', 'USD / bbl'],
  ];
  $('#market-list').innerHTML = markets.map(([n, k, u]) => {
    const { row, prev } = latestWith(k);
    const v = num(row[k]);
    const d = v - num(prev[k]);
    const dStr = Number.isFinite(d) ? `${d >= 0 ? '+' : ''}${fmt(d, 1)}` : '—';
    return `<div class="market-row"><span class="market-name">${n} <small>${u}</small></span><span class="market-value">${fmt(v, 1)}</span><span class="market-change ${d <= 0 ? 'down' : 'up'}">${dStr}</span></div>`;
  }).join('');
}

const pageMeta = {
  overview: ['Overview', 'Signals across a<br><em>changing climate.</em>', 'A connected view of climate drivers, rainfall, agriculture and food-price outcomes across Pakistan and global regions.'],
  explorer: ['Time series', 'Explore the<br><em>monthly record.</em>', 'Compare climate, rainfall and market indicators across the project’s complete monthly series.'],
  forecast: ['Forecasts', 'Model skill &<br><em>climate value.</em>', 'Review registered forecast comparisons and their evidence across prediction horizons.'],
  map: ['Global patterns', 'Regional signals,<br><em>on the map.</em>', 'Explore ENSO-phase rainfall differences across the project’s global study regions.'],
  evidence: ['Evidence', 'What the data<br><em>can support.</em>', 'Follow each link from climate driver to rainfall, production, prices and inflation.'],
  lunar: ['Lunar cycle', 'Cycles in the<br><em>long record.</em>', 'Inspect the registered lunar-cycle time series and its relationship to climate outcomes.'],
};

function tableHTML(rows, cols) {
  if (!rows || !rows.length) return '<div class="empty">No registered records found for this view.</div>';
  return `<div style="overflow:auto"><table class="metric-table"><thead><tr>${cols.map((c) => `<th>${c[1]}</th>`).join('')}</tr></thead><tbody>${rows.slice(0, 45).map((r) => `<tr>${cols.map((c) => `<td class="${c[2] ? 'num' : ''}">${safe(c[3] ? c[3](r[c[0]]) : r[c[0]])}</td>`).join('')}</tr>`).join('')}</tbody></table></div>`;
}

function setPage(page) {
  if (!pageMeta[page]) page = 'overview';
  state.page = page;
  $$('.nav-link').forEach((a) => a.classList.toggle('active', a.dataset.page === page));
  $('#crumb-title').textContent = pageMeta[page][0];
  $('#page-title').innerHTML = pageMeta[page][1];
  $('#page-subtitle').textContent = pageMeta[page][2];
  $('#overview-content').style.display = page === 'overview' ? '' : 'none';
  $('#lower-content').style.display = page === 'overview' ? '' : 'none';
  $('#kpis').style.display = page === 'overview' ? '' : 'none';
  $('#extra-view')?.remove();
  if (page !== 'overview' && state.data) renderExtra(page);
  if (page === 'overview' && state.data) requestAnimationFrame(() => drawChart($('#main-chart'), seriesFor()));
  document.title = `${pageMeta[page][0]} · Climate Domino`;
  location.hash = page;
}

function renderExtra(page) {
  const view = document.createElement('section');
  view.id = 'extra-view';
  view.className = 'detail-view';
  let html = '';

  if (page === 'explorer') {
    html = `
      <article class="detail-card">
        <div class="card-kicker">SERIES EXPLORER</div>
        <h2>Monthly indicators</h2>
        <div class="detail-controls">
          <label for="series-select">Measure</label>
          <select id="series-select">
            <option value="food_cpi_yoy_pct">Food CPI · YoY %</option>
            <option value="roni">ENSO RONI · °C</option>
            <option value="rain_anom_mm">Rainfall anomaly · mm</option>
            <option value="spi_3">Pakistan SPI-3</option>
            <option value="wheat_usd_mt">Wheat price · USD/mt</option>
            <option value="rice_usd_mt">Rice price · USD/mt</option>
            <option value="brent_oil_usd_bbl">Brent crude · USD/bbl</option>
            <option value="policy_rate_pct">Policy rate · %</option>
          </select>
          <label for="series-period">Window</label>
          <select id="series-period">
            <option value="10">10 years</option>
            <option value="5">5 years</option>
            <option value="0">All records</option>
          </select>
        </div>
        <div class="mini-chart"><svg id="extra-chart" width="100%" height="210"></svg></div>
      </article>
      <article class="detail-card">
        <div class="card-kicker">LATEST OBSERVATIONS</div>
        ${tableHTML(state.data.monthly.slice(-12).reverse(), [
          ['date', 'MONTH'],
          ['food_cpi_yoy_pct', 'FOOD CPI · YOY', true, (v) => fmt(v, 1)],
          ['roni', 'RONI', true, (v) => fmt(v, 2)],
          ['wheat_usd_mt', 'WHEAT · USD/MT', true, (v) => fmt(v, 1)],
          ['rain_anom_mm', 'RAIN ANOMALY · MM', true, (v) => fmt(v, 1)],
        ])}
      </article>`;
  } else if (page === 'forecast') {
    const f = state.data.forecasts || [];
    const vsSarima = f.filter((x) => x.comparison === 'sarimax_climate_controls_vs_sarima');
    const vsNaive = f.filter((x) => x.comparison === 'sarimax_climate_controls_vs_seasonal_naive');
    const sarimaWins = vsSarima.filter((x) => num(x.p_fdr_bh) < 0.05).length;
    const naiveWins = vsNaive.filter((x) => num(x.p_fdr_bh) < 0.05).length;
    html = `
      <article class="detail-card">
        <div class="card-kicker">REGISTERED MODEL COMPARISON</div>
        <h2>Climate forecast edge</h2>
        <p>Registered Diebold–Mariano FDR-adjusted comparisons (T-FCST-03). Climate+controls SARIMAX beats seasonal-naive at 1, 3, and 6 months, but does not significantly beat univariate SARIMA at any horizon (q &ge; 0.321).</p>
        <div class="forecast-grid">
          <div class="forecast-model"><small>VS. SARIMA (BH q &lt; 0.05)</small><strong>${sarimaWins}/${vsSarima.length}</strong><small>HORIZONS SIGNIFICANT</small></div>
          <div class="forecast-model"><small>VS. SEASONAL NAIVE</small><strong>${naiveWins}/${vsNaive.length}</strong><small>HORIZONS SIGNIFICANT</small></div>
          <div class="forecast-model"><small>EVIDENCE THRESHOLD</small><strong>q &lt; 0.05</strong><small>BENJAMINI–HOCHBERG</small></div>
        </div>
      </article>
      <article class="detail-card">
        ${tableHTML(f, [
          ['comparison', 'MODEL COMPARISON'],
          ['horizon', 'HORIZON (M)', true],
          ['mean_abs_loss_improvement_pp', 'MAE GAIN · PP', true, (v) => fmt(v, 2)],
          ['p_value', 'RAW p', true, (v) => fmt(v, 4)],
          ['p_fdr_bh', 'FDR q', true, (v) => fmt(v, 4)],
        ])}
      </article>`;
  } else if (page === 'map') {
    const seasons = [...new Set((state.data.global || []).map((r) => r.season).filter(Boolean))].sort();
    html = `
      <article class="detail-card map-card">
        <div class="map-topline">
          <span>ENSO PHASE RAINFALL DIFFERENCE · REGIONAL BOX CENTROIDS</span>
          <div class="detail-controls">
            <select id="map-phase">
              <option value="El_Nino">El Niño vs Neutral</option>
              <option value="La_Nina">La Niña vs Neutral</option>
            </select>
            <select id="map-season">
              <option value="all">All seasons</option>
              ${seasons.map((s) => `<option value="${safe(s)}">${safe(s)}</option>`).join('')}
            </select>
          </div>
        </div>
        <div id="map-canvas" class="map-canvas"></div>
      </article>
      <article class="detail-card">
        <div class="map-legend">Median seasonal rainfall difference (mm) · muted red = below neutral · green = above neutral. Locations show approximate regional box centroids.</div>
      </article>
      <article class="detail-card">
        <div class="card-kicker">REGISTERED REGIONAL DIFFERENCES (T-GLB-04)</div>
        ${tableHTML(state.data.global, [
          ['region', 'REGION'],
          ['season', 'SEASON'],
          ['phase', 'PHASE'],
          ['median_difference_mm', 'MEDIAN Δ · MM', true, (v) => fmt(v, 1)],
          ['pvalue_bh', 'BH q', true, (v) => fmt(v, 3)],
        ])}
      </article>`;
  } else if (page === 'evidence') {
    html = `
      <article class="detail-card">
        <div class="card-kicker">REGISTERED RESEARCH SUMMARY</div>
        <h2>Signals vary across links</h2>
        <p>Selected rainfall associations are observed (Pakistan Rabi rainfall and 3 of 10 global region-seasons). Crop, commodity-price, primary lunar SST, and climate-vs-SARIMA forecast links remain limited or unsupported in tested samples. A complete climate-to-inflation causal chain is not established.</p>
        <div class="chain" id="extra-chain"></div>
      </article>
      <article class="detail-card">
        <div class="card-kicker">GLOBAL ENSO RAINFALL COMPARISONS</div>
        ${tableHTML(state.data.global, [
          ['region', 'REGION'],
          ['season', 'SEASON'],
          ['phase', 'PHASE'],
          ['median_difference_mm', 'MEDIAN Δ · MM', true, (v) => fmt(v, 1)],
          ['pvalue_bh', 'BH q', true, (v) => fmt(v, 3)],
        ])}
      </article>`;
  } else {
    html = `
      <article class="detail-card">
        <div class="card-kicker">LUNAR NODAL CYCLE · MONTHLY</div>
        <h2>Long-cycle indicator and food inflation</h2>
        <div class="legend"><span><i class="dot coral"></i>Food CPI · YoY</span><span><i class="dot ocean"></i>Lunar cycle indicator</span></div>
        <div class="mini-chart"><svg id="extra-chart" width="100%" height="220"></svg></div>
        <p>Exploratory overlay of the registered monthly series; visual co-movement does not establish causality. Primary HadISST Niño 3.4 nodal composite contrast is null (-0.014 °C, BH q = 0.907).</p>
      </article>`;
  }

  view.innerHTML = html;
  $('#overview-content').before(view);

  if (page === 'explorer') {
    const paintExplorer = () => {
      const k = $('#series-select').value;
      const y = Number($('#series-period').value);
      const valid = state.data.monthly.filter((x) => Number.isFinite(num(x[k])));
      const filtered = filterByPeriod(valid, y);
      const color = (k === 'roni' || k === 'spi_3') ? '#5488b8' : '#d26065';
      drawChart($('#extra-chart'), filtered, [[k, color]], 210);
    };
    $('#series-select').onchange = paintExplorer;
    $('#series-period').onchange = paintExplorer;
    requestAnimationFrame(paintExplorer);
  } else if (page === 'lunar') {
    const rows = state.data.monthly.filter(
      (x) => Number.isFinite(num(x.food_cpi_yoy_pct)) && Number.isFinite(num(x.lunar_sin)),
    );
    requestAnimationFrame(() => drawChart($('#extra-chart'), rows, [['food_cpi_yoy_pct', '#d26065'], ['lunar_sin', '#5488b8']], 220));
  } else if (page === 'evidence') {
    const c = $('#chain').cloneNode(true);
    c.id = 'extra-chain';
    $('#extra-chain').replaceWith(c);
  } else if (page === 'map') {
    setupMap();
  }
}

function setupMap() {
  const el = $('#map-canvas');
  if (!window.L) {
    el.innerHTML = '<div class="empty" style="padding:28px">Map library unavailable. The registered comparison table remains available below.</div>';
    return;
  }
  if (state.map) {
    state.map.remove();
    state.map = null;
  }
  const map = L.map(el, { scrollWheelZoom: false }).setView([18, 42], 2);
  state.map = map;
  L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
    attribution: '© OpenStreetMap contributors',
    maxZoom: 8,
  }).addTo(map);

  function paint() {
    map.eachLayer((layer) => {
      if (layer.options?.isPoint) map.removeLayer(layer);
    });
    const phase = $('#map-phase').value;
    const season = $('#map-season').value;
    const rows = (state.data.global || []).filter((r) => r.phase === phase && (season === 'all' || r.season === season));
    const vals = rows.map((r) => Math.abs(num(r.median_difference_mm) || 0));
    const max = Math.max(1, ...vals);
    rows.forEach((r) => {
      const p = state.data.coords[r.region];
      if (!p) return;
      const v = num(r.median_difference_mm) || 0;
      const color = v >= 0 ? '#52a878' : '#d26a6e';
      L.circleMarker([p.lat, p.lon], {
        radius: 7 + (8 * Math.abs(v)) / max,
        color,
        fillColor: color,
        fillOpacity: 0.66,
        weight: 1.5,
        isPoint: true,
      }).bindPopup(
        `<b>${safe(r.region.replaceAll('_', ' '))}</b><br>${safe(r.season)} · ${safe(phase.replace('_', ' '))}<br>Difference: ${fmt(v, 1)} mm<br>BH q: ${fmt(r.pvalue_bh, 3)}`,
      ).addTo(map);
    });
  }

  $('#map-phase').onchange = paint;
  $('#map-season').onchange = paint;
  paint();
  setTimeout(() => map.invalidateSize(), 120);
}

function bind() {
  $$('#navigation .nav-link').forEach((a) => {
    a.onclick = (e) => {
      e.preventDefault();
      setPage(a.dataset.page);
    };
  });
  $$('[data-go]').forEach((a) => {
    a.onclick = () => setPage(a.dataset.go);
  });
  $$('.period').forEach((b) => {
    b.onclick = () => {
      $$('.period').forEach((x) => x.classList.toggle('active', x === b));
      state.period = Number(b.dataset.period);
      if (state.data) drawChart($('#main-chart'), seriesFor());
    };
  });
  $('#refresh').onclick = () => load(true);
  $('#export').onclick = () => {
    if (!state.data) {
      toast('Data not loaded yet');
      return;
    }
    const blob = new Blob([JSON.stringify(state.data, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'climate-domino-dashboard-data.json';
    a.click();
    URL.revokeObjectURL(url);
  };
  window.addEventListener('resize', () => {
    if (state.page === 'overview' && state.data) drawChart($('#main-chart'), seriesFor());
  });
}

async function load(notify = false) {
  if (!$('#page-subtitle').dataset.default) {
    $('#page-subtitle').dataset.default = $('#page-subtitle').textContent;
  }
  renderChain();
  try {
    const res = await fetch('/api/dashboard', { cache: 'no-store' });
    if (!res.ok) throw new Error(`Data endpoint returned ${res.status}`);
    state.data = await res.json();
    if (state.data.error) throw new Error(state.data.error);
    $('#page-subtitle').textContent = $('#page-subtitle').dataset.default;
    renderKpis();
    renderPreviews();
    drawChart($('#main-chart'), seriesFor());
    if (state.page !== 'overview') {
      const p = state.page;
      setPage('overview');
      setPage(p);
    } else if (location.hash && pageMeta[location.hash.slice(1)]) {
      setPage(location.hash.slice(1));
    }
    if (notify) toast('Dashboard data refreshed');
  } catch (err) {
    $('#latest-date').textContent = 'Data unavailable';
    $('#page-subtitle').textContent = `Could not load local project data: ${err.message}. Start the server with ".venv\\Scripts\\python.exe dashboard/web/serve.py".`;
    const msg = `<div class="empty">Unable to load project data (${safe(err.message)}).</div>`;
    if ($('#main-chart')) $('#main-chart').innerHTML = `<text x="20" y="30" fill="#b45c61" font-size="11" font-family="DM Sans">Unable to load /api/dashboard (${safe(err.message)})</text>`;
    if ($('#region-preview')) $('#region-preview').innerHTML = msg;
    if ($('#market-list')) $('#market-list').innerHTML = msg;
    toast('Could not refresh project data');
  }
}

bind();
load();

// ── DASHBOARD MODULE ──────────────────────────

const DS = {
  currentUser: null,
  history: [],
  activeCategory: 'all',
  categories: ['Cardiovascular','Endocrine','Metabolic','Neurological','Respiratory'],
  categoryColors: {
    'Cardiovascular': '#ff3d6b',
    'Endocrine': '#ffd166',
    'Metabolic': '#06d6a0',
    'Neurological': '#7b5ea7',
    'Respiratory': '#118ab2'
  },
  riskMap: {
    'Cardiovascular': 'heart_risk',
    'Endocrine': 'diabetes_risk',
    'Metabolic': 'obesity_risk',
    'Neurological': 'hypertension_risk',
    'Respiratory': 'heart_risk'
  }
};

async function loadDashboard() {
  await loadDashUsers();
  renderDashTimeline([]);
  renderDashNodes(null);
  updateDashStats(null);
  renderLabList();
}

async function loadDashUsers() {
  try {
    const res = await fetch(`${API}/users`);
    const users = await res.json();
    const sel = document.getElementById('dash-user-select');
    if (!sel) return;
    sel.innerHTML = '<option value="">— Select Profile —</option>' +
      users.map(u => `<option value="${u.id}">${u.name}</option>`).join('');
  } catch(e) {}
}

async function onDashUserChange() {
  const uid = document.getElementById('dash-user-select').value;
  if (!uid) { DS.history = []; renderDashNodes(null); renderDashTimeline([]); updateDashStats(null); return; }
  try {
    const res = await fetch(`${API}/history/${uid}`);
    DS.history = await res.json();
    const latest = DS.history[0] || null;
    renderDashNodes(latest);
    renderDashTimeline(DS.history);
    updateDashStats(latest);
    if (latest) animateDashIn();
  } catch(e) {}
}

function updateDashStats(d) {
  const safe = (id, val) => { const el = document.getElementById(id); if (el) el.textContent = val; };
  if (!d) {
    safe('ds-score','—'); safe('ds-heart','—%'); safe('ds-diabetes','—%');
    safe('ds-hypertension','—%'); safe('ds-obesity','—%'); safe('ds-level','No Data');
    return;
  }
  safe('ds-score', d.health_score);
  safe('ds-heart', d.heart_risk + '%');
  safe('ds-diabetes', d.diabetes_risk + '%');
  safe('ds-hypertension', d.hypertension_risk + '%');
  safe('ds-obesity', d.obesity_risk + '%');
  const lv = document.getElementById('ds-level');
  if (lv) {
    lv.textContent = d.risk_level;
    lv.className = 'ds-level-badge ' + (d.risk_level || '').toLowerCase().replace(' ','-');
  }
  // update arc
  const arc = document.getElementById('dash-arc');
  if (arc && d.health_score) {
    const circ = 2 * Math.PI * 54;
    const offset = circ - (d.health_score / 100) * circ;
    const color = d.health_score >= 75 ? '#06d6a0' : d.health_score >= 50 ? '#ffd166' : d.health_score >= 30 ? '#ff8c42' : '#ff3d6b';
    arc.style.strokeDashoffset = offset;
    arc.style.stroke = color;
    document.getElementById('dash-score-num').textContent = d.health_score;
    document.getElementById('dash-score-num').style.color = color;
  }
}

function renderDashNodes(d) {
  const canvas = document.getElementById('dash-node-canvas');
  if (!canvas) return;

  const cat = DS.activeCategory;
  const riskPct = d ? (
    cat === 'Cardiovascular' ? d.heart_risk :
    cat === 'Endocrine' ? d.diabetes_risk :
    cat === 'Metabolic' ? d.obesity_risk :
    cat === 'Neurological' ? d.hypertension_risk :
    cat === 'Respiratory' ? d.heart_risk :
    Math.round((d.heart_risk + d.diabetes_risk + d.hypertension_risk + d.obesity_risk) / 4)
  ) : null;

  const mainColor = DS.categoryColors[cat] || '#00f5d4';
  const primaryLabel = cat === 'all' ? 'Overall Risk' : `${cat} Risk`;
  const riskLabel = riskPct !== null ? (riskPct >= 60 ? 'High Risk' : riskPct >= 35 ? 'Moderate Risk' : 'Low Risk') : 'No Data';
  const riskBg = riskPct !== null ? (riskPct >= 60 ? 'rgba(255,61,107,0.15)' : riskPct >= 35 ? 'rgba(255,140,66,0.15)' : 'rgba(6,214,160,0.15)') : 'rgba(61,96,128,0.15)';
  const riskBorder = riskPct !== null ? (riskPct >= 60 ? 'rgba(255,61,107,0.4)' : riskPct >= 35 ? 'rgba(255,140,66,0.4)' : 'rgba(6,214,160,0.4)') : 'rgba(61,96,128,0.3)';

  const factors = d ? [
    { label: 'Genetics', icon: '🧬', val: d.family_history ? 'High Factor' : 'Low Factor', col: d.family_history ? '#ff8c42' : '#06d6a0', type: 'factor' },
    { label: 'Lab Tests', icon: '🔬', val: '4 markers', col: '#00f5d4', type: 'factor' },
    { label: 'Vitals', icon: '❤️', val: 'BP · BMI', col: '#ff3d6b', type: 'vital' },
    { label: 'Lifestyle', icon: '🏃', val: d.smoker ? 'Smoker' : 'Active', col: d.smoker ? '#ff8c42' : '#06d6a0', type: 'lifestyle' },
  ] : [];

  canvas.innerHTML = `
    <div class="dnc-inner">
      <!-- Connection lines SVG -->
      <svg class="dnc-lines" xmlns="http://www.w3.org/2000/svg">
        <defs>
          <marker id="arr" markerWidth="6" markerHeight="6" refX="3" refY="3" orient="auto">
            <path d="M0,0 L6,3 L0,6 Z" fill="${mainColor}55"/>
          </marker>
        </defs>
        <!-- Lines from factors to center -->
        <line x1="15%" y1="28%" x2="38%" y2="45%" stroke="${mainColor}30" stroke-width="1.5" stroke-dasharray="5,4" marker-end="url(#arr)"/>
        <line x1="85%" y1="28%" x2="62%" y2="45%" stroke="${mainColor}30" stroke-width="1.5" stroke-dasharray="5,4" marker-end="url(#arr)"/>
        <line x1="15%" y1="72%" x2="38%" y2="55%" stroke="${mainColor}30" stroke-width="1.5" stroke-dasharray="5,4" marker-end="url(#arr)"/>
        <line x1="85%" y1="72%" x2="62%" y2="55%" stroke="${mainColor}30" stroke-width="1.5" stroke-dasharray="5,4" marker-end="url(#arr)"/>
        <!-- Consequence line -->
        <line x1="50%" y1="10%" x2="50%" y2="32%" stroke="${mainColor}40" stroke-width="1.5" stroke-dasharray="5,4"/>
      </svg>

      <!-- Consequence node top -->
      <div class="dnode dnode-top">
        <div class="dnode-label-sm">Potential consequence</div>
        <div class="dnode-box" style="border-color:${riskBorder};background:${riskBg};">
          <div class="dnode-icon">⚠️</div>
          <div class="dnode-title">${d ? primaryLabel : 'Awaiting Data'}</div>
          ${d ? `<div class="dnode-factors-line">${riskPct !== null ? riskPct : '—'} factors • ${d.health_score || '—'} score</div>` : ''}
          ${riskPct !== null ? `<div class="dnode-pct-ring">
            <svg width="56" height="56"><circle cx="28" cy="28" r="22" fill="none" stroke="rgba(255,255,255,0.06)" stroke-width="5"/>
            <circle cx="28" cy="28" r="22" fill="none" stroke="${riskPct>=60?'#ff3d6b':riskPct>=35?'#ff8c42':'#06d6a0'}" stroke-width="5" stroke-linecap="round"
              stroke-dasharray="${2*Math.PI*22}" stroke-dashoffset="${2*Math.PI*22 - (riskPct/100)*(2*Math.PI*22)}"
              transform="rotate(-90 28 28)" style="filter:drop-shadow(0 0 6px ${riskPct>=60?'#ff3d6b':riskPct>=35?'#ff8c42':'#06d6a0'}66)"/>
            </svg>
            <div class="dnode-pct-text" style="color:${riskPct>=60?'#ff3d6b':riskPct>=35?'#ff8c42':'#06d6a0'}">${riskPct}%</div>
          </div>` : ''}
        </div>
      </div>

      <!-- Main center node -->
      <div class="dnode dnode-center">
        <div class="dnode-box dnode-main" style="border-color:${mainColor}55;background:linear-gradient(135deg,rgba(14,28,48,0.95),rgba(11,21,37,0.98));">
          <div class="dnode-main-icon" style="color:${mainColor}">🎯</div>
          <div class="dnode-main-title">${primaryLabel}</div>
          <div class="dnode-risk-badge" style="background:${riskBg};border:1px solid ${riskBorder};color:${riskPct!==null?(riskPct>=60?'#ff3d6b':riskPct>=35?'#ff8c42':'#06d6a0'):'#8eafc4'}">
            ${riskLabel}
          </div>
          ${riskPct !== null ? `<div class="dnode-main-pct" style="color:${mainColor}">${riskPct}<span>%</span></div>` : '<div class="dnode-main-pct" style="color:var(--muted)">—</div>'}
        </div>
      </div>

      <!-- Factor nodes -->
      ${factors.map((f, i) => {
        const positions = ['dnode-tl','dnode-tr','dnode-bl','dnode-br'];
        return `<div class="dnode ${positions[i]}">
          <div class="dnode-label-sm">${i < 2 ? 'Real data' : 'Simulation'}</div>
          <div class="dnode-factor-box" style="border-color:${f.col}44;background:rgba(14,28,48,0.9);">
            <div class="dnode-f-top">
              <div class="dnode-f-icon">${f.icon}</div>
              <div>
                <div class="dnode-f-name">${f.label}</div>
                <div class="dnode-f-val" style="color:${f.col}">${f.val}</div>
              </div>
            </div>
            <div class="dnode-f-bar"><div class="dnode-f-fill" style="width:${f.label==='Genetics'?(d&&d.family_history?70:25):f.label==='Lab Tests'?60:f.label==='Vitals'?(d?Math.min(d.heart_risk,100):0):f.label==='Lifestyle'?(d&&d.smoker?80:30):50}%;background:${f.col};box-shadow:0 0 6px ${f.col}66"></div></div>
          </div>
        </div>`;
      }).join('')}

      ${!d ? `<div class="dnc-empty">
        <div style="font-size:48px;margin-bottom:12px;">🔬</div>
        <div style="font-family:var(--font-h);font-size:15px;color:var(--text2);letter-spacing:0.1em;">SELECT A PROFILE TO VISUALIZE RISK</div>
        <div style="font-size:12px;color:var(--muted);margin-top:6px;">Run an analysis first, then view the risk map here</div>
      </div>` : ''}
    </div>`;
}

function renderDashTimeline(history) {
  const wrap = document.getElementById('dash-timeline');
  if (!wrap) return;
  if (!history || !history.length) {
    wrap.innerHTML = `<div class="dtl-empty">No analysis history — run an analysis to see your trend</div>`;
    return;
  }

  const sorted = [...history].reverse().slice(-10);
  const maxW = 600;
  const minS = Math.min(...sorted.map(h => h.health_score));
  const maxS = Math.max(...sorted.map(h => h.health_score));
  const range = Math.max(maxS - minS, 10);

  // Build SVG sparkline
  const pts = sorted.map((h, i) => {
    const x = (i / Math.max(sorted.length - 1, 1)) * 100;
    const y = 100 - ((h.health_score - minS) / range) * 80 - 10;
    return { x, y, h };
  });

  const pathD = pts.map((p, i) => `${i === 0 ? 'M' : 'L'} ${p.x} ${p.y}`).join(' ');
  const areaD = `M ${pts[0].x} 100 ${pts.map(p => `L ${p.x} ${p.y}`).join(' ')} L ${pts[pts.length-1].x} 100 Z`;

  wrap.innerHTML = `
    <div class="dtl-header">
      <span class="dtl-range">Jan – ${new Date().toLocaleString('en',{month:'short'})} ${new Date().getFullYear()}</span>
      <span class="dtl-label">Health Score Trend</span>
    </div>
    <div class="dtl-chart">
      <svg viewBox="0 0 100 100" preserveAspectRatio="none" class="dtl-svg">
        <defs>
          <linearGradient id="tlGrad" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stop-color="#00f5d4" stop-opacity="0.25"/>
            <stop offset="100%" stop-color="#00f5d4" stop-opacity="0"/>
          </linearGradient>
        </defs>
        <path d="${areaD}" fill="url(#tlGrad)"/>
        <path d="${pathD}" fill="none" stroke="#00f5d4" stroke-width="1.5" stroke-linecap="round" vector-effect="non-scaling-stroke" style="filter:drop-shadow(0 0 3px #00f5d4aa)"/>
        ${pts.map((p, i) => `<circle cx="${p.x}" cy="${p.y}" r="1.8" fill="${p.h.health_score >= 70 ? '#06d6a0' : p.h.health_score >= 50 ? '#ffd166' : '#ff3d6b'}" vector-effect="non-scaling-stroke" style="filter:drop-shadow(0 0 3px currentColor)"/>`).join('')}
      </svg>
      <div class="dtl-labels">
        ${sorted.map(h => `<div class="dtl-label-item">${(h.recorded_at||'').slice(5,7)}/${(h.recorded_at||'').slice(8,10)}</div>`).join('')}
      </div>
    </div>
    <div class="dtl-dots">
      ${sorted.slice(-5).map((h, i) => {
        const col = h.health_score >= 70 ? '#06d6a0' : h.health_score >= 50 ? '#ffd166' : '#ff3d6b';
        return `<div class="dtl-dot-item">
          <div class="dtl-dot" style="background:${col};box-shadow:0 0 8px ${col}88"></div>
          <div class="dtl-dot-score" style="color:${col}">${h.health_score}</div>
          <div class="dtl-dot-level">${(h.risk_level||'').slice(0,3)}</div>
        </div>`;
      }).join('')}
    </div>`;
}

function setDashCategory(cat, el) {
  DS.activeCategory = cat;
  document.querySelectorAll('.dash-cat-btn').forEach(b => b.classList.remove('active'));
  el.classList.add('active');
  renderDashNodes(DS.history[0] || null);
}

function renderLabList() {
  const labs = [
    { section: 'Cardiovascular', icon: '❤️', items: [
      { name: 'Lipid Panel', sub: 'LDL · HDL · Triglycerides', dots: ['#ff3d6b','#ffd166','#06d6a0'] },
      { name: 'CRP & ESR', sub: 'Inflammation test', dots: ['#ff8c42','#ffd166','#06d6a0'] },
      { name: 'ECG Markers', sub: 'Cardiac rhythm', dots: ['#06d6a0','#06d6a0','#ffd166'] },
    ]},
    { section: 'Endocrine', icon: '🦋', items: [
      { name: 'HbA1c', sub: 'Avg glucose 3 months', dots: ['#ffd166','#ffd166','#06d6a0'] },
      { name: 'Thyroid Panel', sub: 'TSH · T3 · T4', dots: ['#06d6a0','#06d6a0','#06d6a0'] },
    ]},
    { section: 'Metabolic', icon: '⚗️', items: [
      { name: 'Glucose Fasting', sub: 'Blood sugar test', dots: ['#06d6a0','#ffd166','#ff8c42'] },
      { name: 'Vitamin B12 & Folate', sub: 'Blood test', dots: ['#ffd166','#06d6a0','#06d6a0'] },
    ]},
  ];

  const wrap = document.getElementById('dash-lab-list');
  if (!wrap) return;
  wrap.innerHTML = labs.map(sec => `
    <div class="dlab-section">
      <div class="dlab-sec-head">
        <span>${sec.icon}</span>
        <span>${sec.section}</span>
        <span class="dlab-sec-count">${sec.items.length}</span>
      </div>
      ${sec.items.map(item => `
        <div class="dlab-item">
          <div class="dlab-icon" style="background:${DS.categoryColors[sec.section]}22;color:${DS.categoryColors[sec.section]}">${sec.icon}</div>
          <div class="dlab-info">
            <div class="dlab-name">${item.name}</div>
            <div class="dlab-sub">${item.sub}</div>
          </div>
          <div class="dlab-dots">
            ${item.dots.map(c=>`<div style="width:8px;height:8px;border-radius:50%;background:${c};box-shadow:0 0 4px ${c}88"></div>`).join('')}
          </div>
        </div>`).join('')}
    </div>`).join('');
}

function animateDashIn() {
  document.querySelectorAll('.dnode-box, .dnode-factor-box').forEach((el, i) => {
    el.style.opacity = '0';
    el.style.transform = 'scale(0.9)';
    setTimeout(() => {
      el.style.transition = 'all 0.4s cubic-bezier(0.34,1.56,0.64,1)';
      el.style.opacity = '1';
      el.style.transform = 'scale(1)';
    }, 100 + i * 80);
  });
}

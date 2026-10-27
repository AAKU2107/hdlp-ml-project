/**
 * SynthiX - Machine Learning HLS Architecture Studio
 * Main JavaScript Application (static/js/app.js)
 * =============================================================================
 * Handles:
 * - Application hierarchy state & dynamic 4 sub-options rendering
 * - Real-time NLP intent parsing from custom text
 * - Bidirectional slider <-> number input synchronization
 * - Sub-option auto-population into Optional Hardware Constraints
 * - API invocation for ML inference & timing evaluation (/api/solve)
 * - Stage 1 (Input) to Stage 2 (Results Dashboard) UI transitions
 * - Prominent 1-click Verilog (.v) file download & live RTL viewer
 * - Academic Timing Closure dual report (Train vs Test) in slide-out drawer
 */

(function () {
  'use strict';

  // Global State Store
  const state = {
    applicationsData: {},
    currentMainApp: 'audio',
    currentSubOption: 'speech_enhancement',
    currentFilter: 'AUTO',
    currentVerilogCode: '',
    currentWinnerName: '',
    customTextTimeout: null,
    isEvaluating: false
  };

  // DOM Element References Cache
  const elements = {
    customRequirementInput: null,
    customInputClear: null,
    mainAppDropdown: null,
    taglineDomainName: null,
    taglineDomainDesc: null,
    subOptionsGrid: null,
    subOptionsBadge: null,
    numTargetFreq: null,
    sliderTargetFreq: null,
    labelMaxDelayEquiv: null,
    labelMinFreq: null,
    numLuts: null,
    sliderLuts: null,
    numPower: null,
    sliderPower: null,
    footerPowerMode: null,
    numDelay: null,
    sliderDelay: null,
    btnSolve: null,
    stageInput: null,
    stageAnswer: null,
    answerContent: null,
    scopeSelector: null,
    drawerPanel: null,
    drawerOverlay: null,
    drawerMetricsContent: null,
    toast: null,
    toastMsg: null
  };

  /**
   * Initializes DOM references after page content is loaded
   */
  function cacheElements() {
    elements.customRequirementInput = document.getElementById('customRequirementInput');
    elements.customInputClear = document.getElementById('customInputClear');
    elements.mainAppDropdown = document.getElementById('mainAppDropdown');
    elements.taglineDomainName = document.getElementById('taglineDomainName');
    elements.taglineDomainDesc = document.getElementById('taglineDomainDesc');
    elements.subOptionsGrid = document.getElementById('subOptionsGrid');
    elements.subOptionsBadge = document.getElementById('subOptionsBadge');
    elements.numTargetFreq = document.getElementById('numTargetFreq');
    elements.sliderTargetFreq = document.getElementById('sliderTargetFreq');
    elements.labelMaxDelayEquiv = document.getElementById('labelMaxDelayEquiv');
    elements.labelMinFreq = document.getElementById('labelMinFreq');
    elements.numLuts = document.getElementById('numLuts');
    elements.sliderLuts = document.getElementById('sliderLuts');
    elements.numPower = document.getElementById('numPower');
    elements.sliderPower = document.getElementById('sliderPower');
    elements.footerPowerMode = document.getElementById('footerPowerMode');
    elements.numDelay = document.getElementById('numDelay');
    elements.sliderDelay = document.getElementById('sliderDelay');
    elements.btnSolve = document.getElementById('btnSolve');
    elements.stageInput = document.getElementById('stageInput');
    elements.stageAnswer = document.getElementById('stageAnswer');
    elements.answerContent = document.getElementById('answerContent');
    elements.scopeSelector = document.getElementById('scopeSelector');
    elements.drawerPanel = document.getElementById('drawerPanel');
    elements.drawerOverlay = document.getElementById('drawerOverlay');
    elements.drawerMetricsContent = document.getElementById('drawerMetricsContent');
    elements.toast = document.getElementById('toast');
    elements.toastMsg = document.getElementById('toastMsg');
  }

  /**
   * Fetch hierarchical application metadata from backend
   */
  async function initApplications() {
    try {
      const res = await fetch('/api/applications');
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      state.applicationsData = await res.json();

      // Populate Main Application Dropdown
      if (elements.mainAppDropdown) {
        elements.mainAppDropdown.innerHTML = '';
        Object.keys(state.applicationsData).forEach(key => {
          const app = state.applicationsData[key];
          const opt = document.createElement('option');
          opt.value = key;
          opt.textContent = `${app.icon} ${app.name}`;
          elements.mainAppDropdown.appendChild(opt);
        });

        // Set initial selection
        elements.mainAppDropdown.value = state.currentMainApp;
      }

      updateDomainTagline(state.currentMainApp);
      renderSubOptions(state.currentMainApp);
    } catch (err) {
      console.error('Error fetching application profiles:', err);
      showToast('Could not load application profiles');
    }
  }

  /**
   * Update Domain Tagline Bar below Entry Point
   */
  function updateDomainTagline(appKey) {
    const app = state.applicationsData[appKey];
    if (!app) return;
    if (elements.taglineDomainName) {
      elements.taglineDomainName.textContent = `${app.icon} ${app.name}`;
    }
    if (elements.taglineDomainDesc) {
      elements.taglineDomainDesc.textContent = app.tagline;
    }
    const page2Title = document.getElementById('subOptionsPageTitle');
    if (page2Title) {
      page2Title.textContent = `Sub-Options for ${app.name}`;
    }
  }

  /**
   * Render the 4 Dynamic Sub-Options for the selected Main Application
   */
  function renderSubOptions(appKey) {
    const app = state.applicationsData[appKey];
    if (!app || !app.sub_options || !elements.subOptionsGrid) return;

    elements.subOptionsGrid.innerHTML = '';

    // Verify sub-option exists in the new domain, otherwise select first
    const hasSub = app.sub_options.some(s => s.id === state.currentSubOption);
    if (!hasSub && app.sub_options.length > 0) {
      state.currentSubOption = app.sub_options[0].id;
    }

    app.sub_options.forEach(sub => {
      const isActive = sub.id === state.currentSubOption;
      const box = document.createElement('div');
      box.className = `sub-option-box ${isActive ? 'active' : ''}`;
      box.id = `subBox-${sub.id}`;
      box.setAttribute('role', 'button');
      box.setAttribute('tabindex', '0');
      box.onclick = () => selectSubOption(sub.id);
      box.onkeydown = (e) => {
        if (e.key === 'Enter' || e.key === ' ') {
          e.preventDefault();
          selectSubOption(sub.id);
        }
      };

      box.innerHTML = `
        <div class="sub-box-check-indicator" aria-hidden="true">
          <svg viewBox="0 0 24 24">
            <path fill="none" d="M5 13l4 4L19 7"/>
          </svg>
        </div>
        <div class="sub-box-top">
          <span class="sub-box-icon">${sub.icon}</span>
          <span class="sub-box-topology-pill">${sub.filter_type}</span>
        </div>
        <div class="sub-box-title">${sub.name}</div>
        <div class="sub-box-desc">${sub.description}</div>
        <div class="sub-box-footer">
          <div class="sub-box-spec-row">
            <span>Target Freq:</span>
            <span class="val">${sub.target_freq_mhz} MHz</span>
          </div>
          <div class="sub-box-spec-row">
            <span>Budget:</span>
            <span class="val">&le; ${sub.max_luts} LUT | ${sub.max_power} mW</span>
          </div>
        </div>
      `;
      elements.subOptionsGrid.appendChild(box);
    });

    applySubOptionDefaults(state.currentSubOption);
  }

  /**
   * Handle Sub-Option Click
   */
  function selectSubOption(subId) {
    state.currentSubOption = subId;
    document.querySelectorAll('.sub-option-box').forEach(el => {
      el.classList.toggle('active', el.id === `subBox-${subId}`);
    });
    applySubOptionDefaults(subId);
  }

  /**
   * Auto-populate Optional Hardware Constraints from Sub-Option Defaults
   */
  function applySubOptionDefaults(subId) {
    const app = state.applicationsData[state.currentMainApp];
    if (!app || !app.sub_options) return;
    const sub = app.sub_options.find(s => s.id === subId);
    if (!sub) return;

    // Frequency and Delay
    if (elements.numTargetFreq) elements.numTargetFreq.value = sub.target_freq_mhz;
    if (elements.sliderTargetFreq) elements.sliderTargetFreq.value = Math.round(sub.target_freq_mhz);

    const equivDelay = (1000.0 / sub.target_freq_mhz).toFixed(1);
    if (elements.numDelay) elements.numDelay.value = equivDelay;
    if (elements.sliderDelay) elements.sliderDelay.value = equivDelay;
    if (elements.labelMaxDelayEquiv) elements.labelMaxDelayEquiv.textContent = `Max Delay Limit: ≤ ${equivDelay} ns`;
    if (elements.labelMinFreq) elements.labelMinFreq.textContent = `Equivalent Min Fmax: ${sub.target_freq_mhz} MHz`;

    // Logic LUTs
    if (elements.numLuts) elements.numLuts.value = sub.max_luts;
    if (elements.sliderLuts) elements.sliderLuts.value = sub.max_luts;

    // Power
    if (elements.numPower) elements.numPower.value = sub.max_power;
    if (elements.sliderPower) elements.sliderPower.value = sub.max_power;
    updatePowerModeLabel(sub.max_power);
  }

  function updatePowerModeLabel(val) {
    const p = parseFloat(val);
    const mode = p < 326.0
      ? 'Dynamic Switching Limit (< 326 mW static)'
      : 'Total On-Chip Dissipation (≥ 326 mW static)';
    if (elements.footerPowerMode) {
      elements.footerPowerMode.textContent = mode;
    }
  }

  /**
   * Handle Main Application Dropdown Changes
   */
  function onMainAppDropdownChange() {
    if (!elements.mainAppDropdown) return;
    state.currentMainApp = elements.mainAppDropdown.value;
    updateDomainTagline(state.currentMainApp);
    renderSubOptions(state.currentMainApp);
    if (state.applicationsData[state.currentMainApp]) {
      showToast(`Selected ${state.applicationsData[state.currentMainApp].name}`);
    }
  }

  /**
   * Custom Requirement Text Input Debounce & NLP Resolution
   */
  function setupCustomInputListeners() {
    if (!elements.customRequirementInput) return;

    elements.customRequirementInput.addEventListener('input', (e) => {
      const val = e.target.value.trim();
      if (elements.customInputClear) {
        elements.customInputClear.style.display = val ? 'block' : 'none';
      }

      clearTimeout(state.customTextTimeout);
      if (val.length < 3) return;

      state.customTextTimeout = setTimeout(async () => {
        try {
          const res = await fetch('/api/parse-requirement', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ requirement: val })
          });
          if (!res.ok) return;
          const parsed = await res.json();

          if (parsed.status === 'success' && parsed.main_application) {
            state.currentMainApp = parsed.main_application;
            state.currentSubOption = parsed.sub_option;

            if (elements.mainAppDropdown) {
              elements.mainAppDropdown.value = state.currentMainApp;
            }
            updateDomainTagline(state.currentMainApp);
            renderSubOptions(state.currentMainApp);

            if (parsed.inferred && parsed.inferred.filter_type) {
              selectFilter(parsed.inferred.filter_type);
            }

            showToast(`Mapped: ${state.applicationsData[state.currentMainApp].name} → ${state.currentSubOption}`);
          }
        } catch (err) {
          console.error('NLP parse error:', err);
        }
      }, 350);
    });
  }

  function clearCustomInput() {
    if (elements.customRequirementInput) {
      elements.customRequirementInput.value = '';
      elements.customRequirementInput.focus();
    }
    if (elements.customInputClear) {
      elements.customInputClear.style.display = 'none';
    }
  }

  /**
   * Bidirectional synchronization between sliders and numeric inputs
   */
  function bindSync(slider, num, callback) {
    if (!slider || !num) return;

    slider.addEventListener('input', (e) => {
      num.value = e.target.value;
      if (callback) callback(e.target.value);
    });

    num.addEventListener('input', (e) => {
      slider.value = e.target.value;
      if (callback) callback(e.target.value);
    });
  }

  function setupSliderBindings() {
    bindSync(elements.sliderTargetFreq, elements.numTargetFreq, (val) => {
      const tf = parseFloat(val);
      if (tf > 0) {
        const equivDelay = (1000.0 / tf).toFixed(1);
        if (elements.numDelay) elements.numDelay.value = equivDelay;
        if (elements.sliderDelay) elements.sliderDelay.value = equivDelay;
        if (elements.labelMaxDelayEquiv) elements.labelMaxDelayEquiv.textContent = `Max Delay Limit: ≤ ${equivDelay} ns`;
        if (elements.labelMinFreq) elements.labelMinFreq.textContent = `Equivalent Min Fmax: ${tf.toFixed(1)} MHz`;
      }
    });

    bindSync(elements.sliderLuts, elements.numLuts);
    bindSync(elements.sliderPower, elements.numPower, (val) => {
      updatePowerModeLabel(val);
    });

    bindSync(elements.sliderDelay, elements.numDelay, (val) => {
      const dly = parseFloat(val);
      if (dly > 0) {
        const freq = (1000.0 / dly).toFixed(1);
        if (elements.numTargetFreq) elements.numTargetFreq.value = freq;
        if (elements.sliderTargetFreq) elements.sliderTargetFreq.value = Math.round(freq);
        if (elements.labelMinFreq) elements.labelMinFreq.textContent = `Equivalent Min Fmax: ${freq} MHz`;
        if (elements.labelMaxDelayEquiv) elements.labelMaxDelayEquiv.textContent = `Max Delay Limit: ≤ ${dly.toFixed(1)} ns`;
      }
    });
  }

  /**
   * Filter Topology Selector logic
   */
  function selectFilter(ftype) {
    state.currentFilter = ftype;
    syncScopeButtons(ftype);
  }

  function switchAnswerScope(ftype) {
    state.currentFilter = ftype;
    syncScopeButtons(ftype);
    executeSolver();
  }

  function syncScopeButtons(ftype) {
    document.querySelectorAll('#scopeSelector .scope-pill').forEach(btn => {
      btn.classList.toggle('active', btn.getAttribute('data-filter') === ftype);
    });
    ['ALL', 'LPF', 'HPF', 'BPF'].forEach(t => {
      const el = document.getElementById('tabScope' + t);
      if (el) el.classList.toggle('active', t === ftype);
    });
  }

  /**
   * View / Stage Switching
   */
  /**
   * Multi-Step Page Navigation
   * @param {number} stepNumber - Step index from 1 to 4
   */
  function goToStep(stepNumber) {
    const totalSteps = 4;
    if (stepNumber < 1 || stepNumber > totalSteps) return;

    // Toggle active state for step pages
    for (let i = 1; i <= totalSteps; i++) {
      const page = document.getElementById(`pageStep${i}`);
      if (page) {
        page.classList.toggle('active', i === stepNumber);
      }

      // Update navbar stepper indicators
      const indicator = document.getElementById(`stepIndicator-${i}`);
      if (indicator) {
        indicator.classList.toggle('active', i === stepNumber);
        indicator.classList.toggle('completed', i < stepNumber);
      }

      // Update stepper connectors
      const connector = document.getElementById(`stepConnector-${i}`);
      if (connector) {
        connector.classList.toggle('active', i < stepNumber);
      }
    }

    // Smooth scroll to top of main area
    window.scrollTo({ top: 0, behavior: 'smooth' });
  }

  function showInputStage() {
    goToStep(1);
  }

  function showAnswerStage() {
    goToStep(4);
  }

  /**
   * Hamburger Drawer Controls
   */
  function toggleDrawer() {
    const isOpen = elements.drawerPanel && elements.drawerPanel.classList.contains('open');
    if (isOpen) {
      closeDrawer();
    } else {
      if (elements.drawerPanel) elements.drawerPanel.classList.add('open');
      if (elements.drawerOverlay) elements.drawerOverlay.classList.add('open');
      loadMetricsInDrawer();
    }
  }

  function closeDrawer() {
    if (elements.drawerPanel) elements.drawerPanel.classList.remove('open');
    if (elements.drawerOverlay) elements.drawerOverlay.classList.remove('open');
  }

  /**
   * Execute Solver (Submitting the wireframe form)
   */
  async function executeSolver() {
    if (state.isEvaluating) return;
    state.isEvaluating = true;

    const customReq = elements.customRequirementInput ? elements.customRequirementInput.value.trim() : '';
    const maxLuts = elements.numLuts ? elements.numLuts.value : '';
    const maxPower = elements.numPower ? elements.numPower.value : '';
    const maxDelay = elements.numDelay ? elements.numDelay.value : '';
    const targetFreq = elements.numTargetFreq ? elements.numTargetFreq.value : '';

    if (elements.btnSolve) {
      elements.btnSolve.innerHTML = `<span style="display:inline-block; animation: spin 1s linear infinite;">⟳</span> Evaluating Hardware Architectures...`;
    }

    try {
      const payload = {
        custom_requirement: customReq,
        main_application: state.currentMainApp,
        sub_option: state.currentSubOption,
        max_luts: maxLuts,
        max_power: maxPower,
        max_delay: maxDelay,
        target_freq_mhz: targetFreq,
        filter_type: state.currentFilter,
        clock_ns: 10.0
      };

      const res = await fetch('/api/solve', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
      });

      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data = await res.json();
      renderAnswer(data);
      showAnswerStage();
    } catch (err) {
      console.error('Solve error:', err);
      showToast('Error: ' + err.message);
    } finally {
      state.isEvaluating = false;
      if (elements.btnSolve) {
        elements.btnSolve.innerHTML = `
          <svg width="22" height="22" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13 10V3L4 14h7v7l9-11h-7z"/>
          </svg>
          Predict ML Parameters &amp; Generate Hardware File
        `;
      }
    }
  }

  /**
   * Render Answer Stage (Results Dashboard + Prominent Verilog Download CTA)
   */
  function renderAnswer(data) {
    if (!elements.answerContent) return;
    syncScopeButtons(state.currentFilter);

    if (data.status === 'no_valid_design') {
      const b = data.bottlenecks.map(item => `
        <div style="background: rgba(15,23,42,0.6); padding: 12px 16px; border-radius: var(--radius-sm); border: 1px solid rgba(244,63,94,0.25); display: flex; justify-content: space-between; align-items: center; font-size: 0.85rem;">
          <span><strong>${item.metric}:</strong> Exceeded by <span style="color:var(--rose); font-family:var(--font-mono); font-weight:700;">+${item.excess} ${item.unit}</span></span>
          <span style="color:var(--text-dim); font-size: 0.75rem;">Budget: ${item.required} | Predicted: ${item.predicted}</span>
        </div>
      `).join('');

      const c = data.closest_candidate;

      elements.answerContent.innerHTML = `
        <div style="background: rgba(244, 63, 94, 0.08); border: 1px solid rgba(244, 63, 94, 0.35); border-radius: var(--radius-lg); padding: 36px 40px;">
          <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:12px;">
            <h3 style="color: var(--rose); font-size: 1.35rem; font-weight: 700;">No Candidate Meets All Limits Concurrently</h3>
            <span class="pill-badge amber" style="font-size:0.75rem;">${data.search_scope}</span>
          </div>
          <p style="color: var(--text-muted); font-size: 0.88rem; margin-bottom: 20px;">
            Evaluated <strong>${data.total_evaluated} candidate designs</strong> within your specified envelope.
          </p>

          <div style="display: flex; flex-direction: column; gap: 10px; margin-bottom: 24px;">
            ${b}
          </div>

          <div style="background: rgba(15, 23, 42, 0.6); padding: 18px; border-radius: var(--radius-md); font-size: 0.88rem; margin-bottom: 20px;">
            <span style="color: #ffffff; font-weight: 600;">Closest Viable Design: </span>
            <code style="color: var(--cyan); font-weight: 700;">${c.design_name}</code> (${c.taps} Taps, ${c.bit_width}-bit, Unroll ${c.unroll_factor}) &mdash;
            Needs ${c.luts} LUTs, ${c.total_power_mw} mW, ${c.delay_ns} ns.
          </div>

          <button class="btn-download-prominent" style="width: 100%; justify-content: center; padding: 14px;" onclick="window.SynthiXApp.applyRelaxedValues(${Math.ceil(c.luts * 1.05)}, ${Math.ceil(c.total_power_mw + 4)}, ${(c.delay_ns + 0.8).toFixed(1)})">
            Auto-Relax Constraints to Fit ${c.design_name} (${Math.ceil(c.luts * 1.05)} LUTs, ${Math.ceil(c.total_power_mw + 4)} mW)
          </button>
        </div>
      `;
      return;
    }

    // Successful Winner Architecture Found
    const w = data.winner;
    state.currentWinnerName = w.design_name;

    // Radial meter progress
    const circumference = 251.2;
    const progressOffset = circumference - (circumference * (w.fitness_score / 100.0));

    // Timing closure status badge
    const timingBadge = w.timing_met
      ? `<span class="pill-badge emerald">100 MHz TIMING MET (+${w.wns_ns} ns slack)</span>`
      : `<span class="pill-badge amber">100 MHz SLACK: ${w.wns_ns} ns (Safe Fmax: ${w.fmax_mhz} MHz)</span>`;

    const delayBudgetBadge = `<span class="pill-badge" style="background:rgba(6,182,212,0.1); border-color:rgba(6,182,212,0.3); color:var(--cyan);">Delay: ${w.delay_ns} &le; ${data.constraints.max_delay_ns} ns</span>`;

    // Application metadata
    const appName = data.application_profile ? data.application_profile.name : 'Custom Application';
    const subName = data.sub_profile ? data.sub_profile.name : '';

    // Power usage subtitle
    const pwrTileSub = data.is_dyn_power_budget
      ? `<span class="tile-sub">${w.power_usage_pct}% of ${data.constraints.max_power_mw} mW dyn budget (Total: ${w.total_power_mw} mW)</span>`
      : `<span class="tile-sub">${w.power_usage_pct}% of ${data.constraints.max_power_mw} mW budget (Dyn: ${w.dyn_power_mw} mW)</span>`;

    // Top Runner-ups Table
    const altRows = (data.runner_ups || []).map(r => `
      <tr style="${r.rank === 1 ? 'background:rgba(6,182,212,0.06); font-weight:600;' : ''}">
        <td>#${r.rank}</td>
        <td style="color: #fff; font-weight: 600;">${r.design_name}</td>
        <td><span class="pill-badge" style="font-size:0.7rem; padding:2px 8px;">${r.filter_type}</span></td>
        <td>${r.taps}</td>
        <td>${r.bit_width}-bit</td>
        <td>U${r.unroll_factor}</td>
        <td>${r.alloc_luts}</td>
        <td>${r.total_power_mw} mW</td>
        <td>${r.delay_ns} ns</td>
        <td style="color: var(--cyan); font-weight: 700;">${r.fitness_score}</td>
      </tr>
    `).join('');

    elements.answerContent.innerHTML = `
      <div class="answer-hero-card">
        <div class="hero-top-flex">
          <div class="hero-details">
            <div class="hero-winner-tag">
              <svg width="16" height="16" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M5 13l4 4L19 7"/>
              </svg>
              #1 Recommended Hardware Architecture (${data.search_scope})
            </div>
            <h2 class="hero-title">${w.design_name}</h2>
            <div class="hero-pills">
              <span class="pill-badge violet">${appName}</span>
              ${subName ? `<span class="pill-badge cyan">${subName}</span>` : ''}
              <span class="pill-badge">${w.filter_type} Topology</span>
              <span class="pill-badge">${w.taps} Taps</span>
              <span class="pill-badge">${w.bit_width}-Bit Signed</span>
              <span class="pill-badge">Unroll ${w.unroll_factor}</span>
              ${delayBudgetBadge}
              ${timingBadge}
            </div>
          </div>

          <!-- Radial Fitness Meter -->
          <div class="fitness-meter-box">
            <svg class="meter-svg" viewBox="0 0 100 100">
              <circle class="meter-bg" cx="50" cy="50" r="40"/>
              <circle class="meter-stroke" cx="50" cy="50" r="40" style="stroke-dashoffset: ${progressOffset};"/>
            </svg>
            <div class="meter-label-num">${w.fitness_score}</div>
            <div class="meter-caption">Fitness</div>
          </div>
        </div>

        <!-- PROMINENT HARDWARE FILE DOWNLOAD CALL-TO-ACTION (Wireframe Box 4) -->
        <div class="download-cta-banner">
          <div class="download-file-meta">
            <div class="download-file-icon">
              <svg viewBox="0 0 24 24" fill="none">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"/>
              </svg>
            </div>
            <div class="download-file-text">
              <span class="filename">${w.verilog_filename}</span>
              <span class="filestatus">
                <svg width="14" height="14" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M5 13l4 4L19 7"/>
                </svg>
                Verified Synthesizable Verilog Hardware Design Ready
              </span>
            </div>
          </div>

          <div class="download-cta-actions">
            <a class="btn-download-prominent" href="${w.download_url}" download="${w.verilog_filename}">
              <svg width="18" height="18" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-4 4m0 0l-4-4m4 4V4"/>
              </svg>
              Download Hardware Design File (.v)
            </a>
            <button class="btn-action-secondary" onclick="window.SynthiXApp.toggleVerilogPreview('${w.design_name}')">
              <svg width="16" height="16" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M15 12a3 3 0 11-6 0 3 3 0 016 0z"/>
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M2.458 12C3.732 7.943 7.523 5 12 5c4.478 0 8.268 2.943 9.542 7-1.274 4.057-5.064 7-9.542 7-4.477 0-8.268-2.943-9.542-7z"/>
              </svg>
              View RTL Source
            </button>
            <button class="btn-action-secondary" onclick="window.SynthiXApp.copyVerilog()">
              <svg width="16" height="16" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8 16H6a2 2 0 01-2-2V6a2 2 0 012-2h8a2 2 0 012 2v2m-6 12h8a2 2 0 002-2v-8a2 2 0 00-2-2h-8a2 2 0 00-2 2v8a2 2 0 002 2z"/>
              </svg>
              Copy Verilog
            </button>
          </div>
        </div>

        <!-- 4 Predicted Silicon Metric Tiles -->
        <div class="silicon-metrics-grid">
          <div class="metric-tile">
            <span class="tile-title">Logic LUTs Allocation</span>
            <span class="tile-val">${w.alloc_luts} <span style="font-size:0.85rem; font-weight:400; color:var(--text-dim);">LUTs</span></span>
            <span class="tile-sub">${w.lut_usage_pct}% of ${data.constraints.max_luts} budget (${w.est_luts} est.)</span>
          </div>

          <div class="metric-tile">
            <span class="tile-title">Registers &amp; Multipliers</span>
            <span class="tile-val">${w.alloc_ffs} <span style="font-size:0.85rem; font-weight:400; color:var(--text-dim);">FFs</span></span>
            <span class="tile-sub">${w.alloc_dsps} DSP48E1 hard blocks</span>
          </div>

          <div class="metric-tile">
            <span class="tile-title">Power Dissipation</span>
            <span class="tile-val">${w.dyn_power_mw} <span style="font-size:0.85rem; font-weight:400; color:var(--text-dim);">mW (Dyn)</span></span>
            <span class="tile-sub">Total On-Chip: ${w.total_power_mw} mW (incl. 326 mW static)</span>
          </div>

          <div class="metric-tile">
            <span class="tile-title">Critical Path Delay</span>
            <span class="tile-val">${w.delay_ns} <span style="font-size:0.85rem; font-weight:400; color:var(--text-dim);">ns</span></span>
            <span class="tile-sub">Margin: +${w.delay_margin_ns} ns | Fmax: ${w.fmax_mhz} MHz</span>
          </div>
        </div>

        <!-- Collapsible Verilog Code Viewer Drawer -->
        <div class="code-viewer-drawer" id="codeViewerDrawer">
          <div class="code-header-bar">
            <span>output_verilog/${w.verilog_filename}</span>
            <span id="codeLineCount">0 lines</span>
          </div>
          <pre class="code-block" id="verilogCodeBlock">// Loading RTL code...</pre>
        </div>
      </div>

      <!-- Collapsible Design Space Alternatives Table -->
      <div class="collapsible-card" style="margin-top: 24px;">
        <button class="collapsible-trigger" onclick="window.SynthiXApp.toggleAlternatives()">
          <span>Top Verified Candidate Architectures (${(data.runner_ups || []).length} of ${data.valid_count} Valid Designs)</span>
          <span id="altChevron">▾</span>
        </button>
        <div class="collapsible-content" id="altContent">
          <table class="alt-table">
            <thead>
              <tr>
                <th>Rank</th>
                <th>Design</th>
                <th>Type</th>
                <th>Taps</th>
                <th>Bits</th>
                <th>Unroll</th>
                <th>LUTs</th>
                <th>Power</th>
                <th>Delay</th>
                <th>Fitness</th>
              </tr>
            </thead>
            <tbody>
              ${altRows}
            </tbody>
          </table>
        </div>
      </div>
    `;

    // Preload Verilog code in background
    fetchVerilog(w.design_name);
  }

  function applyRelaxedValues(luts, power, delay) {
    if (elements.numLuts) elements.numLuts.value = luts;
    if (elements.sliderLuts) elements.sliderLuts.value = luts;
    if (elements.numPower) elements.numPower.value = power;
    if (elements.sliderPower) elements.sliderPower.value = power;
    if (elements.numDelay) elements.numDelay.value = delay;
    if (elements.sliderDelay) elements.sliderDelay.value = delay;
    executeSolver();
  }

  function toggleVerilogPreview(designName) {
    const drawer = document.getElementById('codeViewerDrawer');
    if (!drawer) return;
    if (drawer.classList.contains('open')) {
      drawer.classList.remove('open');
    } else {
      drawer.classList.add('open');
      fetchVerilog(designName);
    }
  }

  async function fetchVerilog(designName) {
    try {
      const res = await fetch(`/api/verilog/${designName}`);
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data = await res.json();
      state.currentVerilogCode = data.code || '// Source code not found';

      const block = document.getElementById('verilogCodeBlock');
      const count = document.getElementById('codeLineCount');
      if (block) block.textContent = state.currentVerilogCode;
      if (count) count.textContent = `${data.line_count || 0} lines`;
    } catch (e) {
      console.error(e);
    }
  }

  function copyVerilog() {
    if (!state.currentVerilogCode) return;
    navigator.clipboard.writeText(state.currentVerilogCode).then(() => {
      showToast(`Copied ${state.currentWinnerName}.v to clipboard!`);
    });
  }

  function toggleAlternatives() {
    const content = document.getElementById('altContent');
    const chevron = document.getElementById('altChevron');
    if (!content) return;
    const isOpen = content.classList.contains('open');
    if (isOpen) {
      content.classList.remove('open');
      if (chevron) chevron.textContent = '▾';
    } else {
      content.classList.add('open');
      if (chevron) chevron.textContent = '▴';
    }
  }

  /**
   * Load Dual Metrics in Hamburger Drawer (Train & Test)
   */
  async function loadMetricsInDrawer() {
    if (!elements.drawerMetricsContent) return;
    try {
      const res = await fetch('/api/metrics');
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const d = await res.json();

      const testMet = d.test_report['Timing Met (WNS >= 0)'];
      const testViol = d.test_report['Timing Violated (WNS < 0)'];
      const trainMet = d.train_report['Timing Met (WNS >= 0)'];
      const trainViol = d.train_report['Timing Violated (WNS < 0)'];

      elements.drawerMetricsContent.innerHTML = `
        <!-- Training Report -->
        <div style="background: rgba(30,41,59,0.5); border: 1px solid rgba(255,255,255,0.06); border-radius: var(--radius-sm); padding: 12px; margin-top: 8px;">
          <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom: 6px;">
            <span style="font-weight:700; color:#fff; font-size:0.8rem;">[1] Training Set (${d.train_samples} samples)</span>
            <strong style="color:var(--emerald); font-family:var(--font-mono); font-size:0.85rem;">${d.train_accuracy}% Acc</strong>
          </div>
          <table style="width: 100%; border-collapse: collapse; font-size: 0.74rem; font-family: var(--font-mono);">
            <thead>
              <tr style="color:var(--text-dim); text-align: left; border-bottom: 1px solid rgba(255,255,255,0.08);">
                <th style="padding: 4px 0;">Class</th>
                <th style="padding: 4px 2px;">Prec</th>
                <th style="padding: 4px 2px;">Rec</th>
                <th style="padding: 4px 2px;">F1</th>
              </tr>
            </thead>
            <tbody>
              <tr>
                <td style="color:var(--rose); padding: 4px 0;">Violated (0)</td>
                <td style="padding: 4px 2px;">${trainViol.precision.toFixed(3)}</td>
                <td style="padding: 4px 2px;">${trainViol.recall.toFixed(3)}</td>
                <td style="padding: 4px 2px;">${trainViol['f1-score'].toFixed(3)}</td>
              </tr>
              <tr>
                <td style="color:var(--emerald); padding: 4px 0;">Met (1)</td>
                <td style="padding: 4px 2px;">${trainMet.precision.toFixed(3)}</td>
                <td style="padding: 4px 2px;">${trainMet.recall.toFixed(3)}</td>
                <td style="padding: 4px 2px;">${trainMet['f1-score'].toFixed(3)}</td>
              </tr>
            </tbody>
          </table>
        </div>

        <!-- Testing Report -->
        <div style="background: rgba(30,41,59,0.5); border: 1px solid rgba(6,182,212,0.25); border-radius: var(--radius-sm); padding: 12px; margin-top: 10px;">
          <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom: 6px;">
            <span style="font-weight:700; color:var(--cyan); font-size:0.8rem;">[2] Testing Set (${d.test_samples} samples)</span>
            <strong style="color:var(--emerald); font-family:var(--font-mono); font-size:0.85rem;">${d.test_accuracy}% Acc</strong>
          </div>
          <table style="width: 100%; border-collapse: collapse; font-size: 0.74rem; font-family: var(--font-mono);">
            <thead>
              <tr style="color:var(--text-dim); text-align: left; border-bottom: 1px solid rgba(255,255,255,0.08);">
                <th style="padding: 4px 0;">Class</th>
                <th style="padding: 4px 2px;">Prec</th>
                <th style="padding: 4px 2px;">Rec</th>
                <th style="padding: 4px 2px;">F1</th>
              </tr>
            </thead>
            <tbody>
              <tr>
                <td style="color:var(--rose); padding: 4px 0;">Violated (0)</td>
                <td style="padding: 4px 2px;">${testViol.precision.toFixed(3)}</td>
                <td style="padding: 4px 2px;">${testViol.recall.toFixed(3)}</td>
                <td style="padding: 4px 2px;">${testViol['f1-score'].toFixed(3)}</td>
              </tr>
              <tr>
                <td style="color:var(--emerald); padding: 4px 0;">Met (1)</td>
                <td style="padding: 4px 2px;">${testMet.precision.toFixed(3)}</td>
                <td style="padding: 4px 2px;">${testMet.recall.toFixed(3)}</td>
                <td style="padding: 4px 2px;">${testMet['f1-score'].toFixed(3)}</td>
              </tr>
            </tbody>
          </table>
        </div>
        <div style="font-size: 0.72rem; color: var(--text-dim); margin-top: 10px;">
          Target: <code>Timing_Met</code> (WNS &ge; 0 at 100 MHz board clock). Stratified 80/20 train/test split across 144 physical implementations.
        </div>
      `;
    } catch (e) {
      elements.drawerMetricsContent.innerHTML = `<span style="color:var(--rose);">Error loading metrics: ${e.message}</span>`;
    }
  }

  function showToast(msg) {
    if (!elements.toast || !elements.toastMsg) return;
    elements.toastMsg.textContent = msg;
    elements.toast.classList.add('visible');
    setTimeout(() => {
      elements.toast.classList.remove('visible');
    }, 3000);
  }

  function setupGlobalKeyboardShortcuts() {
    window.addEventListener('keydown', (e) => {
      if (e.key === 'Escape') closeDrawer();
      if (e.key === 'Enter' && elements.stageInput && elements.stageInput.style.display !== 'none') {
        executeSolver();
      }
    });
  }

  // Expose Public API to window for inline onclick triggers and external extensions
  window.SynthiXApp = {
    goToStep,
    showInputStage,
    showAnswerStage,
    toggleDrawer,
    closeDrawer,
    onMainAppDropdownChange,
    selectSubOption,
    clearCustomInput,
    selectFilter,
    switchAnswerScope,
    executeSolver,
    applyRelaxedValues,
    toggleVerilogPreview,
    copyVerilog,
    toggleAlternatives,
    showToast
  };

  // Auto-initialize when DOM is ready
  document.addEventListener('DOMContentLoaded', () => {
    cacheElements();
    setupSliderBindings();
    setupCustomInputListeners();
    setupGlobalKeyboardShortcuts();
    initApplications();
  });

})();

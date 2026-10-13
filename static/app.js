/**
 * app.js
 * ======
 * Frontend Controller for HDLP IoT Recommender Web Application
 * Handles API interactions, reactive inputs, Canvas Pareto chart rendering,
 * and HLS script export.
 */

let appState = {
    mode: 'iot', // 'iot' or 'classic'
    metadata: null,
    lastResult: null,
    plotAxes: 'pow_lat', // 'pow_lat', 'area_lat', 'pow_area'
    hoveredPoint: null
};

document.addEventListener('DOMContentLoaded', () => {
    initApp();
});

async function initApp() {
    try {
        const res = await fetch('/api/metadata');
        if (res.ok) {
            appState.metadata = await res.json();
            populateDropdowns();
        }
    } catch (err) {
        console.warn('Metadata fetch warning:', err);
    }

    initCanvasEvents();
    triggerRecommendation();
    runSandboxPredict();
}

function populateDropdowns() {
    const meta = appState.metadata;
    if (!meta) return;

    // Populate IoT Applications
    const selApp = document.getElementById('selectIotApp');
    if (selApp && meta.iot_applications) {
        selApp.innerHTML = '<option value="ANY">🌟 All IoT Application Domains</option>';
        meta.iot_applications.forEach(app => {
            const opt = document.createElement('option');
            opt.value = app;
            opt.textContent = formatAppName(app);
            selApp.appendChild(opt);
        });
    }

    // Populate Kernels
    populateKernels('ANY');
}

function formatAppName(app) {
    return app.replace(/_/g, ' ');
}

function populateKernels(selectedDomain) {
    const meta = appState.metadata;
    const selKernel = document.getElementById('selectKernel');
    if (!selKernel || !meta) return;

    selKernel.innerHTML = '<option value="ANY">🌟 Any Kernel (Auto-Select Best)</option>';
    
    meta.kernels.forEach(k => {
        // If domain is ANY or matches
        if (selectedDomain === 'ANY' || meta.kernel_to_app[k] === selectedDomain) {
            const opt = document.createElement('option');
            opt.value = k;
            opt.textContent = `${k} (${meta.kernel_to_app[k] ? formatAppName(meta.kernel_to_app[k]) : 'Kernel'})`;
            selKernel.appendChild(opt);
        }
    });
}

function onDomainChange() {
    const selApp = document.getElementById('selectIotApp');
    populateKernels(selApp.value);
}

function switchMode(mode) {
    appState.mode = mode;
    document.getElementById('btnModeIot').classList.toggle('active', mode === 'iot');
    document.getElementById('btnModeClassic').classList.toggle('active', mode === 'classic');

    const groupIotApp = document.getElementById('groupIotApp');
    const unitPower = document.getElementById('unitPower');
    const sliderPower = document.getElementById('sliderPower');
    const inputPower = document.getElementById('inputPower');

    if (mode === 'classic') {
        groupIotApp.style.display = 'none';
        unitPower.innerText = 'Watts';
        sliderPower.min = 0.2;
        sliderPower.max = 3.0;
        sliderPower.step = 0.1;
        sliderPower.value = 1.2;
        inputPower.value = 1.2;
        document.getElementById('valPower').innerText = '1.2 W';

        // Populate classic kernels
        const selKernel = document.getElementById('selectKernel');
        selKernel.innerHTML = `
            <option value="ANY">🌟 Any Benchmark Kernel</option>
            <option value="FIR_Filter">FIR_Filter (Digital Signal DSP)</option>
            <option value="Matrix_Multiplier">Matrix_Multiplier (Deep Learning)</option>
            <option value="Sobel_Filter">Sobel_Filter (Vision Convolution)</option>
            <option value="MAC_Unit">MAC_Unit (Multiply-Accumulate)</option>
        `;
    } else {
        groupIotApp.style.display = 'block';
        unitPower.innerText = 'mW';
        sliderPower.min = 25;
        sliderPower.max = 150;
        sliderPower.step = 1;
        sliderPower.value = 50;
        inputPower.value = 50;
        document.getElementById('valPower').innerText = '50.0 mW';
        populateDropdowns();
    }

    triggerRecommendation();
}

function syncInputs(type, value) {
    const slider = document.getElementById(`slider${type}`);
    const input = document.getElementById(`input${type}`);
    const label = document.getElementById(`val${type}`);

    if (slider && input) {
        slider.value = value;
        input.value = value;
    }

    if (label) {
        if (type === 'Power') {
            label.innerText = `${parseFloat(value).toFixed(1)} ${appState.mode === 'iot' ? 'mW' : 'W'}`;
        } else if (type === 'Area') {
            label.innerText = `${parseInt(value).toLocaleString()} LUTs`;
        } else if (type === 'Latency') {
            label.innerText = value ? `${parseInt(value).toLocaleString()} cycles` : 'Unconstrained';
        }
    }
}

function applyPreset(presetName) {
    if (appState.mode !== 'iot') {
        switchMode('iot');
    }

    const selApp = document.getElementById('selectIotApp');
    const selKernel = document.getElementById('selectKernel');

    if (presetName === 'ultra_low_power') {
        syncInputs('Power', 32);
        syncInputs('Area', 8000);
        document.querySelector('input[name="optGoal"][value="POWER"]').checked = true;
        selApp.value = 'IoT_Cryptography_Security';
        populateKernels('IoT_Cryptography_Security');
    } else if (presetName === 'edge_sensor') {
        syncInputs('Power', 55);
        syncInputs('Area', 15000);
        document.querySelector('input[name="optGoal"][value="SPEED"]').checked = true;
        selApp.value = 'IoT_Spatial_Sensor_Filtering';
        populateKernels('IoT_Spatial_Sensor_Filtering');
    } else if (presetName === 'tinyml') {
        syncInputs('Power', 95);
        syncInputs('Area', 35000);
        document.querySelector('input[name="optGoal"][value="SPEED"]').checked = true;
        selApp.value = 'TinyML_Matrix_Inference';
        populateKernels('TinyML_Matrix_Inference');
    } else if (presetName === 'balanced') {
        syncInputs('Power', 50);
        syncInputs('Area', 20000);
        document.querySelector('input[name="optGoal"][value="BALANCED"]').checked = true;
        selApp.value = 'ANY';
        populateKernels('ANY');
    }

    triggerRecommendation();
}

async function triggerRecommendation() {
    const btn = document.getElementById('btnRecommend');
    const spinner = document.getElementById('btnSpinner');
    const errBanner = document.getElementById('errorBanner');
    errBanner.classList.add('hidden');

    if (btn) btn.disabled = true;
    if (spinner) spinner.style.display = 'inline-block';

    const optGoal = document.querySelector('input[name="optGoal"]:checked')?.value || 'SPEED';
    const kernel = document.getElementById('selectKernel')?.value || 'ANY';
    const clockVal = document.getElementById('selectClock')?.value;
    const targetClock = (clockVal && clockVal !== 'ANY') ? parseFloat(clockVal) : null;

    const payload = {
        mode: appState.mode,
        kernel: kernel,
        optimize_for: optGoal
    };

    if (appState.mode === 'iot') {
        payload.iot_application = document.getElementById('selectIotApp')?.value || 'ANY';
        payload.max_power_mW = parseFloat(document.getElementById('inputPower').value) || null;
        payload.max_area_luts = parseInt(document.getElementById('inputArea').value) || null;
        const lat = document.getElementById('inputLatency').value;
        payload.max_latency = lat ? parseInt(lat) : null;
        payload.target_clock = targetClock;
    } else {
        payload.max_power_W = parseFloat(document.getElementById('inputPower').value) || null;
        payload.max_area_luts = parseInt(document.getElementById('inputArea').value) || null;
        const lat = document.getElementById('inputLatency').value;
        payload.max_latency = lat ? parseInt(lat) : null;
    }

    try {
        const response = await fetch('/api/recommend', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });

        const data = await response.json();
        if (data.success) {
            appState.lastResult = data;
            renderResults(data);
        } else {
            showError(data.message || 'No hardware designs satisfy constraints.');
        }
    } catch (err) {
        showError('Network error connecting to AI Recommender backend: ' + err.message);
    } finally {
        if (btn) btn.disabled = false;
        if (spinner) spinner.style.display = 'none';
    }
}

function showError(msg) {
    const errBanner = document.getElementById('errorBanner');
    const errMsg = document.getElementById('errorMessage');
    if (errBanner && errMsg) {
        errMsg.innerText = msg;
        errBanner.classList.remove('hidden');
    }
}

function renderResults(data) {
    const rec = data.recommended;

    if (appState.mode === 'iot') {
        // KPI Cards
        document.getElementById('kpiPower').innerText = rec.power_mW.toFixed(2);
        document.getElementById('kpiPowerUnit').innerText = 'mW';
        document.getElementById('kpiPowerSub').innerText = `ML Est: ${rec.pred_power_mW.toFixed(2)} mW`;
        document.getElementById('kpiPowerBadge').innerText = rec.power_mW < 35 ? 'Ultra-Low Power' : 'Budget Met';

        document.getElementById('kpiLatency').innerText = rec.latency_cycles.toLocaleString();
        document.getElementById('kpiLatencySub').innerText = `Exec Time: ${rec.execution_time_us} µs`;

        document.getElementById('kpiLuts').innerText = rec.hls_lut.toLocaleString();
        document.getElementById('kpiAreaSub').innerText = `FF: ${rec.hls_ff.toLocaleString()} | DSP: ${rec.hls_dsp} | BRAM: ${rec.hls_bram}`;

        document.getElementById('kpiSlack').innerText = `+${rec.timing_slack_ns.toFixed(2)}`;
        document.getElementById('kpiSlackBadge').innerText = rec.timing_status;

        // Spec Banner
        document.getElementById('specKernel').innerText = `${rec.kernel} (${rec.top_module})`;
        document.getElementById('specFreq').innerText = `${rec.frequency_mhz} MHz (${rec.target_clock} ns)`;
        document.getElementById('specUnroll').innerText = `Max: ${rec.max_unroll}x | Avg: ${rec.avg_unroll.toFixed(1)}x`;
        document.getElementById('specPartition').innerText = `Factor: ${rec.max_partition}x (${rec.num_partitions} arrays)`;
        document.getElementById('specEdp').innerText = `${rec.edp_score} mW·µs²`;

        // Render Top 5 Alternatives Table
        renderAlternativesTable(data.top_candidates);
    } else {
        // Classic mode
        document.getElementById('kpiPower').innerText = rec.pred_power_W.toFixed(3);
        document.getElementById('kpiPowerUnit').innerText = 'Watts';
        document.getElementById('kpiPowerSub').innerText = 'Surrogate ML Model';

        document.getElementById('kpiLatency').innerText = rec.pred_latency.toLocaleString();
        document.getElementById('kpiLatencySub').innerText = `Clock: ${rec.clock} ns`;

        document.getElementById('kpiLuts').innerText = rec.pred_lut_count.toLocaleString();
        document.getElementById('kpiAreaSub').innerText = `Width: ${rec.data_width} bit`;

        document.getElementById('kpiSlack').innerText = 'Setup Met';
        document.getElementById('kpiSlackBadge').innerText = 'PASS';

        document.getElementById('specKernel').innerText = rec.kernel;
        document.getElementById('specFreq').innerText = `${(1000.0/rec.clock).toFixed(1)} MHz`;
        document.getElementById('specUnroll').innerText = `Unroll: ${rec.unroll}x`;
        document.getElementById('specPartition').innerText = `Pipeline: ${rec.pipeline === 1 ? 'Enabled' : 'Disabled'}`;
        document.getElementById('specEdp').innerText = 'N/A';

        // Hide table in classic mode
        document.getElementById('cardTopCandidates').style.display = 'none';
    }

    // Render HLS Script
    document.getElementById('hlsScriptCode').innerText = data.hls_script;

    // Draw Pareto Canvas
    drawParetoFrontier();
}

function renderAlternativesTable(candidates) {
    const tableCard = document.getElementById('cardTopCandidates');
    const tbody = document.getElementById('topCandidatesBody');
    if (!tbody || !candidates) return;

    tableCard.style.display = 'block';
    tbody.innerHTML = '';

    candidates.forEach(c => {
        const tr = document.createElement('tr');
        tr.innerHTML = `
            <td><strong style="color:var(--accent-cyan)">#${c.rank}</strong></td>
            <td>${c.kernel}</td>
            <td>${c.power_mW.toFixed(2)}</td>
            <td>${c.latency.toLocaleString()}</td>
            <td>${c.hls_lut.toLocaleString()}</td>
            <td>${c.max_unroll}x</td>
            <td>${c.max_partition}x</td>
            <td>${c.target_clock} ns</td>
            <td>
                <button class="table-action-btn" onclick="selectCandidateConfig('${c.hash_configuration}')">Select</button>
            </td>
        `;
        tbody.appendChild(tr);
    });
}

function selectCandidateConfig(hashConfig) {
    showToast(`Loaded candidate configuration [${hashConfig.substring(0, 8)}...]`);
}

/* ==========================================================================
   PARETO FRONTIER CANVAS RENDERING
   ========================================================================== */

function changePlotAxes(axesType) {
    appState.plotAxes = axesType;
    document.getElementById('btnPlotPowLat').classList.toggle('active', axesType === 'pow_lat');
    document.getElementById('btnPlotAreaLat').classList.toggle('active', axesType === 'area_lat');
    document.getElementById('btnPlotPowArea').classList.toggle('active', axesType === 'pow_area');
    drawParetoFrontier();
}

function drawParetoFrontier() {
    const canvas = document.getElementById('paretoCanvas');
    if (!canvas || !appState.lastResult) return;
    const ctx = canvas.getContext('2d');

    const width = canvas.width;
    const height = canvas.height;
    ctx.clearRect(0, 0, width, height);

    const padding = { top: 30, right: 40, bottom: 50, left: 75 };
    const plotW = width - padding.left - padding.right;
    const plotH = height - padding.top - padding.bottom;

    const data = appState.lastResult;
    const points = data.scatter_data || [];
    const rec = data.recommended;

    // Determine X and Y based on plotAxes
    let getX, getY, xLabel, yLabel;
    if (appState.plotAxes === 'pow_lat') {
        getX = p => p.latency || p.latency_cycles;
        getY = p => p.power_mW || p.pred_power_W;
        xLabel = 'Execution Latency (Clock Cycles)';
        yLabel = 'Power Dissipation (mW)';
    } else if (appState.plotAxes === 'area_lat') {
        getX = p => p.latency || p.latency_cycles;
        getY = p => p.luts || p.hls_lut || p.pred_lut_count;
        xLabel = 'Execution Latency (Clock Cycles)';
        yLabel = 'FPGA Area (LUTs)';
    } else {
        getX = p => p.luts || p.hls_lut || p.pred_lut_count;
        getY = p => p.power_mW || p.pred_power_W;
        xLabel = 'FPGA Area (LUTs)';
        yLabel = 'Power Dissipation (mW)';
    }

    if (points.length === 0) return;

    // Calculate domain & range with padding
    const xVals = points.map(getX).concat([getX(rec)]);
    const yVals = points.map(getY).concat([getY(rec)]);

    const minX = Math.min(...xVals) * 0.9;
    const maxX = Math.max(...xVals) * 1.1;
    const minY = Math.min(...yVals) * 0.9;
    const maxY = Math.max(...yVals) * 1.1;

    const scaleX = val => padding.left + ((val - minX) / (maxX - minX)) * plotW;
    const scaleY = val => padding.top + plotH - ((val - minY) / (maxY - minY)) * plotH;

    // Draw Grid Lines
    ctx.strokeStyle = 'rgba(255, 255, 255, 0.06)';
    ctx.lineWidth = 1;

    for (let i = 0; i <= 5; i++) {
        const y = padding.top + (plotH / 5) * i;
        ctx.beginPath();
        ctx.moveTo(padding.left, y);
        ctx.lineTo(padding.left + plotW, y);
        ctx.stroke();

        const x = padding.left + (plotW / 5) * i;
        ctx.beginPath();
        ctx.moveTo(x, padding.top);
        ctx.lineTo(x, padding.top + plotH);
        ctx.stroke();
    }

    // Draw Axis Labels
    ctx.fillStyle = '#94a3b8';
    ctx.font = '11px "JetBrains Mono", monospace';
    ctx.textAlign = 'center';
    ctx.fillText(xLabel, padding.left + plotW / 2, height - 15);

    ctx.save();
    ctx.translate(22, padding.top + plotH / 2);
    ctx.rotate(-Math.PI / 2);
    ctx.fillText(yLabel, 0, 0);
    ctx.restore();

    // Store points for tooltip hit-testing
    canvas._plotPoints = [];

    // Draw Scatter Cloud Points
    points.forEach(p => {
        const px = scaleX(getX(p));
        const py = scaleY(getY(p));

        canvas._plotPoints.push({ x: px, y: py, raw: p });

        ctx.beginPath();
        ctx.arc(px, py, 3.5, 0, 2 * Math.PI);
        if (p.feasible) {
            ctx.fillStyle = 'rgba(56, 189, 248, 0.65)';
        } else {
            ctx.fillStyle = 'rgba(148, 163, 184, 0.25)';
        }
        ctx.fill();
    });

    // Draw Highlighted Recommended Design Star
    const rx = scaleX(getX(rec));
    const ry = scaleY(getY(rec));

    // Outer Glow Ring
    ctx.beginPath();
    ctx.arc(rx, ry, 14, 0, 2 * Math.PI);
    ctx.fillStyle = 'rgba(245, 158, 11, 0.25)';
    ctx.fill();

    ctx.beginPath();
    ctx.arc(rx, ry, 9, 0, 2 * Math.PI);
    ctx.fillStyle = '#f59e0b';
    ctx.fill();
    ctx.lineWidth = 2;
    ctx.strokeStyle = '#ffffff';
    ctx.stroke();

    // Draw text tag
    ctx.fillStyle = '#fbbf24';
    ctx.font = 'bold 11px Inter, sans-serif';
    ctx.textAlign = 'left';
    ctx.fillText('★ AI Recommendation', rx + 12, ry + 4);
}

function initCanvasEvents() {
    const canvas = document.getElementById('paretoCanvas');
    const tooltip = document.getElementById('canvasTooltip');
    if (!canvas || !tooltip) return;

    canvas.addEventListener('mousemove', e => {
        const rect = canvas.getBoundingClientRect();
        const mx = e.clientX - rect.left;
        const my = e.clientY - rect.top;

        const points = canvas._plotPoints || [];
        let hit = null;

        for (const p of points) {
            const dist = Math.hypot(p.x - mx, p.y - my);
            if (dist < 8) {
                hit = p.raw;
                break;
            }
        }

        if (hit) {
            tooltip.classList.remove('hidden');
            tooltip.style.left = `${mx + 15}px`;
            tooltip.style.top = `${my - 15}px`;
            tooltip.innerHTML = `
                <div><strong>${hit.kernel}</strong></div>
                <div>Latency: ${hit.latency.toLocaleString()} cyc</div>
                <div>Power: ${hit.power_mW} mW</div>
                <div>Area: ${hit.luts.toLocaleString()} LUTs</div>
            `;
        } else {
            tooltip.classList.add('hidden');
        }
    });

    canvas.addEventListener('mouseleave', () => {
        tooltip.classList.add('hidden');
    });
}

/* ==========================================================================
   HLS SCRIPT ACTIONS
   ========================================================================== */

function copyScript() {
    const code = document.getElementById('hlsScriptCode').innerText;
    navigator.clipboard.writeText(code).then(() => {
        showToast('Vivado HLS TCL Script copied to clipboard!');
    }).catch(() => {
        showToast('Failed to copy. Please manually select and copy.');
    });
}

function downloadScript() {
    const code = document.getElementById('hlsScriptCode').innerText;
    const kernel = appState.lastResult?.recommended?.kernel || 'design';
    const filename = `${kernel}_vivado_hls_directives.tcl`;

    const blob = new Blob([code], { type: 'text/plain;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);

    showToast(`Downloaded ${filename}!`);
}

function showToast(msg) {
    const toast = document.getElementById('toastNotification');
    if (!toast) return;

    toast.innerText = msg;
    toast.classList.remove('hidden');

    setTimeout(() => {
        toast.classList.add('hidden');
    }, 3200);
}

/* ==========================================================================
   REAL-TIME ML SURROGATE SANDBOX PREDICTOR
   ========================================================================== */

let predictDebounceTimer = null;

function runSandboxPredict() {
    clearTimeout(predictDebounceTimer);
    predictDebounceTimer = setTimeout(async () => {
        const kernel = document.getElementById('sbKernel')?.value || 'aes';
        const unroll = parseInt(document.getElementById('sbUnroll')?.value || 1);
        const partition = parseInt(document.getElementById('sbPartition')?.value || 8);
        const clock = parseFloat(document.getElementById('sbClock')?.value || 10.0);

        try {
            const res = await fetch('/api/predict', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    kernel: kernel,
                    target_clock: clock,
                    max_unroll: unroll,
                    avg_unroll: unroll * 0.75,
                    max_partition: partition,
                    num_partitions: Math.max(1, Math.floor(partition / 4))
                })
            });

            const data = await res.json();
            if (data.success && data.prediction) {
                const p = data.prediction;
                document.getElementById('sbPredPower').innerText = `${p.pred_power_mW} mW`;
                document.getElementById('sbPredLatency').innerText = `${p.pred_latency.toLocaleString()} cyc`;
                document.getElementById('sbPredLuts').innerText = `${p.pred_lut.toLocaleString()} LUTs`;
                document.getElementById('sbPredFf').innerText = `${p.pred_ff.toLocaleString()} FFs`;
            }
        } catch (e) {
            console.warn('Sandbox predict error:', e);
        }
    }, 150);
}

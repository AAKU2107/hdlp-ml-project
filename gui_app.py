#!/usr/bin/env python3
"""
AI-Assisted FPGA FIR Filter Recommendation Engine & DSE Studio - GUI Server
=============================================================================
Flask-based interactive web interface providing:
- Real-time IoT constraint sliders (LUTs, Power, Delay, Clock).
- Global or filtered design space exploration across all 144 FIR filter architectures.
- Instant PPA prediction using the hybrid regression model (fir_rf_model.pkl).
- Dynamic hardware silicon allocation & PPA radar/bar visualization.
- Synthesizable Verilog RTL preview and 1-click download from output_verilog/.
- Interactive Timing Closure Classification metrics report (Precision, Recall, F1).
"""

import os
import sys
import threading
import webbrowser
import numpy as np
import pandas as pd
import joblib
from flask import Flask, render_template, request, jsonify, send_file, abort

# Ensure custom transformer is recognized
from model_utils import HardwarePhysicsTransformer

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MODEL_PATH = os.path.join(BASE_DIR, "fir_rf_model.pkl")
DATASET_PATH = os.path.join(BASE_DIR, "vivado_real_dataset.csv")
VERILOG_DIR = os.path.join(BASE_DIR, "output_verilog")
DEVICE_STATIC_POWER_W = 0.3260  # Virtex-7 690T static leakage (326.0 mW)
DEFAULT_CLOCK_NS = 10.000       # 10.0 ns = 100.0 MHz

# High-Level Application Preset Profiles (Consistent with predict_ppa.py)
APPLICATION_PROFILES = {
    "iot": {
        "id": "iot",
        "name": "Ultra-Low Power IoT Sensor",
        "badge": "🌿 Ultra-Low Power IoT",
        "icon": "🌿",
        "tagline": "Battery-operated sensor nodes & telemetry",
        "description": "Ultra-low power and area envelope for battery-operated IoT nodes",
        "max_luts": 150.0,
        "max_power": 150.0,
        "max_delay": 40.0,
        "power_mode": "Active dynamic switching budget (< 326.0 mW leakage)"
    },
    "audio": {
        "id": "audio",
        "name": "Consumer Audio DSP",
        "badge": "🎧 Consumer Audio DSP",
        "icon": "🎧",
        "tagline": "Balanced consumer electronics, soundbars & voice DSP",
        "description": "Balanced latency, power, and fidelity for embedded audio processing",
        "max_luts": 400.0,
        "max_power": 350.0,
        "max_delay": 15.0,
        "power_mode": "Total on-chip dissipation"
    },
    "telecom": {
        "id": "telecom",
        "name": "High-Speed 5G Telecom / Radar",
        "badge": "📡 5G Telecom & Radar",
        "icon": "📡",
        "tagline": "High-throughput 5G baseband & radar beamforming",
        "description": "High-throughput and ultra-low latency for 5G baseband and radar signal chains",
        "max_luts": 800.0,
        "max_power": 600.0,
        "max_delay": 5.0,
        "power_mode": "Total on-chip dissipation"
    },
}

# Hierarchical Main Applications and 4 Sub-Options each (Wireframe Spec)
MAIN_APPLICATIONS = {
    "audio": {
        "id": "audio",
        "name": "Audio & Speech Processing",
        "icon": "🎧",
        "tagline": "Voice DSP, acoustic enhancement, and consumer audio signal chains",
        "sub_options": [
            {
                "id": "speech_enhancement",
                "name": "Speech Noise Reduction",
                "icon": "🎙️",
                "filter_type": "LPF",
                "recommended_arch": "FIR_LPF_16T_16B_U2",
                "description": "Bandlimits ambient high-frequency hiss for crystal-clear voice calling",
                "max_luts": 350.0,
                "max_power": 350.0,
                "max_delay": 15.0,
                "target_freq_mhz": 66.7
            },
            {
                "id": "echo_cancellation",
                "name": "Acoustic Echo Cancellation",
                "icon": "🔊",
                "filter_type": "BPF",
                "recommended_arch": "FIR_BPF_8T_16B_U2",
                "description": "Passes vocal range (300Hz-3.4kHz) while suppressing acoustic room feedback",
                "max_luts": 400.0,
                "max_power": 360.0,
                "max_delay": 15.0,
                "target_freq_mhz": 66.7
            },
            {
                "id": "hifi_equalizer",
                "name": "Hi-Fi Studio Equalizer",
                "icon": "🎚️",
                "filter_type": "LPF",
                "recommended_arch": "FIR_LPF_32T_16B_U4",
                "description": "High-order steep roll-off filter for audiophile DAC anti-aliasing",
                "max_luts": 500.0,
                "max_power": 375.0,
                "max_delay": 20.0,
                "target_freq_mhz": 50.0
            },
            {
                "id": "ultrasound_sonar",
                "name": "Ultrasound Acoustic Front-End",
                "icon": "📡",
                "filter_type": "HPF",
                "recommended_arch": "FIR_HPF_16T_12B_U2",
                "description": "Rejects low-frequency mechanical rumble for 40kHz+ ultrasonic transducers",
                "max_luts": 300.0,
                "max_power": 340.0,
                "max_delay": 12.0,
                "target_freq_mhz": 83.3
            }
        ]
    },
    "telecom": {
        "id": "telecom",
        "name": "Wireless Telecom & Radar",
        "icon": "📡",
        "tagline": "High-throughput 5G baseband, radar beamforming, and SDR channelizers",
        "sub_options": [
            {
                "id": "5g_baseband",
                "name": "5G NR Channel Decimation",
                "icon": "📶",
                "filter_type": "BPF",
                "recommended_arch": "FIR_BPF_8T_16B_U1",
                "description": "Ultra-low latency carrier bandpass filtering for 5G sub-6GHz baseband pipelines",
                "max_luts": 800.0,
                "max_power": 600.0,
                "max_delay": 5.0,
                "target_freq_mhz": 200.0
            },
            {
                "id": "doppler_radar",
                "name": "Doppler Radar Clutter Rejection",
                "icon": "🛰️",
                "filter_type": "HPF",
                "recommended_arch": "FIR_HPF_8T_16B_U1",
                "description": "Suppresses zero-Doppler ground clutter while extracting high-velocity targets",
                "max_luts": 750.0,
                "max_power": 550.0,
                "max_delay": 5.5,
                "target_freq_mhz": 180.0
            },
            {
                "id": "digital_downconverter",
                "name": "DDC Intermediate Frequency",
                "icon": "📻",
                "filter_type": "BPF",
                "recommended_arch": "FIR_BPF_16T_16B_U2",
                "description": "Selects narrow IF band following digital quadrature mixing in SDR receivers",
                "max_luts": 650.0,
                "max_power": 500.0,
                "max_delay": 8.0,
                "target_freq_mhz": 125.0
            },
            {
                "id": "satellite_channelizer",
                "name": "Satellite Telemetry Channelizer",
                "icon": "🌍",
                "filter_type": "LPF",
                "recommended_arch": "FIR_LPF_16T_16B_U2",
                "description": "Narrowband channel separation for high-density spaceborne ground links",
                "max_luts": 700.0,
                "max_power": 520.0,
                "max_delay": 9.0,
                "target_freq_mhz": 111.1
            }
        ]
    },
    "iot": {
        "id": "iot",
        "name": "Ultra-Low Power IoT & Sensing",
        "icon": "🌿",
        "tagline": "Ultra-low leakage silicon for battery-powered smart sensors and telemetry",
        "sub_options": [
            {
                "id": "biomedical_ecg",
                "name": "Biomedical ECG / EMG Monitor",
                "icon": "❤️",
                "filter_type": "LPF",
                "recommended_arch": "FIR_LPF_8T_8B_U1",
                "description": "Eliminates 50/60Hz mains hum and muscle tremors from biological cardiac signals",
                "max_luts": 150.0,
                "max_power": 150.0,
                "max_delay": 40.0,
                "target_freq_mhz": 25.0
            },
            {
                "id": "industrial_vibration",
                "name": "Predictive Vibration Sensor",
                "icon": "⚙️",
                "filter_type": "BPF",
                "recommended_arch": "FIR_BPF_8T_8B_U1",
                "description": "Monitors harmonic bearing wear signatures on industrial machinery",
                "max_luts": 120.0,
                "max_power": 140.0,
                "max_delay": 35.0,
                "target_freq_mhz": 28.5
            },
            {
                "id": "smart_metering",
                "name": "Smart Grid Power Meter",
                "icon": "⚡",
                "filter_type": "LPF",
                "recommended_arch": "FIR_LPF_8T_8B_U1",
                "description": "Ultra-compact logic footprint for smart electricity meters and line telemetry",
                "max_luts": 100.0,
                "max_power": 130.0,
                "max_delay": 40.0,
                "target_freq_mhz": 25.0
            },
            {
                "id": "wearable_ppg",
                "name": "Wearable PPG Pulse Sensor",
                "icon": "⌚",
                "filter_type": "BPF",
                "recommended_arch": "FIR_BPF_8T_12B_U1",
                "description": "Optical photoplethysmogram bandpass filter for heart rate & SpO2 tracking",
                "max_luts": 150.0,
                "max_power": 150.0,
                "max_delay": 30.0,
                "target_freq_mhz": 33.3
            }
        ]
    },
    "aerospace": {
        "id": "aerospace",
        "name": "Aerospace & Defense Electronics",
        "icon": "🚀",
        "tagline": "Mission-critical, hardened signal chains with deterministic latency",
        "sub_options": [
            {
                "id": "avionics_gnss",
                "name": "Avionics Anti-Jam GNSS",
                "icon": "🛰️",
                "filter_type": "BPF",
                "recommended_arch": "FIR_BPF_8T_16B_U2",
                "description": "GPS L1/L5 passband rejection against electronic warfare spoofing & jamming",
                "max_luts": 600.0,
                "max_power": 450.0,
                "max_delay": 7.5,
                "target_freq_mhz": 133.3
            },
            {
                "id": "sonar_tracking",
                "name": "Naval Sonar Acoustic Array",
                "icon": "⚓",
                "filter_type": "LPF",
                "recommended_arch": "FIR_LPF_16T_16B_U2",
                "description": "Hydrophone beamforming low-pass filter for submarine acoustic tracking",
                "max_luts": 550.0,
                "max_power": 420.0,
                "max_delay": 12.0,
                "target_freq_mhz": 83.3
            },
            {
                "id": "electronic_warfare",
                "name": "EW Pulse Detection & RWR",
                "icon": "🎯",
                "filter_type": "HPF",
                "recommended_arch": "FIR_HPF_8T_16B_U1",
                "description": "Radar warning receiver (RWR) fast edge detector for hostile threat tracking",
                "max_luts": 750.0,
                "max_power": 520.0,
                "max_delay": 5.5,
                "target_freq_mhz": 181.8
            },
            {
                "id": "missile_telemetry",
                "name": "Guidance & Telemetry Receiver",
                "icon": "🚀",
                "filter_type": "BPF",
                "recommended_arch": "FIR_BPF_8T_16B_U1",
                "description": "High-order IF channel filter for supersonic RF telemetry and guidance links",
                "max_luts": 850.0,
                "max_power": 600.0,
                "max_delay": 8.0,
                "target_freq_mhz": 125.0
            }
        ]
    }
}


def parse_custom_requirement(text):
    """
    Intelligent keyword / intent parser that maps freeform requirement text
    to the optimal Main Application and Sub-Option, extracting hardware clues.
    """
    if not text:
        return "iot", "biomedical_ecg", {}

    t = text.lower()
    inferred = {}

    # Check for frequency / speed clues
    if "ghz" in t or "200mhz" in t or "100mhz" in t or "high speed" in t or "fast" in t or "5g" in t or "radar" in t:
        main_app = "telecom"
        sub_opt = "5g_baseband"
    elif "ecg" in t or "emg" in t or "heart" in t or "biomedical" in t or "cardiac" in t:
        main_app = "iot"
        sub_opt = "biomedical_ecg"
    elif "vibration" in t or "bearing" in t or "industrial" in t or "accelerometer" in t:
        main_app = "iot"
        sub_opt = "industrial_vibration"
    elif "meter" in t or "grid" in t or "battery" in t or "ultra low power" in t or "leakage" in t:
        main_app = "iot"
        sub_opt = "smart_metering"
    elif "ppg" in t or "spo2" in t or "pulse" in t or "wearable" in t:
        main_app = "iot"
        sub_opt = "wearable_ppg"
    elif "echo" in t or "reflection" in t or "teleconference" in t:
        main_app = "audio"
        sub_opt = "echo_cancellation"
    elif "speech" in t or "voice" in t or "audio" in t or "sound" in t or "microphone" in t:
        main_app = "audio"
        sub_opt = "speech_enhancement"
    elif "hifi" in t or "equalizer" in t or "audiophile" in t or "music" in t:
        main_app = "audio"
        sub_opt = "hifi_equalizer"
    elif "ultrasound" in t or "sonar" in t or "transducer" in t:
        main_app = "audio"
        sub_opt = "ultrasound_sonar"
    elif "gnss" in t or "gps" in t or "avionics" in t or "anti-jam" in t or "spoof" in t:
        main_app = "aerospace"
        sub_opt = "avionics_gnss"
    elif "hydrophone" in t or "submarine" in t or "naval" in t:
        main_app = "aerospace"
        sub_opt = "sonar_tracking"
    elif "jamming" in t or "electronic warfare" in t or "rwr" in t:
        main_app = "aerospace"
        sub_opt = "electronic_warfare"
    elif "missile" in t or "supersonic" in t or "guidance" in t or "aerospace" in t:
        main_app = "aerospace"
        sub_opt = "missile_telemetry"
    elif "telecom" in t or "doppler" in t or "ddc" in t or "satellite" in t:
        main_app = "telecom"
        sub_opt = "doppler_radar"
    else:
        # Balanced default
        main_app = "audio"
        sub_opt = "speech_enhancement"

    # Filter type extraction
    if "low pass" in t or "lpf" in t:
        inferred["filter_type"] = "LPF"
    elif "high pass" in t or "hpf" in t:
        inferred["filter_type"] = "HPF"
    elif "band pass" in t or "bpf" in t:
        inferred["filter_type"] = "BPF"

    return main_app, sub_opt, inferred


app = Flask(__name__, template_folder=os.path.join(BASE_DIR, "templates"), static_folder=os.path.join(BASE_DIR, "static"))

# Global model cache for instant sub-millisecond inference
REGRESSION_MODEL = None


def get_model():
    global REGRESSION_MODEL
    if REGRESSION_MODEL is None:
        if not os.path.exists(MODEL_PATH):
            raise FileNotFoundError(f"Model file not found at {MODEL_PATH}. Run train_model.py first.")
        REGRESSION_MODEL = joblib.load(MODEL_PATH)
    return REGRESSION_MODEL


def evaluate_dse(max_luts=None, max_power_mw=None, max_delay_ns=None, filter_type=None, clock_ns=DEFAULT_CLOCK_NS, application=None, sub_option=None, custom_req=None):
    """
    Evaluates design space across candidate FIR architectures using the hybrid ML model.
    Supports application preset profiles, hierarchical sub-options, custom text, or optional hardware constraints.
    Returns structured results including winner, runner-ups, application metadata, and constraint status.
    """
    pipeline = get_model()

    app_profile = None
    sub_profile = None

    # Resolve from hierarchical main applications and sub-options
    if application and application in MAIN_APPLICATIONS:
        main_data = MAIN_APPLICATIONS[application]
        app_profile = {
            "id": main_data["id"],
            "name": main_data["name"],
            "icon": main_data["icon"],
            "tagline": main_data["tagline"]
        }
        # Find sub-option
        if sub_option:
            for s in main_data["sub_options"]:
                if s["id"] == sub_option:
                    sub_profile = s
                    break
        if not sub_profile and main_data["sub_options"]:
            sub_profile = main_data["sub_options"][0]
    elif application and str(application).strip().lower() in APPLICATION_PROFILES:
        app_key = str(application).strip().lower()
        app_profile = APPLICATION_PROFILES[app_key]

    # Hardware constraints resolution (Optional - defaults populated from sub-option or safe defaults)
    if sub_profile:
        default_luts = sub_profile["max_luts"]
        default_pwr = sub_profile["max_power"]
        default_dly = sub_profile["max_delay"]
        if not filter_type or filter_type.upper() in ["AUTO", "ALL", ""]:
            filter_type = sub_profile.get("filter_type")
    elif app_profile and "max_luts" in app_profile:
        default_luts = app_profile["max_luts"]
        default_pwr = app_profile["max_power"]
        default_dly = app_profile["max_delay"]
    else:
        default_luts = 400.0
        default_pwr = 360.0
        default_dly = 15.0

    # Apply defaults if user left them optional/blank
    try:
        max_luts = float(max_luts) if max_luts is not None and str(max_luts).strip() != "" else default_luts
    except (ValueError, TypeError):
        max_luts = default_luts

    try:
        max_power_mw = float(max_power_mw) if max_power_mw is not None and str(max_power_mw).strip() != "" else default_pwr
    except (ValueError, TypeError):
        max_power_mw = default_pwr

    try:
        max_delay_ns = float(max_delay_ns) if max_delay_ns is not None and str(max_delay_ns).strip() != "" else default_dly
    except (ValueError, TypeError):
        max_delay_ns = default_dly

    if max_luts <= 0: max_luts = default_luts
    if max_power_mw <= 0: max_power_mw = default_pwr
    if max_delay_ns <= 0: max_delay_ns = default_dly

    if filter_type and filter_type.upper() in ["LPF", "HPF", "BPF"]:
        filter_types = [filter_type.upper()]
        search_scope = f"Scoped Search ({filter_type.upper()})"
    else:
        filter_types = ["LPF", "HPF", "BPF"]
        search_scope = "Global Search (LPF, HPF, BPF)"

    taps_list = [8, 16, 24, 32]
    bits_list = [8, 12, 16]
    unroll_list = [1, 2, 3, 4]

    candidates = []
    for ftype in filter_types:
        for t in taps_list:
            for b in bits_list:
                for u in unroll_list:
                    candidates.append({
                        "Filter_Type": ftype,
                        "Taps": t,
                        "Bit_Width": b,
                        "Unroll_Factor": u
                    })

    cand_df = pd.DataFrame(candidates)
    total_evaluated = len(cand_df)

    # ML Inference
    raw_preds = pipeline.predict(cand_df)

    # Physical clamping and derived metrics
    pred_luts = np.maximum(5.0, raw_preds[:, 0])
    pred_ffs = np.maximum(8.0, raw_preds[:, 1])
    bits_arr = cand_df["Bit_Width"].values
    pred_dsps = np.where(bits_arr <= 8, 0.0, np.maximum(0.0, raw_preds[:, 2]))
    pred_dyn_p = np.maximum(0.001, raw_preds[:, 3])
    pred_total_p_w = DEVICE_STATIC_POWER_W + pred_dyn_p
    pred_total_p_mw = pred_total_p_w * 1000.0
    pred_delay = np.maximum(1.50, raw_preds[:, 5])

    pred_wns = np.round(clock_ns - pred_delay, 3)
    pred_fmax = np.round(1000.0 / pred_delay, 2)

    cand_df["LUTs"] = pred_luts
    cand_df["FFs"] = pred_ffs
    cand_df["DSPs"] = pred_dsps
    cand_df["Dyn_Power_mW"] = pred_dyn_p * 1000.0
    cand_df["Total_Power_W"] = pred_total_p_w
    cand_df["Total_Power_mW"] = pred_total_p_mw
    cand_df["Delay_ns"] = pred_delay
    cand_df["WNS_ns"] = pred_wns
    cand_df["Fmax_MHz"] = pred_fmax
    cand_df["Design_Name"] = [
        f"FIR_{r.Filter_Type}_{int(r.Taps)}T_{int(r.Bit_Width)}B_U{int(r.Unroll_Factor)}"
        for _, r in cand_df.iterrows()
    ]

    # Power Constraint Handling (Dynamic switching vs Total on-chip dissipation)
    # The Virtex-7 baseline static leakage is 326.0 mW.
    # When a budget < 326.0 mW is given (e.g. IoT limit of 150 mW), evaluate against dynamic switching power.
    is_dyn_power_budget = max_power_mw < (DEVICE_STATIC_POWER_W * 1000.0)
    if is_dyn_power_budget:
        pwr_mask = cand_df["Dyn_Power_mW"] <= max_power_mw
        pwr_col = "Dyn_Power_mW"
        pwr_label = f"{max_power_mw:.1f} mW (Active Dynamic Switching Limit)"
        pwr_margin_budget = max(5.0, max_power_mw)
    else:
        pwr_mask = cand_df["Total_Power_mW"] <= max_power_mw
        pwr_col = "Total_Power_mW"
        pwr_label = f"{max_power_mw:.1f} mW (Total On-Chip Dissipation)"
        static_p_mw = DEVICE_STATIC_POWER_W * 1000.0
        pwr_margin_budget = max(5.0, max_power_mw - static_p_mw)

    # Filter by constraints
    valid_mask = (
        (cand_df["LUTs"] <= max_luts) &
        pwr_mask &
        (cand_df["Delay_ns"] <= max_delay_ns)
    )
    valid_df = cand_df[valid_mask].copy()

    if valid_df.empty:
        # Calculate closest candidate
        lut_violation = np.maximum(0.0, (cand_df["LUTs"] - max_luts) / max_luts)
        pwr_violation = np.maximum(0.0, (cand_df[pwr_col] - max_power_mw) / max_power_mw)
        dly_violation = np.maximum(0.0, (cand_df["Delay_ns"] - max_delay_ns) / max_delay_ns)
        cand_df["Deficit"] = lut_violation + pwr_violation + dly_violation
        closest = cand_df.sort_values(by="Deficit").iloc[0]

        bottlenecks = []
        if closest["LUTs"] > max_luts:
            bottlenecks.append({
                "metric": "Logic LUTs",
                "required": float(max_luts),
                "predicted": round(float(closest["LUTs"]), 1),
                "excess": round(float(closest["LUTs"] - max_luts), 1),
                "unit": "LUTs"
            })
        if closest[pwr_col] > max_power_mw:
            bottlenecks.append({
                "metric": "Dynamic Power Limit" if is_dyn_power_budget else "Total Power",
                "required": float(max_power_mw),
                "predicted": round(float(closest[pwr_col]), 1),
                "excess": round(float(closest[pwr_col] - max_power_mw), 1),
                "unit": "mW (Dyn)" if is_dyn_power_budget else "mW"
            })
        if closest["Delay_ns"] > max_delay_ns:
            bottlenecks.append({
                "metric": "Critical Delay",
                "required": float(max_delay_ns),
                "predicted": round(float(closest["Delay_ns"]), 2),
                "excess": round(float(closest["Delay_ns"] - max_delay_ns), 2),
                "unit": "ns"
            })

        return {
            "status": "no_valid_design",
            "search_scope": search_scope,
            "application_profile": app_profile,
            "total_evaluated": total_evaluated,
            "is_dyn_power_budget": is_dyn_power_budget,
            "power_budget_label": pwr_label,
            "closest_candidate": {
                "design_name": closest["Design_Name"],
                "filter_type": closest["Filter_Type"],
                "taps": int(closest["Taps"]),
                "bit_width": int(closest["Bit_Width"]),
                "unroll_factor": int(closest["Unroll_Factor"]),
                "luts": round(float(closest["LUTs"]), 1),
                "total_power_mw": round(float(closest["Total_Power_mW"]), 1),
                "dyn_power_mw": round(float(closest["Dyn_Power_mW"]), 2),
                "delay_ns": round(float(closest["Delay_ns"]), 2),
                "fmax_mhz": round(float(closest["Fmax_MHz"]), 2)
            },
            "bottlenecks": bottlenecks
        }

    # Rank valid candidates with Multi-Objective Fitness
    pwr_margin = np.clip((pwr_margin_budget - valid_df["Dyn_Power_mW"]) / pwr_margin_budget, 0.0, 1.0)
    lut_margin = (max_luts - valid_df["LUTs"]) / max_luts
    dly_margin = (max_delay_ns - valid_df["Delay_ns"]) / max_delay_ns
    ppa_margin = 0.40 * pwr_margin + 0.35 * lut_margin + 0.25 * dly_margin

    cap_score = (
        0.50 * (valid_df["Taps"] / 32.0) +
        0.30 * (valid_df["Bit_Width"] / 16.0) +
        0.20 * (valid_df["Unroll_Factor"] / 4.0)
    )

    valid_df["Fitness_Score"] = np.round((0.60 * ppa_margin + 0.40 * cap_score) * 100.0, 1)
    ranked_df = valid_df.sort_values(by="Fitness_Score", ascending=False).reset_index(drop=True)

    def format_candidate(row, rank=1):
        v_name = f"{row['Design_Name']}.v"
        v_path = os.path.join(VERILOG_DIR, v_name)
        power_usage_pct = (
            round(float(row["Dyn_Power_mW"] / max_power_mw * 100.0), 1)
            if is_dyn_power_budget
            else round(float(row["Total_Power_mW"] / max_power_mw * 100.0), 1)
        )
        return {
            "rank": rank,
            "design_name": row["Design_Name"],
            "filter_type": row["Filter_Type"],
            "taps": int(row["Taps"]),
            "bit_width": int(row["Bit_Width"]),
            "unroll_factor": int(row["Unroll_Factor"]),
            "fitness_score": float(row["Fitness_Score"]),
            "alloc_luts": int(round(row["LUTs"])),
            "est_luts": round(float(row["LUTs"]), 1),
            "alloc_ffs": int(round(row["FFs"])),
            "est_ffs": round(float(row["FFs"]), 1),
            "alloc_dsps": int(round(row["DSPs"])),
            "est_dsps": round(float(row["DSPs"]), 1),
            "dyn_power_mw": round(float(row["Dyn_Power_mW"]), 2),
            "static_power_mw": round(DEVICE_STATIC_POWER_W * 1000.0, 1),
            "total_power_mw": round(float(row["Total_Power_mW"]), 2),
            "total_power_w": round(float(row["Total_Power_W"]), 4),
            "delay_ns": round(float(row["Delay_ns"]), 3),
            "delay_margin_ns": round(float(max_delay_ns - row["Delay_ns"]), 3),
            "wns_ns": round(float(row["WNS_ns"]), 3),
            "fmax_mhz": round(float(row["Fmax_MHz"]), 2),
            "timing_met": bool(row["WNS_ns"] >= 0.0),
            "lut_usage_pct": round(float(row["LUTs"] / max_luts * 100.0), 1),
            "power_usage_pct": power_usage_pct,
            "is_dyn_power_budget": is_dyn_power_budget,
            "power_budget_label": pwr_label,
            "delay_usage_pct": round(float(row["Delay_ns"] / max_delay_ns * 100.0), 1),
            "download_url": f"/api/verilog/{row['Design_Name']}?download=1",
            "verilog_filename": v_name,
            "verilog_exists": os.path.exists(v_path)
        }

    winner = format_candidate(ranked_df.iloc[0], rank=1)

    # Top runner-ups (up to 5)
    runner_ups = []
    for i in range(min(5, len(ranked_df))):
        runner_ups.append(format_candidate(ranked_df.iloc[i], rank=i + 1))

    return {
        "status": "success",
        "search_scope": search_scope,
        "total_evaluated": total_evaluated,
        "valid_count": len(ranked_df),
        "application_profile": app_profile,
        "sub_profile": sub_profile,
        "custom_requirement": custom_req,
        "is_dyn_power_budget": is_dyn_power_budget,
        "power_budget_label": pwr_label,
        "winner": winner,
        "runner_ups": runner_ups,
        "constraints": {
            "max_luts": max_luts,
            "max_power_mw": max_power_mw,
            "max_delay_ns": max_delay_ns,
            "clock_ns": clock_ns,
            "filter_type": filter_type,
            "application": application,
            "sub_option": sub_option
        }
    }


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/profiles", methods=["GET"])
def api_profiles():
    """Returns application preset profiles."""
    return jsonify(APPLICATION_PROFILES)


@app.route("/api/applications", methods=["GET"])
def api_applications():
    """Returns hierarchical Main Applications and their 4 Sub-Options."""
    return jsonify(MAIN_APPLICATIONS)


@app.route("/api/parse-requirement", methods=["POST"])
def api_parse_requirement():
    """Parses freeform user text requirement to infer application and sub-option."""
    try:
        data = request.get_json() or {}
        req_text = data.get("requirement", "")
        main_app, sub_opt, inferred = parse_custom_requirement(req_text)
        return jsonify({
            "status": "success",
            "main_application": main_app,
            "sub_option": sub_opt,
            "inferred": inferred
        })
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 400


@app.route("/api/solve", methods=["POST"])
def api_solve():
    try:
        data = request.get_json() or {}
        custom_req = str(data.get("custom_requirement", "")).strip()
        main_app = data.get("main_application")
        sub_opt = data.get("sub_option")
        application = data.get("application")

        if not main_app and custom_req:
            inferred_main, inferred_sub, inferred_params = parse_custom_requirement(custom_req)
            main_app = inferred_main
            if not sub_opt:
                sub_opt = inferred_sub

        target_app = main_app or application
        if target_app in ["", "custom", "CUSTOM", "none", "None", None]:
            target_app = None

        # Handle target_freq_mhz if provided
        target_freq = data.get("target_freq_mhz")
        max_delay = data.get("max_delay")
        if (max_delay is None or str(max_delay).strip() == "") and target_freq:
            try:
                tf = float(target_freq)
                if tf > 0:
                    max_delay = round(1000.0 / tf, 3)
            except (ValueError, TypeError):
                pass

        max_luts = data.get("max_luts")
        max_power = data.get("max_power")
        filter_type = data.get("filter_type")
        if filter_type in ["ALL", "", "Auto", "AUTO", None]:
            filter_type = None
        clock_ns = float(data.get("clock_ns", DEFAULT_CLOCK_NS))

        res = evaluate_dse(
            max_luts=max_luts,
            max_power_mw=max_power,
            max_delay_ns=max_delay,
            filter_type=filter_type,
            clock_ns=clock_ns,
            application=target_app,
            sub_option=sub_opt,
            custom_req=custom_req
        )
        return jsonify(res)
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 400


@app.route("/api/verilog/<design_name>", methods=["GET"])
def api_verilog(design_name):
    # Sanitize module name
    clean_name = os.path.basename(design_name).replace(".v", "")
    filename = f"{clean_name}.v"
    filepath = os.path.join(VERILOG_DIR, filename)

    if not os.path.exists(filepath):
        return jsonify({"error": f"Verilog file '{filename}' not found."}), 404

    as_attachment = request.args.get("download", "0") == "1"
    if as_attachment:
        return send_file(filepath, as_attachment=True, download_name=filename)

    with open(filepath, "r", encoding="utf-8") as f:
        code = f.read()

    return jsonify({
        "design_name": clean_name,
        "filename": filename,
        "line_count": len(code.splitlines()),
        "code": code
    })


@app.route("/api/metrics", methods=["GET"])
def api_metrics():
    """Returns Timing Closure Classifier performance metrics for academic report (Train and Test)."""
    if not os.path.exists(DATASET_PATH):
        return jsonify({"error": "Dataset not found"}), 404

    from sklearn.ensemble import RandomForestClassifier
    from sklearn.model_selection import train_test_split
    from sklearn.preprocessing import OneHotEncoder
    from sklearn.compose import ColumnTransformer
    from sklearn.pipeline import Pipeline
    from sklearn.metrics import classification_report, accuracy_score, confusion_matrix

    df = pd.read_csv(DATASET_PATH)
    y = (df["WNS_ns"] >= 0).astype(int)
    X = df[["Filter_Type", "Taps", "Bit_Width", "Unroll_Factor"]]

    preprocessor = ColumnTransformer([
        ("cat", OneHotEncoder(sparse_output=False, handle_unknown="ignore"), ["Filter_Type"]),
        ("num", "passthrough", ["Taps", "Bit_Width", "Unroll_Factor"])
    ])

    clf_pipeline = Pipeline([
        ("prep", preprocessor),
        ("rf", RandomForestClassifier(n_estimators=100, random_state=42))
    ])

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.20, random_state=42, stratify=y
    )

    clf_pipeline.fit(X_train, y_train)
    y_train_pred = clf_pipeline.predict(X_train)
    y_test_pred = clf_pipeline.predict(X_test)

    train_acc = float(accuracy_score(y_train, y_train_pred))
    test_acc = float(accuracy_score(y_test, y_test_pred))

    train_report = classification_report(
        y_train, y_train_pred, target_names=["Timing Violated (WNS < 0)", "Timing Met (WNS >= 0)"], output_dict=True
    )
    test_report = classification_report(
        y_test, y_test_pred, target_names=["Timing Violated (WNS < 0)", "Timing Met (WNS >= 0)"], output_dict=True
    )
    cm_test = confusion_matrix(y_test, y_test_pred).tolist()
    cm_train = confusion_matrix(y_train, y_train_pred).tolist()

    return jsonify({
        "accuracy": round(test_acc * 100.0, 2),
        "test_accuracy": round(test_acc * 100.0, 2),
        "train_accuracy": round(train_acc * 100.0, 2),
        "total_samples": len(df),
        "train_samples": len(X_train),
        "test_samples": len(X_test),
        "report": test_report,        # Backward compatibility
        "test_report": test_report,
        "train_report": train_report,
        "confusion_matrix": cm_test,
        "confusion_matrix_train": cm_train,
        "features": ["Filter_Type", "Taps", "Bit_Width", "Unroll_Factor"],
        "target": "Timing_Met (WNS >= 0 at 100 MHz clock constraint)"
    })


def open_browser():
    webbrowser.open_new("http://127.0.0.1:5000")


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    no_browser = "--no-browser" in sys.argv

    # Ensure regression model is loaded
    print("\n[+] Initializing ML Recommendation Engine...")
    get_model()
    print("[+] Model loaded successfully. Starting GUI Server on http://127.0.0.1:5000 ...")

    if not no_browser:
        threading.Timer(1.2, open_browser).start()

    app.run(host="127.0.0.1", port=port, debug=False)

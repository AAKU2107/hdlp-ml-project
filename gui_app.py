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
DEVICE_STATIC_POWER_W = 0.3260  # Virtex-7 690T static leakage (326 mW)
DEFAULT_CLOCK_NS = 10.000       # 10.0 ns = 100 MHz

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


def evaluate_dse(max_luts, max_power_mw, max_delay_ns, filter_type=None, clock_ns=DEFAULT_CLOCK_NS):
    """
    Evaluates design space across candidate FIR architectures using the hybrid ML model.
    Returns structured results including winner, runner-ups, and constraint status.
    """
    pipeline = get_model()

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

    # Filter by user constraints
    valid_mask = (
        (cand_df["LUTs"] <= max_luts) &
        (cand_df["Total_Power_mW"] <= max_power_mw) &
        (cand_df["Delay_ns"] <= max_delay_ns)
    )
    valid_df = cand_df[valid_mask].copy()

    if valid_df.empty:
        # Calculate closest candidate
        lut_violation = np.maximum(0.0, (cand_df["LUTs"] - max_luts) / max_luts)
        pwr_violation = np.maximum(0.0, (cand_df["Total_Power_mW"] - max_power_mw) / max_power_mw)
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
        if closest["Total_Power_mW"] > max_power_mw:
            bottlenecks.append({
                "metric": "Total Power",
                "required": float(max_power_mw),
                "predicted": round(float(closest["Total_Power_mW"]), 1),
                "excess": round(float(closest["Total_Power_mW"] - max_power_mw), 1),
                "unit": "mW"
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
            "total_evaluated": total_evaluated,
            "closest_candidate": {
                "design_name": closest["Design_Name"],
                "filter_type": closest["Filter_Type"],
                "taps": int(closest["Taps"]),
                "bit_width": int(closest["Bit_Width"]),
                "unroll_factor": int(closest["Unroll_Factor"]),
                "luts": round(float(closest["LUTs"]), 1),
                "total_power_mw": round(float(closest["Total_Power_mW"]), 1),
                "delay_ns": round(float(closest["Delay_ns"]), 2),
                "fmax_mhz": round(float(closest["Fmax_MHz"]), 2)
            },
            "bottlenecks": bottlenecks
        }

    # Rank valid candidates with Multi-Objective Fitness
    static_p_mw = DEVICE_STATIC_POWER_W * 1000.0
    dyn_budget = max(5.0, max_power_mw - static_p_mw)
    pwr_margin = np.clip((dyn_budget - valid_df["Dyn_Power_mW"]) / dyn_budget, 0.0, 1.0)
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
            "static_power_mw": round(static_p_mw, 1),
            "total_power_mw": round(float(row["Total_Power_mW"]), 2),
            "total_power_w": round(float(row["Total_Power_W"]), 4),
            "delay_ns": round(float(row["Delay_ns"]), 3),
            "delay_margin_ns": round(float(max_delay_ns - row["Delay_ns"]), 3),
            "wns_ns": round(float(row["WNS_ns"]), 3),
            "fmax_mhz": round(float(row["Fmax_MHz"]), 2),
            "timing_met": bool(row["WNS_ns"] >= 0.0),
            "lut_usage_pct": round(float(row["LUTs"] / max_luts * 100.0), 1),
            "power_usage_pct": round(float(row["Total_Power_mW"] / max_power_mw * 100.0), 1),
            "delay_usage_pct": round(float(row["Delay_ns"] / max_delay_ns * 100.0), 1),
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
        "winner": winner,
        "runner_ups": runner_ups,
        "constraints": {
            "max_luts": max_luts,
            "max_power_mw": max_power_mw,
            "max_delay_ns": max_delay_ns,
            "clock_ns": clock_ns,
            "filter_type": filter_type
        }
    }


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/solve", methods=["POST"])
def api_solve():
    try:
        data = request.get_json() or {}
        max_luts = float(data.get("max_luts", 300))
        max_power = float(data.get("max_power", 360))
        max_delay = float(data.get("max_delay", 20.0))
        filter_type = data.get("filter_type")
        if filter_type in ["ALL", "", None]:
            filter_type = None
        clock_ns = float(data.get("clock_ns", DEFAULT_CLOCK_NS))

        res = evaluate_dse(max_luts, max_power, max_delay, filter_type=filter_type, clock_ns=clock_ns)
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
    """Returns Timing Closure Classifier performance metrics for academic report."""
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
    y_pred = clf_pipeline.predict(X_test)

    acc = float(accuracy_score(y_test, y_pred))
    report = classification_report(
        y_test, y_pred, target_names=["Timing Violated (WNS < 0)", "Timing Met (WNS >= 0)"], output_dict=True
    )
    cm = confusion_matrix(y_test, y_pred).tolist()

    return jsonify({
        "accuracy": round(acc * 100.0, 2),
        "total_samples": len(df),
        "train_samples": len(X_train),
        "test_samples": len(X_test),
        "report": report,
        "confusion_matrix": cm,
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

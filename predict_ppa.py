#!/usr/bin/env python3
"""
IoT Constraint-Driven FPGA DSE Recommendation Engine & Solver
==============================================================
Step 4 Recommendation Tool:
- Input: User specifies physical IoT constraints (--filter, --max-luts, --max-power, --max-delay).
- Search Engine: Evaluates the complete multi-parameter grid (Taps: 8-32, Bits: 8-16, Unroll: 1-4)
  using the untouched hybrid surrogate regression pipeline ('fir_rf_model.pkl').
- Optimization: Filters valid designs and selects the #1 Optimal Winner ranked by PPA Fitness.
- Handoff: Pinpoints and hands off the exact synthesizable Verilog module from 'output_verilog/'.
- Classification Metrics (--metrics): Evaluates Timing Closure Classification (Timing_Met: WNS >= 0)
  displaying standard Precision, Recall, and F1-Score for academic documentation.
"""

import os
import sys
import argparse
import numpy as np
import pandas as pd
import joblib

# Import custom transformer so joblib resolves classes within the shared module namespace
from model_utils import HardwarePhysicsTransformer

DEFAULT_MODEL_PATH = "fir_rf_model.pkl"
DEFAULT_DATASET_PATH = "vivado_real_dataset.csv"
VERILOG_DIR = "output_verilog"
DEVICE_STATIC_POWER_W = 0.3260  # Virtex-7 690T baseline static leakage (326.0 mW)
DEFAULT_CLOCK_NS = 10.000       # Target clock period constraint (10.0 ns = 100.0 MHz)

# High-level Application Preset Profiles
APPLICATION_PROFILES = {
    "iot": {
        "name": "Ultra-Low Power IoT Sensor",
        "description": "Ultra-low power and area envelope for battery-operated IoT nodes",
        "max_luts": 150.0,
        "max_power": 150.0,
        "max_delay": 40.0,
    },
    "audio": {
        "name": "Consumer Audio DSP",
        "description": "Balanced latency, power, and fidelity for embedded audio processing",
        "max_luts": 400.0,
        "max_power": 350.0,
        "max_delay": 15.0,
    },
    "telecom": {
        "name": "High-Speed 5G Telecom / Radar",
        "description": "High-throughput and ultra-low latency for 5G baseband and radar signal chains",
        "max_luts": 800.0,
        "max_power": 600.0,
        "max_delay": 5.0,
    },
}


def parse_arguments():
    """Parse user CLI arguments for IoT constraints, application profiles, or classification metrics."""
    parser = argparse.ArgumentParser(
        description="AI-Assisted IoT Constraint Solver & FPGA FIR Filter Recommendation Engine",
        formatter_class=argparse.RawTextHelpFormatter,
    )

    # 1. High-Level Application Preset Profile
    parser.add_argument(
        "--application",
        type=lambda s: s.strip().lower(),
        choices=list(APPLICATION_PROFILES.keys()),
        default=None,
        help="Application preset profile: 'iot', 'audio', or 'telecom' (automatically configures LUT, Power, and Delay limits)",
    )

    # 2. Hardware Physical Constraint Inputs (Manual)
    parser.add_argument(
        "--filter",
        type=lambda s: s.strip().upper(),
        choices=["LPF", "HPF", "BPF"],
        default=None,
        help="Optional filter type filter: LPF, HPF, or BPF (Default: Global search across ALL types)",
    )
    parser.add_argument(
        "--max-luts",
        type=float,
        help="Maximum allowed Logic LUTs budget (e.g., 150, 400, 800)",
    )
    parser.add_argument(
        "--max-power",
        type=float,
        help="Maximum allowed Power budget in milliwatts (mW) (e.g., 150, 350, 600)",
    )
    parser.add_argument(
        "--max-delay",
        type=float,
        help="Maximum allowed critical path delay in nanoseconds (ns) (e.g., 5.0, 15.0, 40.0)",
    )
    parser.add_argument(
        "--clock-ns",
        type=float,
        default=DEFAULT_CLOCK_NS,
        help=f"Target clock period constraint in nanoseconds (default: {DEFAULT_CLOCK_NS:.1f} ns = {1000.0/DEFAULT_CLOCK_NS:.1f} MHz)",
    )
    parser.add_argument(
        "--model",
        type=str,
        default=DEFAULT_MODEL_PATH,
        help=f"Path to serialized regression model pipeline (default: '{DEFAULT_MODEL_PATH}')",
    )
    parser.add_argument(
        "--dataset",
        type=str,
        default=DEFAULT_DATASET_PATH,
        help=f"Path to dataset CSV for classification evaluation (default: '{DEFAULT_DATASET_PATH}')",
    )
    parser.add_argument(
        "--metrics",
        action="store_true",
        help="Hidden flag: Train Timing Closure Classifier and display Precision, Recall, and F1 scores",
    )

    args = parser.parse_args()

    # If --metrics is requested, skip constraint input validation
    if args.metrics:
        return args

    # 3. Application Preset Profile Override & Notification
    if args.application:
        profile = APPLICATION_PROFILES[args.application]
        args.max_luts = profile["max_luts"]
        args.max_power = profile["max_power"]
        args.max_delay = profile["max_delay"]

        print("\n" + "=" * 75)
        print(f"  [+] LOADED APPLICATION PROFILE: '{args.application.upper()}' ({profile['name']})")
        print("===========================================================================")
        print(f"      - Description            : {profile['description']}")
        print(f"      - Physical Limits Set    :")
        print(f"          * Max Logic LUTs     : <= {args.max_luts:.1f} LUTs")
        if args.max_power < DEVICE_STATIC_POWER_W * 1000.0:
            print(f"          * Max Power Limit    : <= {args.max_power:.1f} mW (Active dynamic switching budget)")
        else:
            print(f"          * Max Power Limit    : <= {args.max_power:.1f} mW (Total on-chip dissipation)")
        print(f"          * Max Critical Delay : <= {args.max_delay:.2f} ns (Min Freq: {1000.0/args.max_delay:.1f} MHz)")
        print("===========================================================================\n")
    else:
        # Otherwise validate required IoT constraint inputs (global search: filter is optional)
        missing = []
        if args.max_luts is None:
            missing.append("--max-luts (e.g., --max-luts 300)")
        if args.max_power is None:
            missing.append("--max-power (e.g., --max-power 360)")
        if args.max_delay is None:
            missing.append("--max-delay (e.g., --max-delay 15.0)")

        if missing:
            print("\n[!] Input Error: Missing required constraints.")
            print("    You can either choose a high-level application preset:")
            print("      python predict_ppa.py --application [iot | audio | telecom]")
            print("    Or specify physical hardware limits manually:")
            for m in missing:
                print(f"      * {m}")
            print("\n    Example: python predict_ppa.py --application iot")
            print("    Example: python predict_ppa.py --max-luts 300 --max-power 360 --max-delay 15.0")
            print("    Or run with '--metrics' to view classification performance.\n")
            sys.exit(1)

    # Sanity bounds check
    if args.max_luts <= 0:
        print(f"\n[!] Input Error: --max-luts must be positive (received: {args.max_luts}).\n")
        sys.exit(1)
    if args.max_power <= 0:
        print(f"\n[!] Input Error: --max-power must be positive (received: {args.max_power}).\n")
        sys.exit(1)
    if args.max_delay <= 0:
        print(f"\n[!] Input Error: --max-delay must be positive (received: {args.max_delay}).\n")
        sys.exit(1)

    return args


def run_classification_metrics(dataset_path: str):
    """
    Trains a Timing Closure Classifier on vivado_real_dataset.csv
    predicting Timing_Met (1 if WNS >= 0 else 0) and prints standard
    scikit-learn classification reports (Precision, Recall, F1 Score)
    for both the Training Set and the Testing Set.
    """
    if not os.path.exists(dataset_path):
        print(f"\n[!] Error: Dataset not found at '{os.path.abspath(dataset_path)}'\n")
        sys.exit(1)

    from sklearn.ensemble import RandomForestClassifier
    from sklearn.model_selection import train_test_split
    from sklearn.preprocessing import OneHotEncoder
    from sklearn.compose import ColumnTransformer
    from sklearn.pipeline import Pipeline
    from sklearn.metrics import classification_report, accuracy_score

    df = pd.read_csv(dataset_path)

    # Target: 1 if design meets the 100 MHz clock constraint (WNS >= 0), 0 if violated
    y = (df["WNS_ns"] >= 0).astype(int)
    X = df[["Filter_Type", "Taps", "Bit_Width", "Unroll_Factor"]]

    # Preprocessing
    preprocessor = ColumnTransformer(
        [
            ("cat", OneHotEncoder(sparse_output=False, handle_unknown="ignore"), ["Filter_Type"]),
            ("num", "passthrough", ["Taps", "Bit_Width", "Unroll_Factor"]),
        ]
    )

    clf_pipeline = Pipeline(
        [
            ("prep", preprocessor),
            ("rf", RandomForestClassifier(n_estimators=100, random_state=42)),
        ]
    )

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.20, random_state=42, stratify=y
    )

    clf_pipeline.fit(X_train, y_train)
    y_train_pred = clf_pipeline.predict(X_train)
    y_test_pred = clf_pipeline.predict(X_test)

    train_acc = accuracy_score(y_train, y_train_pred)
    test_acc = accuracy_score(y_test, y_test_pred)

    print("\n" + "=" * 75)
    print("      AI-ASSISTED FPGA TIMING CLOSURE CLASSIFIER EVALUATION REPORT       ")
    print("===========================================================================")
    print("  MODEL METADATA & EXPERIMENT SETUP:")
    print("    * Classification Target : Timing_Met (1 = Timing Met [WNS >= 0], 0 = Violated [WNS < 0])")
    print("    * Estimator             : RandomForestClassifier(n_estimators=100, random_state=42)")
    print(f"    * Dataset Size          : {len(df)} total physical Vivado implementations")
    print(f"    * Train / Test Split    : {len(X_train)} Train (80%) | {len(X_test)} Test (20%) [Stratified]")
    print(f"    * Training Set Accuracy : {train_acc * 100:.2f}%")
    print(f"    * Testing Set Accuracy  : {test_acc * 100:.2f}%")
    print("-" * 75)
    print(f"  [1] TRAINING SET CLASSIFICATION REPORT (N = {len(X_train)} samples):")
    print("---------------------------------------------------------------------------")
    print(
        classification_report(
            y_train,
            y_train_pred,
            target_names=["Timing_Violated (0)", "Timing_Met (1)"],
            digits=4,
        )
    )
    print("-" * 75)
    print(f"  [2] TESTING SET CLASSIFICATION REPORT (N = {len(X_test)} samples):")
    print("---------------------------------------------------------------------------")
    print(
        classification_report(
            y_test,
            y_test_pred,
            target_names=["Timing_Violated (0)", "Timing_Met (1)"],
            digits=4,
        )
    )
    print("===========================================================================\n")
    sys.exit(0)


def load_regression_model(model_path: str):
    """Load the trained scikit-learn hybrid regression Pipeline from disk."""
    if not os.path.exists(model_path):
        print(f"\n[!] Error: Regression model file not found at '{os.path.abspath(model_path)}'")
        print("    Please run 'python train_model.py' to generate 'fir_rf_model.pkl'.\n")
        sys.exit(1)

    try:
        pipeline = joblib.load(model_path)
        return pipeline
    except Exception as e:
        print(f"\n[!] Error loading model file '{model_path}': {e}\n")
        sys.exit(1)


def solve_iot_constraints(args, pipeline):
    """
    Evaluates parameter configurations across all filter types (LPF, HPF, BPF) or the requested filter,
    filters by user physical constraints, ranks by PPA Fitness, and selects the winning design.
    """
    # 1. Determine search space: global across all 3 filter types or scoped to a specific filter
    if args.filter:
        filter_types = [args.filter]
        search_scope_str = f"Specific Filter ({args.filter})"
    else:
        filter_types = ["LPF", "HPF", "BPF"]
        search_scope_str = "Global Search (LPF, HPF, BPF)"

    taps_list = [8, 16, 24, 32]
    bits_list = [8, 12, 16]
    unroll_list = [1, 2, 3, 4]

    candidates = []
    for ftype in filter_types:
        for t in taps_list:
            for b in bits_list:
                for u in unroll_list:
                    candidates.append(
                        {
                            "Filter_Type": ftype,
                            "Taps": t,
                            "Bit_Width": b,
                            "Unroll_Factor": u,
                        }
                    )

    cand_df = pd.DataFrame(candidates)
    total_evaluated = len(cand_df)

    # 2. Batch predict PPA using untouched hybrid regression model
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
    target_clock_ns = args.clock_ns
    target_freq_mhz = 1000.0 / target_clock_ns
    pred_wns = np.round(target_clock_ns - pred_delay, 3)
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

    # 3. Filter candidates by user constraints
    is_dyn_power_budget = args.max_power < (DEVICE_STATIC_POWER_W * 1000.0)
    if is_dyn_power_budget:
        pwr_mask = cand_df["Dyn_Power_mW"] <= args.max_power
        pwr_col = "Dyn_Power_mW"
        pwr_label = f"{args.max_power:.1f} mW (Active Dynamic Switching Limit)"
        pwr_margin_budget = max(5.0, args.max_power)
    else:
        pwr_mask = cand_df["Total_Power_mW"] <= args.max_power
        pwr_col = "Total_Power_mW"
        pwr_label = f"{args.max_power:.1f} mW (Total On-Chip Dissipation)"
        static_p_mw = DEVICE_STATIC_POWER_W * 1000.0
        pwr_margin_budget = max(5.0, args.max_power - static_p_mw)

    valid_mask = (
        (cand_df["LUTs"] <= args.max_luts)
        & pwr_mask
        & (cand_df["Delay_ns"] <= args.max_delay)
    )
    valid_df = cand_df[valid_mask].copy()

    # 4. Handle Case: No design met all constraints
    if valid_df.empty:
        # Identify the closest candidate (minimal normalized violation)
        lut_violation = np.maximum(0.0, (cand_df["LUTs"] - args.max_luts) / args.max_luts)
        pwr_violation = np.maximum(0.0, (cand_df[pwr_col] - args.max_power) / args.max_power)
        dly_violation = np.maximum(0.0, (cand_df["Delay_ns"] - args.max_delay) / args.max_delay)
        total_deficit = lut_violation + pwr_violation + dly_violation
        cand_df["Deficit"] = total_deficit
        closest = cand_df.sort_values(by="Deficit").iloc[0]

        print("\n" + "=" * 75)
        print("          AI-ASSISTED FPGA FIR FILTER CONSTRAINT SOLVER REPORT           ")
        print("===========================================================================")
        print("  [USER CONSTRAINTS]:")
        print(f"      - Search Scope          : {search_scope_str}")
        if hasattr(args, "application") and args.application:
            print(f"      - Application Preset    : {args.application.upper()} ({APPLICATION_PROFILES[args.application]['name']})")
        print(f"      - Max Logic LUTs Budget : {args.max_luts:.1f} LUTs")
        print(f"      - Max Power Limit       : {pwr_label}")
        print(f"      - Max Critical Delay    : {args.max_delay:.2f} ns (Min Freq: {1000.0/args.max_delay:.1f} MHz)")
        print("-" * 75)
        print("  [!] NO VALID DESIGN MEETS ALL CONSTRAINTS CONCURRENTLY!")
        print(f"      Total Evaluated   : {total_evaluated} candidate designs")
        print(f"      Closest Candidate : {closest['Design_Name']}")
        print(f"      Candidate Metrics : LUTs = {closest['LUTs']:.1f}, Power = {closest[pwr_col]:.1f} mW, Delay = {closest['Delay_ns']:.2f} ns")
        print("      Bottlenecks:")
        if closest["LUTs"] > args.max_luts:
            print(f"        * Exceeded LUTs by {closest['LUTs'] - args.max_luts:.1f} LUTs")
        if closest[pwr_col] > args.max_power:
            print(f"        * Exceeded Power by {closest[pwr_col] - args.max_power:.1f} mW")
        if closest["Delay_ns"] > args.max_delay:
            print(f"        * Exceeded Delay by {closest['Delay_ns'] - args.max_delay:.2f} ns")
        print("\n      Recommendation: Relax the bottleneck constraint above to find valid configurations.")
        print("===========================================================================\n")
        sys.exit(0)

    # 5. Rank surviving candidates by Multi-Objective PPA & Capability Fitness Score
    pwr_margin = np.clip((pwr_margin_budget - valid_df["Dyn_Power_mW"]) / pwr_margin_budget, 0.0, 1.0)

    # Area & Timing Margins
    lut_margin = (args.max_luts - valid_df["LUTs"]) / args.max_luts
    dly_margin = (args.max_delay - valid_df["Delay_ns"]) / args.max_delay
    ppa_margin = 0.40 * pwr_margin + 0.35 * lut_margin + 0.25 * dly_margin

    # DSP Capability Bonus (rewards higher tap order, precision, and throughput when budgets permit)
    cap_score = (
        0.50 * (valid_df["Taps"] / 32.0)
        + 0.30 * (valid_df["Bit_Width"] / 16.0)
        + 0.20 * (valid_df["Unroll_Factor"] / 4.0)
    )

    # Composite Balanced Fitness Score (60% PPA Safety Margin + 40% DSP Quality/Precision)
    valid_df["Fitness_Score"] = np.round((0.60 * ppa_margin + 0.40 * cap_score) * 100.0, 1)

    # Sort descending by Fitness
    ranked_df = valid_df.sort_values(by="Fitness_Score", ascending=False).reset_index(drop=True)
    winner = ranked_df.iloc[0]

    # Discrete Silicon Hardware Allocations (rounded to physical FPGA slices)
    alloc_luts = int(round(winner["LUTs"]))
    alloc_ffs = int(round(winner["FFs"]))
    alloc_dsps = int(round(winner["DSPs"]))

    # Check synthesizable Verilog file existence on disk
    v_filename = f"{winner['Design_Name']}.v"
    v_filepath = os.path.join(VERILOG_DIR, v_filename)
    v_exists = os.path.exists(v_filepath)

    # 6. Display Clean, Professional ASCII Report
    print("\n" + "=" * 75)
    print("          AI-ASSISTED FPGA FIR FILTER CONSTRAINT SOLVER REPORT           ")
    print("===========================================================================")
    print("  [USER CONSTRAINTS]:")
    print(f"      - Search Scope           : {search_scope_str}")
    if hasattr(args, "application") and args.application:
        print(f"      - Application Preset     : {args.application.upper()} ({APPLICATION_PROFILES[args.application]['name']})")
    print(f"      - Max Allowed Logic LUTs : {args.max_luts:.1f} LUTs")
    print(f"      - Max Allowed Power      : {pwr_label}")
    print(f"      - Max Allowed Delay      : {args.max_delay:.2f} ns (Min Freq: {1000.0/args.max_delay:.1f} MHz)")
    print(f"      - Target Clock Constraint: {target_clock_ns:.3f} ns ({target_freq_mhz:.1f} MHz)")
    print("-" * 75)
    print("  [WINNING DESIGN FOUND]:")
    print(f"      * Target Module          : {winner['Design_Name']}")
    print(f"      * Recommended Filter Type: {winner['Filter_Type']}")
    print(f"      * Filter Architecture   : {int(winner['Taps'])} Taps | {int(winner['Bit_Width'])}-bit signed | Unroll Factor {int(winner['Unroll_Factor'])}")
    print(f"      * Optimization Rank      : Rank #1 (Out of {len(ranked_df)} valid designs from {total_evaluated} evaluated)")
    print(f"      * PPA Fitness Score      : {winner['Fitness_Score']:.1f} / 100  (Balanced Efficiency & Precision)")
    print("-" * 75)
    print("  [PREDICTED METRICS]:")
    print(f"      * Logic LUTs Utilization : {alloc_luts:8d} LUTs   (est. {winner['LUTs']:.1f} | Budget: {args.max_luts:.1f} LUTs)")
    print(f"      * Registers (Flip-Flops) : {alloc_ffs:8d} FFs    (est. {winner['FFs']:.1f})")
    print(f"      * DSP48E1 Hard Slices    : {alloc_dsps:8d} DSPs   (est. {winner['DSPs']:.1f})")
    print(f"      * Dynamic Switching Power: {winner['Dyn_Power_mW']:8.2f} mW")
    print(f"      * Total On-Chip Power    : {winner['Total_Power_mW']:8.2f} mW  ({winner['Total_Power_W']:.4f} W)")
    print(f"      * Critical Path Delay    : {winner['Delay_ns']:8.3f} ns   (Budget: {args.max_delay:.2f} ns | Margin: +{args.max_delay - winner['Delay_ns']:.3f} ns)")
    print(f"      * Worst Slack (WNS)      : {winner['WNS_ns']:+8.3f} ns   (@ {target_clock_ns:.1f} ns board clock)")
    print(f"      * Max Clock Frequency    : {winner['Fmax_MHz']:8.2f} MHz")

    if winner["WNS_ns"] >= 0.0:
        print(f"\n      [+] TIMING STATUS: MET (Design passes timing with +{winner['WNS_ns']:.3f} ns slack)")
    else:
        print(f"\n      [!] TIMING STATUS: VIOLATED (Critical delay exceeds {target_clock_ns:.1f} ns by {abs(winner['WNS_ns']):.3f} ns)")
        print(f"          Safe operating frequency is up to {winner['Fmax_MHz']:.2f} MHz.")

    print("-" * 75)
    print("  [VERILOG HANDOFF]:")
    if v_exists:
        rel_path = os.path.relpath(v_filepath)
        print(f"      SUCCESS: Optimal Verilog file '{v_filename}' is ready for FPGA synthesis.")
        print(f"      Source Path: {rel_path} (Verified on disk)")
    else:
        print(f"      SUCCESS: Optimal Verilog module '{winner['Design_Name']}' identified.")
        print(f"      Source File: {v_filename} (Ready to generate/synthesize)")

    print("===========================================================================\n")


def main():
    args = parse_arguments()

    # 1. Handle hidden classification metrics flag
    if args.metrics:
        run_classification_metrics(args.dataset)

    # 2. Load untouched regression model
    pipeline = load_regression_model(args.model)

    # 3. Execute constraint-driven search and handoff
    solve_iot_constraints(args, pipeline)


if __name__ == "__main__":
    main()

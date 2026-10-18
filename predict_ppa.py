#!/usr/bin/env python3
"""
CLI Tool: Fast Physics-Informed FPGA PPA & Timing Predictor for IoT FIR Filters
================================================================================
Loads the trained hybrid surrogate pipeline ('fir_rf_model.pkl') and performs
real-time inference to predict complete post-implementation PPA metrics:
1. Area        : Logic LUTs, Flip-Flops (FFs), DSP48E1 Slices
2. Power       : Dynamic Switching Power (W & mW), Device Static Leakage, Total Power
3. Performance : Critical Data Path Delay (ns), Worst Negative Slack (WNS ns),
                 and Maximum Clock Frequency (Fmax MHz).

Includes strict input validation and physical timing feasibility analysis.
"""

import os
import sys
import argparse
import pandas as pd
import joblib

# Import custom transformer so joblib finds it in the expected module namespace
from model_utils import HardwarePhysicsTransformer

DEFAULT_MODEL_PATH = "fir_rf_model.pkl"
DEFAULT_CLOCK_NS = 10.000  # Default 10.0 ns = 100.0 MHz
DEVICE_STATIC_POWER_W = 0.3260  # Virtex-7 690T baseline static leakage


def parse_arguments():
    """Parse user CLI arguments for FIR filter configuration and clock constraint."""
    parser = argparse.ArgumentParser(
        description="Predict FPGA PPA (Area, Power, Timing/Fmax) for IoT FIR Filter configurations.",
        formatter_class=argparse.RawTextHelpFormatter,
    )
    parser.add_argument(
        "--type",
        type=lambda s: s.strip().upper(),
        choices=["LPF", "HPF", "BPF"],
        required=True,
        help="Filter frequency response type: LPF (Low-pass), HPF (High-pass), or BPF (Band-pass)",
    )
    parser.add_argument(
        "--taps",
        type=int,
        required=True,
        help="Number of filter taps / filter order length (valid range: 2 to 1024)",
    )
    parser.add_argument(
        "--bits",
        type=int,
        required=True,
        help="Data & coefficient bit-width (valid range: 2 to 64)",
    )
    parser.add_argument(
        "--unroll",
        type=int,
        required=True,
        help="Hardware loop unroll factor / parallel MAC engines (valid range: 1 to taps)",
    )
    parser.add_argument(
        "--clock-ns",
        type=float,
        default=DEFAULT_CLOCK_NS,
        help=f"Target clock period constraint in nanoseconds (default: {DEFAULT_CLOCK_NS} ns = {1000.0/DEFAULT_CLOCK_NS:.1f} MHz)",
    )
    parser.add_argument(
        "--model",
        type=str,
        default=DEFAULT_MODEL_PATH,
        help=f"Path to serialized trained model pipeline (default: '{DEFAULT_MODEL_PATH}')",
    )
    args = parser.parse_args()

    # 1. Strict Input Guardrails
    if args.taps < 2 or args.taps > 1024:
        print(f"\n[!] Input Error: --taps must be between 2 and 1024 (received: {args.taps}).\n")
        sys.exit(1)

    if args.bits < 2 or args.bits > 64:
        print(f"\n[!] Input Error: --bits must be between 2 and 64 (received: {args.bits}).\n")
        sys.exit(1)

    if args.unroll < 1:
        print(f"\n[!] Input Error: --unroll must be >= 1 (received: {args.unroll}).\n")
        sys.exit(1)

    if args.unroll > args.taps:
        print(
            f"\n[!] Architectural Error: Unroll_Factor (--unroll {args.unroll}) cannot exceed "
            f"Tap Count (--taps {args.taps}). An FIR filter cannot allocate more parallel MAC "
            f"engines than total filter coefficients.\n"
        )
        sys.exit(1)

    if args.clock_ns <= 0.0:
        print(f"\n[!] Input Error: --clock-ns must be strictly positive (received: {args.clock_ns}).\n")
        sys.exit(1)

    return args


def load_model(model_path: str):
    """Load the trained scikit-learn Pipeline from disk."""
    if not os.path.exists(model_path):
        print(f"\n[!] Error: Model file not found at '{os.path.abspath(model_path)}'")
        print("    Please run 'python train_model.py' first to train and generate the model.\n")
        sys.exit(1)

    try:
        pipeline = joblib.load(model_path)
        return pipeline
    except Exception as e:
        print(f"\n[!] Error loading model file '{model_path}': {e}\n")
        sys.exit(1)


def main():
    args = parse_arguments()

    # 1. Load trained ML pipeline
    pipeline = load_model(args.model)

    # 2. Format input parameters into single-row DataFrame
    input_df = pd.DataFrame(
        [
            {
                "Filter_Type": args.type,
                "Taps": args.taps,
                "Bit_Width": args.bits,
                "Unroll_Factor": args.unroll,
            }
        ]
    )

    # 3. Predict Core PPA Targets
    # Predictions: [LUTs, FFs, DSPs, Dynamic_Power_W, Total_Power_W, Data_Path_Delay_ns]
    raw_pred = pipeline.predict(input_df)[0]

    # Post-processing & physical clamping
    pred_luts = max(5.0, raw_pred[0])
    pred_ffs = max(8.0, raw_pred[1])
    pred_dsps = 0.0 if args.bits <= 8 else max(0.0, raw_pred[2])
    pred_dyn_p = max(0.001, raw_pred[3])
    pred_static_p = DEVICE_STATIC_POWER_W
    pred_total_p = pred_static_p + pred_dyn_p

    # Performance / Timing metrics
    pred_delay = max(1.50, raw_pred[5])
    target_clock_ns = args.clock_ns
    target_freq_mhz = 1000.0 / target_clock_ns
    pred_wns = round(target_clock_ns - pred_delay, 3)
    pred_fmax = round(1000.0 / pred_delay, 2)

    # 4. Display clean, formatted terminal output
    print("\n" + "=" * 75)
    print("       AI-ASSISTED FPGA FIR FILTER COMPLETE PPA & TIMING REPORT           ")
    print("===========================================================================")
    print("  [1] HARDWARE ARCHITECTURAL CONFIGURATION:")
    print(f"      - Filter Type        : {args.type}")
    print(f"      - Tap Count          : {args.taps} taps")
    print(f"      - Word Length        : {args.bits}-bit signed")
    print(f"      - Unroll Factor      : {args.unroll} parallel MAC engine(s)")
    print(f"      - Target Clock Spec  : {target_clock_ns:.3f} ns ({target_freq_mhz:.1f} MHz)")
    print("-" * 75)
    print("  [2] PREDICTED AREA (HARDWARE UTILIZATION):")
    print(f"      * Logic LUTs         : {pred_luts:8.1f}  (est. ~{round(pred_luts)} LUTs)")
    print(f"      * Registers (FF)     : {pred_ffs:8.1f}  (est. ~{round(pred_ffs)} FFs)")
    print(f"      * DSP48E1 Slices     : {pred_dsps:8.1f}  (est. ~{round(pred_dsps)} DSPs)")
    print("-" * 75)
    print("  [3] PREDICTED POWER DISSIPATION:")
    print(f"      * Dynamic Switching  : {pred_dyn_p*1000:8.2f} mW  ({pred_dyn_p:8.4f} W)")
    print(f"      * Device Static Leak : {pred_static_p*1000:8.2f} mW  ({pred_static_p:8.4f} W)")
    print(f"      * Total On-Chip Power: {pred_total_p*1000:8.2f} mW  ({pred_total_p:8.4f} W)")
    print("-" * 75)
    print("  [4] PREDICTED PERFORMANCE & TIMING CLOSURE:")
    print(f"      * Critical Path Delay: {pred_delay:8.3f} ns")
    print(f"      * Worst Slack (WNS)  : {pred_wns:+8.3f} ns")
    print(f"      * Max Frequency (Fmax): {pred_fmax:8.2f} MHz")

    if pred_wns >= 0.0:
        print(f"\n  [+] TIMING STATUS: MET (Design passes timing with +{pred_wns:.3f} ns slack)")
    else:
        slack_deficit = abs(pred_wns)
        print(f"\n  [!] TIMING STATUS: VIOLATION DETECTED!")
        print(f"      Critical path delay ({pred_delay:.3f} ns) exceeds target clock ({target_clock_ns:.3f} ns) by {slack_deficit:.3f} ns.")
        print(f"      Circuit will fail at {target_freq_mhz:.1f} MHz. Maximum safe operating frequency is {pred_fmax:.2f} MHz.")
        print(f"      Recommendation: Insert pipeline registers in adder tree or specify --clock-ns {pred_delay:.3f}")

    print("-" * 75)
    print("  [5] ARCHITECTURAL SILICON INSIGHTS:")
    if args.bits <= 8:
        print("      * Multiplier Regime  : Distributed Fabric LUTs (0 DSPs inferred by Vivado).")
    else:
        print(f"      * Multiplier Regime  : Dedicated DSP48E1 hard slices ({round(pred_dsps)} inferred).")

    if args.taps >= 16 and args.type in ["HPF", "BPF"] and args.bits >= 12:
        print("      * Cascade Feature    : Active PCIN->PCOUT cascade chain absorbing adder tree into DSPs.")
    elif args.type == "HPF" and args.taps == 8 and args.bits >= 12:
        print("      * Coefficient Quirk  : Small coefficients (+3, -3) mapped to shift-add LUTs before cascade.")

    print("===========================================================================\n")


if __name__ == "__main__":
    main()

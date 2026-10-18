#!/usr/bin/env python3
"""
Test Suite: 30 Comprehensive FPGA FIR Filter Tests
===================================================
Evaluates the trained physics-guided surrogate model across 30 diverse test configurations:
1. Timing Closure Evaluation: Tests whether each configuration meets the 100 MHz (10.0 ns)
   hardware clock constraint (PASSED if WNS >= 0 ns, FAILED if WNS < 0 ns).
2. Prediction Accuracy vs Vivado Ground Truth: Compares predicted PPA (LUTs, FFs, DSPs, Dynamic Power, Delay)
   against actual post-implementation metrics from the dataset.
"""

import os
import joblib
import pandas as pd
import numpy as np
from model_utils import HardwarePhysicsTransformer

MODEL_PATH = "fir_rf_model.pkl"
DATASET_PATH = "vivado_real_dataset.csv"
CLOCK_NS = 10.000  # Standard 100 MHz clock constraint


def run_30_tests():
    if not os.path.exists(MODEL_PATH):
        raise FileNotFoundError(f"Model file '{MODEL_PATH}' not found.")
    if not os.path.exists(DATASET_PATH):
        raise FileNotFoundError(f"Dataset file '{DATASET_PATH}' not found.")

    pipeline = joblib.load(MODEL_PATH)
    df = pd.read_csv(DATASET_PATH)

    # Select 30 systematically distributed configurations across the entire parameter space
    # (Covering LPF, HPF, BPF; 8, 16, 24, 32 Taps; 8, 12, 16 bits; U1, U2, U3, U4)
    # Using deterministic indices spread across the 144-row dataset
    selected_indices = [
        # LPF (10 tests: small taps, large taps, 8b fabric, 12/16b DSP, U1-U4)
        0,   # LPF 8T 8B U1
        3,   # LPF 8T 8B U4
        5,   # LPF 8T 12B U2
        11,  # LPF 8T 16B U4
        12,  # LPF 16T 8B U1
        14,  # LPF 16T 8B U3
        17,  # LPF 16T 12B U2
        23,  # LPF 16T 16B U4
        30,  # LPF 24T 12B U3
        47,  # LPF 32T 16B U4
        # HPF (10 tests: 8T anomaly, 16T cascade, 24T/32T large adder trees)
        48,  # HPF 8T 8B U1
        51,  # HPF 8T 8B U4
        53,  # HPF 8T 12B U2
        59,  # HPF 8T 16B U4
        60,  # HPF 16T 8B U1
        65,  # HPF 16T 12B U2
        71,  # HPF 16T 16B U4
        78,  # HPF 24T 12B U3
        84,  # HPF 32T 8B U1
        95,  # HPF 32T 16B U4
        # BPF (10 tests: zero-LUT cascade absorption, high tap count)
        96,  # BPF 8T 8B U1
        99,  # BPF 8T 8B U4
        101, # BPF 8T 12B U2
        107, # BPF 8T 16B U4
        108, # BPF 16T 8B U1
        113, # BPF 16T 12B U2
        119, # BPF 16T 16B U4
        126, # BPF 24T 12B U3
        132, # BPF 32T 8B U1
        143, # BPF 32T 16B U4
    ]

    sample_df = df.iloc[selected_indices].copy().reset_index(drop=True)

    test_results = []
    for idx, row in sample_df.iterrows():
        input_data = pd.DataFrame([{
            "Filter_Type": row["Filter_Type"],
            "Taps": int(row["Taps"]),
            "Bit_Width": int(row["Bit_Width"]),
            "Unroll_Factor": int(row["Unroll_Factor"]),
        }])

        # Predict
        raw_pred = pipeline.predict(input_data)[0]
        pred_luts = max(5.0, raw_pred[0])
        pred_ffs = max(8.0, raw_pred[1])
        pred_dsps = 0.0 if row["Bit_Width"] <= 8 else max(0.0, raw_pred[2])
        pred_dyn_p = max(0.001, raw_pred[3])
        pred_delay = max(1.5, raw_pred[5])

        pred_wns = round(CLOCK_NS - pred_delay, 3)
        pred_fmax = round(1000.0 / pred_delay, 2)

        actual_delay = float(row["Data_Path_Delay_ns"])
        actual_wns = float(row["WNS_ns"])
        actual_fmax = float(row["Fmax_MHz"])

        # Timing Status: PASSED if WNS >= 0, FAILED if WNS < 0
        timing_pass = pred_wns >= 0.0

        test_results.append({
            "Test_Num": idx + 1,
            "Design_Name": row["Design_Name"],
            "Filter_Type": row["Filter_Type"],
            "Taps": int(row["Taps"]),
            "Bit_Width": int(row["Bit_Width"]),
            "Unroll": int(row["Unroll_Factor"]),
            "Pred_LUTs": round(pred_luts, 1),
            "Act_LUTs": int(row["LUTs"]),
            "Pred_DSPs": round(pred_dsps, 1),
            "Act_DSPs": int(row["DSPs"]),
            "Pred_Dyn_mW": round(pred_dyn_p * 1000, 2),
            "Act_Dyn_mW": round(float(row["Dynamic_Power_W"]) * 1000, 2),
            "Pred_Delay_ns": round(pred_delay, 2),
            "Act_Delay_ns": round(actual_delay, 2),
            "WNS_ns": pred_wns,
            "Fmax_MHz": pred_fmax,
            "Timing_Status": "PASSED" if timing_pass else "FAILED",
        })

    res_df = pd.DataFrame(test_results)
    
    # Save results to CSV for persistent inspection
    res_df.to_csv("test_30_results.csv", index=False)
    
    return res_df


if __name__ == "__main__":
    df_res = run_30_tests()
    print("\n========================= 30 TESTS EVALUATION SUMMARY =========================")
    print(df_res[["Test_Num", "Design_Name", "Pred_Delay_ns", "Act_Delay_ns", "WNS_ns", "Fmax_MHz", "Timing_Status"]].to_string(index=False))
    print("\n----------------------------- PASS/FAIL BREAKDOWN -----------------------------")
    print(df_res["Timing_Status"].value_counts())

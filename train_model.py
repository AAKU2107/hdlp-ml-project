#!/usr/bin/env python3
"""
AI-Assisted FPGA DSE - Hybrid Physics-Guided Surrogate Model Training
======================================================================
Trains a physics-informed Machine Learning surrogate pipeline to predict
complete post-implementation PPA (Power, Performance, and Area) metrics:
- Area        : LUTs, FFs, DSPs
- Power       : Dynamic_Power_W, Total_Power_W
- Performance : Data_Path_Delay_ns, and derived WNS_ns & Fmax_MHz

Architecture:
1. Feature Engineering: HardwarePhysicsTransformer from model_utils (non-negative basis features).
2. Categorical Preprocessing: ColumnTransformer with OneHotEncoder on Filter_Type.
3. Hybrid Estimator: VotingRegressor combining:
   - 45% RandomForestRegressor (captures local non-linear placement & synthesis heuristics)
   - 55% Positive-Constrained LinearRegression (guarantees strictly monotonic positive extrapolation)
4. MultiOutputRegressor wrapper for joint multi-target PPA prediction.
5. Model Serialization: Exported to 'fir_rf_model.pkl' via joblib.
"""

import os
import sys
import argparse
import numpy as np
import pandas as pd
import joblib

from sklearn.model_selection import train_test_split
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder
from sklearn.multioutput import MultiOutputRegressor
from sklearn.ensemble import VotingRegressor, RandomForestRegressor
from sklearn.linear_model import LinearRegression
from sklearn.pipeline import Pipeline
from sklearn.metrics import r2_score, mean_absolute_error

# Import custom transformer from shared module to ensure clean pickle serialization
from model_utils import HardwarePhysicsTransformer, PHYSICAL_FEATURE_COLS

DEFAULT_DATASET = "vivado_real_dataset.csv"
DEFAULT_MODEL_OUTPUT = "fir_rf_model.pkl"
DEFAULT_TEST_SIZE = 0.20
RANDOM_STATE = 42

FEATURE_COLS = ["Filter_Type", "Taps", "Bit_Width", "Unroll_Factor"]
CATEGORICAL_COLS = ["Filter_Type"]

# 6 Core Direct Targets
TARGET_COLS = [
    "LUTs",
    "FFs",
    "DSPs",
    "Dynamic_Power_W",
    "Total_Power_W",
    "Data_Path_Delay_ns",
]


def load_dataset(csv_path: str) -> tuple[pd.DataFrame, list[str]]:
    """Load dataset and verify required features and targets exist."""
    if not os.path.exists(csv_path):
        raise FileNotFoundError(f"Dataset file not found: {os.path.abspath(csv_path)}")

    df = pd.read_csv(csv_path)
    print(f"[*] Loaded dataset from: {os.path.abspath(csv_path)}")
    print(f"    - Total records: {len(df)}")
    print(f"    - Columns: {list(df.columns)}")

    # Verify required feature columns exist
    for col in FEATURE_COLS:
        if col not in df.columns:
            raise KeyError(f"Required feature column '{col}' missing from dataset.")

    # Verify target columns exist
    for col in TARGET_COLS:
        if col not in df.columns:
            raise KeyError(f"Required target column '{col}' missing from dataset.")

    # Ensure no missing target rows
    df_clean = df.dropna(subset=FEATURE_COLS + TARGET_COLS).copy()
    if len(df_clean) < len(df):
        print(f"    [!] Dropped {len(df) - len(df_clean)} rows containing missing values.")

    return df_clean, TARGET_COLS


def build_pipeline() -> Pipeline:
    """
    Construct an end-to-end scikit-learn Pipeline with:
    1. HardwarePhysicsTransformer (computes 5 non-negative physical basis columns)
    2. ColumnTransformer (OneHotEncoder for Filter_Type, passthrough on physical columns)
    3. MultiOutputRegressor wrapping a VotingRegressor (45% RF + 55% Positive Linear)
    """
    # 1. Feature Preprocessor
    preprocessor = ColumnTransformer(
        transformers=[
            (
                "cat",
                OneHotEncoder(categories="auto", sparse_output=False, handle_unknown="ignore"),
                CATEGORICAL_COLS,
            ),
            ("phys", "passthrough", PHYSICAL_FEATURE_COLS),
        ],
        remainder="drop",
    )

    # 2. Hybrid Base Estimator
    rf_estimator = RandomForestRegressor(
        n_estimators=120,
        max_depth=7,
        min_samples_leaf=2,
        random_state=RANDOM_STATE,
        n_jobs=-1,
    )
    phys_linear_estimator = LinearRegression(
        positive=True,
        fit_intercept=False,
    )

    voting_estimator = VotingRegressor(
        estimators=[
            ("rf", rf_estimator),
            ("phys_lin", phys_linear_estimator),
        ],
        weights=[0.45, 0.55],
    )

    # 3. Multi-Output Regressor
    multi_regressor = MultiOutputRegressor(estimator=voting_estimator)

    # 4. Complete Pipeline
    pipeline = Pipeline(
        steps=[
            ("physics", HardwarePhysicsTransformer()),
            ("preprocessor", preprocessor),
            ("regressor", multi_regressor),
        ]
    )

    return pipeline


def evaluate_model(pipeline: Pipeline, X_test: pd.DataFrame, y_test: pd.DataFrame) -> dict:
    """Predict on the test set and compute independent R^2 and MAE for all direct and derived metrics."""
    y_pred = pipeline.predict(X_test)
    y_test_arr = y_test.values

    metrics = {}
    print("\n" + "=" * 90)
    print("           HYBRID PPA SURROGATE MODEL EVALUATION ON TEST SET (80/20 SPLIT)           ")
    print("======================================================================================")
    print(f"{'Target Metric':<22} | {'Category':<14} | {'R^2 Score':<12} | {'Mean Absolute Error (MAE)':<25}")
    print("-" * 90)

    categories = {
        "LUTs": "Area (Logic)",
        "FFs": "Area (Regs)",
        "DSPs": "Area (Arith)",
        "Dynamic_Power_W": "Power (Dyn)",
        "Total_Power_W": "Power (Total)",
        "Data_Path_Delay_ns": "Timing (Delay)",
    }

    units = {
        "LUTs": "LUTs",
        "FFs": "FFs",
        "DSPs": "DSPs",
        "Dynamic_Power_W": "W (Dyn)",
        "Total_Power_W": "W (Total)",
        "Data_Path_Delay_ns": "ns",
    }

    delay_idx = TARGET_COLS.index("Data_Path_Delay_ns")

    for i, col in enumerate(TARGET_COLS):
        r2 = r2_score(y_test_arr[:, i], y_pred[:, i])
        mae = mean_absolute_error(y_test_arr[:, i], y_pred[:, i])
        metrics[col] = {"r2": r2, "mae": mae}

        cat = categories.get(col, "General")
        u = units.get(col, "")
        print(f"{col:<22} | {cat:<14} | {r2:>10.4f}   | {mae:>15.4f} {u}")

    # Derived Performance Metrics: WNS_ns and Fmax_MHz (Clock = 10.0 ns)
    test_delay_act = y_test_arr[:, delay_idx]
    test_delay_pred = y_pred[:, delay_idx]

    act_wns = 10.0 - test_delay_act
    pred_wns = 10.0 - test_delay_pred
    r2_wns = r2_score(act_wns, pred_wns)
    mae_wns = mean_absolute_error(act_wns, pred_wns)
    print(f"{'WNS_ns (derived)':<22} | {'Timing (Slack)':<14} | {r2_wns:>10.4f}   | {mae_wns:>15.4f} ns")

    act_fmax = 1000.0 / test_delay_act
    pred_fmax = 1000.0 / test_delay_pred
    r2_fmax = r2_score(act_fmax, pred_fmax)
    mae_fmax = mean_absolute_error(act_fmax, pred_fmax)
    print(f"{'Fmax_MHz (derived)':<22} | {'Timing (Fmax)':<14} | {r2_fmax:>10.4f}   | {mae_fmax:>15.4f} MHz")

    print("=" * 90)
    return metrics


def sample_inference(pipeline: Pipeline):
    """Demonstrate instant PPA and timing inference on sample IoT FIR configurations."""
    sample_inputs = pd.DataFrame(
        [
            {"Filter_Type": "LPF", "Taps": 8, "Bit_Width": 8, "Unroll_Factor": 1},
            {"Filter_Type": "LPF", "Taps": 16, "Bit_Width": 12, "Unroll_Factor": 2},
            {"Filter_Type": "HPF", "Taps": 24, "Bit_Width": 16, "Unroll_Factor": 4},
            {"Filter_Type": "BPF", "Taps": 32, "Bit_Width": 8, "Unroll_Factor": 1},
            # Extrapolation test: outside training grid (e.g., 48 taps, 20-bit)
            {"Filter_Type": "LPF", "Taps": 48, "Bit_Width": 20, "Unroll_Factor": 4},
        ]
    )

    predictions = pipeline.predict(sample_inputs)

    print("\n" + "=" * 90)
    print("                    SAMPLE PPA & PERFORMANCE INFERENCE PREDICTIONS                    ")
    print("======================================================================================")
    for idx, row in sample_inputs.iterrows():
        pred = predictions[idx]
        pred_luts = max(5.0, pred[0])
        pred_ffs = max(8.0, pred[1])
        pred_dsps = 0.0 if row["Bit_Width"] <= 8 else max(0.0, pred[2])
        pred_dyn_p = max(0.001, pred[3])
        pred_total_p = 0.3260 + pred_dyn_p
        pred_delay = max(1.5, pred[5])
        pred_wns = 10.0 - pred_delay
        pred_fmax = 1000.0 / pred_delay

        timing_status = "MET" if pred_wns >= 0 else "VIOLATED"
        print(f"[*] Config #{idx+1}: {row['Filter_Type']} | {row['Taps']} Taps | {row['Bit_Width']}b | U{row['Unroll_Factor']}")
        print(f"    -> Area     : LUTs = {pred_luts:6.1f}, FFs = {pred_ffs:6.1f}, DSPs = {pred_dsps:4.1f}")
        print(f"    -> Power    : Dynamic = {pred_dyn_p*1000:6.1f} mW, Total = {pred_total_p:6.4f} W")
        print(f"    -> Timing   : Delay = {pred_delay:5.2f} ns, WNS = {pred_wns:+6.2f} ns, Fmax = {pred_fmax:6.1f} MHz [{timing_status}]")
    print("=" * 90 + "\n")


def main():
    parser = argparse.ArgumentParser(description="Train Physics-Informed Multi-Output Model for FPGA FIR DSE.")
    parser.add_argument("--dataset", type=str, default=DEFAULT_DATASET, help="Path to input dataset CSV.")
    parser.add_argument("--model-output", type=str, default=DEFAULT_MODEL_OUTPUT, help="Output .pkl model path.")
    parser.add_argument("--test-size", type=float, default=DEFAULT_TEST_SIZE, help="Validation test split ratio (default: 0.20).")
    args = parser.parse_args()

    print("======================================================================================")
    print("   AI-Assisted IoT FIR DSE: Hybrid Physics-Guided Surrogate Model Training            ")
    print("======================================================================================")

    # 1. Load Dataset
    df, target_cols = load_dataset(args.dataset)

    # 2. Define Features (X) and Targets (y)
    X = df[FEATURE_COLS]
    y = df[target_cols]

    print(f"\n[*] Input Features (X) : {FEATURE_COLS}")
    print(f"[*] Target Metrics (y) : {target_cols}")

    # 3. 80/20 Train-Test Split
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=args.test_size, random_state=RANDOM_STATE
    )
    print(f"[*] Dataset Split: {len(X_train)} Training samples (80%), {len(X_test)} Testing samples (20%)")

    # 4. Construct Hybrid Pipeline
    pipeline = build_pipeline()

    # 5. Model Training
    print("[*] Training MultiOutputRegressor(VotingRegressor(45% RF + 55% Positive Physics Linear))...")
    pipeline.fit(X_train, y_train)
    print("[+] Model training completed successfully.")

    # 6. Evaluation on Test Set
    evaluate_model(pipeline, X_test, y_test)

    # 7. Serialize Pipeline to Disk
    model_path = os.path.abspath(args.model_output)
    joblib.dump(pipeline, model_path)
    print(f"[+] Trained hybrid pipeline successfully saved to: {model_path}")
    print(f"    - File size: {os.path.getsize(model_path) / 1024:.2f} KB")

    # 8. Reload & Inference Verification
    reloaded_pipeline = joblib.load(model_path)
    sample_inference(reloaded_pipeline)


if __name__ == "__main__":
    main()

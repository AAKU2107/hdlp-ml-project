"""
tune_and_optimize.py
====================
Explores Feature Engineering & Hyperparameter Optimization for HDLP PPA Prediction.
Evaluates engineered interaction terms:
  - clock_x_unroll = target_clock * max_unroll
  - unroll_x_partition = max_unroll * max_partition
  - partition_ratio = max_partition / (max_unroll + 1e-5)
Compares tuned Random Forest vs Baseline.
"""

import time
import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import r2_score, mean_absolute_error

print("=" * 75)
print("  HDLP ML Hyperparameter Tuning & Feature Engineering Benchmark")
print("=" * 75)

# Load data
df = pd.read_csv("db4hls_iot_dataset.csv")
df_pass = df[df['timing_status'] == 'PASS'].copy()

# Base features
base_feature_cols = ['kernel', 'target_clock', 'max_unroll', 'avg_unroll', 'max_partition', 'num_partitions']
target_cols = ['hls_lut', 'hls_ff', 'latency', 'power_mW']

# Feature Engineering
df_eng = df_pass.copy()
df_eng['clock_x_unroll'] = df_eng['target_clock'] * df_eng['max_unroll']
df_eng['unroll_x_partition'] = df_eng['max_unroll'] * df_eng['max_partition']
df_eng['partition_ratio'] = df_eng['max_partition'] / (df_eng['max_unroll'] + 1.0)

eng_feature_cols = base_feature_cols + ['clock_x_unroll', 'unroll_x_partition', 'partition_ratio']

# 1. Baseline Evaluation
print("\n[1/3] Benchmarking Baseline Features (6 base features)...")
X_base = pd.get_dummies(df_pass[base_feature_cols], drop_first=True)
y = df_pass[target_cols]

X_train, X_test, y_train, y_test = train_test_split(X_base, y, test_size=0.2, random_state=42)
rf_base = RandomForestRegressor(n_estimators=100, random_state=42, n_jobs=-1)
rf_base.fit(X_train, y_train)
y_pred_base = rf_base.predict(X_test)
r2_base = r2_score(y_test, y_pred_base)
print(f"      Baseline Multi-Output R²: {r2_base*100:.2f}%")

# 2. Engineered Features Evaluation
print("\n[2/3] Benchmarking Engineered Interaction Terms (9 features)...")
X_eng = pd.get_dummies(df_eng[eng_feature_cols], drop_first=True)
X_train_e, X_test_e, y_train_e, y_test_e = train_test_split(X_eng, y, test_size=0.2, random_state=42)

rf_eng = RandomForestRegressor(n_estimators=100, random_state=42, n_jobs=-1)
rf_eng.fit(X_train_e, y_train_e)
y_pred_eng = rf_eng.predict(X_test_e)
r2_eng = r2_score(y_test_e, y_pred_eng)
print(f"      Engineered Multi-Output R²: {r2_eng*100:.2f}%")

# 3. Tuned Hyperparameters (n_estimators=150, min_samples_split=3, max_features=0.8)
print("\n[3/3] Benchmarking Tuned Hyperparameters (n_estimators=150, max_features=0.85)...")
rf_tuned = RandomForestRegressor(n_estimators=150, max_features=0.85, random_state=42, n_jobs=-1)
rf_tuned.fit(X_train_e, y_train_e)
y_pred_tuned = rf_tuned.predict(X_test_e)
r2_tuned = r2_score(y_test_e, y_pred_tuned)
print(f"      Tuned Model Multi-Output R²: {r2_tuned*100:.2f}%")

print("\n" + "=" * 75)
print(f"{'Target Metric':<16} | {'Baseline R²':<15} | {'Engineered R²':<15} | {'Tuned R²':<15}")
print("-" * 75)
for i, col in enumerate(target_cols):
    b_r2 = r2_score(y_test.iloc[:, i], y_pred_base[:, i])
    e_r2 = r2_score(y_test_e.iloc[:, i], y_pred_eng[:, i])
    t_r2 = r2_score(y_test_e.iloc[:, i], y_pred_tuned[:, i])
    print(f"{col:<16} | {b_r2*100:6.2f}%         | {e_r2*100:6.2f}%         | {t_r2*100:6.2f}%")
print("=" * 75)

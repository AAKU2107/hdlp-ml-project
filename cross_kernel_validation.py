"""
cross_kernel_validation.py
===========================
Executes Leave-One-Kernel-Out (LOKO) Cross-Validation.
Evaluates the true zero-shot generalization of our ML surrogate model:
Trains on N-1 computational kernels and tests on the held-out N-th kernel.
"""

import time
import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import r2_score, mean_absolute_error

print("=" * 75)
print("  HDLP Leave-One-Kernel-Out (LOKO) Generalization Benchmark")
print("=" * 75)

# 1. Load Data
df = pd.read_csv("db4hls_iot_dataset.csv")
df_pass = df[df['timing_status'] == 'PASS'].copy()

# Features that do NOT include kernel identity (purely microarchitectural knobs)
feature_cols = ['target_clock', 'max_unroll', 'avg_unroll', 'max_partition', 'num_partitions']
target_cols = ['hls_lut', 'hls_ff', 'latency', 'power_mW']

kernels = df_pass['kernel'].value_counts()
# Filter kernels with at least 500 samples for statistically valid testing
eval_kernels = kernels[kernels >= 500].index.tolist()

print(f"\nEvaluating generalization across {len(eval_kernels)} distinct hardware kernels:")
for k in eval_kernels:
    print(f"  - {k:<20}: {len(df_pass[df_pass['kernel'] == k]):,} designs")

results = []

print("\n" + "-" * 75)
print(f"{'Held-Out Kernel':<20} | {'Latency R²':<12} | {'Power R²':<12} | {'LUT Area R²':<12}")
print("-" * 75)

for held_out in eval_kernels:
    train_df = df_pass[df_pass['kernel'] != held_out]
    test_df = df_pass[df_pass['kernel'] == held_out]
    
    X_train = train_df[feature_cols]
    y_train = train_df[target_cols]
    
    X_test = test_df[feature_cols]
    y_test = test_df[target_cols]
    
    rf = RandomForestRegressor(n_estimators=60, max_depth=15, random_state=42, n_jobs=-1)
    rf.fit(X_train, y_train)
    
    y_pred = rf.predict(X_test)
    
    r2_lat = r2_score(y_test['latency'], y_pred[:, 2])
    r2_pwr = r2_score(y_test['power_mW'], y_pred[:, 3])
    r2_lut = r2_score(y_test['hls_lut'], y_pred[:, 0])
    
    # Bound R2 display for readability
    r2_lat_str = f"{r2_lat*100:6.1f}%" if r2_lat > -1.0 else "< -100%"
    r2_pwr_str = f"{r2_pwr*100:6.1f}%" if r2_pwr > -1.0 else "< -100%"
    r2_lut_str = f"{r2_lut*100:6.1f}%" if r2_lut > -1.0 else "< -100%"
    
    print(f"{held_out:<20} | {r2_lat_str:<12} | {r2_pwr_str:<12} | {r2_lut_str:<12}")
    
    results.append({
        'kernel': held_out,
        'samples': len(test_df),
        'latency_r2': r2_lat,
        'power_r2': r2_pwr,
        'lut_r2': r2_lut
    })

print("=" * 75)
print("LOKO analysis complete! Demonstrating within-kernel vs cross-kernel predictability.")

"""
train_benchmark.py
==================
Trains Multi-Output Random Forest Regressor on db4hls_iot_dataset.csv
Predicts HLS hardware physical metrics:
  - hls_lut: FPGA Look-Up Table Area
  - hls_ff: Flip-Flop Register Count
  - latency: Execution Latency (clock cycles)
  - power_mW: UltraScale+ Power Dissipation (milliwatts)

Saves the trained model to:
  - trained_hls_model.pkl (Standard Python pickle format)
  - trained_hls_model_joblib.pkl (Joblib compressed format)
  - hls_model_bundle.pkl (Dictionary bundle with model, features, targets, metrics)
"""

import time
import pickle
import joblib
import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import r2_score, mean_absolute_error, root_mean_squared_error

print("=" * 70)
print("  HDLP ML Model Training Pipeline (db4hls_iot_dataset.csv)")
print("=" * 70)

# 1. Load Dataset
print("\n[1/5] Loading db4hls_iot_dataset.csv...")
t0 = time.time()
df = pd.read_csv("db4hls_iot_dataset.csv")
print(f"      Total records loaded: {len(df):,} rows, {df.shape[1]} columns")

# 2. Filter Timing Closure (Physical Validity)
print("\n[2/5] Filtering for physically valid timing-passing designs (timing_status == 'PASS')...")
df_pass = df[df['timing_status'] == 'PASS'].copy()
print(f"      Valid timing-passing designs: {len(df_pass):,} (pruned {len(df) - len(df_pass)} violated designs)")

# 3. Feature & Target Formulation
print("\n[3/5] Encoding microarchitectural features & target physical metrics...")
feature_cols = ['kernel', 'target_clock', 'max_unroll', 'avg_unroll', 'max_partition', 'num_partitions']
target_cols = ['hls_lut', 'hls_ff', 'latency', 'power_mW']

X = pd.get_dummies(df_pass[feature_cols], drop_first=True)
y = df_pass[target_cols]

print(f"      Feature matrix shape: {X.shape[0]:,} samples x {X.shape[1]} encoded features")
print(f"      Target vector shape:  {y.shape[0]:,} samples x {y.shape[1]} physical targets")
print(f"      Feature columns: {list(X.columns)}")

X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
print(f"      Train set size: {len(X_train):,} samples (80%)")
print(f"      Test set size:  {len(X_test):,} samples (20%)")

# 4. Train Multi-Output Random Forest Regressor
print("\n[4/5] Training Multi-Output RandomForestRegressor (n_estimators=100, n_jobs=-1)...")
t_train_start = time.time()
rf = RandomForestRegressor(n_estimators=100, random_state=42, n_jobs=-1)
rf.fit(X_train, y_train)
t_train = time.time() - t_train_start
print(f"      Model training completed in {t_train:.2f} seconds!")

# 5. Evaluate Performance on Unseen Test Set
print("\n[5/5] Evaluating Model Performance on Test Set (6,322 unseen designs)...")
y_pred = rf.predict(X_test)

metrics_summary = {}
print("\n" + "=" * 70)
print(f"{'Target Metric':<16} | {'Test R² Score':<15} | {'MAE':<15} | {'RMSE':<15}")
print("-" * 70)

for i, col in enumerate(y.columns):
    r2 = r2_score(y_test.iloc[:, i], y_pred[:, i])
    mae = mean_absolute_error(y_test.iloc[:, i], y_pred[:, i])
    rmse = root_mean_squared_error(y_test.iloc[:, i], y_pred[:, i])
    metrics_summary[col] = {
        'r2': float(r2),
        'mae': float(mae),
        'rmse': float(rmse)
    }
    unit = " mW" if col == "power_mW" else (" cyc" if col == "latency" else " units")
    print(f"{col:<16} | {r2*100:6.2f}%         | {mae:10.2f}{unit:<5} | {rmse:10.2f}{unit:<5}")

overall_r2 = r2_score(y_test, y_pred)
print("=" * 70)
print(f"OVERALL MULTI-OUTPUT TEST R² ACCURACY: {overall_r2*100:.2f}%\n")

# 6. Save Model to .pkl Files
print("Saving trained model to disk...")

# 6a. Standard Python pickle
pickle_path = "trained_hls_model.pkl"
with open(pickle_path, "wb") as f:
    pickle.dump(rf, f, protocol=pickle.HIGHEST_PROTOCOL)
print(f"  [OK] Saved standard pickle:   {pickle_path}")

# 6b. Joblib compressed format
joblib_path = "trained_hls_model_joblib.pkl"
joblib.dump(rf, joblib_path, compress=3)
print(f"  [OK] Saved joblib model:       {joblib_path}")

# 6c. Complete model bundle with metadata
bundle_path = "hls_model_bundle.pkl"
bundle_data = {
    'model': rf,
    'feature_names': list(X.columns),
    'feature_cols_raw': feature_cols,
    'target_names': target_cols,
    'overall_r2': float(overall_r2),
    'metrics': metrics_summary,
    'train_samples': len(X_train),
    'test_samples': len(X_test)
}
with open(bundle_path, "wb") as f:
    pickle.dump(bundle_data, f, protocol=pickle.HIGHEST_PROTOCOL)
print(f"  [OK] Saved full bundle:        {bundle_path}")

# 7. Verification On Sample Test Rows
print("\n" + "=" * 70)
print("VERIFICATION: Sample Test Predictions (Actual vs ML Predicted):")
print("=" * 70)

sample_actual = y_test.iloc[:5]
sample_pred = np.round(y_pred[:5], 2)

comp_df = pd.DataFrame({
    'Actual LUT': sample_actual['hls_lut'].values,
    'Pred LUT': sample_pred[:, 0],
    'Actual Latency': sample_actual['latency'].values,
    'Pred Latency': sample_pred[:, 2],
    'Actual Power (mW)': sample_actual['power_mW'].values,
    'Pred Power (mW)': sample_pred[:, 3]
})
print(comp_df.to_string(index=False))
print("=" * 70)
print("\nModel training, evaluation, and packaging complete!")

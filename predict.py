"""
predict.py
==========
Simple, clean script showing how to load the trained model (.pkl)
and predict hardware metrics (LUTs, FFs, Latency, Power_mW)
without any UI.
"""

import pickle
import pandas as pd
import numpy as np

# 1. Load the trained model bundle
print("Loading hls_model_bundle.pkl...")
with open("hls_model_bundle.pkl", "rb") as f:
    bundle = pickle.load(f)

model = bundle['model']
feature_names = bundle['feature_names']
target_names = bundle['target_names']

print("Model loaded successfully!")
print(f"Features: {feature_names}")
print(f"Targets:  {target_names}")
print(f"Model Overall Test R² Score: {bundle['overall_r2']*100:.2f}%\n")

# 2. Example: Define a new candidate configuration
# Microarchitectural knobs:
# kernel: aes (default baseline), target_clock: 10 ns, max_unroll: 8, avg_unroll: 4.5, max_partition: 16, num_partitions: 3
candidate = pd.DataFrame([{
    'kernel': 'aes',
    'target_clock': 10.0,
    'max_unroll': 8,
    'avg_unroll': 4.5,
    'max_partition': 16,
    'num_partitions': 3
}])

# Align one-hot encoded columns
candidate_encoded = pd.get_dummies(candidate, drop_first=True)
for col in feature_names:
    if col not in candidate_encoded.columns:
        candidate_encoded[col] = 0
candidate_encoded = candidate_encoded[feature_names]

# 3. Predict full physical PPA metrics
pred = model.predict(candidate_encoded)[0]

print("=" * 55)
print("  ML PREDICTION FOR CANDIDATE MICROARCHITECTURE")
print("=" * 55)
print(f"  Target Kernel:        aes")
print(f"  Target Clock:         10.0 ns (100 MHz)")
print(f"  Unroll Factor:        Max 8x (Avg 4.5x)")
print(f"  Array Partitions:     Max 16x (3 arrays)")
print("-" * 55)
print(f"  Predicted LUT Area:   {int(round(pred[0])):,} FPGA LUTs")
print(f"  Predicted FF Count:   {int(round(pred[1])):,} Flip-Flops")
print(f"  Predicted Latency:    {int(round(pred[2])):,} clock cycles")
print(f"  Predicted Power:      {pred[3]:.3f} mW")
print("=" * 55)

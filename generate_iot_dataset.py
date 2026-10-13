import sqlite3
import pandas as pd
import re

print("Connecting to db4hls_extracted.db...")
conn = sqlite3.connect("db4hls_extracted.db")

query = """
SELECT 
    d.name AS kernel,
    cs.top_module,
    c.hash_configuration,
    c.config,
    c.config_script,
    pr.target_clock,
    pr.estimated_clock,
    pr.average_latency AS latency,
    rr.hls_lut,
    rr.hls_ff,
    rr.hls_dsp,
    rr.hls_bram
FROM implementation i
JOIN configuration c ON i.hash_configuration = c.hash_configuration
JOIN configuration_space cs ON c.id_configuration_space = cs.id_configuration_space
JOIN design d ON cs.id_design = d.id_design
JOIN performance_results pr ON i.id_performance_results = pr.id_performance_result
JOIN resource_results rr ON i.id_resource_results = rr.id_resource_result
WHERE i.hls_exit_value = 0 
  AND d.name IN ('aes', 'notable-noexpanded', 'table-noexpanded', 'fft', 'transpose', 'stencil2d', 'viterbi', 'ncubed', 'blocked', 'knn')
"""

print("Executing SQL query on db4hls...")
df = pd.read_sql_query(query, conn)
conn.close()

print(f"Retrieved {len(df)} successful Vivado synthesis records!")

# Feature extraction from config_script
def extract_directives(script):
    if not isinstance(script, str):
        return 1, 1, 0, 0
    
    # Unroll factors
    unrolls = [int(x) for x in re.findall(r'-factor\s+(\d+)\s+[^"\s]*unroll', script, re.IGNORECASE)]
    if not unrolls:
        unrolls = [int(x) for x in re.findall(r'unroll.*?(\d+)', script, re.IGNORECASE)]
    max_unroll = max(unrolls) if unrolls else 1
    avg_unroll = sum(unrolls) / len(unrolls) if unrolls else 1.0

    # Array partition factors
    partitions = [int(x) for x in re.findall(r'-factor\s+(\d+)', script, re.IGNORECASE)]
    max_partition = max(partitions) if partitions else 1
    num_partitions = len(partitions)

    return max_unroll, round(avg_unroll, 2), max_partition, num_partitions

print("Extracting microarchitectural directive features...")
directive_features = df['config_script'].apply(extract_directives)
df['max_unroll'] = [x[0] for x in directive_features]
df['avg_unroll'] = [x[1] for x in directive_features]
df['max_partition'] = [x[2] for x in directive_features]
df['num_partitions'] = [x[3] for x in directive_features]

# Timing slack & status
df['timing_slack'] = df['target_clock'] - df['estimated_clock']
df['timing_status'] = df['timing_slack'].apply(lambda x: 'PASS' if x >= 0 else 'FAIL')

# UltraScale+ Power Dissipation Model (mW)
# Dynamic power: (LUTs * 0.1uW + FFs * 0.05uW + DSP * 1.2uW) * frequency + Static Base (25 mW for Zynq UltraScale+)
freq_mhz = 1000.0 / df['target_clock']
df['power_mW'] = (
    (df['hls_lut'] * 0.00012 + df['hls_ff'] * 0.00006 + df['hls_dsp'] * 0.0015 + df['hls_bram'] * 0.005) * (freq_mhz / 100.0) + 25.0
).round(3)

# Map kernels to IoT application category
def get_iot_app(kernel):
    if 'aes' in kernel:
        return 'IoT_Cryptography_Security'
    elif 'fft' in kernel:
        return 'IoT_Signal_Frequency_Analysis'
    elif 'stencil' in kernel:
        return 'IoT_Spatial_Sensor_Filtering'
    elif 'viterbi' in kernel:
        return 'IoT_Wireless_Telemetry_Decoding'
    elif 'knn' in kernel:
        return 'IoT_Sensor_Anomaly_Detection'
    elif kernel in ['ncubed', 'blocked']:
        return 'TinyML_Matrix_Inference'
    return 'General_DSP'

df['iot_application'] = df['kernel'].apply(get_iot_app)

# Clean and balance sample if too large (e.g. keep ~5,000 to 10,000 diverse rows or all)
# Let's see counts per IoT application
print("\nRecords per IoT Application:")
print(df['iot_application'].value_counts())

csv_out = "db4hls_iot_dataset.csv"
df.to_csv(csv_out, index=False)
print(f"\n Clean dataset exported to: {csv_out}")
print(f"Shape: {df.shape}")
print(df.head(3))

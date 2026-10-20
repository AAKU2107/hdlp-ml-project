#!/usr/bin/env python3
"""
Auditing 30 Constraint Tests Against predict_ppa.py
"""

import subprocess
import re
import pandas as pd

test_queries = [
    # General / Global searches (10 tests)
    {'id': 1,  'luts': 200, 'power': 350, 'delay': 15.0, 'filter': None},
    {'id': 2,  'luts': 300, 'power': 360, 'delay': 20.0, 'filter': None},
    {'id': 3,  'luts': 500, 'power': 370, 'delay': 25.0, 'filter': None},
    {'id': 4,  'luts': 150, 'power': 345, 'delay': 10.0, 'filter': None},
    {'id': 5,  'luts': 250, 'power': 355, 'delay': 12.0, 'filter': None},
    {'id': 6,  'luts': 400, 'power': 365, 'delay': 18.0, 'filter': None},
    {'id': 7,  'luts': 600, 'power': 380, 'delay': 30.0, 'filter': None},
    {'id': 8,  'luts': 100, 'power': 340, 'delay': 8.0,  'filter': None},
    {'id': 9,  'luts': 800, 'power': 385, 'delay': 35.0, 'filter': None},
    {'id': 10, 'luts': 120, 'power': 348, 'delay': 11.0, 'filter': None},
    # LPF specific searches (10 tests)
    {'id': 11, 'luts': 150, 'power': 350, 'delay': 15.0, 'filter': 'LPF'},
    {'id': 12, 'luts': 250, 'power': 360, 'delay': 20.0, 'filter': 'LPF'},
    {'id': 13, 'luts': 400, 'power': 370, 'delay': 25.0, 'filter': 'LPF'},
    {'id': 14, 'luts': 550, 'power': 380, 'delay': 30.0, 'filter': 'LPF'},
    {'id': 15, 'luts': 80,  'power': 342, 'delay': 9.0,  'filter': 'LPF'},
    {'id': 16, 'luts': 300, 'power': 355, 'delay': 16.0, 'filter': 'LPF'},
    {'id': 17, 'luts': 180, 'power': 352, 'delay': 12.5, 'filter': 'LPF'},
    {'id': 18, 'luts': 700, 'power': 385, 'delay': 40.0, 'filter': 'LPF'},
    {'id': 19, 'luts': 120, 'power': 346, 'delay': 10.5, 'filter': 'LPF'},
    {'id': 20, 'luts': 350, 'power': 365, 'delay': 22.0, 'filter': 'LPF'},
    # HPF specific searches (5 tests)
    {'id': 21, 'luts': 100, 'power': 350, 'delay': 15.0, 'filter': 'HPF'},
    {'id': 22, 'luts': 200, 'power': 360, 'delay': 20.0, 'filter': 'HPF'},
    {'id': 23, 'luts': 350, 'power': 370, 'delay': 25.0, 'filter': 'HPF'},
    {'id': 24, 'luts': 500, 'power': 380, 'delay': 30.0, 'filter': 'HPF'},
    {'id': 25, 'luts': 80,  'power': 345, 'delay': 10.0, 'filter': 'HPF'},
    # BPF specific searches (5 tests)
    {'id': 26, 'luts': 100, 'power': 345, 'delay': 8.0,  'filter': 'BPF'},
    {'id': 27, 'luts': 150, 'power': 350, 'delay': 12.0, 'filter': 'BPF'},
    {'id': 28, 'luts': 250, 'power': 360, 'delay': 16.0, 'filter': 'BPF'},
    {'id': 29, 'luts': 400, 'power': 370, 'delay': 22.0, 'filter': 'BPF'},
    {'id': 30, 'luts': 50,  'power': 340, 'delay': 6.0,  'filter': 'BPF'},
]

results = []
for q in test_queries:
    cmd = ["python", "predict_ppa.py", "--max-luts", str(q['luts']), "--max-power", str(q['power']), "--max-delay", str(q['delay'])]
    if q['filter']:
        cmd.extend(["--filter", q['filter']])
    
    proc = subprocess.run(cmd, capture_output=True, text=True)
    out = proc.stdout
    
    # Parse output
    mod_m = re.search(r"Target Module\s*:\s*([A-Za-z0-9_]+)", out)
    winner = mod_m.group(1) if mod_m else "None"
    
    score_m = re.search(r"PPA Fitness Score\s*:\s*([\d\.]+)", out)
    score = float(score_m.group(1)) if score_m else 0.0
    
    dsp_m = re.search(r"DSP48E1 Slices\s*:\s*([\d\.]+)", out)
    dsp = float(dsp_m.group(1)) if dsp_m else 0.0
    is_fractional_dsp = (dsp % 1.0) != 0.0
    
    lut_m = re.search(r"Logic LUTs Utilization\s*:\s*([\d\.]+)", out)
    luts = float(lut_m.group(1)) if lut_m else 0.0
    
    pwr_m = re.search(r"Total On-Chip Power\s*:\s*([\d\.]+)", out)
    pwr = float(pwr_m.group(1)) if pwr_m else 0.0
    
    dly_m = re.search(r"Critical Path Delay\s*:\s*([\d\.]+)", out)
    dly = float(dly_m.group(1)) if dly_m else 0.0

    # Extract tap order from winner
    tap_m = re.search(r"_(\d+)T_", winner)
    taps = int(tap_m.group(1)) if tap_m else 0

    results.append({
        'Test_ID': q['id'],
        'Scope': q['filter'] if q['filter'] else 'GLOBAL',
        'Constraints': f"L<={q['luts']} P<={q['power']} D<={q['delay']}",
        'Winner': winner,
        'Taps': taps,
        'Fitness_Score': score,
        'DSP_Val': dsp,
        'Fractional_DSP': is_fractional_dsp,
        'LUTs': luts,
        'Power_mW': pwr,
        'Delay_ns': dly
    })

res_df = pd.DataFrame(results)
res_df.to_csv("audit_30_tests_results.csv", index=False)
print("=== AUDIT SUMMARY OF 30 TESTS ===")
print(res_df[['Test_ID', 'Scope', 'Winner', 'Taps', 'Fitness_Score', 'DSP_Val', 'Fractional_DSP']].to_string(index=False))

print("\n--- STATISTICAL FREQUENCY OF ANOMALIES ---")
print(f"Total Tests Run               : {len(res_df)}")
print(f"Tests with Fractional DSPs    : {res_df['Fractional_DSP'].sum()} / {len(res_df)} ({res_df['Fractional_DSP'].mean()*100:.1f}%)")
print(f"Average Fitness Score         : {res_df['Fitness_Score'].mean():.1f} / 100")
print(f"Max Fitness Score Observed    : {res_df['Fitness_Score'].max():.1f} / 100")
print(f"Min Fitness Score Observed    : {res_df['Fitness_Score'].min():.1f} / 100")
print(f"Percentage of 8-Tap Winners   : {(res_df['Taps'] == 8).sum()} / {len(res_df)} ({(res_df['Taps'] == 8).mean()*100:.1f}%)")
print("\nWinner Breakdown by Module:")
print(res_df['Winner'].value_counts())

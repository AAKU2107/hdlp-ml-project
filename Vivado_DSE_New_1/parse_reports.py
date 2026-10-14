"""
parse_reports.py
================
Parses Vivado generated report files:
  - utilization.rpt -> Slice LUTs, Slice Registers (FFs)
  - timing.rpt      -> Worst Negative Slack (WNS), Data Path Delay -> Fmax (MHz)
  - power.rpt       -> Total On-Chip Power (mW)
Outputs a clean summary table matching Step 9 & 10 of the workshop document.
"""

import os
import re
import pandas as pd

def parse_utilization(rpt_path):
    luts, ffs = None, None
    if not os.path.exists(rpt_path):
        return luts, ffs
    with open(rpt_path, 'r', encoding='utf-8', errors='ignore') as f:
        content = f.read()
    # Match Slice LUTs | Slice Registers
    lut_match = re.search(r'\|\s*Slice LUTs\s*\|\s*(\d+)', content)
    ff_match = re.search(r'\|\s*Slice Registers\s*\|\s*(\d+)', content)
    if lut_match:
        luts = int(lut_match.group(1))
    if ff_match:
        ffs = int(ff_match.group(1))
    return luts, ffs

def parse_timing(rpt_path, clock_period_ns=10.0):
    wns, fmax = None, None
    if not os.path.exists(rpt_path):
        return wns, fmax
    with open(rpt_path, 'r', encoding='utf-8', errors='ignore') as f:
        content = f.read()
    # Match Worst Negative Slack (WNS)
    wns_match = re.search(r'Worst Negative Slack \(WNS\):\s*([\-\d\.]+)\s*ns', content)
    if wns_match:
        wns = float(wns_match.group(1))
        # Tmin = Tclk - WNS
        tmin = clock_period_ns - wns
        if tmin > 0:
            fmax = round(1000.0 / tmin, 2)
    return wns, fmax

def parse_power(rpt_path):
    power_mw = None
    if not os.path.exists(rpt_path):
        return power_mw
    with open(rpt_path, 'r', encoding='utf-8', errors='ignore') as f:
        content = f.read()
    # Match Total On-Chip Power (W or mW)
    pwr_match = re.search(r'Total On-Chip Power \(W\)\s*\|\s*([\d\.]+)', content)
    if pwr_match:
        power_mw = round(float(pwr_match.group(1)) * 1000.0, 2)
    return power_mw

def generate_ppa_summary():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    util_rpt = os.path.join(base_dir, "utilization.rpt")
    time_rpt = os.path.join(base_dir, "timing.rpt")
    pwr_rpt  = os.path.join(base_dir, "power.rpt")

    luts, ffs = parse_utilization(util_rpt)
    wns, fmax = parse_timing(time_rpt)
    pwr_mw   = parse_power(pwr_rpt)

    print("=" * 60)
    print("  Vivado Automated PPA Analysis Summary (Dr. Kasambe Step 9/10)")
    print("=" * 60)
    print(f"  Parameter               | Design Value")
    print("-" * 60)
    print(f"  LUTs (Look-Up Tables)   | {luts if luts is not None else 'N/A'}")
    print(f"  FFs (Flip-Flops)        | {ffs if ffs is not None else 'N/A'}")
    print(f"  Fmax (Max Frequency)    | {f'{fmax} MHz' if fmax is not None else 'N/A'}")
    print(f"  Power Dissipation       | {f'{pwr_mw} mW' if pwr_mw is not None else 'N/A'}")
    print("=" * 60)

if __name__ == "__main__":
    generate_ppa_summary()

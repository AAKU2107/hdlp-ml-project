"""
dse.py
======
Automates Vivado execution using Python subprocess.
Invokes run_vivado.tcl in batch mode to synthesize, implement,
and generate PPA reports (utilization.rpt, timing.rpt, power.rpt).
"""

import os
import sys
import subprocess

# Default Vivado paths across standard Xilinx installations
VIVADO_CANDIDATE_PATHS = [
    r"C:\Xilinx\Vivado\2019.1\bin\vivado.bat",
    r"C:\Xilinx\Vivado\2020.2\bin\vivado.bat",
    r"C:\Xilinx\Vivado\2022.2\bin\vivado.bat",
    r"C:\Xilinx\Vivado\2023.1\bin\vivado.bat",
    r"C:\Xilinx\Vivado\2024.1\bin\vivado.bat",
    "vivado.bat",
    "vivado"
]

def find_vivado():
    for p in VIVADO_CANDIDATE_PATHS:
        if os.path.exists(p):
            return p
    return "vivado"  # fallback to PATH

base_dir = os.path.dirname(os.path.abspath(__file__))
tcl_script = os.path.join(base_dir, "run_vivado.tcl")
vivado_bin = find_vivado()

print("=" * 60)
print("Starting automated Vivado run...")
print(f"Vivado Path: {vivado_bin}")
print(f"TCL Script:  {tcl_script}")
print("=" * 60)

try:
    res = subprocess.run([
        vivado_bin,
        "-mode", "batch",
        "-source", tcl_script
    ], check=True)
    print("\n[OK] Vivado automation completed successfully!")
    print("Reports generated: utilization.rpt, timing.rpt, power.rpt")
except FileNotFoundError:
    print("\n[NOTE] Vivado binary was not found at standard path.")
    print("If you are running on a college/lab PC with Vivado installed, please ensure Vivado path is set.")
except subprocess.CalledProcessError as e:
    print(f"\n[ERROR] Vivado exited with error code {e.returncode}")

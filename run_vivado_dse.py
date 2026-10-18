#!/usr/bin/env python3
"""
Vivado Automation & Real Hardware PPA Extraction Pipeline
=========================================================
Automates FPGA Design Space Exploration (DSE) for 144 FIR filter configurations
using Xilinx / AMD Vivado batch mode:
1. Dynamically generates per-design timing constraints (.xdc).
2. Dynamically generates per-design Vivado TCL scripts (.tcl) matching professor's flow:
   - Project creation with target part (Virtex-7 690T xc7vx690tffg1761-2)
   - Synthesis (launch_runs synth_1)
   - Implementation through bitstream generation (launch_runs impl_1 -to_step write_bitstream)
   - Report generation: utilization, timing summary, and on-chip power.
3. Silently executes Vivado batch runs via subprocess.
4. Parses report files:
   - LUTs, FFs, DSPs, BRAM from utilization report
   - Total On-Chip Power, Dynamic & Static Power from power report
   - WNS (Worst Negative Slack), Data Path Delay, and Fmax from timing report
5. Appends extracted metrics to 'vivado_real_dataset.csv'.
6. Supports incremental resuming (skips already processed designs).
"""

import os
import sys
import re
import csv
import glob
import shutil
import argparse
import subprocess
from pathlib import Path

# Workspace Directories
WORKSPACE_DIR = os.path.dirname(os.path.abspath(__file__))
VERILOG_DIR = os.path.join(WORKSPACE_DIR, "output_verilog")
XDC_DIR = os.path.join(WORKSPACE_DIR, "xdc")
TCL_DIR = os.path.join(WORKSPACE_DIR, "tcl")
PROJECTS_DIR = os.path.join(WORKSPACE_DIR, "projects")
REPORTS_DIR = os.path.join(WORKSPACE_DIR, "reports")
OUTPUT_CSV = os.path.join(WORKSPACE_DIR, "vivado_real_dataset.csv")

# FPGA Target Part
# Virtex-7 690T target part
TARGET_PART = "xc7vx690tffg1761-2"
CLOCK_PERIOD_NS = 10.000


def find_vivado_binary() -> str:
    """Locate the Vivado executable in PATH or standard installation directories."""
    # 1. Check system PATH
    for cmd in ["vivado", "vivado.bat"]:
        p = shutil.which(cmd)
        if p:
            return p

    # 2. Check known Windows installations
    candidates = [
        r"C:\AMDDesignTools67\2026.1\Vivado\bin\vivado.bat",
        r"C:\AMDDesignTools\2026.1\Vivado\bin\vivado.bat",
        r"C:\Xilinx\Vivado\2026.1\bin\vivado.bat",
        r"C:\Xilinx\Vivado\2024.1\bin\vivado.bat",
        r"C:\Xilinx\Vivado\2023.2\bin\vivado.bat",
    ]
    for c in candidates:
        if os.path.exists(c):
            return c

    # 3. Search wildcard
    for root in [r"C:\AMDDesignTools67", r"C:\AMDDesignTools", r"C:\Xilinx"]:
        if os.path.exists(root):
            matches = glob.glob(os.path.join(root, "*", "Vivado", "bin", "vivado.bat"))
            if matches:
                return matches[0]

    raise FileNotFoundError(
        "Vivado executable not found in system PATH or standard directories. "
        "Please ensure Vivado is installed and added to PATH."
    )


def ensure_directories():
    """Create project directories to maintain a clean workspace."""
    for d in [XDC_DIR, TCL_DIR, PROJECTS_DIR, REPORTS_DIR]:
        os.makedirs(d, exist_ok=True)

    # Create DRC pre-bitstream hook script so write_bitstream succeeds on unconstrained I/O pins
    hook_path = os.path.join(TCL_DIR, "drc_pre_bitstream.tcl")
    if not os.path.exists(hook_path):
        with open(hook_path, "w", encoding="utf-8") as f:
            f.write("# Pre-bitstream DRC severity downgrade for unconstrained benchmark pinouts\n")
            f.write("set_property SEVERITY {Warning} [get_drc_checks NSTD-1]\n")
            f.write("set_property SEVERITY {Warning} [get_drc_checks UCIO-1]\n")


def generate_xdc(design_name: str) -> str:
    """Generate clock constraint XDC file."""
    xdc_path = os.path.join(XDC_DIR, f"{design_name}.xdc")
    content = f"create_clock -period {CLOCK_PERIOD_NS:.3f} -name clk [get_ports clk]\n"
    with open(xdc_path, "w", encoding="utf-8") as f:
        f.write(content)
    return xdc_path


def generate_tcl(design_name: str) -> str:
    """Generate Vivado automation TCL script following professor's methodology."""
    tcl_path = os.path.join(TCL_DIR, f"{design_name}.tcl")
    
    # We use [list [file join ...]] to handle Windows paths that may contain spaces
    tcl_script = f"""# ==============================================================================
# Auto-Generated Vivado Batch TCL Script for {design_name}
# Flow: Synthesis -> Implementation -> Bitstream -> Report Generation
# ==============================================================================

set base_dir [pwd]
create_project -force {design_name}_project [file join $base_dir "projects" "{design_name}_project"] -part {TARGET_PART}
add_files [list [file join $base_dir "output_verilog" "{design_name}.v"]]
add_files -fileset constrs_1 [list [file join $base_dir "xdc" "{design_name}.xdc"]]
set_property top {design_name} [current_fileset]
update_compile_order -fileset sources_1

# Pre-bitstream DRC hook to allow unconstrained benchmark I/O pinouts
set_property STEPS.WRITE_BITSTREAM.TCL.PRE [file join $base_dir "tcl" "drc_pre_bitstream.tcl"] [get_runs impl_1]

# Synthesis Stage
launch_runs synth_1 -jobs 4
wait_on_run synth_1

# Implementation & Bitstream Stage
launch_runs impl_1 -to_step write_bitstream -jobs 4
wait_on_run impl_1

# Reporting Stage
open_run impl_1
report_utilization -file [file join $base_dir "reports" "{design_name}_utilization.rpt"]
report_timing_summary -file [file join $base_dir "reports" "{design_name}_timing.rpt"]
report_power -file [file join $base_dir "reports" "{design_name}_power.rpt"]

close_project
exit
"""
    with open(tcl_path, "w", encoding="utf-8") as f:
        f.write(tcl_script)
    return tcl_path


def run_vivado(vivado_bin: str, tcl_path: str) -> bool:
    """Run Vivado batch script silently."""
    cmd = [vivado_bin, "-mode", "batch", "-source", tcl_path]
    print(f"[*] Executing Vivado: {' '.join(cmd)}")
    result = subprocess.run(cmd, cwd=WORKSPACE_DIR, capture_output=True, text=True)
    if result.returncode != 0:
        print(f"[!] Warning: Vivado exited with code {result.returncode}")
        # Print tail of stderr/stdout if there was an issue
        out_lines = result.stdout.splitlines()[-10:] if result.stdout else []
        for line in out_lines:
            print(f"    | {line}")
        return False
    return True


def parse_utilization_report(design_name: str) -> dict:
    """Extract LUTs, FFs, DSPs, and BRAMs from _utilization.rpt."""
    rpt_path = os.path.join(REPORTS_DIR, f"{design_name}_utilization.rpt")
    metrics = {"LUTs": None, "FFs": None, "DSPs": 0, "BRAM_18K": 0}
    if not os.path.exists(rpt_path):
        return metrics

    with open(rpt_path, "r", encoding="utf-8", errors="ignore") as f:
        text = f.read()

    # Slice LUTs
    lut_match = re.search(r"\|\s*Slice LUTs\s*\|\s*(\d+)\s*\|", text)
    if lut_match:
        metrics["LUTs"] = int(lut_match.group(1))

    # Slice Registers / Flip Flops
    ff_match = re.search(r"\|\s*Slice Registers\s*\|\s*(\d+)\s*\|", text)
    if not ff_match:
        ff_match = re.search(r"\|\s*Register as Flip Flop\s*\|\s*(\d+)\s*\|", text)
    if ff_match:
        metrics["FFs"] = int(ff_match.group(1))

    # DSPs
    dsp_match = re.search(r"\|\s*DSPs\s*\|\s*(\d+)\s*\|", text)
    if dsp_match:
        metrics["DSPs"] = int(dsp_match.group(1))

    # Block RAM (RAMB18)
    bram_match = re.search(r"\|\s*RAMB18\s*\|\s*(\d+)\s*\|", text)
    if bram_match:
        metrics["BRAM_18K"] = int(bram_match.group(1))

    return metrics


def parse_power_report(design_name: str) -> dict:
    """Extract Total On-Chip Power, Dynamic Power, and Static Power from _power.rpt."""
    rpt_path = os.path.join(REPORTS_DIR, f"{design_name}_power.rpt")
    metrics = {"Total_Power_W": None, "Dynamic_Power_W": None, "Static_Power_W": None}
    if not os.path.exists(rpt_path):
        return metrics

    with open(rpt_path, "r", encoding="utf-8", errors="ignore") as f:
        text = f.read()

    total_match = re.search(r"\|\s*Total On-Chip Power \(W\)\s*\|\s*([\d\.]+)\s*\|", text)
    if total_match:
        metrics["Total_Power_W"] = float(total_match.group(1))

    dyn_match = re.search(r"\|\s*Dynamic \(W\)\s*\|\s*([\d\.]+)\s*\|", text)
    if dyn_match:
        metrics["Dynamic_Power_W"] = float(dyn_match.group(1))

    stat_match = re.search(r"\|\s*Device Static \(W\)\s*\|\s*([\d\.]+)\s*\|", text)
    if stat_match:
        metrics["Static_Power_W"] = float(stat_match.group(1))

    return metrics


def parse_timing_report(design_name: str) -> dict:
    """Extract WNS, Data Path Delay, and calculate Fmax from _timing.rpt."""
    rpt_path = os.path.join(REPORTS_DIR, f"{design_name}_timing.rpt")
    metrics = {"WNS_ns": None, "Data_Path_Delay_ns": None, "Fmax_MHz": None}
    if not os.path.exists(rpt_path):
        return metrics

    with open(rpt_path, "r", encoding="utf-8", errors="ignore") as f:
        text = f.read()

    # Worst Negative Slack in Design Timing Summary
    wns_match = re.search(r"Design Timing Summary.*?WNS\(ns\).*?\n\s*[-+\s]+\n\s*([-\d\.]+)", text, re.DOTALL)
    if wns_match:
        metrics["WNS_ns"] = float(wns_match.group(1))

    # Data Path Delay
    dpd_match = re.search(r"Data Path Delay:\s*([\d\.]+)ns", text)
    if dpd_match:
        metrics["Data_Path_Delay_ns"] = float(dpd_match.group(1))

    # Calculate Fmax (MHz)
    # T_min = Clock_Period - WNS (or Data_Path_Delay fallback)
    if metrics["WNS_ns"] is not None:
        t_min = CLOCK_PERIOD_NS - metrics["WNS_ns"]
        if t_min > 0:
            metrics["Fmax_MHz"] = round(1000.0 / t_min, 2)
    elif metrics["Data_Path_Delay_ns"] is not None and metrics["Data_Path_Delay_ns"] > 0:
        metrics["Fmax_MHz"] = round(1000.0 / metrics["Data_Path_Delay_ns"], 2)

    return metrics


def load_existing_results() -> set:
    """Read existing dataset to support graceful resume, purging any incomplete/poisoned rows."""
    processed = set()
    if not os.path.exists(OUTPUT_CSV):
        return processed

    valid_rows = []
    fieldnames = None
    purged_count = 0

    with open(OUTPUT_CSV, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        fieldnames = reader.fieldnames
        for row in reader:
            dname = row.get("Design_Name", "").strip()
            # Check if required PPA metrics are present and valid
            luts = row.get("LUTs", "").strip()
            ffs = row.get("FFs", "").strip()
            power = row.get("Total_Power_W", "").strip()
            wns = row.get("WNS_ns", "").strip()

            is_valid = (
                dname != ""
                and luts not in ["", "None", "nan", "NaN"]
                and ffs not in ["", "None", "nan", "NaN"]
                and power not in ["", "None", "nan", "NaN"]
                and wns not in ["", "None", "nan", "NaN"]
            )

            if is_valid:
                valid_rows.append(row)
                processed.add(dname)
            else:
                purged_count += 1
                if dname:
                    print(f"    [!] Purging incomplete/failed synthesis row: {dname}")

    # If any corrupted/poisoned rows were found, rewrite CSV with only valid rows
    if purged_count > 0 and fieldnames:
        with open(OUTPUT_CSV, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(valid_rows)
        print(f"[*] Cleaned up dataset: purged {purged_count} invalid rows from {os.path.basename(OUTPUT_CSV)}")

    return processed


def append_result(row_dict: dict, fieldnames: list):
    """Append a single processed row to the CSV file immediately."""
    file_exists = os.path.exists(OUTPUT_CSV)
    with open(OUTPUT_CSV, "a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        if not file_exists or os.path.getsize(OUTPUT_CSV) == 0:
            writer.writeheader()
        writer.writerow(row_dict)


def parse_design_parameters(design_name: str) -> dict:
    """Parse filter metadata from design naming convention: FIR_<Type>_<Taps>T_<Width>B_U<Unroll>."""
    m = re.match(r"FIR_([A-Z]+)_(\d+)T_(\d+)B_U(\d+)", design_name)
    if m:
        ftype, taps, bw, unroll = m.groups()
        return {
            "Filter_Type": ftype,
            "Taps": int(taps),
            "Bit_Width": int(bw),
            "Unroll_Factor": int(unroll),
        }
    return {
        "Filter_Type": "UNKNOWN",
        "Taps": 0,
        "Bit_Width": 0,
        "Unroll_Factor": 0,
    }


def main():
    parser = argparse.ArgumentParser(description="Automate Vivado DSE flow for FIR filter designs.")
    parser.add_argument("--all", action="store_true", help="Execute complete batch flow for all 144 designs.")
    parser.add_argument("--single", action="store_true", help="Run only the first design for verification (default).")
    parser.add_argument("--limit", type=int, default=None, help="Limit execution to first N designs.")
    parser.add_argument("--design", type=str, default=None, help="Run a specific design by name.")
    args = parser.parse_args()

    print("======================================================================")
    print("      Vivado FPGA Design Space Exploration (DSE) Automation Flow      ")
    print("======================================================================")

    # 1. Setup workspace directories
    ensure_directories()
    vivado_bin = find_vivado_binary()
    print(f"[*] Vivado Executable : {vivado_bin}")
    print(f"[*] Target FPGA Part  : {TARGET_PART}")
    print(f"[*] Target Frequency  : {1000.0/CLOCK_PERIOD_NS:.1f} MHz (Clock = {CLOCK_PERIOD_NS:.1f} ns)")

    # 2. Gather design files
    if not os.path.exists(VERILOG_DIR):
        print(f"[!] Error: Verilog directory '{VERILOG_DIR}' does not exist.")
        sys.exit(1)

    # Load design order from fir_design_dataset.csv if available
    csv_ref = os.path.join(WORKSPACE_DIR, "fir_design_dataset.csv")
    ordered_designs = []
    if os.path.exists(csv_ref):
        with open(csv_ref, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for r in reader:
                p = os.path.join(VERILOG_DIR, f"{r['Design_Name']}.v")
                if os.path.exists(p):
                    ordered_designs.append((int(r["Design_ID"]), r["Design_Name"], p))

    if not ordered_designs:
        raw_files = sorted(glob.glob(os.path.join(VERILOG_DIR, "FIR_*.v")))
        ordered_designs = [(i, os.path.splitext(os.path.basename(p))[0], p) for i, p in enumerate(raw_files, start=1)]

    total_designs = len(ordered_designs)
    print(f"[*] Found {total_designs} designs in '{VERILOG_DIR}'")

    if total_designs == 0:
        print("[!] No designs found to process. Please run generate_dataset.py first.")
        sys.exit(1)

    # Filter target designs
    if args.design:
        ordered_designs = [d for d in ordered_designs if d[1] == args.design]
        if not ordered_designs:
            print(f"[!] Error: Design '{args.design}' not found in '{VERILOG_DIR}'")
            sys.exit(1)
    elif not args.all:
        limit = args.limit if args.limit is not None else 1
        ordered_designs = ordered_designs[:limit]
        print(f"[*] Running in TEST mode on {len(ordered_designs)} design(s) (use --all to run all 144).")

    # 3. CSV Fieldnames
    fieldnames = [
        "Design_ID", "Design_Name", "Filter_Type", "Taps", "Bit_Width", "Unroll_Factor",
        "Clock_Period_ns", "LUTs", "FFs", "DSPs", "BRAM_18K",
        "Total_Power_W", "Dynamic_Power_W", "Static_Power_W",
        "WNS_ns", "Data_Path_Delay_ns", "Fmax_MHz"
    ]

    # Load existing results for resilience
    processed_designs = load_existing_results()
    print(f"[*] Currently processed designs in dataset : {len(processed_designs)}")

    # 4. Process each design
    for idx, (did, design_name, v_path) in enumerate(ordered_designs, start=1):
        params = parse_design_parameters(design_name)

        print(f"\n[{idx}/{len(ordered_designs)}] Processing Design #{did}: {design_name}")
        print(f"    - Type: {params['Filter_Type']} | Taps: {params['Taps']} | Width: {params['Bit_Width']}b | Unroll: {params['Unroll_Factor']}")

        # Resilience check
        if design_name in processed_designs:
            print(f"    -> [SKIP] Design '{design_name}' already present in {os.path.basename(OUTPUT_CSV)}.")
            continue

        # Step A: Generate XDC
        xdc_path = generate_xdc(design_name)
        print(f"    -> [Step A] XDC constraint generated: {os.path.basename(xdc_path)}")

        # Step B: Generate TCL
        tcl_path = generate_tcl(design_name)
        print(f"    -> [Step B] TCL script generated: {os.path.basename(tcl_path)}")

        # Step C: Execute Vivado Batch Run
        print(f"    -> [Step C] Running Vivado Synthesis & Implementation pipeline...")
        success = run_vivado(vivado_bin, tcl_path)
        if not success:
            print(f"    [!] Warning: Vivado execution reported issues for {design_name}.")

        # Step D: Parse Reports
        print(f"    -> [Step D] Parsing generated PPA reports...")
        util_data = parse_utilization_report(design_name)
        power_data = parse_power_report(design_name)
        timing_data = parse_timing_report(design_name)

        row = {
            "Design_ID": did,
            "Design_Name": design_name,
            "Filter_Type": params["Filter_Type"],
            "Taps": params["Taps"],
            "Bit_Width": params["Bit_Width"],
            "Unroll_Factor": params["Unroll_Factor"],
            "Clock_Period_ns": CLOCK_PERIOD_NS,
            "LUTs": util_data["LUTs"],
            "FFs": util_data["FFs"],
            "DSPs": util_data["DSPs"],
            "BRAM_18K": util_data["BRAM_18K"],
            "Total_Power_W": power_data["Total_Power_W"],
            "Dynamic_Power_W": power_data["Dynamic_Power_W"],
            "Static_Power_W": power_data["Static_Power_W"],
            "WNS_ns": timing_data["WNS_ns"],
            "Data_Path_Delay_ns": timing_data["Data_Path_Delay_ns"],
            "Fmax_MHz": timing_data["Fmax_MHz"],
        }

        # Append to CSV only if synthesis succeeded with valid metrics
        if (
            row["LUTs"] is not None
            and row["FFs"] is not None
            and row["Total_Power_W"] is not None
            and row["WNS_ns"] is not None
        ):
            append_result(row, fieldnames)
            processed_designs.add(design_name)
        else:
            print(f"    [!] Warning: Skipping CSV append for '{design_name}' due to missing/failed synthesis metrics.")

        # Print summary for this design
        print(f"    -> PPA Results:")
        print(f"       * Resources : LUTs = {row['LUTs']}, FFs = {row['FFs']}, DSPs = {row['DSPs']}, BRAM = {row['BRAM_18K']}")
        print(f"       * Power     : Total = {row['Total_Power_W']} W (Dynamic = {row['Dynamic_Power_W']} W, Static = {row['Static_Power_W']} W)")
        print(f"       * Timing    : WNS = {row['WNS_ns']} ns, Data Path Delay = {row['Data_Path_Delay_ns']} ns, Fmax = {row['Fmax_MHz']} MHz")

    # 5. Final summary
    print("\n" + "=" * 90)
    print("                     VIVADO AUTOMATION FLOW COMPLETED                     ")
    print("==========================================================================")
    print(f"[*] Output Dataset File : {os.path.abspath(OUTPUT_CSV)}")
    if os.path.exists(OUTPUT_CSV):
        with open(OUTPUT_CSV, "r", encoding="utf-8") as f:
            lines = [line.strip() for line in f if line.strip()]
        print(f"[*] Total Recorded Rows : {len(lines) - 1} records (+ header)")
    print("==========================================================================\n")


if __name__ == "__main__":
    main()

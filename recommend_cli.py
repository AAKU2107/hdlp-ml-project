"""
recommend_cli.py
================
Command-Line Interface for HDLP IoT Hardware Design Recommender

Usage:
  python recommend_cli.py
  python recommend_cli.py --kernel aes --max-power 60 --max-luts 20000 --optimize speed
  python recommend_cli.py --app IoT_Sensor_Anomaly_Detection --optimize balanced
  python recommend_cli.py --mode classic --kernel Matrix_Multiplier --max-power 1.2
"""

import argparse
import sys
import os
from model_package import get_engine

def print_banner():
    banner = r"""
================================================================================
   _  _ ___  _    ___   ___ ___ _____   ___                                      
  | || |   \| |  | _ \ |_ _/ _ \_   _| | _ \___ __ ___ _ __  _ __  ___ _ _  __| |
  | __ | |) | |__|  _/  | | (_) || |   |   / -_) _/ _ \ '  \| '  \/ -_) ' \/ _` |
  |_||_|___/|____|_|   |___\___/ |_|   |_|_\___\__\___/_|_|_|_|_|_\___|_||_\__,_|
           Hardware Design & Low Power Machine Learning EDA Engine
================================================================================
"""
    print(banner)

def run_cli():
    parser = argparse.ArgumentParser(description="HDLP IoT Hardware Recommender Tool")
    parser.add_argument("--mode", choices=["iot", "classic"], default="iot", help="Dataset mode: 'iot' (31k Vivado HLS designs) or 'classic' (FIR/MatMult/Sobel/MAC)")
    parser.add_argument("--app", default="ANY", help="IoT Application Domain (e.g., IoT_Cryptography_Security, IoT_Sensor_Anomaly_Detection, TinyML_Matrix_Inference)")
    parser.add_argument("--kernel", default="ANY", help="Kernel name (e.g. aes, fft, stencil2d, viterbi, knn, ncubed, blocked)")
    parser.add_argument("--max-power", type=float, default=None, help="Maximum Power constraint (mW for IoT mode, W for classic mode)")
    parser.add_argument("--max-luts", type=int, default=None, help="Maximum FPGA LUT Area budget")
    parser.add_argument("--max-latency", type=int, default=None, help="Maximum Execution Latency in clock cycles")
    parser.add_argument("--clock", type=float, default=None, help="Target Clock Period in ns (e.g. 5.0, 10.0, 15.0)")
    parser.add_argument("--optimize", choices=["speed", "power", "area", "balanced"], default="speed", help="Optimization priority goal")
    parser.add_argument("--save-script", type=str, default=None, help="File path to save the recommended HLS TCL script (e.g., output.tcl)")
    parser.add_argument("--interactive", action="store_true", help="Launch step-by-step interactive terminal questionnaire")

    args = parser.parse_args()
    print_banner()

    engine = get_engine()
    meta = engine.get_metadata()

    if args.interactive:
        print("\n[INTERACTIVE MODE ENABLED]")
        print("Available IoT Application Domains:")
        for idx, app in enumerate(meta['iot_applications'], 1):
            print(f"  {idx}. {app}")
        print("  0. ANY")
        
        choice = input("\nSelect Domain [0-7, default 0]: ").strip()
        if choice.isdigit() and 1 <= int(choice) <= len(meta['iot_applications']):
            args.app = meta['iot_applications'][int(choice) - 1]
        else:
            args.app = "ANY"

        print(f"\nAvailable Kernels: {', '.join(meta['kernels'])} (or ANY)")
        k_in = input(f"Select Kernel [default ANY]: ").strip()
        if k_in:
            args.kernel = k_in

        pow_in = input(f"Max Power budget in mW [Enter to skip, e.g. 50]: ").strip()
        if pow_in:
            args.max_power = float(pow_in)

        lut_in = input(f"Max Area budget in LUTs [Enter to skip, e.g. 15000]: ").strip()
        if lut_in:
            args.max_luts = int(lut_in)

        lat_in = input(f"Max Latency in cycles [Enter to skip, e.g. 1000]: ").strip()
        if lat_in:
            args.max_latency = int(lat_in)

        opt_in = input(f"Optimization Goal (speed/power/area/balanced) [default speed]: ").strip()
        if opt_in in ["speed", "power", "area", "balanced"]:
            args.optimize = opt_in

    print("\n" + "-" * 75)
    print("SEARCH CONSTRAINTS SPECIFIED:")
    print(f"  • Operating Mode:       {args.mode.upper()}")
    print(f"  • IoT Application:      {args.app}")
    print(f"  • Target Kernel:        {args.kernel}")
    print(f"  • Max Power Budget:     {f'{args.max_power} mW' if args.max_power else 'Unconstrained'}")
    print(f"  • Max Area Budget:      {f'{args.max_luts:,} LUTs' if args.max_luts else 'Unconstrained'}")
    print(f"  • Max Latency Budget:   {f'{args.max_latency:,} cycles' if args.max_latency else 'Unconstrained'}")
    print(f"  • Target Clock:         {f'{args.clock} ns' if args.clock else 'Any viable clock'}")
    print(f"  • Optimization Goal:    {args.optimize.upper()}")
    print("-" * 75)

    if args.mode == "iot":
        result = engine.recommend_iot_design(
            iot_application=args.app,
            kernel=args.kernel,
            max_power_mW=args.max_power,
            max_area_luts=args.max_luts,
            max_latency=args.max_latency,
            target_clock=args.clock,
            optimize_for=args.optimize
        )
    else:
        result = engine.recommend_classic_design(
            kernel=args.kernel,
            max_power_W=args.max_power,
            max_area_luts=args.max_luts,
            max_latency=args.max_latency,
            optimize_for=args.optimize
        )

    if not result.get("success"):
        print(f"\n[!] RECOMMENDATION FAILED: {result.get('message', 'No valid designs found.')}\n")
        sys.exit(1)

    rec = result["recommended"]

    print("\n" + "=" * 75)
    print("  * AI / ML OPTIMAL HARDWARE DESIGN RECOMMENDATION FOUND *")
    print("=" * 75)
    if args.mode == "iot":
        print(f"  Kernel Function:       {rec['kernel']} (Top: {rec['top_module']})")
        print(f"  IoT Domain:            {rec['iot_application']}")
        print(f"  Clock Period / Freq:   {rec['target_clock']} ns ({rec['frequency_mhz']} MHz)")
        print(f"  Loop Unroll Factors:   Max = {rec['max_unroll']}x  (Avg = {rec['avg_unroll']:.1f}x)")
        print(f"  Array Partitions:      Max Factor = {rec['max_partition']}x  ({rec['num_partitions']} partitioned arrays)")
        print(f"  Timing Slack:          +{rec['timing_slack_ns']} ns ({rec['timing_status']})")
        print("-" * 75)
        print("  PHYSICAL PPA PERFORMANCE METRICS:")
        print(f"    - Power Dissipation: {rec['power_mW']:.3f} mW  (ML Est: {rec['pred_power_mW']:.3f} mW)")
        print(f"    - Execution Latency: {rec['latency_cycles']:,} cycles  (ML Est: {rec['pred_latency']:,} cycles)")
        print(f"    - Total FPGA Area:   {rec['hls_lut']:,} LUTs, {rec['hls_ff']:,} FFs")
        print(f"    - Dedicated Blocks:  {rec['hls_dsp']} DSP slices, {rec['hls_bram']} BRAMs")
        print(f"    - Total Exec Time:   {rec['execution_time_us']:.2f} microseconds")
        print(f"    - EDP Score:         {rec['edp_score']:.2f} mW*us^2")
    else:
        print(f"  Kernel:                {rec['kernel']}")
        print(f"  Data Width:            {rec['data_width']} bits")
        print(f"  Pipelining:            {'Enabled' if rec['pipeline'] == 1 else 'Disabled'}")
        print(f"  Unroll Factor:         {rec['unroll']}x")
        print(f"  Predicted Power:       {rec['pred_power_W']:.3f} Watts")
        print(f"  Predicted Latency:     {rec['pred_latency']:,} clock cycles")
        print(f"  Predicted Area:        {rec['pred_lut_count']:,} FPGA LUTs")

    print("=" * 75)

    if args.mode == "iot" and result.get("top_candidates"):
        print("\nTOP 5 PARETO TRADE-OFF ALTERNATIVES:")
        print(f"{'Rank':<5}{'Kernel':<12}{'Power(mW)':<12}{'Latency':<14}{'LUTs':<10}{'Unroll':<8}{'Clock':<6}")
        print("-" * 70)
        for c in result["top_candidates"]:
            print(f"#{c['rank']:<4}{c['kernel']:<12}{c['power_mW']:<12.2f}{c['latency']:<14,}{c['hls_lut']:<10,}{c['max_unroll']:<8}{c['target_clock']:<6}")

    print("\n" + "=" * 75)
    print("RECOMMENDED VIVADO HLS SYNTHESIS DIRECTIVES SCRIPT:")
    print("=" * 75)
    script_text = result["hls_script"]
    print(script_text)
    print("=" * 75)

    if args.save_script:
        with open(args.save_script, "w") as f:
            f.write(script_text)
        print(f"\n[OK] Script successfully exported to: {os.path.abspath(args.save_script)}\n")

if __name__ == "__main__":
    run_cli()

"""
pareto_optimizer.py
===================
Multi-Objective Pareto Design Space Exploration (DSE) Engine for HDLP.
Finds non-dominated microarchitectures under user constraints (Power, Area, Latency)
and generates publication-quality Pareto frontier visualizations.
"""

import os
import argparse
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

# Set publication style
plt.style.use('seaborn-v0_8-whitegrid' if 'seaborn-v0_8-whitegrid' in plt.style.available else 'default')
plt.rcParams['font.sans-serif'] = 'Arial'
plt.rcParams['axes.edgecolor'] = '#CCCCCC'
plt.rcParams['axes.linewidth'] = 0.8

def identify_pareto(costs):
    """
    Find the Pareto-efficient points (assuming all columns in costs are to be minimized).
    costs: (n_points, n_objectives) numpy array
    Returns boolean array of shape (n_points,) indicating Pareto optimality.
    """
    is_efficient = np.ones(costs.shape[0], dtype=bool)
    for i, c in enumerate(costs):
        if is_efficient[i]:
            # Keep any point with a lower cost on at least one objective
            # and strictly lower on at least one objective
            is_efficient[is_efficient] = np.any(costs[is_efficient] < c, axis=1) | np.all(costs[is_efficient] == c, axis=1)
            is_efficient[i] = True  # Self remains efficient
    return is_efficient

def run_pareto_dse(dataset_path="db4hls_iot_dataset.csv",
                   kernel="aes",
                   max_power_mW=None,
                   max_lut=None,
                   max_latency=None,
                   output_plot="pareto_tradeoff_analysis.png"):
    print("=" * 75)
    print("  HDLP Multi-Objective Pareto Design Space Exploration (DSE)")
    print("=" * 75)

    df = pd.read_csv(dataset_path)
    df_pass = df[df['timing_status'] == 'PASS'].copy()

    # Filter by kernel
    if kernel.lower() != 'all':
        df_k = df_pass[df_pass['kernel'].str.lower() == kernel.lower()].copy()
        if len(df_k) == 0:
            print(f"Warning: Kernel '{kernel}' not found. Available kernels: {list(df_pass['kernel'].unique())}")
            df_k = df_pass.copy()
            kernel = "All Kernels"
    else:
        df_k = df_pass.copy()
        kernel = "All Kernels"

    print(f"\n[1/4] Target Kernel: {kernel} | Available Valid Design Points: {len(df_k):,}")

    # Apply User Constraints
    df_feasible = df_k.copy()
    if max_power_mW is not None:
        df_feasible = df_feasible[df_feasible['power_mW'] <= max_power_mW]
    if max_lut is not None:
        df_feasible = df_feasible[df_feasible['hls_lut'] <= max_lut]
    if max_latency is not None:
        df_feasible = df_feasible[df_feasible['latency'] <= max_latency]

    print(f"[2/4] Feasible points under user budget constraints: {len(df_feasible):,} / {len(df_k):,}")
    if len(df_feasible) == 0:
        print("  [ERROR] No designs meet the constraints! Relaxing constraints to show full kernel space.")
        df_feasible = df_k.copy()

    # Calculate Pareto Frontier on Feasible Set (Minimizing: Latency, Power, LUT Area)
    objectives = df_feasible[['latency', 'power_mW', 'hls_lut']].values
    pareto_mask = identify_pareto(objectives)
    df_pareto = df_feasible[pareto_mask].sort_values(by='latency')

    print(f"[3/4] Identified {len(df_pareto)} Pareto-Optimal non-dominated design points.")

    # Select the "Best / Recommended Design" = Fastest latency on the Pareto frontier
    best_design = df_pareto.iloc[0]
    print("\n" + "=" * 75)
    print("  RECOMMENDED PARETO-OPTIMAL MICROARCHITECTURE WINNER")
    print("=" * 75)
    print(f"  Kernel:             {best_design['kernel']} ({best_design['top_module']})")
    print(f"  Execution Latency:  {int(best_design['latency']):,} clock cycles (Fastest feasible)")
    print(f"  Power Dissipation:  {best_design['power_mW']:.3f} mW")
    print(f"  FPGA LUT Area:      {int(best_design['hls_lut']):,} LUTs")
    print(f"  Flip-Flop Count:    {int(best_design['hls_ff']):,} FFs")
    print(f"  Target Clock:       {best_design['target_clock']} ns")
    print(f"  Max Unroll Factor:  {best_design['max_unroll']}")
    print(f"  Max Partition:      {best_design['max_partition']}")
    print("=" * 75)

    # 4. Generate Visual Figure
    print(f"\n[4/4] Generating Pareto Frontier Visualization -> {output_plot}...")
    fig, axes = plt.subplots(1, 2, figsize=(15, 6), dpi=300)

    # Subplot 1: Power (mW) vs Latency (Cycles)
    ax1 = axes[0]
    # Non-Pareto feasible designs
    non_pareto = df_feasible[~pareto_mask]
    ax1.scatter(non_pareto['latency'], non_pareto['power_mW'],
                c='#94A3B8', alpha=0.45, s=28, label='Feasible Sub-Optimal Designs')
    
    # Pareto frontier designs
    ax1.scatter(df_pareto['latency'], df_pareto['power_mW'],
                c='#EF4444', s=70, edgecolors='black', linewidth=0.8, zorder=5, label='Pareto Frontier (Non-Dominated)')
    ax1.plot(df_pareto['latency'], df_pareto['power_mW'],
             color='#DC2626', linestyle='--', linewidth=1.5, zorder=4)

    # Highlight Best Winner
    ax1.scatter([best_design['latency']], [best_design['power_mW']],
                c='#10B981', s=160, marker='*', edgecolors='black', linewidth=1.2, zorder=6,
                label=f"Winner ({int(best_design['latency']):,} cyc, {best_design['power_mW']:.1f} mW)")

    if max_power_mW:
        ax1.axhline(max_power_mW, color='#B91C1C', linestyle=':', linewidth=1.2, label=f'Max Power Budget ({max_power_mW} mW)')

    ax1.set_xscale('log')
    ax1.set_title(f"Pareto Trade-Off: Latency vs. Power ({kernel})", fontsize=12, fontweight='bold', pad=10)
    ax1.set_xlabel("Execution Latency (Clock Cycles - Log Scale)", fontsize=10, fontweight='bold')
    ax1.set_ylabel("Power Dissipation (mW)", fontsize=10, fontweight='bold')
    ax1.legend(loc='best', frameon=True, fontsize=8.5)

    # Subplot 2: Area (LUT Count) vs Latency (Cycles)
    ax2 = axes[1]
    ax2.scatter(non_pareto['latency'], non_pareto['hls_lut'],
                c='#94A3B8', alpha=0.45, s=28, label='Feasible Sub-Optimal Designs')
    ax2.scatter(df_pareto['latency'], df_pareto['hls_lut'],
                c='#3B82F6', s=70, edgecolors='black', linewidth=0.8, zorder=5, label='Pareto Frontier (Area-Optimal)')
    ax2.plot(df_pareto['latency'], df_pareto['hls_lut'],
             color='#2563EB', linestyle='--', linewidth=1.5, zorder=4)

    ax2.scatter([best_design['latency']], [best_design['hls_lut']],
                c='#10B981', s=160, marker='*', edgecolors='black', linewidth=1.2, zorder=6,
                label=f"Winner ({int(best_design['latency']):,} cyc, {int(best_design['hls_lut']):,} LUTs)")

    if max_lut:
        ax2.axhline(max_lut, color='#1D4ED8', linestyle=':', linewidth=1.2, label=f'Max LUT Budget ({max_lut:,} LUTs)')

    ax2.set_xscale('log')
    ax2.set_title(f"Pareto Trade-Off: Latency vs. Area ({kernel})", fontsize=12, fontweight='bold', pad=10)
    ax2.set_xlabel("Execution Latency (Clock Cycles - Log Scale)", fontsize=10, fontweight='bold')
    ax2.set_ylabel("FPGA Look-Up Table (LUT) Count", fontsize=10, fontweight='bold')
    ax2.legend(loc='best', frameon=True, fontsize=8.5)

    plt.tight_layout()
    plt.savefig(output_plot, bbox_inches='tight')
    plt.close()
    print(f"  [OK] Saved high-resolution plot to: {output_plot}")

    return best_design, df_pareto

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Multi-Objective Pareto DSE for HDLP")
    parser.add_argument("--kernel", type=str, default="aes", help="Target benchmark kernel (e.g., aes, stencil2d, knn)")
    parser.add_argument("--max_power", type=float, default=30.0, help="Max power budget in mW")
    parser.add_argument("--max_lut", type=float, default=12000, help="Max LUT area budget")
    parser.add_argument("--max_latency", type=float, default=None, help="Max latency cycles")
    parser.add_argument("--output_plot", type=str, default="pareto_tradeoff_analysis.png", help="Output plot path")

    args = parser.parse_args()
    run_pareto_dse(
        kernel=args.kernel,
        max_power_mW=args.max_power,
        max_lut=args.max_lut,
        max_latency=args.max_latency,
        output_plot=args.output_plot
    )

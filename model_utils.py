#!/usr/bin/env python3
"""
Hardware Physics Modeling Utilities for IoT FIR Filter DSE
===========================================================
Defines the HardwarePhysicsTransformer and hardware feature engineering functions
in a shared, standalone module to ensure clean joblib/pickle serialization across
training and inference scripts.
"""

import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, TransformerMixin

PHYSICAL_FEATURE_COLS = [
    "LUT_Fabric_Mult",
    "LUT_DSP_Routing",
    "DSP_Slices_Work",
    "FF_Shift_Pipe",
    "Delay_Cascade_Work",
]

CORE_FEATURE_COLS = ["Filter_Type", "Taps", "Bit_Width", "Unroll_Factor"]


class HardwarePhysicsTransformer(BaseEstimator, TransformerMixin):
    """
    Scikit-learn compatible transformer that computes strictly non-negative,
    physically-grounded basis functions from high-level FIR filter parameters.

    Captures:
    1. DSP vs. Fabric LUT multiplier regimes (smooth sigmoid transition at 10-bit).
    2. DSP cascade routing (PCIN->PCOUT) and adder-tree absorption.
    3. Filter type coefficient symmetries and small-tap LUT anomalies (HPF 8-tap boost).
    4. Multi-DSP cascading for wide multipliers (>18-bit).
    5. Combinatorial adder tree delay scaling vs. tap count and unroll factor.
    """

    def __init__(self):
        pass

    def fit(self, X, y=None):
        return self

    def transform(self, X):
        # Support both pandas DataFrame and numpy ndarray / list of dicts
        if isinstance(X, pd.DataFrame):
            df_in = X.copy()
            ftype = df_in["Filter_Type"].astype(str).values
            taps = df_in["Taps"].astype(float).values
            bits = df_in["Bit_Width"].astype(float).values
            unroll = df_in["Unroll_Factor"].astype(float).values
        elif isinstance(X, np.ndarray):
            ftype = X[:, 0].astype(str)
            taps = X[:, 1].astype(float)
            bits = X[:, 2].astype(float)
            unroll = X[:, 3].astype(float)
            df_in = pd.DataFrame({
                "Filter_Type": ftype,
                "Taps": taps,
                "Bit_Width": bits,
                "Unroll_Factor": unroll,
            })
        else:
            df_in = pd.DataFrame(X)
            ftype = df_in["Filter_Type"].astype(str).values
            taps = df_in["Taps"].astype(float).values
            bits = df_in["Bit_Width"].astype(float).values
            unroll = df_in["Unroll_Factor"].astype(float).values

        # 1. Multiplier Architecture Regime (Sigmoid transition around 10-bit)
        # At <= 8-bit, Vivado maps multipliers to distributed fabric LUTs
        # At >= 12-bit, Vivado maps multipliers to DSP48E1 slices
        dsp_regime = 1.0 / (1.0 + np.exp(-(bits - 10.0) * 3.0))
        lut_mult_regime = 1.0 - dsp_regime

        # 2. Filter Type Indicator Encodings
        is_bpf = (ftype == "BPF").astype(float)
        is_hpf = (ftype == "HPF").astype(float)
        is_lpf = (ftype == "LPF").astype(float)

        # Architectural scaling by filter type
        lut_type_scale = 1.0 - 0.48 * is_bpf - 0.15 * is_hpf
        dsp_type_scale = 1.0 - 0.45 * is_bpf

        # 3. Small-Coefficient HPF LUT Boost (8-tap anomaly)
        # At 8 taps, small coefficients (+3, -3) map to fabric shift-add LUTs before
        # 16-tap DSP cascade chains absorb the adder tree
        short_hpf_lut_boost = (
            is_hpf
            * dsp_regime
            * np.exp(-(((taps - 8.0) / 4.0) ** 2))
            * (bits * 2.2)
        )

        # 4. Multi-DSP Cascading for Bits > 18 (Xilinx DSP48E1 has 25x18 multiplier)
        dsp_width_mult = np.where(bits > 18.0, (bits / 16.0) ** 1.3, 1.0)

        # 5. Physical Basis Functions (Guaranteed Non-Negative)
        # A. Fabric LUTs used for distributed multipliers (<=8-bit regime)
        lut_fabric_mult = np.maximum(
            0.0,
            taps * (bits / 8.0) * (unroll / 4.0) * lut_mult_regime * lut_type_scale,
        )

        # B. Fabric LUTs used for DSP routing, control logic, and accumulator multiplexing
        lut_dsp_routing = np.maximum(
            0.0,
            (
                (is_lpf * (taps * 0.4 + bits * 2.2) + is_hpf * (bits * 1.8) + is_bpf * (bits * 0.5))
                * (0.5 + 0.5 * (unroll / 4.0))
                * dsp_regime
                + short_hpf_lut_boost
            ),
        )

        # C. Dedicated DSP48E1 slices
        dsp_slices_work = np.maximum(
            0.0,
            np.maximum(0.0, taps - 2.0 * (1.0 - is_bpf))
            * (unroll / 4.0)
            * dsp_regime
            * dsp_type_scale
            * dsp_width_mult,
        )

        # D. Flip-Flop Registers (Shift register delay line + pipeline registers)
        ff_shift_pipe = np.maximum(
            0.0,
            taps * bits * (0.65 + 0.35 * (unroll / 4.0)) * (1.0 - 0.05 * is_bpf),
        )

        # E. Critical Path Delay Work (Combinatorial adder tree & cascade propagation delay)
        delay_cascade_work = np.maximum(
            0.0,
            taps
            * (0.50 + 0.50 * (unroll / 4.0))
            * (0.55 * lut_mult_regime + 1.0 * dsp_regime)
            * (1.0 - 0.42 * is_bpf)
            * (1.0 + 0.015 * np.maximum(0.0, bits - 8.0)),
        )

        # 6. Assemble output DataFrame
        df_out = pd.DataFrame(
            {
                "Filter_Type": ftype,
                "Taps": taps,
                "Bit_Width": bits,
                "Unroll_Factor": unroll,
                "LUT_Fabric_Mult": lut_fabric_mult,
                "LUT_DSP_Routing": lut_dsp_routing,
                "DSP_Slices_Work": dsp_slices_work,
                "FF_Shift_Pipe": ff_shift_pipe,
                "Delay_Cascade_Work": delay_cascade_work,
            },
            index=df_in.index,
        )

        return df_out

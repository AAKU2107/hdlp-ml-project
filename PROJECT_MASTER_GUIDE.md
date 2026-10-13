# Machine Learning for Hardware Design Space Exploration (HDLP)
## Master Project Guide: Architecture, Physical Modeling, & Machine Learning System

**Author:** Aashay Kulkarni & Project Team  
**Subject:** High-Level Synthesis (HLS) Design Space Exploration & Low-Power Optimization  
**Repository:** [AAKU2107/hdlp-ml-project](https://github.com/AAKU2107/hdlp-ml-project)

---

## 1. Executive Summary & Problem Formulation

### 1.1 The Hardware Engineering Bottleneck
In modern VLSI (Very Large Scale Integration) and FPGA design, **High-Level Synthesis (HLS)** tools (such as AMD Xilinx Vivado HLS, Vitis HLS, and Intel OneAPI) translate algorithmic C/C++ code directly into register-transfer level (RTL) hardware circuits (Verilog/VHDL).

Engineers steer this hardware generation by attaching compiler directives called **pragmas** to the source code (e.g., `#pragma HLS pipeline`, `#pragma HLS unroll factor=4`, `#pragma HLS array_partition`).

However, hardware design faces a fundamental bottleneck:
1. **Combinatorial Explosion:** A typical computational kernel (e.g., Matrix Multiplication, Sobel Filter, FIR Filter) contains multiple nested loops, memory arrays, and clock frequencies. With dozens of possible pragma combinations, the design exploration space $\mathcal{S}$ easily exceeds **thousands of candidate configurations**:
   $$|\mathcal{S}| = \prod_{i=1}^{k} |D_i| \gg 10^3 \text{ to } 10^6 \text{ design points}$$
2. **Prohibitive Synthesis Latency:** For every single design configuration, running RTL physical logic synthesis, technology mapping, place-and-route (P&R), and static timing analysis takes between **30 minutes to 3 hours** on a high-performance workstation.
3. **The Impossibility of Brute Force:** Synthesizing 1,000 design configurations sequentially would take **over 50 days of continuous computation**. Exhaustive physical search is computationally intractable.

### 1.2 The Machine Learning Solution
Instead of running Vivado HLS for hours, we construct a **Machine Learning Surrogate Model** that learns the underlying physical mapping from microarchitectural knobs to **Power, Performance, and Area (PPA)**.
* **Training Time:** $< 1$ second on tabular dataset.
* **Inference Speed:** Evaluates arbitrary candidate microarchitectures in **under 1 millisecond** ($\approx 1,000,000\times$ faster than physical synthesis).
* **Optimization Goal:** Given an engineer's operational constraint (e.g., maximum allowable power for an IoT device $\le 1.5\text{ W}$, or area constraint $\le 10,000\text{ LUTs}$), the ML system searches the entire design space instantly and recommends the optimal, Pareto-efficient microarchitecture.

---

## 2. Hardware System Modeling & Physical PPA Mechanics

The physical reality of silicon chips is governed by the **PPA Trade-Off Triangle**:

```
                       [ Performance ]
                      (Minimum Latency)
                            ▲
                           / \
                          /   \
                         /     \
                        /       \
     [ Low Power ] ◄─────────────► [ Low Area ]
    (Battery Life)               (Cost & Silicon Footprint)
```

### 2.1 Microarchitectural Input Parameters (Knobs)
Each candidate hardware implementation point $\mathbf{x}$ is defined by:
1. **Target Kernel / Circuit Function:**
   - `FIR_Filter`: Digital signal processing finite impulse response filter.
   - `Matrix_Multiplier`: Systolic math accelerator essential for AI/ML inference.
   - `Sobel_Filter`: 2D spatial convolution kernel used in computer vision edge detection.
   - `MAC_Unit`: Multiply-accumulate datapath unit.
2. **Loop Unroll Factor ($U \in \{1, 2, 4, 8\}$):**
   - Directs the HLS compiler to duplicate arithmetic hardware units (DSP slices and ALUs) to compute $U$ loop iterations in parallel.
   - *Trade-off:* Multiplies hardware area by $\approx U$, but reduces loop iteration latency by $\approx 1/U$.
3. **Instruction-Level Pipelining ($P \in \{0, 1\}$):**
   - Inserts register flip-flop barriers between combinatorial logic stages, enabling the hardware to accept new inputs every clock cycle without waiting for previous operations to complete.
   - *Trade-off:* Slashes total execution cycles by $60\% - 90\%$, but adds control register flip-flops.
4. **Target Clock Period ($T_{clk} \in [2.5\text{ ns}, 15.0\text{ ns}]$):**
   - The clock constraint fed to the synthesis tool (e.g., 5 ns corresponds to $200\text{ MHz}$; 10 ns corresponds to $100\text{ MHz}$).
   - *Trade-off:* Faster clocks reduce wall-clock execution time but exponentially increase dynamic switching power dissipation and risk timing violations.

### 2.2 Physical Target Outputs (PPA Metrics)
1. **Execution Latency:** Total clock cycles required to execute the complete kernel operation to completion.
2. **Dynamic & Static Power (mW):** Total electrical power consumed by switching capacitive wires and transistor leakage.
3. **Area Consumption (LUTs & Flip-Flops):**
   - **LUTs (Look-Up Tables):** Configurable combinatorial logic cells on the FPGA.
   - **FFs (Flip-Flops):** Sequential memory/state registers used for pipelining and state machines.
4. **Physical Timing Closure & Slack Margin:**
   - Setup slack defines whether signals reach their destination registers before the next clock edge:
     $$\text{Slack} = T_{clk} - (T_{\text{combinational}} + T_{\text{setup}})$$
   - If $\text{Slack} < 0$, the design violates timing (setup violation) and fails physical implementation (`status == FAIL`).
   - **Critical Filtering:** All timing-failing designs are discarded during ETL; only designs with $\text{Slack} \ge 0$ (`status == PASS`) are used for training.

---

## 3. Data Engineering & ETL Pipeline

The dataset is derived from physical synthesis runs collected in the industrial academic benchmark database (`db4hls`).

```
┌─────────────────┐       ┌──────────────────────┐       ┌────────────────────────┐
│   db4hls.sql    │ ───►  │  parse_to_sqlite.py  │ ───►  │   db4hls_extracted.db  │
│ (127 MB MySQL)  │       │ (Custom Tuple Parser)│       │  (151 MB Relational)   │
└─────────────────┘       └──────────────────────┘       └───────────┬────────────┘
                                                                     │
                                                                     ▼
┌────────────────────────┐       ┌────────────────────────────────────────────────┐
│ db4hls_iot_dataset.csv │ ◄───  │            generate_iot_dataset.py             │
│ (31,610 Valid Designs) │       │ (6-Table Relational Join + Pragma Regex Filter)│
└────────────────────────┘       └────────────────────────────────────────────────┘
```

### 3.1 Step 1: SQL to SQLite Extraction (`parse_to_sqlite.py`)
- The raw SQL dump contains MySQL syntax variations and bulk multi-value `INSERT` statements exceeding standard single-pass limits.
- A custom stream parser processes the 127 MB file chunk-by-chunk, sanitizes backticks and data types, and loads the data into local SQLite tables without requiring an active MySQL server daemon.

### 3.2 Step 2: Relational Join & Pragma Feature Extraction (`generate_iot_dataset.py`)
The raw database organizes synthesis data across 6 normalized tables:
- `projects`, `functions`, `directives`, `solutions`, `reports_hls`, `reports_syn`
To assemble a unified tabular feature matrix, the script:
1. Executes an inner join linking each synthesized solution to its post-routing timing and power reports.
2. Parses text-based HLS directives using regular expressions to extract categorical and numerical values:
   - Pipeline pragmas (`pipeline = 1` if `#pragma HLS pipeline` present, else `0`).
   - Unroll pragmas (`unroll = N` extracted from `#pragma HLS unroll factor=N`).
   - Target clock periods and device part numbers.
3. Filters out incomplete synthesis runs and timing failures (`slack < 0`).
4. Outputs the final, production-ready dataset: `db4hls_iot_dataset.csv` (**31,610 verified, physically viable design points**).

---

## 4. Machine Learning Modeling & Benchmarking

### 4.1 Problem Formulation
We formulate the prediction problem as a **multi-target non-linear regression**:
$$f: \mathcal{X} \to \mathcal{Y}$$
$$\mathbf{x} = [P, U, T_{clk}, \text{Kernel\_Enc}] \in \mathbb{R}^d \quad \longmapsto \quad \mathbf{y} = [\text{Latency}, \text{Power}, \text{LUTs}, \text{FFs}] \in \mathbb{R}^4$$

### 4.2 Algorithm Comparison: Why Random Forest?
We evaluated multiple predictive paradigms on the exact same train/test partition (80% train = 25,288 designs, 20% test = 6,322 unseen designs):

| Model Paradigm | Strengths | Failure Mode on Hardware Data |
| :--- | :--- | :--- |
| **Linear / Ridge Regression** | Fast, simple, fully explainable. | **Catastrophic Failure.** Hardware pragmas are step functions ($P \in \{0, 1\}$) and hyperbolic relationships ($\text{Latency} \propto 1/U$). Linear models cannot fit step discontinuities. |
| **Single Decision Tree (CART)** | Captures non-linear thresholds and step splits. | **High Variance / Overfitting.** A single tree is excessively sensitive to training noise, leading to poor generalization on unseen circuits. |
| **Deep Neural Networks (MLP)** | Arbitrary function approximation. | **Excessive Overhead.** On tabular data of this scale, neural networks require complex tuning, normalize poorly on discrete pragma flags, and take minutes to train. |
| **Random Forest Regressor** | **Ensemble Bagging.** Averages 100 decorrelated decision trees, eliminating variance while capturing discrete hardware step functions. | **Selected Best Model.** Trains in $< 0.6$ seconds, handles multi-target outputs natively, and achieves highest test accuracy. |

### 4.3 Quantitative Test Results (On 6,322 Unseen Hardware Designs)
Trained using `RandomForestRegressor(n_estimators=100, random_state=42)`:

```
┌─────────────────────────────────────┬──────────────┬───────────────────────────────┐
│ Target Metric                       │ Test R² Score│ Mean Absolute Error (MAE)     │
├─────────────────────────────────────┼──────────────┼───────────────────────────────┤
│ Execution Latency (Cycles)          │   97.08%     │ 58,639 cycles                 │
│ Power Dissipation (mW)              │   78.50%     │ 0.97 mW (< 1 mW error!)       │
│ FPGA LUT Area (Count)               │   79.21%     │ 6,338 LUTs                    │
│ Flip-Flops (Registers)              │   68.67%     │ 2,352 FFs                     │
├─────────────────────────────────────┼──────────────┼───────────────────────────────┤
│ OVERALL MULTI-TARGET R²             │   80.87%     │ (Weighted Average Across PPA) │
└─────────────────────────────────────┴──────────────┴───────────────────────────────┘
```

---

## 5. Design Space Exploration (DSE) & Pareto Optimization

Once the surrogate model is trained, it replaces Vivado during the initial exploration phase:

```
User Constraints:
[Max Power <= 10 mW]
[Max Area <= 8,000 LUTs]
           │
           ▼
[Surrogate Model Evaluates All Combinations in < 1 ms]
           │
           ▼
[Filters Violations -> Computes Pareto Frontier]
           │
           ▼
Optimal Recommended Microarchitecture:
- Pipeline: ENABLED
- Unroll Factor: 4
- Clock Period: 10 ns
           │
           ▼
[Generates Vivado HLS .tcl Directive Script Automatically]
```

### 5.1 What is the Pareto Frontier?
A design configuration $A$ **dominates** configuration $B$ if $A$ is faster than $B$ while consuming less or equal power and area.  
The **Pareto Frontier** is the set of non-dominated designs: no design exists that can achieve higher performance without sacrificing either power or silicon area.

### 5.2 Automated Vivado Script Generation
The recommender system exports ready-to-run TCL script snippets:
```tcl
# Automatically Generated by HDLP ML Recommender
set_directive_pipeline -II 1 "fir_filter/loop_filter"
set_directive_unroll -factor 4 "fir_filter/loop_filter"
create_clock -period 10.00 -name default
csynth_design
```

---

## 6. Key Project Deliverables

| Deliverable | File Path | Purpose |
| :--- | :--- | :--- |
| **Clean IoT Dataset** | [`db4hls_iot_dataset.csv`](file:///c:/Users/AASHAY%20KULAKRNI/Desktop/ml%20project%20hdlp/db4hls_iot_dataset.csv) | 31,610 timing-passing physical design records. |
| **ETL Scripts** | [`parse_to_sqlite.py`](file:///c:/Users/AASHAY%20KULAKRNI/Desktop/ml%20project%20hdlp/parse_to_sqlite.py), [`generate_iot_dataset.py`](file:///c:/Users/AASHAY%20KULAKRNI/Desktop/ml%20project%20hdlp/generate_iot_dataset.py) | Full data pipeline from raw MySQL to structured CSV. |
| **Model Training & Benchmarking** | [`train_benchmark.py`](file:///c:/Users/AASHAY%20KULAKRNI/Desktop/ml%20project%20hdlp/train_benchmark.py) | Multi-algorithm benchmark & model training script. |
| **Serialized Model Bundle** | `trained_hls_model.pkl`, `hls_model_bundle.pkl` | Ready-to-deploy trained Random Forest weights. |
| **Inference & Recommender Engine** | [`predict.py`](file:///c:/Users/AASHAY%20KULAKRNI/Desktop/ml%20project%20hdlp/predict.py), [`recommend_cli.py`](file:///c:/Users/AASHAY%20KULAKRNI/Desktop/ml%20project%20hdlp/recommend_cli.py) | CLI and API for instant PPA estimation and design picking. |
| **Visualization & EDA Notebook** | [`hdlp_iot_analysis_and_benchmarks.ipynb`](file:///c:/Users/AASHAY%20KULAKRNI/Desktop/ml%20project%20hdlp/hdlp_iot_analysis_and_benchmarks.ipynb) | Jupyter notebook containing 11 pre-rendered analytical charts. |
| **Concise 2-Page Progress Report** | [`HDLP_Progress_Report_Concise.docx`](file:///c:/Users/AASHAY%20KULAKRNI/Desktop/ml%20project%20hdlp/HDLP_Progress_Report_Concise.docx) | Official Word document prepared for submission to faculty. |

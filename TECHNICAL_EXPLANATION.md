# Hardware Design & Low Power (HDLP) PPA Optimization: Technical Architecture & System Report

**Author:** Aashay Kulkarni  
**Domain:** Machine Learning for Electronic Design Automation (EDA) / High-Level Synthesis (HLS)  
**Task:** Multi-Objective Design Space Exploration (DSE) & Pareto-Optimal Microarchitecture Recommendation

---

## 1. Executive Summary & Problem Formulation

In modern VLSI and FPGA circuit engineering, High-Level Synthesis (HLS) tools (e.g., AMD Vivado HLS, Intel OneAPI) translate algorithmic C/C++ code into register-transfer level (RTL) hardware. Designers guide this synthesis process using microarchitectural directives (pragmas) such as loop unrolling, pipelining, and bit-width selection.

### The Problem: Combinatorial Explosion & Synthesis Bottlenecks
* The combinatorial configuration space of architectural directives is **NP-hard** ($|\mathcal{S}| = \prod_{i} |K_i|$).
* Traditional RTL physical synthesis, place-and-route, and timing analysis take **tens of minutes to hours per candidate design point**. Running full synthesis across thousands of configurations is computationally intractable.
* **Our Solution:** A Machine Learning-driven surrogate model that learns the physical mapping from microarchitectural knobs to **Power, Performance, and Area (PPA)**. The model evaluates arbitrary candidate configurations in milliseconds and finds the optimal design satisfying user-defined physical constraints ($\le P_{\text{budget}}$).

---

## 2. Hardware System Modeling & Synthetic Dataset

The system simulates synthesis results for $N = 1,000$ hardware configurations across four compute-intensive benchmarks commonly evaluated in HLS literature (PolyBench / MachSuite):
1. **`FIR_Filter`**: Finite Impulse Response digital signal processing filter.
2. **`Matrix_Multiplier`**: Systolic compute engine for deep learning and linear algebra.
3. **`Sobel_Filter`**: 2D spatial convolution kernel for computer vision edge detection.
4. **`MAC_Unit`**: Multiply-Accumulate block fundamental to DSP accelerators.

### 2.1 Microarchitectural Input Space ($X$)
Each configuration point $\mathbf{x} \in \mathcal{X}$ is parameterized by:
* **`data_width`** ($W \in \{8, 16, 32\}$): Fixed-point arithmetic operand bit-width.
* **`pipeline`** ($P \in \{0, 1\}$): Instruction-level pipelining pragma (`#pragma HLS pipeline`).
* **`unroll`** ($U \in \{1, 2, 4, 8\}$): Loop unrolling factor controlling parallel datapaths (`#pragma HLS unroll`).
* **`clock`** ($T_{clk} \in \{5.0, 10.0, 15.0\}\text{ ns}$): Target clock constraint (200 MHz, 100 MHz, 66.7 MHz).

### 2.2 Physical PPA Modeling Equations
The dataset models realistic VLSI and FPGA synthesis behaviors:

1. **Area / Look-Up Table (LUT) Count:**
   $$\text{LUT Count} = 1000 \times \left(\frac{W}{16}\right) \times U \times \epsilon_{\text{area}}, \quad \epsilon_{\text{area}} \sim \mathcal{U}(0.9, 1.1)$$
   *Area scales linearly with operand precision and duplicate processing elements.*

2. **Latency (Execution Cycles):**
   $$\text{Latency} = \max\left(1, \left\lfloor \frac{500}{U} \times (0.4 \cdot P + 1.0 \cdot (1 - P)) \times \epsilon_{\text{lat}} \right\rfloor\right), \quad \epsilon_{\text{lat}} \sim \mathcal{U}(0.9, 1.1)$$
   *Loop unrolling divides loop iteration latency by $U$; pipelining overlaps loop stages, reducing initiation interval by $60\%$.*

3. **Total Power Dissipation (Watts):**
   $$\text{Power} = \frac{\text{LUT Count}}{50,000} + \left(\frac{100}{T_{clk}} \times 0.05\right)$$
   *Captures dynamic switching power (proportional to frequency $f = 1/T_{clk}$ and active resource count) plus baseline static dissipation.*

4. **Physical Timing Closure & Slack Margin:**
   $$\text{Slack} = T_{clk} - \left(\frac{\text{LUT Count}}{15,000}\right) - 2.0\text{ ns}$$
   *Designs with $\text{Slack} < 0$ violate setup timing ($T_{clk} < T_{\text{comb}} + T_{\text{setup}}$) and are marked `FAIL`. Only timing-clean designs (`status == 'PASS'`) are considered physically realizable.*

---

## 3. Algorithm Justification: Why Random Forest?

The core learning task is **multi-output non-linear regression**:
$$f: \mathbb{R}^4 \to \mathbb{R}^2 \quad \text{mapping} \quad [W, P, U, T_{clk}] \mapsto [\text{Power}, \text{Latency}]$$

We evaluated multiple machine learning paradigms. The selection of **Random Forest Regressor** is justified mathematically and structurally below:

### 3.1 Random Forest vs. Linear & Polynomial Regression
* **Discontinuous & Step-Function Knobs:** Pipelining is a binary step function ($P \in \{0, 1\}$); unrolling doubles in discrete powers of two ($U \in \{1, 2, 4, 8\}$).
* **Non-Linear Inversion:** Latency exhibits hyperbolic decay ($\propto 1/U$), while Area exhibits linear expansion ($\propto U$). Linear models fail catastrophically because they cannot represent hyperbolic responses without manual feature transformations that introduce high multicollinearity.

### 3.2 Random Forest vs. A Single Decision Tree (CART)
* A single decision tree has **high variance** and is notoriously vulnerable to data perturbations (small shifts in training data yield radically different tree splits).
* **Bagging / Variance Reduction:** Random Forest trains an ensemble of $B = 100$ decorrelated trees via bootstrap aggregation and random subspace feature selection ($m = \sqrt{p}$ or $p/3$).
* The variance of the ensemble estimator is given by:
  $$\text{Var}(\bar{f}) = \rho \sigma^2 + \frac{1 - \rho}{B} \sigma^2$$
  Because each tree uses a random subset of features, the pairwise tree correlation $\rho$ is minimized, driving variance down while preserving zero bias.

### 3.3 Random Forest vs. Deep Neural Networks (Multilayer Perceptrons)
* **Dataset Scale & Inductive Bias:** On tabular datasets of moderate size ($N \approx 1,000$), deep neural networks lack the spatial or temporal inductive biases of CNNs/RNNs and are prone to severe overfitting or getting trapped in local minima unless heavily regularized.
* **Hyperparameter Sensitivity:** Neural networks require exhaustive tuning of learning rates, optimizers, batch sizes, activations, and weight decay. Random Forest is robust out-of-the-box with near-zero tuning overhead.
* **Execution Latency:** Random Forest trains in $< 0.5\text{ seconds}$ on standard CPUs, making it suitable for fast iterative retraining in EDA pipelines.

### 3.4 Multi-Output Joint Estimation
Scikit-learn’s `RandomForestRegressor` naturally optimizes multi-output splits simultaneously by minimizing the trace of the multivariate mean squared error matrix at each split:
$$\mathcal{L}(Q) = \frac{1}{|Q|} \sum_{i \in Q} \|\mathbf{y}_i - \bar{\mathbf{y}}_Q\|_2^2$$
This captures joint interactions between Power and Latency without training disjoint single-task models.

---

## 4. System Architecture & Execution Pipeline

```
 ┌─────────────────────────────────────────────────────────────┐
 │                  Hardware Dataset Simulation                 │
 │       1,000 Points: [Kernel, Width, Pipe, Unroll, Clock]   │
 └──────────────────────────────┬──────────────────────────────┘
                                │
                                ▼
 ┌─────────────────────────────────────────────────────────────┐
 │             Timing Slack Filtering (Slack >= 0)             │
 │          Prunes physically invalid 'FAIL' designs           │
 └──────────────────────────────┬──────────────────────────────┘
                                │
                                ▼
 ┌─────────────────────────────────────────────────────────────┐
 │           Random Forest Multi-Output Model Training         │
 │          X: [W, P, U, Clock]  ──►  y: [Power, Latency]      │
 │          Test R² = 99.55%  |  Power MAE = 0.0049 W         │
 └──────────────────────────────┬──────────────────────────────┘
                                │
                                ▼
 ┌─────────────────────────────────────────────────────────────┐
 │                USER PARAMETER INPUT SECTION                 │
 │     e.g., Max Power <= 1.5 W, Kernel = Matrix_Multiplier    │
 └──────────────────────────────┬──────────────────────────────┘
                                │
                                ▼
 ┌─────────────────────────────────────────────────────────────┐
 │                 ML Surrogate Inference Engine                │
 │       Evaluates candidate microarchitectures via model      │
 │       Predicts [Pwr, Lat] for all combinations in <10ms     │
 └──────────────────────────────┬──────────────────────────────┘
                                │
                                ▼
 ┌─────────────────────────────────────────────────────────────┐
 │               Constrained Optimization & Output             │
 │   arg min Latency(x)  s.t.  Power(x) <= USER_MAX_POWER      │
 │   Returns Optimal Architecture & Generates Pareto Plots     │
 └─────────────────────────────────────────────────────────────┘
```

---

## 5. Constraint-Based Optimization Formulation

When an engineer inputs their target parameters, the optimization problem is solved:
$$\mathbf{x}^* = \arg\min_{\mathbf{x} \in \mathcal{C}} \hat{f}_{\text{latency}}(\mathbf{x})$$
$$\text{subject to:} \quad \hat{f}_{\text{power}}(\mathbf{x}) \le P_{\text{user\_budget}}$$
$$\text{and} \quad \text{Slack}(\mathbf{x}) \ge 0$$

Where $\mathcal{C}$ is the candidate set satisfying any fixed user inputs (e.g., fixed `kernel = Matrix_Multiplier`, `data_width = 16`, `clock = 10.0 ns`).

### Sample Optimization Output:
* **User Constraints:** Power $\le 1.5\text{ W}$, Kernel = `Matrix_Multiplier`, Width = `16-bit`, Clock = `10.0 ns`
* **Optimal Design Identified by ML:**
  * Pipelining: **Enabled (`1`)**
  * Unroll Factor: **`8`**
  * Clock: **`10.0 ns`**
  * Predicted Power: **$0.660\text{ W}$** (Complies with $\le 1.5\text{ W}$ budget)
  * Predicted Latency: **$24\text{ cycles}$** (Global minimum latency feasible)

---

## 6. Empirical Validation Results

| Metric | Overall | Power ($W$) | Latency (Cycles) |
| :--- | :--- | :--- | :--- |
| **Coefficient of Determination ($R^2$)** | **`99.55%`** | **`99.93%`** | **`99.16%`** |
| **Mean Absolute Error (MAE)** | — | **`0.0049 W`** ($4.9\text{ mW}$) | **`7.77 cycles`** |
| **Root Mean Squared Error (RMSE)** | — | **`0.0079 W`** | **`12.21 cycles`** |
| **Inference Time per Candidate** | — | **$< 0.05\text{ ms}$** | **$< 0.05\text{ ms}$** |

### Conclusion
The Random Forest surrogate model replaces slow physical synthesis loops with sub-millisecond multi-objective inference, accurately exploring the PPA Pareto frontier and identifying optimal microarchitectures under user power constraints.

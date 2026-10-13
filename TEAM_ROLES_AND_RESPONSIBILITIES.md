# Team Roles & Responsibilities Guide
## Machine Learning for Hardware Design Space Exploration (HDLP)

**Authors:** Aashay Kulkarni & Project Teammate  
**Project:** ML-Driven HLS Microarchitecture Design Space Exploration (DSE) & Low-Power Optimization  
**Repository:** [AAKU2107/hdlp-ml-project](https://github.com/AAKU2107/hdlp-ml-project)

---

## 1. High-Level Role Division Overview

To demonstrate genuine teamwork and ensure both team members can answer questions during evaluation, the project is structured into **two distinct tracks**:

```
                       ┌────────────────────────────────────────┐
                       │  ML for Hardware Design & Low Power   │
                       └───────────────────┬────────────────────┘
                                           │
                  ┌────────────────────────┴────────────────────────┐
                  ▼                                                 ▼
      【 Track 1: Teammate 】                            【 Track 2: Aashay Kulkarni 】
   Hardware & Data Pipeline Lead                       ML Modeling & Optimization Lead
  • High-Level Synthesis (HLS) Domain                 • ML Model Architecture & Benchmarking
  • Database ETL (SQL -> SQLite -> CSV)               • Multi-Output Training & Validation
  • Hardware Directives (Pragmas & Slack)             • Evaluation Metrics (R², MAE Analysis)
  • Synthesis TCL Directive Generation                • Pareto Design Space Exploration (DSE)
```

---

## 2. Track 1: Teammate (Hardware & Data Pipeline Lead)

### 2.1 Scope of Ownership
Your teammate is responsible for explaining the **hardware engineering context**, **the data extraction pipeline**, and **physical circuit feasibility**.

### 2.2 Key Concepts Your Teammate Must Master
1. **High-Level Synthesis (HLS):**
   - High-Level Synthesis compiles algorithmic C/C++ code into FPGA/ASIC hardware (Verilog/VHDL) using electronic design automation (EDA) tools like AMD Xilinx Vivado HLS.
2. **The 3 Core Hardware Pragmas:**
   - **Loop Pipelining (`#pragma HLS pipeline`):** Overlaps loop execution stages like an assembly line. Lowers execution latency by up to 90%.
   - **Loop Unrolling (`#pragma HLS unroll factor=N`):** Duplicates physical compute hardware (DSPs, adders, multipliers) to perform $N$ calculations in parallel. Increases area by $\approx N\times$ but finishes in $1/N$ clock cycles.
   - **Clock Period Constraint ($T_{clk}$):** Dictates target operating frequency (e.g., $10\text{ ns} = 100\text{ MHz}$; $5\text{ ns} = 200\text{ MHz}$).
3. **Physical Timing Closure & Slack Margin:**
   - $\text{Slack} = T_{clk} - (T_{\text{comb}} + T_{\text{setup}})$.
   - If $\text{Slack} < 0$, electrical signals do not reach registers in time before the clock tick (timing violation). Such designs fail real-world deployment.

### 2.3 Files Owned by Your Teammate
* [`parse_to_sqlite.py`](file:///c:/Users/AASHAY%20KULAKRNI/Desktop/ml%20project%20hdlp/parse_to_sqlite.py): Converts the raw 127 MB MySQL dump (`db4hls.sql`) into a lightweight local SQLite relational database (`db4hls_extracted.db`).
* [`generate_iot_dataset.py`](file:///c:/Users/AASHAY%20KULAKRNI/Desktop/ml%20project%20hdlp/generate_iot_dataset.py): Performs relational 6-table joins, uses regular expressions to extract pragma parameters, filters out timing-failing runs, and creates `db4hls_iot_dataset.csv` (31,610 valid physical designs).
* [`recommend_cli.py`](file:///c:/Users/AASHAY%20KULAKRNI/Desktop/ml%20project%20hdlp/recommend_cli.py) (TCL Generation component): Generates automated Vivado HLS `.tcl` synthesis scripts for the chosen optimal design.

### 2.4 Questions Your Teacher Will Ask Your Teammate & Model Answers

> **Q1: "Where did this dataset come from and why did you have to write an ETL pipeline?"**  
> **Teammate Answer:**  
> *"The raw data comes from the academic HLS database (`db4hls`), which contains physical synthesis runs of benchmark algorithms like FIR filters and matrix multipliers across thousands of pragma settings. However, it was stored as a massive 127 MB MySQL relational dump across 6 separate tables. I built a custom parser to convert it to SQLite, executed relational joins to pair configurations with post-routing reports, extracted pragma values using regex, and produced our clean 31,610-row dataset."*

> **Q2: "Why did you discard some designs during data cleaning?"**  
> **Teammate Answer:**  
> *"In physical FPGA synthesis, aggressive overclocking or excessive logic depth can cause negative setup slack ($\text{Slack} < 0$). These designs fail timing closure and cannot function on physical silicon. If we trained our ML model on broken hardware, it would give designers misleading predictions. We strictly filtered the dataset so the model only learns physically realizable implementations."*

> **Q3: "How does loop unrolling affect chip area and latency?"**  
> **Teammate Answer:**  
> *"Unrolling by a factor of $U$ duplicates the physical arithmetic datapaths. For example, unrolling by 8 instantiates 8 parallel multipliers, reducing the total loop iterations by a factor of 8 (drastically reducing latency), but scaling the Look-Up Table (LUT) area consumption by roughly 8 times."*

---

## 3. Track 2: Aashay Kulkarni (ML Modeling & Optimization Lead)

### 3.1 Scope of Ownership
You are responsible for explaining the **machine learning formulation**, **model selection & mathematical justification**, **evaluation metrics**, and **surrogate optimization**.

### 3.2 Key Concepts You (Aashay) Must Master
1. **Multi-Target Non-Linear Regression:**
   - The ML task is predicting multiple continuous physical targets simultaneously: $\mathbf{x} \mapsto [\text{Latency}, \text{Power}, \text{LUT Area}, \text{Flip-Flops}]$.
2. **Why Random Forest is Mathematically Superior:**
   - **Step-Function Knobs:** Hardware pragmas are discrete step functions (pipelining is 0 or 1; unroll factors are 1, 2, 4, 8). Linear regression assumes straight-line behavior and fails catastrophically.
   - **Ensemble Bagging:** A single decision tree has high variance and easily overfits. Random Forest trains 100 decorrelated trees with bootstrap sampling and feature sub-sampling, reducing variance ($\text{Var}(\bar{f}) = \rho \sigma^2 + \frac{1-\rho}{B}\sigma^2$) while keeping bias low.
   - **Tabular Data Efficiency:** Deep Neural Networks require excessive hyperparameter tuning and easily overfit on tabular datasets of 30,000 rows. Random Forest trains in 0.55 seconds and generalizes reliably.
3. **Quantitative Metrics to Quote Confidently:**
   - **Latency $R^2$:** **97.08%** (MAE: 58,639 cycles)
   - **Power $R^2$:** **78.50%** (MAE: 0.97 mW — within 1 milliwatt of ground truth!)
   - **LUT Area $R^2$:** **79.21%** (MAE: 6,338 LUTs)
   - **Overall Multi-Target $R^2$:** **80.87%** on 6,322 unseen test designs.

### 3.3 Files Owned by You (Aashay)
* [`train_benchmark.py`](file:///c:/Users/AASHAY%20KULAKRNI/Desktop/ml%20project%20hdlp/train_benchmark.py): Model training script comparing Linear Regression, Decision Trees, and Random Forest; evaluates train/test splits.
* `trained_hls_model.pkl` / `hls_model_bundle.pkl`: Serialized model weights and preprocessor bundle.
* [`predict.py`](file:///c:/Users/AASHAY%20KULAKRNI/Desktop/ml%20project%20hdlp/predict.py): Standalone inference script that accepts hardware configurations and outputs instant PPA predictions.
* [`hdlp_iot_analysis_and_benchmarks.ipynb`](file:///c:/Users/AASHAY%20KULAKRNI/Desktop/ml%20project%20hdlp/hdlp_iot_analysis_and_benchmarks.ipynb): End-to-end Jupyter notebook with 11 pre-rendered analytical charts.

### 3.4 Questions Your Teacher Will Ask You & Model Answers

> **Q1: "Why not use a Deep Neural Network / Multi-Layer Perceptron (MLP)?"**  
> **Aashay Answer:**  
> *"On tabular engineering datasets with discrete categorical and ordinal inputs, decision-tree ensembles consistently outperform deep learning (as established in empirical ML benchmarks like Grinsztajn et al.). Deep networks are prone to getting trapped in local minima, require extensive normalization, and take minutes to train. Random Forest trained in 0.55 seconds, achieved 97% accuracy on latency, and offers reproducible, stable predictions with zero tuning overhead."*

> **Q2: "What is an R² score and why is your latency R² so much higher than flip-flops?"**  
> **Aashay Answer:**  
> *"$R^2$ (coefficient of determination) measures the proportion of variance in the physical metric explained by our model. A score of 97.08% on latency means our model captures almost all execution timing variations because loop iterations and pipeline stages follow rigid mathematical schedules ($Latency \approx N / (U \times Pipeline)$). Flip-Flops (68.67% $R^2$) have slightly lower predictability because commercial synthesis tools perform proprietary logic optimizations, retiming, and register-sharing that introduce non-linear noise."*

> **Q3: "How does your model help an IoT hardware designer in practice?"**  
> **Aashay Answer:**  
> *"If an IoT designer has a strict power budget—for example, a coin-cell battery allowing at most 5 mW—they input 'Max Power = 5 mW'. Instead of spending 50 days synthesizing 1,000 combinations in Vivado, our ML surrogate model evaluates all 1,000 configurations in under 1 second, filters out designs that exceed 5 mW, and picks the fastest Pareto-optimal microarchitecture."*

---

## 4. How Both of You Should Present Together (Presentation Flow)

When presenting to your faculty advisor or evaluator, use this 3-part tag-team flow:

```
[ Stage 1: Problem & Data ] ──► [ Stage 2: Machine Learning ] ──► [ Stage 3: Demo & Results ]
     (Led by Teammate)                   (Led by Aashay)                   (Both Together)
```

1. **Stage 1 (Teammate - 2 minutes):**
   - Introduce the bottleneck: *"Vivado synthesis takes hours per run; exploring 1,000 designs is impossible."*
   - Introduce the dataset and ETL pipeline: *"I extracted 31,610 valid physical synthesis runs from the relational database, extracted loop unrolling and pipelining pragmas, and filtered out timing failures."*
2. **Stage 2 (Aashay - 2 minutes):**
   - Introduce the ML surrogate formulation: *"We benchmarked Linear Regression vs. Decision Trees vs. Random Forest. Random Forest won with an 80.87% multi-target R² and 97.08% latency accuracy."*
   - Show the metrics table and explain why Random Forest handles discrete step functions better than linear models.
3. **Stage 3 (Both - 2 minutes):**
   - Open [`predict.py`](file:///c:/Users/AASHAY%20KULAKRNI/Desktop/ml%20project%20hdlp/predict.py) or [`hdlp_iot_analysis_and_benchmarks.ipynb`](file:///c:/Users/AASHAY%20KULAKRNI/Desktop/ml%20project%20hdlp/hdlp_iot_analysis_and_benchmarks.ipynb).
   - Enter a test design configuration and show that predictions are returned in **0.001 seconds**.
   - Show the generated `.docx` report ([`HDLP_Progress_Report_Concise.docx`](file:///c:/Users/AASHAY%20KULAKRNI/Desktop/ml%20project%20hdlp/HDLP_Progress_Report_Concise.docx)) and mention that all code is version-controlled on GitHub.

---

## 5. Upcoming Sprint Action Items (Who Does What Next)

| Task | Owner | Target Outcome |
| :--- | :--- | :--- |
| **Cross-Kernel Generalization (LOKO)** | **Aashay** | Run Leave-One-Kernel-Out validation to evaluate accuracy on completely unseen circuits. |
| **Pareto-Frontier Visualization** | **Aashay** | Plot 2D trade-off curves (Power vs. Latency) showing non-dominated designs. |
| **Automated Vivado TCL Export** | **Teammate** | Expand [`recommend_cli.py`](file:///c:/Users/AASHAY%20KULAKRNI/Desktop/ml%20project%20hdlp/recommend_cli.py) to save `.tcl` files ready to load into Vivado HLS. |
| **FPGA Part Expansion** | **Teammate** | Group datasets by target FPGA families (Xilinx Zynq-7000 vs. Artix-7 vs. UltraScale+). |
| **10-Slide Final Deck** | **Both** | Create slides covering Problem, Architecture, Data, ML Results, and Demo. |

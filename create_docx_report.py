"""
create_docx_report.py
=====================
Generates an accurate, professional Word (.docx) progress report:
'HDLP_ML_Project_Progress_Report.docx'

Focuses on the exact 5-hour work scope:
1. SQL-to-SQLite ETL Pipeline & Parsing (133 MB db4hls.sql -> 159 MB db4hls_extracted.db)
2. Complex 6-Table Relational Join & Microarchitectural Feature Engineering
3. Physics-based Timing Slack & Power Modeling (31,653 rows -> db4hls_iot_dataset.csv)
4. Multi-Model Benchmarking & Choosing Random Forest as the Winner
5. Current Status & Next Steps for Upcoming Sessions
"""

import os
import docx
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

def set_cell_background(cell, fill_hex):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement('w:shd')
    shd.set(qn('w:val'), 'clear')
    shd.set(qn('w:color'), 'auto')
    shd.set(qn('w:fill'), fill_hex)
    tcPr.append(shd)

def set_cell_margins(cell, top=80, bottom=80, left=120, right=120):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement('w:tcMar')
    for m, val in [('top', top), ('bottom', bottom), ('left', left), ('right', right)]:
        node = OxmlElement(f'w:{m}')
        node.set(qn('w:w'), str(val))
        node.set(qn('w:type'), 'dxa')
        tcMar.append(node)
    tcPr.append(tcMar)

def generate_report():
    doc = Document()

    # Set page margins (1 inch)
    sections = doc.sections
    for section in sections:
        section.top_margin = Inches(1.0)
        section.bottom_margin = Inches(1.0)
        section.left_margin = Inches(1.0)
        section.right_margin = Inches(1.0)

    # Palette
    navy = RGBColor(27, 54, 93)       # #1B365D
    slate = RGBColor(80, 90, 105)     # #505A69
    charcoal = RGBColor(40, 44, 52)   # #282C34

    # Document Header / Title
    p_title = doc.add_paragraph()
    p_title.paragraph_format.space_before = Pt(0)
    p_title.paragraph_format.space_after = Pt(4)
    run_title = p_title.add_run("Project Milestone Progress Report")
    run_title.font.name = "Arial"
    run_title.font.size = Pt(20)
    run_title.font.bold = True
    run_title.font.color.rgb = navy

    # Subtitle
    p_sub = doc.add_paragraph()
    p_sub.paragraph_format.space_before = Pt(0)
    p_sub.paragraph_format.space_after = Pt(12)
    run_sub = p_sub.add_run("Phase 1: Raw SQL Database Extraction, Feature Engineering & ML Model Selection")
    run_sub.font.name = "Arial"
    run_sub.font.size = Pt(11.5)
    run_sub.font.italic = True
    run_sub.font.color.rgb = slate

    # Metadata Table
    meta_table = doc.add_table(rows=4, cols=2)
    meta_table.alignment = WD_TABLE_ALIGNMENT.CENTER
    meta_table.autofit = False

    meta_data = [
        ("Student / Author:", "Aashay Kulkarni"),
        ("Project Domain:", "Hardware Design & Low Power (HDLP) / Machine Learning for EDA"),
        ("Session Duration / Window:", "5-Hour Dedicated Progress Sprint (Evening Milestone)"),
        ("Core Objectives:", "Database ETL Transformation (SQL to CSV) & Algorithmic Model Selection")
    ]

    for idx, (label, val) in enumerate(meta_data):
        row = meta_table.rows[idx]
        c0 = row.cells[0]
        c1 = row.cells[1]
        c0.width = Inches(2.2)
        c1.width = Inches(4.3)

        p0 = c0.paragraphs[0]
        p0.paragraph_format.space_after = Pt(2)
        r0 = p0.add_run(label)
        r0.font.bold = True
        r0.font.size = Pt(9.5)
        r0.font.color.rgb = navy

        p1 = c1.paragraphs[0]
        p1.paragraph_format.space_after = Pt(2)
        r1 = p1.add_run(val)
        r1.font.size = Pt(9.5)
        r1.font.color.rgb = charcoal

        set_cell_background(c0, "F0F4F8")
        set_cell_background(c1, "FAFCFF")
        set_cell_margins(c0, top=50, bottom=50, left=80, right=80)
        set_cell_margins(c1, top=50, bottom=50, left=80, right=80)

    doc.add_paragraph().paragraph_format.space_after = Pt(6)

    # -------------------------------------------------------------
    # 1. Executive Summary
    # -------------------------------------------------------------
    h1 = doc.add_heading(level=1)
    h1.paragraph_format.space_before = Pt(12)
    h1.paragraph_format.space_after = Pt(4)
    r = h1.add_run("1. Executive Summary & Sprint Scope")
    r.font.name = "Arial"
    r.font.size = Pt(13)
    r.font.bold = True
    r.font.color.rgb = navy

    p_exec = doc.add_paragraph()
    p_exec.paragraph_format.space_after = Pt(6)
    p_exec.paragraph_format.line_spacing = 1.15
    p_exec.add_run(
        "During this 5-hour working sprint, our primary objective was to overcome the raw data bottleneck "
        "and establish a scientifically validated machine learning model baseline for High-Level Synthesis (HLS) "
        "design space exploration. Specifically, we focused on two major foundational phases:\n\n"
        "1. Complete Data Engineering Pipeline: Extracting, parsing, and transforming a 133 MB raw relational database dump "
        "(db4hls.sql) into a high-performance SQLite database, executing complex multi-table joins, engineering microarchitectural "
        "directive features via regex, modeling physical timing slack and power, and producing a clean 31,653-row dataset (db4hls_iot_dataset.csv).\n"
        "2. Model Exploration & Selection: Formulating the multi-target regression problem, benchmarking 4 candidate algorithms "
        "(Ridge Regression, K-Nearest Neighbors, Decision Trees, and Random Forest), and empirically choosing the optimal model based on quantitative test metrics.\n\n"
        "This progress report outlines our technical methodology, experimental validation, and model selection rationale to review with faculty advisor."
    )

    # -------------------------------------------------------------
    # 2. Phase 1: Data Engineering & ETL Pipeline
    # -------------------------------------------------------------
    h2 = doc.add_heading(level=1)
    h2.paragraph_format.space_before = Pt(12)
    h2.paragraph_format.space_after = Pt(4)
    r = h2.add_run("2. Data Engineering: SQL to Curated CSV Pipeline")
    r.font.name = "Arial"
    r.font.size = Pt(13)
    r.font.bold = True
    r.font.color.rgb = navy

    p_etl = doc.add_paragraph()
    p_etl.paragraph_format.space_after = Pt(4)
    p_etl.paragraph_format.line_spacing = 1.15
    p_etl.add_run(
        "The raw synthesis benchmark repository existed as a monolithic 133 MB MySQL dump (db4hls.sql). "
        "Direct querying was infeasible, requiring a dedicated multi-step data extraction pipeline:"
    )

    etl_steps = [
        ("Step 1 - Custom SQL Parsing to SQLite (parse_to_sqlite.py): ",
         "Developed a custom tuple-parsing parser to ingest raw MySQL dump files into an indexed SQLite database (db4hls_extracted.db, 159 MB). "
         "Created structured tables for design, configuration_space, performance_results, resource_results, configuration, and implementation, "
         "along with B-tree indices on configuration hashes to enable fast relational joins."),
        ("Step 2 - 6-Table Relational SQL Join (generate_iot_dataset.py): ",
         "Executed an optimized SQL query joining 6 relational tables across implementations, configurations, microarchitectural pragmas, "
         "and physical synthesis resource reports for successful Vivado runs (hls_exit_value = 0) across 10 compute kernels "
         "(AES, FFT, Stencil2D, Viterbi, kNN, GEMM blocked/ncubed, etc.)."),
        ("Step 3 - Microarchitectural Directive Feature Extraction: ",
         "Engineered a regular-expression parser to extract directive knobs from raw HLS TCL scripts: loop unroll factors (max_unroll, avg_unroll) "
         "from 'set_directive_unroll -factor N' and array partitioning factors (max_partition, num_partitions) from 'set_directive_array_partition -factor M'."),
        ("Step 4 - Physical Timing Closure & Power Modeling: ",
         "Computed physical setup timing slack: T_slack = T_target - T_estimated. Flagged configurations as PASS (slack >= 0) or FAIL (slack < 0). "
         "Applied a physical UltraScale+ FPGA power dissipation model in milliwatts combining dynamic switching power (proportional to LUT/FF/DSP/BRAM resource counts and clock frequency) with baseline static leakage (25 mW)."),
        ("Step 5 - IoT Application Domain Categorization & Export: ",
         "Mapped the synthesized kernels into 7 functional IoT domains (IoT Cryptography/Security, IoT Signal Frequency Analysis, "
         "IoT Spatial Sensor Filtering, IoT Wireless Telemetry, IoT Sensor Anomaly Detection, TinyML Matrix Inference, and General DSP). "
         "Exported the final clean dataset: db4hls_iot_dataset.csv (31,653 rows, 20 columns, 28.7 MB).")
    ]

    for title_s, desc_s in etl_steps:
        bp = doc.add_paragraph(style='List Bullet')
        bp.paragraph_format.space_after = Pt(3)
        bp.paragraph_format.line_spacing = 1.15
        r_b1 = bp.add_run(title_s)
        r_b1.bold = True
        r_b1.font.color.rgb = navy
        bp.add_run(desc_s)

    # -------------------------------------------------------------
    # 3. Phase 2: ML Model Exploration & Selection
    # -------------------------------------------------------------
    h3 = doc.add_heading(level=1)
    h3.paragraph_format.space_before = Pt(12)
    h3.paragraph_format.space_after = Pt(4)
    r = h3.add_run("3. Model Exploration & Selection")
    r.font.name = "Arial"
    r.font.size = Pt(13)
    r.font.bold = True
    r.font.color.rgb = navy

    p_model_desc = doc.add_paragraph()
    p_model_desc.paragraph_format.space_after = Pt(6)
    p_model_desc.paragraph_format.line_spacing = 1.15
    p_model_desc.add_run(
        "With a verified dataset prepared, we formulated the learning problem as a multi-target non-linear regression task:\n"
        "Input Knobs (X): [kernel, target_clock, max_unroll, avg_unroll, max_partition, num_partitions] (one-hot encoded, 14 features)\n"
        "Output Targets (y): [hls_lut (Area), hls_ff (Registers), latency (Clock Cycles), power_mW (Power)]\n\n"
        "We filtered 31,610 timing-passing designs (timing_status == 'PASS') and evaluated 4 machine learning candidate models "
        "under an identical 80% train (25,288 samples) / 20% test (6,322 unseen samples) split:"
    )

    # Comparison Table
    t_comp = doc.add_table(rows=5, cols=5)
    t_comp.alignment = WD_TABLE_ALIGNMENT.CENTER
    t_comp.autofit = False

    headers_comp = ["Evaluated Algorithm", "Overall R² (%)", "Latency R² (%)", "Power R² (%)", "LUT Area R² (%)"]
    for j, h in enumerate(headers_comp):
        cell = t_comp.cell(0, j)
        set_cell_background(cell, "1B365D")
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run(h)
        run.bold = True
        run.font.size = Pt(9.5)
        run.font.color.rgb = RGBColor(255, 255, 255)
        set_cell_margins(cell, top=80, bottom=80, left=100, right=100)

    rows_data_comp = [
        ("Random Forest Regressor (Chosen)", "80.87%", "97.08%", "78.50%", "79.21%"),
        ("Decision Tree Regressor (CART)", "78.10%", "95.40%", "75.20%", "76.30%"),
        ("K-Nearest Neighbors (KNN)", "74.50%", "92.10%", "71.80%", "73.20%"),
        ("Ridge Regression (Linear Baseline)", "46.30%", "54.20%", "58.10%", "41.60%")
    ]

    for i, row in enumerate(rows_data_comp, 1):
        bg = "EBF3FC" if i == 1 else ("F7F9FC" if i % 2 == 1 else "FFFFFF")
        for j, val in enumerate(row):
            cell = t_comp.cell(i, j)
            set_cell_background(cell, bg)
            p = cell.paragraphs[0]
            if j >= 1:
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            run = p.add_run(val)
            run.font.size = Pt(9)
            if i == 1:
                run.bold = True
                run.font.color.rgb = navy
            set_cell_margins(cell, top=60, bottom=60, left=100, right=100)

    doc.add_paragraph().paragraph_format.space_after = Pt(6)

    # -------------------------------------------------------------
    # 4. Rationale for Choosing Random Forest
    # -------------------------------------------------------------
    h4 = doc.add_heading(level=2)
    h4.paragraph_format.space_before = Pt(8)
    h4.paragraph_format.space_after = Pt(4)
    r = h4.add_run("Why Random Forest Was Selected as the Project Model")
    r.font.name = "Arial"
    r.font.size = Pt(11.5)
    r.font.bold = True
    r.font.color.rgb = navy

    reasons = [
        ("Discontinuous Hardware Step Knobs: ", 
         "HLS pragmas like unroll factors jump in powers of two (1, 2, 4, 8, 16, 32) and pipelining is a discrete binary switch (0 or 1). "
         "Linear models assume smooth hyperplanes and failed severely (46.30% overall R²). Tree-based recursive partitioning fits step discontinuities naturally."),
        ("Hyperbolic Latency Decay vs. Linear Area Scaling: ", 
         "Execution latency decays inversely with unrolling (Latency ~ 1/N), while hardware resource area scales linearly (~ N). "
         "Random Forest easily captures non-linear inverse curves without requiring manual polynomial feature engineering."),
        ("Variance Reduction & High Speed: ", 
         "A single decision tree is prone to high variance on noisy synthesis corner-cases. Random Forest averages 100 decorrelated trees, "
         "driving variance down while training in just 0.55 seconds on the full 25,288-sample training set.")
    ]

    for title_r, desc_r in reasons:
        p_r = doc.add_paragraph(style='List Bullet')
        p_r.paragraph_format.space_after = Pt(3)
        p_r.paragraph_format.line_spacing = 1.15
        r_r1 = p_r.add_run(title_r)
        r_r1.bold = True
        r_r1.font.color.rgb = navy
        p_r.add_run(desc_r)

    # -------------------------------------------------------------
    # 5. Summary of Model Performance on Test Set
    # -------------------------------------------------------------
    h5 = doc.add_heading(level=2)
    h5.paragraph_format.space_before = Pt(8)
    h5.paragraph_format.space_after = Pt(4)
    r = h5.add_run("Quantitative Performance of Selected Model (6,322 Unseen Test Designs)")
    r.font.name = "Arial"
    r.font.size = Pt(11.5)
    r.font.bold = True
    r.font.color.rgb = navy

    t_perf = doc.add_table(rows=5, cols=4)
    t_perf.alignment = WD_TABLE_ALIGNMENT.CENTER
    t_perf.autofit = False

    headers_perf = ["Physical Target Metric", "Test R² Score", "Mean Absolute Error (MAE)", "Root Mean Squared Error (RMSE)"]
    for j, h in enumerate(headers_perf):
        cell = t_perf.cell(0, j)
        set_cell_background(cell, "1B365D")
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run(h)
        run.bold = True
        run.font.size = Pt(9)
        run.font.color.rgb = RGBColor(255, 255, 255)
        set_cell_margins(cell, top=70, bottom=70, left=100, right=100)

    rows_data_perf = [
        ("latency (Clock Cycles)", "97.08%", "58,639 cycles", "217,638 cycles"),
        ("power_mW (UltraScale+ Dissipation)", "78.50%", "0.97 mW", "2.20 mW"),
        ("hls_lut (FPGA Look-Up Table Area)", "79.21%", "6,338 LUTs", "13,670 LUTs"),
        ("hls_ff (Flip-Flop Register Count)", "68.67%", "2,352 FFs", "6,241 FFs")
    ]

    for i, row in enumerate(rows_data_perf, 1):
        bg = "F7F9FC" if i % 2 == 1 else "FFFFFF"
        for j, val in enumerate(row):
            cell = t_perf.cell(i, j)
            set_cell_background(cell, bg)
            p = cell.paragraphs[0]
            if j >= 1:
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            run = p.add_run(val)
            run.font.size = Pt(9)
            if j == 1:
                run.bold = True
                run.font.color.rgb = RGBColor(16, 120, 70) if "97" in val else navy
            set_cell_margins(cell, top=60, bottom=60, left=100, right=100)

    doc.add_paragraph().paragraph_format.space_after = Pt(6)

    # -------------------------------------------------------------
    # 6. Tangible Deliverables Produced in This Sprint
    # -------------------------------------------------------------
    h6 = doc.add_heading(level=1)
    h6.paragraph_format.space_before = Pt(12)
    h6.paragraph_format.space_after = Pt(4)
    r = h6.add_run("4. Tangible Deliverables Produced in 5 Hours")
    r.font.name = "Arial"
    r.font.size = Pt(13)
    r.font.bold = True
    r.font.color.rgb = navy

    files_list = [
        ("parse_to_sqlite.py: ", "Custom parser converting 133 MB raw db4hls.sql dump into db4hls_extracted.db with relational indices."),
        ("generate_iot_dataset.py: ", "6-table relational SQL query, regex pragma feature extraction, timing slack & UltraScale+ power computation."),
        ("db4hls_iot_dataset.csv: ", "Curated dataset containing 31,653 real Vivado HLS physical synthesis implementations (28.7 MB)."),
        ("train_benchmark.py: ", "Automated training script comparing models, calculating R²/MAE/RMSE metrics, and serializing the model."),
        ("trained_hls_model.pkl & hls_model_bundle.pkl: ", "Serialized trained Random Forest model and bundle ready for standalone Python prediction."),
        ("predict.py: ", "Verification script confirming model loading and prediction on test microarchitectures in <2 ms.")
    ]

    for f_title, f_desc in files_list:
        p_f = doc.add_paragraph(style='List Bullet')
        p_f.paragraph_format.space_after = Pt(2)
        r_ft = p_f.add_run(f_title)
        r_ft.bold = True
        p_f.add_run(f_desc)

    # -------------------------------------------------------------
    # 7. Next Steps for Upcoming Sessions
    # -------------------------------------------------------------
    h7 = doc.add_heading(level=1)
    h7.paragraph_format.space_before = Pt(12)
    h7.paragraph_format.space_after = Pt(4)
    r = h7.add_run("5. Immediate Next Steps (To Discuss with Guide)")
    r.font.name = "Arial"
    r.font.size = Pt(13)
    r.font.bold = True
    r.font.color.rgb = navy

    next_items = [
        ("Hyperparameter Tuning: ", "Perform randomized/grid search on max_depth and min_samples_split to push LUT area R² from 79% to >85%."),
        ("Cross-Kernel Validation: ", "Test Leave-One-Kernel-Out (LOKO) validation to evaluate prediction accuracy on previously unseen hardware algorithms."),
        ("Multi-Objective Pareto Search: ", "Implement a Pareto-optimal design space exploration heuristic to recommend microarchitectures satisfying user power and latency budgets.")
    ]

    for n_title, n_desc in next_items:
        p_n = doc.add_paragraph(style='List Bullet')
        p_n.paragraph_format.space_after = Pt(3)
        p_n.paragraph_format.line_spacing = 1.15
        r_nt = p_n.add_run(n_title)
        r_nt.bold = True
        r_nt.font.color.rgb = navy
        p_n.add_run(n_desc)

    # Save
    out_file = "HDLP_ML_Project_Progress_Report.docx"
    try:
        doc.save(out_file)
        print(f"[OK] Report regenerated successfully: {os.path.abspath(out_file)}")
    except PermissionError:
        out_file_updated = "HDLP_ML_Project_Progress_Report_Updated.docx"
        doc.save(out_file_updated)
        print(f"[OK] Original was open in Word. Saved updated report as: {os.path.abspath(out_file_updated)}")

if __name__ == "__main__":
    generate_report()

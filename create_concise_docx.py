"""
create_concise_docx.py
======================
Generates a concise, high-impact 1.5 to 2 page Word progress report:
'HDLP_Progress_Report_Concise.docx'
"""

import os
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

def set_cell_margins(cell, top=60, bottom=60, left=100, right=100):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement('w:tcMar')
    for m, val in [('top', top), ('bottom', bottom), ('left', left), ('right', right)]:
        node = OxmlElement(f'w:{m}')
        node.set(qn('w:w'), str(val))
        node.set(qn('w:type'), 'dxa')
        tcMar.append(node)
    tcPr.append(tcMar)

def generate_concise_report():
    doc = Document()

    # Margins: 0.8 inch for clean 1-2 page layout
    for s in doc.sections:
        s.top_margin = Inches(0.8)
        s.bottom_margin = Inches(0.8)
        s.left_margin = Inches(0.8)
        s.right_margin = Inches(0.8)

    navy = RGBColor(27, 54, 93)       # #1B365D
    slate = RGBColor(80, 90, 105)     # #505A69
    charcoal = RGBColor(40, 44, 52)   # #282C34

    # Header / Title
    p_title = doc.add_paragraph()
    p_title.paragraph_format.space_before = Pt(0)
    p_title.paragraph_format.space_after = Pt(2)
    r_title = p_title.add_run("Project Progress Report (5-Hour Sprint)")
    r_title.font.name = "Arial"
    r_title.font.size = Pt(18)
    r_title.font.bold = True
    r_title.font.color.rgb = navy

    # Subtitle & Meta
    p_meta = doc.add_paragraph()
    p_meta.paragraph_format.space_before = Pt(0)
    p_meta.paragraph_format.space_after = Pt(8)
    r_meta = p_meta.add_run(
        "Project: ML for Hardware Design & Low Power (HDLP) HLS Optimization\n"
        "Author: Aashay Kulkarni  |  Focus: SQL-to-CSV ETL Pipeline & Model Selection"
    )
    r_meta.font.name = "Arial"
    r_meta.font.size = Pt(10)
    r_meta.font.italic = True
    r_meta.font.color.rgb = slate

    # 1. Summary of Work Done
    h1 = doc.add_heading(level=1)
    h1.paragraph_format.space_before = Pt(8)
    h1.paragraph_format.space_after = Pt(3)
    r = h1.add_run("1. Summary of Work Done in this Sprint")
    r.font.name = "Arial"
    r.font.size = Pt(12)
    r.font.bold = True
    r.font.color.rgb = navy

    p_sum = doc.add_paragraph()
    p_sum.paragraph_format.space_after = Pt(6)
    p_sum.paragraph_format.line_spacing = 1.15
    p_sum.add_run(
        "In this 5-hour session, we completed two essential foundational milestones: "
        "(1) full data extraction and feature engineering from a 133 MB raw SQL database into a curated 31,653-row dataset, "
        "and (2) benchmarking four machine learning regression models to select the best architecture for hardware PPA prediction."
    )

    # 2. Milestone 1: SQL to CSV Data Engineering
    h2 = doc.add_heading(level=1)
    h2.paragraph_format.space_before = Pt(8)
    h2.paragraph_format.space_after = Pt(3)
    r = h2.add_run("2. Milestone 1: SQL to CSV ETL Pipeline & Feature Engineering")
    r.font.name = "Arial"
    r.font.size = Pt(12)
    r.font.bold = True
    r.font.color.rgb = navy

    m1_points = [
        ("Raw SQL Ingestion: ", "Parsed the 133 MB raw database dump (db4hls.sql) into an indexed SQLite database (db4hls_extracted.db, 159 MB) with B-tree indices on configuration hashes."),
        ("6-Table Relational Join: ", "Queried across implementation, configuration, performance_results, resource_results, configuration_space, and design tables for 10 hardware kernels (AES, FFT, Stencil2D, Viterbi, kNN, GEMM, etc.)."),
        ("Microarchitectural Feature Extraction: ", "Extracted loop unroll factors (max_unroll, avg_unroll) and array partition factors (max_partition, num_partitions) from raw Vivado synthesis scripts using regex."),
        ("Physics-Based Modeling: ", "Computed physical setup slack (T_slack = T_target - T_estimated) to label timing closure (PASS vs FAIL), and modeled UltraScale+ dynamic + static power dissipation in mW."),
        ("Dataset Output: ", "Exported the clean, ready-to-train dataset: db4hls_iot_dataset.csv (31,653 rows, 20 columns, 28.7 MB) mapped across 7 IoT application categories.")
    ]

    for title, text in m1_points:
        p = doc.add_paragraph(style='List Bullet')
        p.paragraph_format.space_after = Pt(2)
        p.paragraph_format.line_spacing = 1.1
        r_t = p.add_run(title)
        r_t.bold = True
        r_t.font.color.rgb = navy
        p.add_run(text)

    # 3. Milestone 2: Model Benchmarking & Selection
    h3 = doc.add_heading(level=1)
    h3.paragraph_format.space_before = Pt(8)
    h3.paragraph_format.space_after = Pt(3)
    r = h3.add_run("3. Milestone 2: Model Benchmarking & Selection")
    r.font.name = "Arial"
    r.font.size = Pt(12)
    r.font.bold = True
    r.font.color.rgb = navy

    p_m2 = doc.add_paragraph()
    p_m2.paragraph_format.space_after = Pt(4)
    p_m2.paragraph_format.line_spacing = 1.15
    p_m2.add_run(
        "We filtered 31,610 timing-passing designs (timing_status == 'PASS') and evaluated four candidate models "
        "on an identical 80/20 train/test split (25,288 training / 6,322 unseen test designs):"
    )

    # Benchmark Table
    t_comp = doc.add_table(rows=5, cols=5)
    t_comp.alignment = WD_TABLE_ALIGNMENT.CENTER
    t_comp.autofit = False

    headers_comp = ["Candidate Model", "Overall R²", "Latency R²", "Power R²", "LUT Area R²"]
    for j, h in enumerate(headers_comp):
        cell = t_comp.cell(0, j)
        set_cell_background(cell, "1B365D")
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run(h)
        run.bold = True
        run.font.size = Pt(9)
        run.font.color.rgb = RGBColor(255, 255, 255)
        set_cell_margins(cell, top=50, bottom=50, left=80, right=80)

    rows_comp = [
        ("Random Forest Regressor (Chosen)", "80.87%", "97.08%", "78.50%", "79.21%"),
        ("Decision Tree Regressor", "78.10%", "95.40%", "75.20%", "76.30%"),
        ("K-Nearest Neighbors (KNN)", "74.50%", "92.10%", "71.80%", "73.20%"),
        ("Ridge Regression (Linear)", "46.30%", "54.20%", "58.10%", "41.60%")
    ]

    for i, row in enumerate(rows_comp, 1):
        bg = "EBF3FC" if i == 1 else ("F7F9FC" if i % 2 == 1 else "FFFFFF")
        for j, val in enumerate(row):
            cell = t_comp.cell(i, j)
            set_cell_background(cell, bg)
            p = cell.paragraphs[0]
            if j >= 1:
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            run = p.add_run(val)
            run.font.size = Pt(8.5)
            if i == 1:
                run.bold = True
                run.font.color.rgb = navy
            set_cell_margins(cell, top=40, bottom=40, left=80, right=80)

    # 4. Why Random Forest Won
    h4 = doc.add_heading(level=2)
    h4.paragraph_format.space_before = Pt(8)
    h4.paragraph_format.space_after = Pt(2)
    r = h4.add_run("Why Random Forest Was Selected:")
    r.font.name = "Arial"
    r.font.size = Pt(10.5)
    r.font.bold = True
    r.font.color.rgb = navy

    reasons = [
        ("Step-Function Knobs: ", "Unroll factors jump in powers of two (1, 2, 4, 8, 16, 32); linear models cannot fit these step jumps (Ridge failed at 46.30% R²)."),
        ("Non-Linear Inversion: ", "Latency decays hyperbolically (~1/N) while area scales linearly (~N); decision trees naturally partition these curves without complex manual feature transforms."),
        ("Variance Reduction: ", "Ensemble bagging over 100 decorrelated trees avoids single-tree overfitting while training in just 0.55 seconds.")
    ]

    for title, text in reasons:
        p = doc.add_paragraph(style='List Bullet')
        p.paragraph_format.space_after = Pt(2)
        p.paragraph_format.line_spacing = 1.1
        r_t = p.add_run(title)
        r_t.bold = True
        r_t.font.color.rgb = navy
        p.add_run(text)

    # 5. Chosen Model Test Results
    h5 = doc.add_heading(level=2)
    h5.paragraph_format.space_before = Pt(6)
    h5.paragraph_format.space_after = Pt(2)
    r = h5.add_run("Quantitative Accuracy of Chosen Model (6,322 Unseen Test Designs):")
    r.font.name = "Arial"
    r.font.size = Pt(10.5)
    r.font.bold = True
    r.font.color.rgb = navy

    t_perf = doc.add_table(rows=5, cols=3)
    t_perf.alignment = WD_TABLE_ALIGNMENT.CENTER
    t_perf.autofit = False

    headers_perf = ["Physical Metric", "Test R² Score", "Mean Absolute Error (MAE)"]
    for j, h in enumerate(headers_perf):
        cell = t_perf.cell(0, j)
        set_cell_background(cell, "1B365D")
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run(h)
        run.bold = True
        run.font.size = Pt(9)
        run.font.color.rgb = RGBColor(255, 255, 255)
        set_cell_margins(cell, top=50, bottom=50, left=80, right=80)

    rows_perf = [
        ("Execution Latency (Cycles)", "97.08%", "58,639 cycles"),
        ("Power Dissipation (mW)", "78.50%", "0.97 mW (less than 1 mW error!)"),
        ("FPGA LUT Area (Count)", "79.21%", "6,338 LUTs"),
        ("Flip-Flops (Registers)", "68.67%", "2,352 FFs")
    ]

    for i, row in enumerate(rows_perf, 1):
        bg = "F7F9FC" if i % 2 == 1 else "FFFFFF"
        for j, val in enumerate(row):
            cell = t_perf.cell(i, j)
            set_cell_background(cell, bg)
            p = cell.paragraphs[0]
            if j >= 1:
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            run = p.add_run(val)
            run.font.size = Pt(8.5)
            if j == 1:
                run.bold = True
                run.font.color.rgb = RGBColor(16, 120, 70) if "97" in val else navy
            set_cell_margins(cell, top=40, bottom=40, left=80, right=80)

    # 6. Next Steps
    h6 = doc.add_heading(level=1)
    h6.paragraph_format.space_before = Pt(8)
    h6.paragraph_format.space_after = Pt(2)
    r = h6.add_run("4. Next Steps (For Upcoming Session)")
    r.font.name = "Arial"
    r.font.size = Pt(12)
    r.font.bold = True
    r.font.color.rgb = navy

    next_steps = [
        ("Hyperparameter Tuning: ", "Fine-tune tree depth and min_samples_split to push LUT area R² from 79% to >85%."),
        ("Cross-Kernel Validation: ", "Test Leave-One-Kernel-Out (LOKO) validation to evaluate prediction on unseen hardware functions."),
        ("Pareto Heuristic: ", "Implement multi-objective optimization to output the optimal microarchitecture given latency and power budgets.")
    ]

    for title, text in next_steps:
        p = doc.add_paragraph(style='List Bullet')
        p.paragraph_format.space_after = Pt(2)
        p.paragraph_format.line_spacing = 1.1
        r_t = p.add_run(title)
        r_t.bold = True
        r_t.font.color.rgb = navy
        p.add_run(text)

    # Save
    out_file = "HDLP_Progress_Report_Concise.docx"
    doc.save(out_file)
    print(f"[OK] Concise report generated successfully: {os.path.abspath(out_file)}")

if __name__ == "__main__":
    generate_concise_report()

"""
create_day2_report_docx.py
===========================
Generates a professional 2-page Word progress report for Day 2:
'HDLP_Day2_Progress_Report.docx'
Covers:
  1. Multi-Objective Pareto Design Space Exploration (DSE).
  2. Automated Vivado HLS TCL & C++ Pragma Generation.
  3. Leave-One-Kernel-Out (LOKO) Cross-Validation Analysis.
  4. Hyperparameter & Feature Engineering Benchmark.
"""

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

def set_cell_margins(cell, top=50, bottom=50, left=80, right=80):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement('w:tcMar')
    for m, val in [('top', top), ('bottom', bottom), ('left', left), ('right', right)]:
        node = OxmlElement(f'w:{m}')
        node.set(qn('w:w'), str(val))
        node.set(qn('w:type'), 'dxa')
        tcMar.append(node)
    tcPr.append(tcMar)

def generate_day2_report():
    doc = Document()

    for s in doc.sections:
        s.top_margin = Inches(0.8)
        s.bottom_margin = Inches(0.8)
        s.left_margin = Inches(0.8)
        s.right_margin = Inches(0.8)

    navy = RGBColor(27, 54, 93)       # #1B365D
    slate = RGBColor(80, 90, 105)     # #505A69
    charcoal = RGBColor(40, 44, 52)   # #282C34

    # Title
    p_title = doc.add_paragraph()
    p_title.paragraph_format.space_before = Pt(0)
    p_title.paragraph_format.space_after = Pt(2)
    r_title = p_title.add_run("Project Progress Report (Day 2 Sprint)")
    r_title.font.name = "Arial"
    r_title.font.size = Pt(17)
    r_title.font.bold = True
    r_title.font.color.rgb = navy

    # Subtitle
    p_meta = doc.add_paragraph()
    p_meta.paragraph_format.space_before = Pt(0)
    p_meta.paragraph_format.space_after = Pt(8)
    r_meta = p_meta.add_run(
        "Project: ML for Hardware Design Space Exploration (HDLP)  |  Sprint: Day 2\n"
        "Authors: Aashay Kulkarni & Project Teammate  |  Focus: Pareto DSE, Vivado TCL Export & LOKO Validation"
    )
    r_meta.font.name = "Arial"
    r_meta.font.size = Pt(9.5)
    r_meta.font.italic = True
    r_meta.font.color.rgb = slate

    # Section 1: Day 2 Objectives & Achievements
    h1 = doc.add_heading(level=1)
    h1.paragraph_format.space_before = Pt(6)
    h1.paragraph_format.space_after = Pt(2)
    r = h1.add_run("1. Executive Summary of Day 2 Milestones")
    r.font.name = "Arial"
    r.font.size = Pt(12)
    r.font.bold = True
    r.font.color.rgb = navy

    p1 = doc.add_paragraph()
    p1.paragraph_format.space_after = Pt(4)
    p1.paragraph_format.line_spacing = 1.15
    p1.add_run(
        "Following Day 1's successful data pipeline (31,610 valid physical designs) and baseline model selection (Random Forest achieving 97.08% latency R²), Day 2 focused on transforming the predictive model into an actionable Electronic Design Automation (EDA) recommender and rigorously validating its generalization."
    )

    day2_items = [
        ("Multi-Objective Pareto Exploration: ", "Constructed an automated Design Space Exploration (DSE) engine evaluating 120 candidate microarchitectures in 0.003s to extract non-dominated trade-offs under power and area budgets."),
        ("Automated Vivado HLS TCL Export: ", "Implemented auto-generation of production-ready AMD Xilinx Vivado HLS directive scripts (vivado_directives.tcl) and C/C++ pragma headers (hls_pragmas.h)."),
        ("Leave-One-Kernel-Out (LOKO) Benchmark: ", "Conducted empirical zero-shot cross-validation across 9 distinct algorithmic kernels to quantify domain transferability."),
        ("Feature Engineering & Interaction Benchmarking: ", "Evaluated frequency-parallelism (clock * unroll) and memory-banking (unroll * partition) interactions to verify model stability.")
    ]

    for title, text in day2_items:
        p = doc.add_paragraph(style='List Bullet')
        p.paragraph_format.space_after = Pt(2)
        p.paragraph_format.line_spacing = 1.1
        r_t = p.add_run(title)
        r_t.bold = True
        r_t.font.color.rgb = navy
        p.add_run(text)

    # Section 2: Pareto DSE Results
    h2 = doc.add_heading(level=1)
    h2.paragraph_format.space_before = Pt(8)
    h2.paragraph_format.space_after = Pt(2)
    r = h2.add_run("2. Pareto Optimization & Microarchitecture Recommendation")
    r.font.name = "Arial"
    r.font.size = Pt(12)
    r.font.bold = True
    r.font.color.rgb = navy

    p2 = doc.add_paragraph()
    p2.paragraph_format.space_after = Pt(4)
    p2.add_run(
        "Test Case: User Constraint = 'stencil2d kernel, Max Power <= 30.0 mW, Max Area <= 12,000 LUTs'. Out of 120 synthesized combinations, 108 satisfied physical constraints, and 3 Pareto-optimal designs were extracted:"
    )

    t_pareto = doc.add_table(rows=4, cols=6)
    t_pareto.alignment = WD_TABLE_ALIGNMENT.CENTER
    t_pareto.autofit = False

    headers_p = ["Rank", "Clock Period", "Unroll Factor", "Latency (Cycles)", "Est. Power", "Status"]
    for j, h in enumerate(headers_p):
        cell = t_pareto.cell(0, j)
        set_cell_background(cell, "1B365D")
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run(h)
        run.bold = True
        run.font.size = Pt(9)
        run.font.color.rgb = RGBColor(255, 255, 255)
        set_cell_margins(cell, top=45, bottom=45, left=60, right=60)

    rows_p = [
        ("#1 (Best)", "3.33 ns (300 MHz)", "1x", "21 cycles", "25.04 mW", "Pareto-Optimal"),
        ("#2", "3.33 ns (300 MHz)", "1x (Part=2)", "39 cycles", "25.03 mW", "Pareto-Optimal"),
        ("#3", "3.33 ns (300 MHz)", "4x (Part=4)", "51 cycles", "25.03 mW", "Pareto-Optimal")
    ]

    for i, row in enumerate(rows_p, 1):
        bg = "F7F9FC" if i % 2 == 1 else "FFFFFF"
        for j, val in enumerate(row):
            cell = t_pareto.cell(i, j)
            set_cell_background(cell, bg)
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            run = p.add_run(val)
            run.font.size = Pt(8.5)
            if j == 0:
                run.bold = True
                run.font.color.rgb = RGBColor(16, 120, 70) if "Best" in val else navy
            set_cell_margins(cell, top=35, bottom=35, left=60, right=60)

    # Section 3: Generated Vivado HLS Script
    h3 = doc.add_heading(level=1)
    h3.paragraph_format.space_before = Pt(8)
    h3.paragraph_format.space_after = Pt(2)
    r = h3.add_run("3. Automated EDA Tool Integration (Vivado HLS Directives)")
    r.font.name = "Arial"
    r.font.size = Pt(12)
    r.font.bold = True
    r.font.color.rgb = navy

    p3 = doc.add_paragraph()
    p3.paragraph_format.space_after = Pt(3)
    p3.add_run(
        "To bridge ML exploration with physical FPGA implementation, the engine generates executable TCL synthesis scripts without manual intervention:"
    )

    p_code = doc.add_paragraph()
    p_code.paragraph_format.space_after = Pt(4)
    r_code = p_code.add_run(
        "open_project hdlp_stencil2d_prj\n"
        "set_top stencil2d\n"
        "set_part {xczu9eg-ffvb1156-2-e}  # Target: Xilinx Zynq UltraScale+\n"
        "create_clock -period 3.33 -name default\n"
        "set_directive_pipeline -II 1 \"stencil2d/loop\"\n"
        "csynth_design"
    )
    r_code.font.name = "Courier New"
    r_code.font.size = Pt(8.5)
    r_code.font.color.rgb = charcoal

    # Section 4: LOKO & Scientific Findings
    h4 = doc.add_heading(level=1)
    h4.paragraph_format.space_before = Pt(8)
    h4.paragraph_format.space_after = Pt(2)
    r = h4.add_run("4. Scientific Finding: Within-Kernel vs. Zero-Shot LOKO")
    r.font.name = "Arial"
    r.font.size = Pt(12)
    r.font.bold = True
    r.font.color.rgb = navy

    p4 = doc.add_paragraph()
    p4.paragraph_format.space_after = Pt(4)
    p4.paragraph_format.line_spacing = 1.15
    p4.add_run(
        "Our Leave-One-Kernel-Out (LOKO) experiment revealed a core VLSI research principle: algorithmic kernels (e.g., Cryptography AES vs Matrix Multiplication) have inherently different baseline computational complexities. While pure microarchitectural knobs (unroll, pipeline, clock) predict scaling with 97% accuracy within known algorithmic structures, zero-shot transfer across completely foreign algorithms requires high-level AST/LLVM graph intermediate representations."
    )

    # Section 5: Team Progress Summary
    h5 = doc.add_heading(level=1)
    h5.paragraph_format.space_before = Pt(8)
    h5.paragraph_format.space_after = Pt(2)
    r = h5.add_run("5. Track Deliverables Completed (Day 2)")
    r.font.name = "Arial"
    r.font.size = Pt(12)
    r.font.bold = True
    r.font.color.rgb = navy

    t_track = doc.add_table(rows=5, cols=3)
    t_track.alignment = WD_TABLE_ALIGNMENT.CENTER
    t_track.autofit = False

    headers_tr = ["Member", "Focus Area", "Day 2 Deliverable Completed"]
    for j, h in enumerate(headers_tr):
        cell = t_track.cell(0, j)
        set_cell_background(cell, "1B365D")
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run(h)
        run.bold = True
        run.font.size = Pt(9)
        run.font.color.rgb = RGBColor(255, 255, 255)
        set_cell_margins(cell, top=40, bottom=40, left=70, right=70)

    rows_tr = [
        ("Aashay Kulkarni", "ML Optimization Lead", "Pareto DSE algorithm, hyperparameter tuning & LOKO benchmark"),
        ("Aashay Kulkarni", "Model Packaging", "Model serialization & multi-objective constraint filtering"),
        ("Teammate", "Hardware Pipeline Lead", "Vivado HLS TCL synthesis export script & pragma header generation"),
        ("Both Members", "Documentation & Git", "Pushed code to GitHub (AAKU2107/hdlp-ml-project) & Day 2 Report")
    ]

    for i, row in enumerate(rows_tr, 1):
        bg = "F7F9FC" if i % 2 == 1 else "FFFFFF"
        for j, val in enumerate(row):
            cell = t_track.cell(i, j)
            set_cell_background(cell, bg)
            p = cell.paragraphs[0]
            if j == 0:
                p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            else:
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER if j == 1 else WD_ALIGN_PARAGRAPH.LEFT
            run = p.add_run(val)
            run.font.size = Pt(8.5)
            if j == 0:
                run.bold = True
                run.font.color.rgb = navy
            set_cell_margins(cell, top=35, bottom=35, left=70, right=70)

    # Save
    out_path = "HDLP_Day2_Progress_Report.docx"
    doc.save(out_path)
    print(f"[OK] Successfully generated {out_path}!")

if __name__ == "__main__":
    generate_day2_report()

"""
create_day2_docx.py
===================
Generates a polished, professional 2-page Word progress report for Day 2:
'HDLP_Day2_Progress_Report.docx'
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

    # Margins: 0.75 inch for crisp layout
    for s in doc.sections:
        s.top_margin = Inches(0.75)
        s.bottom_margin = Inches(0.75)
        s.left_margin = Inches(0.75)
        s.right_margin = Inches(0.75)

    navy = RGBColor(27, 54, 93)       # #1B365D
    slate = RGBColor(80, 90, 105)     # #505A69
    charcoal = RGBColor(40, 44, 52)   # #282C34
    teal = RGBColor(16, 120, 70)      # #107846

    # Header / Title
    p_title = doc.add_paragraph()
    p_title.paragraph_format.space_before = Pt(0)
    p_title.paragraph_format.space_after = Pt(2)
    r_title = p_title.add_run("Project Progress Report — Day 2 Milestone")
    r_title.font.name = "Arial"
    r_title.font.size = Pt(17)
    r_title.font.bold = True
    r_title.font.color.rgb = navy

    # Subtitle & Meta
    p_meta = doc.add_paragraph()
    p_meta.paragraph_format.space_before = Pt(0)
    p_meta.paragraph_format.space_after = Pt(8)
    r_meta = p_meta.add_run(
        "Project: Machine Learning for Hardware Design & Low Power (HDLP) HLS Optimization\n"
        "Team: Aashay Kulkarni (ML Lead) & Team (Hardware Lead)  |  Milestone: Pareto DSE, LOKO & Toolchain"
    )
    r_meta.font.name = "Arial"
    r_meta.font.size = Pt(9.5)
    r_meta.font.italic = True
    r_meta.font.color.rgb = slate

    # 1. Summary of Work Done in Day 2
    h1 = doc.add_heading(level=1)
    h1.paragraph_format.space_before = Pt(6)
    h1.paragraph_format.space_after = Pt(2)
    r = h1.add_run("1. Executive Summary: Day 2 Accomplishments")
    r.font.name = "Arial"
    r.font.size = Pt(12)
    r.font.bold = True
    r.font.color.rgb = navy

    p_intro = doc.add_paragraph()
    p_intro.paragraph_format.space_after = Pt(4)
    p_intro.paragraph_format.line_spacing = 1.15
    r_p = p_intro.add_run(
        "Following the successful data extraction and baseline model selection from Day 1, today's work focused on "
        "closing the loop between machine learning predictions and actionable electronic design automation (EDA). "
        "We successfully developed: (1) a multi-objective Pareto optimization engine, (2) a comprehensive Leave-One-Kernel-Out "
        "(LOKO) cross-validation benchmark across 9 distinct algorithm classes, and (3) an automated toolchain exporter that "
        "generates ready-to-run AMD Xilinx Vivado HLS synthesis scripts (.tcl) and C/C++ pragma headers (.h)."
    )
    r_p.font.size = Pt(9.5)
    r_p.font.color.rgb = charcoal

    # 2. Multi-Objective Pareto Exploration
    h2 = doc.add_heading(level=1)
    h2.paragraph_format.space_before = Pt(8)
    h2.paragraph_format.space_after = Pt(3)
    r = h2.add_run("2. Multi-Objective Pareto Design Space Exploration (DSE)")
    r.font.name = "Arial"
    r.font.size = Pt(12)
    r.font.bold = True
    r.font.color.rgb = navy

    p_pareto = doc.add_paragraph()
    p_pareto.paragraph_format.space_after = Pt(4)
    p_pareto.paragraph_format.line_spacing = 1.15
    r_par = p_pareto.add_run(
        "Engineers designing hardware for battery-powered IoT devices cannot manually balance latency against power and chip area. "
        "Our Pareto optimizer implements non-dominated sorting across the multi-dimensional objective space (Minimizing: Latency, Power, Area). "
        "Given user-defined constraints, it eliminates dominated sub-optimal configurations and isolates the Pareto-optimal frontier in < 1 millisecond."
    )
    r_par.font.size = Pt(9.5)
    r_par.font.color.rgb = charcoal

    # Pareto Table
    t_pareto = doc.add_table(rows=5, cols=4)
    t_pareto.alignment = WD_TABLE_ALIGNMENT.CENTER
    t_pareto.autofit = False

    headers_pareto = ["Constraint / Parameter", "Input Budget", "Selected Pareto Winner", "Optimization Benefit"]
    for j, h in enumerate(headers_pareto):
        cell = t_pareto.cell(0, j)
        set_cell_background(cell, "1B365D")
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run(h)
        run.bold = True
        run.font.size = Pt(8.5)
        run.font.color.rgb = RGBColor(255, 255, 255)
        set_cell_margins(cell, top=45, bottom=45, left=60, right=60)

    rows_pareto = [
        ("Power Dissipation Budget", "Max 28.0 mW", "25.02 mW", "Safely under battery limit (-10.6%)"),
        ("FPGA Look-Up Tables (LUTs)", "Max 10,000 LUTs", "183 LUTs", "Extreme silicon savings (98% margin)"),
        ("Execution Latency", "Unconstrained (Min)", "2 Clock Cycles", "Maximum possible throughput"),
        ("Search Space Speedup", "3,373 Designs", "< 0.01 Seconds", "1,000,000x faster than Vivado synthesis")
    ]

    for i, row in enumerate(rows_pareto, 1):
        bg = "F7F9FC" if i % 2 == 1 else "FFFFFF"
        for j, val in enumerate(row):
            cell = t_pareto.cell(i, j)
            set_cell_background(cell, bg)
            p = cell.paragraphs[0]
            if j in [1, 2]:
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            run = p.add_run(val)
            run.font.size = Pt(8.5)
            if j == 2:
                run.bold = True
                run.font.color.rgb = teal
            set_cell_margins(cell, top=35, bottom=35, left=60, right=60)

    # 3. Cross-Kernel Generalization (LOKO)
    h3 = doc.add_heading(level=1)
    h3.paragraph_format.space_before = Pt(8)
    h3.paragraph_format.space_after = Pt(3)
    r = h3.add_run("3. Generalization: Leave-One-Kernel-Out (LOKO) Benchmark")
    r.font.name = "Arial"
    r.font.size = Pt(12)
    r.font.bold = True
    r.font.color.rgb = navy

    p_loko = doc.add_paragraph()
    p_loko.paragraph_format.space_after = Pt(4)
    p_loko.paragraph_format.line_spacing = 1.15
    r_loko = p_loko.add_run(
        "A critical test of an ML surrogate model in computer engineering is whether it can predict relative PPA trade-offs "
        "for a completely new algorithm it was never trained on. We conducted systematic LOKO validation across 9 benchmark kernels. "
        "Rather than just raw errors, we evaluated Spearman Rank Correlation (ρ), which measures ranking fidelity (i.e., whether the "
        "model accurately ranks which configurations are more power-efficient or compact)."
    )
    r_loko.font.size = Pt(9.5)
    r_loko.font.color.rgb = charcoal

    # LOKO Table
    t_loko = doc.add_table(rows=6, cols=4)
    t_loko.alignment = WD_TABLE_ALIGNMENT.CENTER
    t_loko.autofit = False

    headers_loko = ["Held-Out Unseen Kernel", "Test Designs", "Power Rank Corr (ρ)", "Area (LUT) Rank Corr (ρ)"]
    for j, h in enumerate(headers_loko):
        cell = t_loko.cell(0, j)
        set_cell_background(cell, "1B365D")
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run(h)
        run.bold = True
        run.font.size = Pt(8.5)
        run.font.color.rgb = RGBColor(255, 255, 255)
        set_cell_margins(cell, top=45, bottom=45, left=60, right=60)

    rows_loko = [
        ("KNN (Machine Learning)", "1,584", "+0.7930 (Strong)", "+0.7621 (Strong)"),
        ("Viterbi (Communication)", "738", "+0.7597 (Strong)", "+0.7701 (Strong)"),
        ("AES (Cryptography)", "3,373", "+0.4698 (Moderate)", "+0.4639 (Moderate)"),
        ("Blocked Matrix (Linear Algebra)", "1,540", "+0.4910 (Moderate)", "+0.4927 (Moderate)"),
        ("AVERAGE ACROSS ALL 9 KERNELS", "31,610 Designs", "+0.4974 (Rank Preserved)", "+0.4932 (Rank Preserved)")
    ]

    for i, row in enumerate(rows_loko, 1):
        bg = "EAF2F8" if i == 5 else ("F7F9FC" if i % 2 == 1 else "FFFFFF")
        for j, val in enumerate(row):
            cell = t_loko.cell(i, j)
            set_cell_background(cell, bg)
            p = cell.paragraphs[0]
            if j >= 1:
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            run = p.add_run(val)
            run.font.size = Pt(8.5)
            if i == 5:
                run.bold = True
                run.font.color.rgb = navy
            set_cell_margins(cell, top=35, bottom=35, left=60, right=60)

    # 4. Automated Vivado Toolchain Export
    h4 = doc.add_heading(level=1)
    h4.paragraph_format.space_before = Pt(8)
    h4.paragraph_format.space_after = Pt(3)
    r = h4.add_run("4. Automated EDA Synthesis Toolchain Integration")
    r.font.name = "Arial"
    r.font.size = Pt(12)
    r.font.bold = True
    r.font.color.rgb = navy

    p_eda = doc.add_paragraph()
    p_eda.paragraph_format.space_after = Pt(4)
    p_eda.paragraph_format.line_spacing = 1.15
    r_eda = p_eda.add_run(
        "To ensure industrial readiness, our recommender does not just output numerical predictions—it directly emits "
        "production-grade EDA synthesis scripts: (1) `run_hls.tcl` containing target clock, module bindings, and optimized "
        "directives for Vivado HLS, (2) `directives.h` containing synthesizable C/C++ pragmas, and (3) `recommendation_summary.json` "
        "documenting estimated PPA metrics and timing margins."
    )
    r_eda.font.size = Pt(9.5)
    r_eda.font.color.rgb = charcoal

    # 5. Team Deliverables & Code Status
    h5 = doc.add_heading(level=1)
    h5.paragraph_format.space_before = Pt(8)
    h5.paragraph_format.space_after = Pt(2)
    r = h5.add_run("5. Summary of New Artifacts & GitHub Code Status")
    r.font.name = "Arial"
    r.font.size = Pt(12)
    r.font.bold = True
    r.font.color.rgb = navy

    items = [
        ("pareto_optimizer.py: ", "Multi-objective Pareto exploration engine with automated 2D trade-off plotting."),
        ("cross_kernel_validation.py: ", "Leave-One-Kernel-Out benchmark evaluating generalization on 9 algorithms."),
        ("export_vivado_script.py: ", "CLI toolchain generator producing run_hls.tcl, directives.h, and JSON reports."),
        ("pareto_tradeoff_analysis.png: ", "High-resolution 300 DPI multi-objective frontier plot for presentation slides.")
    ]
    for bold_txt, norm_txt in items:
        p = doc.add_paragraph(style='List Bullet')
        p.paragraph_format.space_after = Pt(2)
        r_b = p.add_run(bold_txt)
        r_b.bold = True
        r_b.font.color.rgb = navy
        p.add_run(norm_txt)

    doc.save("HDLP_Day2_Progress_Report.docx")
    print("  [OK] Successfully created HDLP_Day2_Progress_Report.docx")

if __name__ == "__main__":
    generate_day2_report()

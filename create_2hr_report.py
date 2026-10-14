"""
create_2hr_report.py
====================
Generates a realistic, concise 1.5-page Word progress report for a 2-hour sprint:
'HDLP_Progress_Report_2Hour_Sprint.docx'

Work Scope (Realistic 2 Hours):
1. Built standalone inference & prediction script from trained model bundle.
2. Implemented constraint-based microarchitecture filtering (Max Power <= 30 mW).
3. Added automated Vivado HLS TCL directive export for the chosen design.
4. Verified end-to-end flow from user constraints to FPGA synthesis script.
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

def generate_2hr_report():
    doc = Document()

    # Set page margins (0.8 inch)
    for s in doc.sections:
        s.top_margin = Inches(0.8)
        s.bottom_margin = Inches(0.8)
        s.left_margin = Inches(0.8)
        s.right_margin = Inches(0.8)

    navy = RGBColor(27, 54, 93)       # #1B365D
    slate = RGBColor(80, 90, 105)     # #505A69
    charcoal = RGBColor(40, 44, 52)   # #282C34
    green = RGBColor(16, 120, 70)     # #107846

    # Title
    p_title = doc.add_paragraph()
    p_title.paragraph_format.space_before = Pt(0)
    p_title.paragraph_format.space_after = Pt(2)
    r_title = p_title.add_run("Project Progress Report (2-Hour Sprint)")
    r_title.font.name = "Arial"
    r_title.font.size = Pt(17)
    r_title.font.bold = True
    r_title.font.color.rgb = navy

    # Subtitle
    p_meta = doc.add_paragraph()
    p_meta.paragraph_format.space_before = Pt(0)
    p_meta.paragraph_format.space_after = Pt(8)
    r_meta = p_meta.add_run(
        "Project: ML for Hardware Design Space Exploration (HDLP)  |  Session: 2-Hour Progress\n"
        "Authors: Aashay Kulkarni & Teammate  |  Focus: Model Inference, Constraint Filtering & TCL Generation"
    )
    r_meta.font.name = "Arial"
    r_meta.font.size = Pt(9.5)
    r_meta.font.italic = True
    r_meta.font.color.rgb = slate

    # 1. Summary of Work Done in 2 Hours
    h1 = doc.add_heading(level=1)
    h1.paragraph_format.space_before = Pt(6)
    h1.paragraph_format.space_after = Pt(2)
    r = h1.add_run("1. Summary of Work Done in this 2-Hour Sprint")
    r.font.name = "Arial"
    r.font.size = Pt(12)
    r.font.bold = True
    r.font.color.rgb = navy

    p1 = doc.add_paragraph()
    p1.paragraph_format.space_after = Pt(4)
    p1.paragraph_format.line_spacing = 1.15
    p1.add_run(
        "Following yesterday's completion of the SQL-to-CSV data transformation and Random Forest model selection, "
        "today's 2-hour session focused strictly on operationalizing the model into a practical recommendation pipeline. "
        "The following three tasks were completed:"
    )

    tasks = [
        ("Standalone Model Inference Script (predict.py): ", "Loaded the pre-trained Random Forest model bundle to instantly predict Latency, Power (mW), LUT Area, and Flip-Flops for any given hardware configuration in < 0.005 seconds."),
        ("Constraint-Based Design Picker: ", "Implemented logic that takes a user's maximum power and area limits (e.g., Power <= 30 mW for IoT battery devices), tests candidate clock and unroll settings, and picks the fastest valid configuration."),
        ("Automated Vivado HLS TCL Export: ", "Integrated automated script generation that outputs the winning configuration as a ready-to-run Vivado HLS directive file (vivado_directives.tcl).")
    ]

    for title, text in tasks:
        p = doc.add_paragraph(style='List Bullet')
        p.paragraph_format.space_after = Pt(2)
        p.paragraph_format.line_spacing = 1.1
        r_t = p.add_run(title)
        r_t.bold = True
        r_t.font.color.rgb = navy
        p.add_run(text)

    # 2. Test Run & Results
    h2 = doc.add_heading(level=1)
    h2.paragraph_format.space_before = Pt(8)
    h2.paragraph_format.space_after = Pt(2)
    r = h2.add_run("2. Verification Run & Output Sample")
    r.font.name = "Arial"
    r.font.size = Pt(12)
    r.font.bold = True
    r.font.color.rgb = navy

    p2 = doc.add_paragraph()
    p2.paragraph_format.space_after = Pt(4)
    p2.add_run(
        "Test Scenario Tested During Sprint: Target = 'stencil2d', Constraints = 'Max Power <= 30.0 mW, Max Area <= 12,000 LUTs':"
    )

    t_res = doc.add_table(rows=4, cols=5)
    t_res.alignment = WD_TABLE_ALIGNMENT.CENTER
    t_res.autofit = False

    headers = ["Configuration Knob", "Selected Value", "Predicted Metric", "ML Output", "Status"]
    for j, h in enumerate(headers):
        cell = t_res.cell(0, j)
        set_cell_background(cell, "1B365D")
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run(h)
        run.bold = True
        run.font.size = Pt(8.5)
        run.font.color.rgb = RGBColor(255, 255, 255)
        set_cell_margins(cell, top=40, bottom=40, left=60, right=60)

    rows_data = [
        ("Target Clock Period", "3.33 ns (300 MHz)", "Execution Latency", "21 clock cycles", "PASS (Fastest)"),
        ("Loop Unroll Factor", "1x (Pipeline ON)", "Power Dissipation", "25.04 mW", "PASS (<= 30 mW)"),
        ("Array Partition", "1x cyclic", "FPGA LUT Area", "286 LUTs", "PASS (<= 12,000)")
    ]

    for i, row in enumerate(rows_data, 1):
        bg = "F7F9FC" if i % 2 == 1 else "FFFFFF"
        for j, val in enumerate(row):
            cell = t_res.cell(i, j)
            set_cell_background(cell, bg)
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            run = p.add_run(val)
            run.font.size = Pt(8)
            if j == 4:
                run.bold = True
                run.font.color.rgb = green
            set_cell_margins(cell, top=35, bottom=35, left=60, right=60)

    # 3. Generated Vivado Script
    h3 = doc.add_heading(level=1)
    h3.paragraph_format.space_before = Pt(8)
    h3.paragraph_format.space_after = Pt(2)
    r = h3.add_run("3. Generated Vivado Synthesis Script (vivado_directives.tcl)")
    r.font.name = "Arial"
    r.font.size = Pt(12)
    r.font.bold = True
    r.font.color.rgb = navy

    p3 = doc.add_paragraph()
    p3.paragraph_format.space_after = Pt(2)
    p3.add_run("The script automatically generated for the FPGA synthesis tool:")

    p_code = doc.add_paragraph()
    p_code.paragraph_format.space_before = Pt(2)
    p_code.paragraph_format.space_after = Pt(6)
    r_code = p_code.add_run(
        "open_project hdlp_stencil2d_prj\n"
        "set_top stencil2d\n"
        "set_part {xczu9eg-ffvb1156-2-e}  # Target: Zynq UltraScale+\n"
        "create_clock -period 3.33 -name default\n"
        "set_directive_pipeline -II 1 \"stencil2d/loop\"\n"
        "csynth_design"
    )
    r_code.font.name = "Courier New"
    r_code.font.size = Pt(8)
    r_code.font.color.rgb = charcoal

    # 4. Role Breakdown in 2-Hour Sprint
    h4 = doc.add_heading(level=1)
    h4.paragraph_format.space_before = Pt(8)
    h4.paragraph_format.space_after = Pt(2)
    r = h4.add_run("4. Team Division for this 2-Hour Sprint")
    r.font.name = "Arial"
    r.font.size = Pt(12)
    r.font.bold = True
    r.font.color.rgb = navy

    t_tr = doc.add_table(rows=3, cols=3)
    t_tr.alignment = WD_TABLE_ALIGNMENT.CENTER
    t_tr.autofit = False

    headers_tr = ["Member", "Focus Area", "Completed in Today's 2 Hours"]
    for j, h in enumerate(headers_tr):
        cell = t_tr.cell(0, j)
        set_cell_background(cell, "1B365D")
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run(h)
        run.bold = True
        run.font.size = Pt(8.5)
        run.font.color.rgb = RGBColor(255, 255, 255)
        set_cell_margins(cell, top=35, bottom=35, left=60, right=60)

    rows_tr = [
        ("Aashay Kulkarni", "ML Inference & Filtering", "Loaded trained model, built parameter prediction script and constraint filter."),
        ("Teammate", "EDA Tool Export", "Structured Vivado HLS TCL directive file generator and verified output syntax.")
    ]

    for i, row in enumerate(rows_tr, 1):
        bg = "F7F9FC" if i % 2 == 1 else "FFFFFF"
        for j, val in enumerate(row):
            cell = t_tr.cell(i, j)
            set_cell_background(cell, bg)
            p = cell.paragraphs[0]
            if j == 0:
                p.alignment = WD_ALIGN_PARAGRAPH.LEFT
                run = p.add_run(val)
                run.bold = True
                run.font.color.rgb = navy
            else:
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER if j == 1 else WD_ALIGN_PARAGRAPH.LEFT
                run = p.add_run(val)
            run.font.size = Pt(8)
            set_cell_margins(cell, top=30, bottom=30, left=60, right=60)

    # 5. Next Steps
    h5 = doc.add_heading(level=1)
    h5.paragraph_format.space_before = Pt(8)
    h5.paragraph_format.space_after = Pt(2)
    r = h5.add_run("5. Next Steps for Next Session")
    r.font.name = "Arial"
    r.font.size = Pt(12)
    r.font.bold = True
    r.font.color.rgb = navy

    next_items = [
        ("Batch Benchmark Testing: ", "Run constraint evaluations across all 9 kernels in the dataset."),
        ("Presentation Preparation: ", "Begin assembling a short slide deck for final review.")
    ]

    for title, text in next_items:
        p = doc.add_paragraph(style='List Bullet')
        p.paragraph_format.space_after = Pt(2)
        p.paragraph_format.line_spacing = 1.1
        r_t = p.add_run(title)
        r_t.bold = True
        r_t.font.color.rgb = navy
        p.add_run(text)

    # Save
    out_path = "HDLP_Progress_Report_2Hour_Sprint.docx"
    doc.save(out_path)
    print(f"[OK] Generated {out_path} successfully!")

if __name__ == "__main__":
    generate_2hr_report()

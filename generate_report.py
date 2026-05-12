"""
generate_report.py -- Compile prosthetic arm simulation results into a Word document.

Run: py -3 generate_report.py
Output: ./output/prosthetic_arm_report.docx (or a timestamped .docx if that file is locked)
"""
import os, json, sys, copy
from datetime import date, datetime

import matplotlib
matplotlib.use("Agg")

from docx import Document
from docx.shared import Pt, Cm, RGBColor, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from docx.opc.constants import RELATIONSHIP_TYPE as RT

# ── reference table ────────────────────────────────────────────────────
# Keys match the [Ref#N] tags used in config.py, physics.py, validation.py.
REFERENCES = {
    1: ("Ayub et al. (2016)", "https://doi.org/10.1177/0309364616650077"),
    2: ("Fryer (1992)",        "http://www.oandplibrary.org/alp/chap06-02.asp"),
    3: ("NAP NBK453290",       "https://www.ncbi.nlm.nih.gov/books/NBK453290/"),
    4: ("Ramasamy et al. (2022)", "https://doi.org/10.3390/app12020880"),
    5: ("Smit et al. (2018)", "https://www.ncbi.nlm.nih.gov/pmc/articles/PMC5808823/"),
    6: ("TRS/Steeper JAWS spec", ""),   # no public URL; physical doc
    7: ("Zhang et al. (2016)", "https://doi.org/10.1515/hukin-2016-0006"),
    9:  ("De Leva (1996)",      "https://doi.org/10.1016/0021-9290(96)00011-2"),
    11: ("ICRC (2006)",         "https://www.icrc.org/sites/default/files/external/doc/en/assets/files/other/eng-trans-humeral.pdf"),
}

GITHUB_REPO_URL = (
    "https://github.com/AnnaLaPella/arm_simulation_parameter_optimization"
)

# ── paths ──────────────────────────────────────────────────────────────
BASE = os.path.dirname(os.path.abspath(__file__))
OUT  = os.path.join(BASE, "output")


def save_report_docx(doc, out_dir, filename="prosthetic_arm_report.docx"):
    """
    Save the Word report. If the target file is locked (e.g. open in Word on
    Windows), write a timestamped copy instead of failing.
    """
    os.makedirs(out_dir, exist_ok=True)
    primary = os.path.join(out_dir, filename)
    try:
        doc.save(primary)
        return primary
    except PermissionError:
        stem, ext = os.path.splitext(filename)
        alt_name = f"{stem}_{datetime.now().strftime('%Y%m%d_%H%M%S')}{ext}"
        alt_path = os.path.join(out_dir, alt_name)
        doc.save(alt_path)
        print(
            f"\nNote: could not overwrite {filename} (often because it is open in Word). "
            f"Saved under a new name instead."
        )
        return alt_path


# ── helpers ────────────────────────────────────────────────────────────

def set_cell_bg(cell, hex_color):
    """Set table cell background color."""
    tc   = cell._tc
    tcPr = tc.get_or_add_tcPr()
    shd  = OxmlElement("w:shd")
    shd.set(qn("w:val"),   "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"),  hex_color)
    tcPr.append(shd)


def add_hyperlink_run(
    paragraph, url, display_text, superscript=False, size=8, web_link_style=False
):
    """
    Append a clickable hyperlink run to an existing paragraph.
    Falls back to plain blue text if url is empty.

    web_link_style: if True, force classic blue + single underline (OOXML), so the link
    reads clearly even when the document has no Hyperlink character style defined.
    """
    if not url:
        run = paragraph.add_run(display_text)
        run.font.name  = "Calibri"
        run.font.size  = Pt(size)
        run.font.color.rgb = RGBColor(0x1F, 0x49, 0x7D)
        if superscript:
            run.font.superscript = True
        return run

    r_id = paragraph.part.relate_to(url, RT.HYPERLINK, is_external=True)
    hl = OxmlElement("w:hyperlink")
    hl.set(qn("r:id"), r_id)

    rPr = OxmlElement("w:rPr")
    if web_link_style:
        # Explicit web-style link (Word default link blue, underline)
        rfonts = OxmlElement("w:rFonts")
        rfonts.set(qn("w:ascii"), "Calibri")
        rfonts.set(qn("w:hAnsi"), "Calibri")
        rPr.append(rfonts)
        col = OxmlElement("w:color")
        col.set(qn("w:val"), "0563C1")
        rPr.append(col)
        u_el = OxmlElement("w:u")
        u_el.set(qn("w:val"), "single")
        rPr.append(u_el)
    else:
        rStyle = OxmlElement("w:rStyle")
        rStyle.set(qn("w:val"), "Hyperlink")
        rPr.append(rStyle)
    if superscript:
        va = OxmlElement("w:vertAlign")
        va.set(qn("w:val"), "superscript")
        rPr.append(va)
    sz_el = OxmlElement("w:sz")
    sz_el.set(qn("w:val"), str(int(size * 2)))  # half-points
    rPr.append(sz_el)

    r_el = OxmlElement("w:r")
    r_el.append(rPr)
    t_el = OxmlElement("w:t")
    t_el.text = display_text
    r_el.append(t_el)
    hl.append(r_el)
    paragraph._p.append(hl)
    return hl


def add_citation(paragraph, ref_numbers, size=8):
    """
    Append superscript citation numbers to a paragraph.

    ref_numbers : int or list[int]  — keys into REFERENCES dict
    Each number becomes a clickable hyperlink (if the ref has a URL).

    Example: add_citation(p, [1, 4])  →  appends  [1,4]  in superscript.
    """
    if isinstance(ref_numbers, int):
        ref_numbers = [ref_numbers]

    def _sup_run(text):
        r = paragraph.add_run(text)
        r.font.name = "Calibri"
        r.font.size = Pt(size)
        r.font.superscript = True
        return r

    _sup_run("[")
    for i, n in enumerate(ref_numbers):
        if i > 0:
            _sup_run(",")
        _, url = REFERENCES.get(n, ("", ""))
        add_hyperlink_run(paragraph, url, str(n), superscript=True, size=size)
    _sup_run("]")


def add_heading(doc, text, level=1):
    p = doc.add_heading(text, level=level)
    run = p.runs[0] if p.runs else p.add_run(text)
    run.font.name  = "Calibri"
    run.font.bold  = True
    run.font.size  = Pt(16) if level == 1 else Pt(13)
    run.font.color.rgb = RGBColor(0x1F, 0x49, 0x7D)
    p.paragraph_format.space_before = Pt(12)
    p.paragraph_format.space_after  = Pt(6)
    return p


def add_body(doc, text, italic=False, size=11, bold=False, color=None):
    p = doc.add_paragraph()
    run = p.add_run(text)
    run.font.name  = "Calibri"
    run.font.size  = Pt(size)
    run.font.italic = italic
    run.font.bold   = bold
    if color:
        run.font.color.rgb = color
    p.paragraph_format.space_after = Pt(4)
    return p


def add_page_break(doc):
    doc.add_page_break()


def make_table(doc, headers, rows, bold_row_idx=None):
    """Create a styled table. bold_row_idx: 0-based data row to bold."""
    n_cols = len(headers)
    table  = doc.add_table(rows=1 + len(rows), cols=n_cols)
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.LEFT

    # Header row
    hdr_cells = table.rows[0].cells
    for i, h in enumerate(headers):
        hdr_cells[i].text = h
        set_cell_bg(hdr_cells[i], "D9E1F2")
        for run in hdr_cells[i].paragraphs[0].runs:
            run.font.bold = True
            run.font.name = "Calibri"
            run.font.size = Pt(10)

    # Data rows
    for r_idx, row_data in enumerate(rows):
        cells = table.rows[r_idx + 1].cells
        bg = "EBF3FB" if r_idx % 2 == 0 else "FFFFFF"
        for c_idx, val in enumerate(row_data):
            cells[c_idx].text = str(val)
            set_cell_bg(cells[c_idx], bg)
            for run in cells[c_idx].paragraphs[0].runs:
                run.font.name = "Calibri"
                run.font.size = Pt(10)
                if bold_row_idx is not None and r_idx == bold_row_idx:
                    run.font.bold = True

    return table


def add_plot(doc, img_path, title, caption, source=""):
    """Insert a centered plot with bold title and italic caption."""
    p_title = doc.add_paragraph()
    p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p_title.add_run(title)
    run.font.bold  = True
    run.font.name  = "Calibri"
    run.font.size  = Pt(12)

    if os.path.exists(img_path):
        p_img = doc.add_paragraph()
        p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run_img = p_img.add_run()
        run_img.add_picture(img_path, width=Cm(15))
    else:
        fname = os.path.basename(img_path)
        add_body(doc, f"[Plot not found: {fname}]", italic=True,
                 color=RGBColor(0xC0, 0x00, 0x00))

    p_cap = doc.add_paragraph()
    p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run_cap = p_cap.add_run(caption)
    run_cap.font.italic = True
    run_cap.font.name   = "Calibri"
    run_cap.font.size   = Pt(9)
    if source:
        run_src = p_cap.add_run(f"  [Source: {source}]")
        run_src.font.italic = True
        run_src.font.name   = "Calibri"
        run_src.font.size   = Pt(8)
        run_src.font.color.rgb = RGBColor(0x70, 0x70, 0x70)

    p_cap.paragraph_format.space_after = Pt(10)


def setup_document():
    """Create document with margins, header, footer."""
    doc = Document()

    # Page size: letter
    section = doc.sections[0]
    section.page_width  = Inches(8.5)
    section.page_height = Inches(11)
    section.top_margin    = Inches(1)
    section.bottom_margin = Inches(1)
    section.left_margin   = Inches(1)
    section.right_margin  = Inches(1)

    # Header: document title left-aligned
    header = section.header
    hp = header.paragraphs[0]
    hp.text = "Transhumeral Body-Powered Prosthetic Arm — Simulation Report"
    hp.alignment = WD_ALIGN_PARAGRAPH.LEFT
    for run in hp.runs:
        run.font.name  = "Calibri"
        run.font.size  = Pt(9)
        run.font.color.rgb = RGBColor(0x70, 0x70, 0x70)

    # Footer: page number right-aligned
    footer = section.footer
    fp = footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    run_f = fp.add_run()
    run_f.font.name = "Calibri"
    run_f.font.size = Pt(9)
    fldChar1 = OxmlElement("w:fldChar")
    fldChar1.set(qn("w:fldCharType"), "begin")
    instrText = OxmlElement("w:instrText")
    instrText.text = "PAGE"
    fldChar2 = OxmlElement("w:fldChar")
    fldChar2.set(qn("w:fldCharType"), "end")
    run_f._r.append(fldChar1)
    run_f._r.append(instrText)
    run_f._r.append(fldChar2)

    return doc


# ── document sections ──────────────────────────────────────────────────

def build_cover(doc):
    for _ in range(6):
        doc.add_paragraph()

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("Transhumeral Body-Powered Prosthetic Arm")
    r.font.name = "Calibri"
    r.font.size = Pt(26)
    r.font.bold = True
    r.font.color.rgb = RGBColor(0x1F, 0x49, 0x7D)

    p2 = doc.add_paragraph()
    p2.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r2 = p2.add_run("Simulation Report")
    r2.font.name = "Calibri"
    r2.font.size = Pt(20)
    r2.font.bold = True
    r2.font.color.rgb = RGBColor(0x1F, 0x49, 0x7D)

    doc.add_paragraph()

    p3 = doc.add_paragraph()
    p3.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r3 = p3.add_run("Parametric Analysis for Sports Use (Badminton, Billiards, Shuffleboard)")
    r3.font.name   = "Calibri"
    r3.font.size   = Pt(14)
    r3.font.italic = True

    doc.add_paragraph()

    p4 = doc.add_paragraph()
    p4.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r4 = p4.add_run(f"Date: {date.today().strftime('%B %d, %Y')}")
    r4.font.name = "Calibri"
    r4.font.size = Pt(11)

    doc.add_paragraph()

    p_gh = doc.add_paragraph()
    p_gh.alignment = WD_ALIGN_PARAGRAPH.CENTER
    add_hyperlink_run(
        p_gh,
        GITHUB_REPO_URL,
        "Source code on GitHub",
        superscript=False,
        size=11,
        web_link_style=True,
    )

    doc.add_paragraph()

    note_lines = [
        "Primary sport use case: Badminton jump smash.",
        "Terminal device: TRS/Steeper JAWS Voluntary Opening Prehensor (NJAWS-TD).",
        "All physics models are quasi-static.",
    ]
    for line in note_lines:
        pn = doc.add_paragraph()
        pn.alignment = WD_ALIGN_PARAGRAPH.CENTER
        rn = pn.add_run(line)
        rn.font.name = "Calibri"
        rn.font.size = Pt(10)

    doc.add_paragraph()

    # Warning box (simulated with bold red text)
    pw = doc.add_paragraph()
    pw.alignment = WD_ALIGN_PARAGRAPH.CENTER
    rw = pw.add_run(
        "⚠  WARNING: This simulation contains unverified parameters. "
        "See Section 6 (Appendix) for flags."
    )
    rw.font.name  = "Calibri"
    rw.font.size  = Pt(11)
    rw.font.bold  = True
    rw.font.color.rgb = RGBColor(0xC0, 0x00, 0x00)

    add_page_break(doc)


def build_section1(doc):
    sys.path.insert(0, BASE)
    from config import CONFIG

    add_heading(doc, "1. What This Simulation Models")

    # Paragraph 1
    p1 = doc.add_paragraph()
    r = p1.add_run(
        "This simulation models the mechanical chain of a transhumeral (above-elbow) "
        "body-powered prosthetic arm from shoulder/scapular motion through a Bowden cable "
        "system to elbow flexion and prehensor operation. The primary design use case is "
        "the badminton jump smash, which imposes the highest mechanical demands across the "
        "target sports (badminton, billiards, shuffleboard, croquet, racquet sports). "
        "Smash joint moments are from Ramasamy et al. (2022)"
    )
    r.font.name = "Calibri"; r.font.size = Pt(11)
    add_citation(p1, 4)
    r2 = p1.add_run(" and elbow/wrist ROM requirements from Zhang et al. (2016)")
    r2.font.name = "Calibri"; r2.font.size = Pt(11)
    add_citation(p1, 7)
    r2.font.name = "Calibri"  # reset after citation
    p1.paragraph_format.space_after = Pt(4)

    # Paragraph 2
    p2 = doc.add_paragraph()
    r = p2.add_run(
        "The simulation is quasi-static: it computes forces and torques at snapshots of "
        "joint angle configurations, not across time. Dynamic effects (inertia, acceleration) "
        "during an actual smash stroke are NOT captured. Efficiency values validated against "
        "Ayub et al. (2016)"
    )
    r.font.name = "Calibri"; r.font.size = Pt(11)
    add_citation(p2, 1)
    r2 = p2.add_run(
        "; maximum user cable force limit from Smit et al. (2018)"
    )
    r2.font.name = "Calibri"; r2.font.size = Pt(11)
    add_citation(p2, 5)
    r3 = p2.add_run("; excursion benchmarks from NAP (2017)")
    r3.font.name = "Calibri"; r3.font.size = Pt(11)
    add_citation(p2, 3)
    r3.font.name = "Calibri"
    p2.paragraph_format.space_after = Pt(4)

    # Paragraph 3 — bullet list
    add_body(doc, "Key design decisions modeled:")
    icrc_mm = float(CONFIG["ICRC_length_reduction_mm"])
    icrc_cm = icrc_mm / 10.0
    bullets = [
        ("Single Bowden cable system (dual-function: elbow flexion + prehensor). "
         "Lift tab lever arm from Fryer (1992)", [2]),
        ("JAWS VO prehensor (spring-closes, no cable tension needed to maintain grip). "
         "Specs from TRS/Steeper", [6]),
        ("Toggleable ESAR wrist spring (Hooke's Law: τ = k·θ, E = ½k·θ²). "
         "Sized using Ramasamy et al. (2022)", [4]),
        ("Toggleable elbow bypass spring (gravity assist). Reference: Fryer & Michael (1992)", [2]),
        ("Optional constant-90° dual-pulley mode (team design concept)", []),
        ("Anthropometric segment lengths from De Leva (1996)", [9]),
        (f"Prosthetic EJC-to-tip length = (sound-side forearm + hand) − ICRC reduction "
         f"({icrc_mm:g} mm ≈ {icrc_cm:g} cm), per ICRC (2006) guidelines", [11]),
    ]
    for text, refs in bullets:
        pb = doc.add_paragraph(style="List Bullet")
        rb = pb.add_run(text)
        rb.font.name = "Calibri"; rb.font.size = Pt(11)
        if refs:
            add_citation(pb, refs)

    add_heading(doc, "Key inputs (current config.py)", level=2)
    add_body(
        doc,
        "Values below are read from the live CONFIG used for this report (including any "
        "derived geometry). Re-run sim.py / optimize.py after editing config.py.",
        italic=True,
        size=9,
    )
    _geom_rows = [
        ["sound_side_forearm_mm + sound_side_hand_mm (sound EJC→tip)",
         f"{CONFIG['sound_side_forearm_mm'] + CONFIG['sound_side_hand_mm']:.1f}", "mm"],
        ["ICRC_length_reduction_mm", f"{CONFIG['ICRC_length_reduction_mm']:.1f}", "mm"],
        ["prosthetic_total_length_mm (EJC→TD tip)", f"{CONFIG['prosthetic_total_length_mm']:.1f}", "mm"],
        ["prosthetic_forearm_tube_mm (EJC→wrist)", f"{CONFIG['prosthetic_forearm_tube_mm']:.1f}", "mm"],
        ["TD_length_mm", f"{CONFIG['TD_length_mm']:.1f}", "mm"],
        ["prosthetic_COM_from_elbow_mm", f"{CONFIG['prosthetic_COM_from_elbow_mm']:.1f}", "mm"],
        ["prosthetic_forearm_mass_kg", f"{CONFIG['prosthetic_forearm_mass_kg']:.2f}", "kg"],
        ["lift_tab_distance_mm", f"{CONFIG['lift_tab_distance_mm']:.1f}", "mm"],
        ["user_body_mass_kg", f"{CONFIG['user_body_mass_kg']:.1f}", "kg"],
    ]
    make_table(doc, ["Quantity", "Value", "Units"], _geom_rows)

    add_page_break(doc)


def build_section2(doc):
    add_heading(doc, "2. Validation Results")

    # Import and run validation
    sys.path.insert(0, BASE)
    from config import CONFIG
    from validation import run_all_validations

    results = run_all_validations(copy.deepcopy(CONFIG))

    headers = ["Test Name", "Result", "Value", "Target", "Notes"]
    rows = []
    for r in results:
        status = r["status"]
        name   = r["name"]
        value  = r.get("value", "")
        target = r.get("target", "")

        # Format value
        try:
            val_str = f"{float(value):.4f}"
        except (TypeError, ValueError):
            val_str = str(value)

        # Notes: extract from msg beyond the standard prefix
        msg = r.get("msg", "")
        # Use first meaningful sentence after the standard prefix
        parts = msg.split("--")
        notes = parts[-1].strip() if len(parts) > 1 else ""
        if len(notes) > 120:
            notes = notes[:117] + "..."

        rows.append([name, f"({status})", val_str, str(target), notes])

    table = make_table(doc, headers, rows)

    # Color the result column text by status
    for r_idx, r in enumerate(results):
        cell = table.rows[r_idx + 1].cells[1]
        for para in cell.paragraphs:
            for run in para.runs:
                if r["status"] == "PASS":
                    run.font.color.rgb = RGBColor(0x00, 0x70, 0x00)
                elif r["status"] == "FAIL":
                    run.font.color.rgb = RGBColor(0xC0, 0x00, 0x00)
                else:
                    run.font.color.rgb = RGBColor(0xBF, 0x86, 0x00)

    doc.add_paragraph()
    n_warn = sum(1 for r in results if r["status"] == "WARN")
    n_fail = sum(1 for r in results if r["status"] == "FAIL")
    if n_warn:
        add_body(
            doc,
            f"{n_warn} WARN result(s) flag items that could not be verified against primary "
            "literature sources. See config.py comments and Section 6 (Appendix).",
            italic=True,
        )
    if n_fail:
        add_body(
            doc,
            f"{n_fail} FAIL result(s): review the table above before trusting downstream outputs.",
            italic=True,
            color=RGBColor(0xC0, 0x00, 0x00),
        )
    add_page_break(doc)


def build_section3(doc):
    sys.path.insert(0, BASE)
    from config import CONFIG
    c = CONFIG

    add_heading(doc, "3. Simulation Plots")
    add_body(
        doc,
        "Figure PNGs are whatever was last written by sim.py to ./output/. Captions and "
        "Section 1.1 use the current config.py. Re-run sim.py after changing parameters so "
        "curves match the text.",
        italic=True,
        size=9,
    )

    eff_gain_pct = float(c["validation_efficiency_gain_15_to_60_deg"]) * 100.0
    max_user_n = float(c["validation_max_user_cable_force_N"])
    wrist_ext_nm = float(c["badminton_wrist_extension_moment_Nm"])
    elbow_rom_max = float(c["elbow_ROM_deg_max"])
    badminton_elbow_rom = float(c["badminton_elbow_ROM_required_deg"])
    bm_elbow_m = float(c["badminton_elbow_flexion_moment_Nm"])
    bm_elbow_sd = float(c["badminton_elbow_moment_SD_Nm"])
    spring_nat_deg = float(c["elbow_spring_natural_angle_deg"])

    # Each plot: file, title, caption, source_label, refs (list of ref numbers)
    plots = [
        {
            "file":    "plot1_cable_efficiency.png",
            "title":   "Plot 1 — Cable Transmission Efficiency vs Shoulder Flexion",
            "caption": (
                "Shows how much of the user's shoulder effort survives Bowden cable friction "
                "and reaches the elbow. Higher shoulder flexion straightens the cable path, "
                f"reducing friction losses. Ayub et al. (2016) report ~{eff_gain_pct:.0f}% gain "
                "in grip efficiency from 15° to 60° (stored in config as the validation target); "
                "Section 2 notes how the quasi-static model maps onto that benchmark."
            ),
            "source": "Ayub et al. 2016",
            "refs":   [1],
        },
        {
            "file":    "plot2_elbow_torque.png",
            "title":   "Plot 2 — Elbow Torque vs Joint Angle",
            "caption": (
                "Torque at the elbow joint across the full ROM for different lift tab "
                "distances. The shaded band is the badminton elbow-flexion moment from config "
                f"({bm_elbow_m:.2f} ± {bm_elbow_sd:.2f} Nm, Ramasamy 2022). "
                "Curves must stay above the gravity torque line (dashed) to be operable. "
                "Constant-90° dual-pulley mode (dashed curves) maximises torque but removes "
                "proprioceptive feedback."
            ),
            "source": "Fryer 1992 (lift tab); Ramasamy 2022 (badminton req)",
            "refs":   [2, 4],
        },
        {
            "file":    "plot3_tension_vs_load.png",
            "title":   "Plot 3 — Required Cable Tension vs Held Load",
            "caption": (
                "Shows how much shoulder pull force is needed to hold a load at the prehensor "
                f"at different elbow angles. The arm must stay below the {max_user_n:.0f} N user "
                "capacity line (Smit et al. 2018; value in config) at all operating conditions."
            ),
            "source": "Smit et al. 2018 (max force)",
            "refs":   [5],
        },
        {
            "file":    "plot4_wrist_ESAR.png",
            "title":   "Plot 4 — ESAR Wrist Spring",
            "caption": (
                "Energy stored and torque generated by the ESAR wrist spring across the full "
                "wrist ROM. Spring sized to resist peak wrist extension moment during badminton "
                f"smash ({wrist_ext_nm:.2f} Nm from Ramasamy 2022, as entered in config). "
                "Energy stored in backswing returns at impact."
            ),
            "source": "Ramasamy et al. 2022",
            "refs":   [4],
        },
        {
            "file":    "plot5_ROM_vs_lift_tab.png",
            "title":   "Plot 5 — Elbow ROM vs Lift Tab Distance",
            "caption": (
                "Fundamental design tradeoff: longer lift tab → more torque but less ROM per mm "
                f"of excursion. Design must meet both the {elbow_rom_max:.0f}° modeled elbow ROM "
                f"ceiling and the {badminton_elbow_rom:.1f}° badminton minimum (Zhang et al. 2016) "
                "simultaneously."
            ),
            "source": "NAP NBK453290; Zhang et al. 2016",
            "refs":   [3, 7],
        },
        {
            "file":    "plot6_excursion_budget.png",
            "title":   "Plot 6 — Cable Excursion Budget",
            "caption": (
                "Shows whether the user's shoulder motion can generate enough cable travel "
                "for both full elbow flexion AND prehensor operation. Green line shows "
                "maximum available excursion at optimal posture. Bars above the green line "
                "indicate the design is not operable at that configuration."
            ),
            "source": "NAP NBK453290",
            "refs":   [3],
        },
        {
            "file":    "plot7_spring_toggle.png",
            "title":   "Plot 7 — Elbow Spring Toggle",
            "caption": (
                "Cable tension savings from the elbow bypass spring (Fryer & Michael 1992). "
                "Shaded area is the tension reduction at each elbow angle. Spring assists "
                f"most near its natural angle ({spring_nat_deg:.0f}°) and may resist motion at extremes."
            ),
            "source": "Fryer & Michael 1992",
            "refs":   [2],
        },
        {
            "file":    "plot8_compliant_cable.png",
            "title":   "Plot 8 — Compliant Cable Effect",
            "caption": (
                "Position error (grip control loss) as cable stiffness decreases. A rigid "
                "steel Bowden cable has near-zero error. Elastic cables store energy but lose "
                "position precision — informs whether a compliant cable is worth the tradeoff."
            ),
            "source": "Engineering estimate",
            "refs":   [],
        },
        {
            "file":    "plot9_sport_heatmap.png",
            "title":   "Plot 9 — Sport-Specific Heatmaps",
            "caption": (
                "Required cable tension across shoulder flexion angles and lift tab distances "
                "for badminton, billiards, and general ADL. Stars mark minimum-effort "
                "configuration per sport. Badminton requires higher shoulder flexion than "
                "billiards for optimal operation."
            ),
            "source": "Composite: Ayub 2016; Ramasamy 2022",
            "refs":   [1, 4],
        },
        {
            "file":    "plot10_badminton_smash.png",
            "title":   "Plot 10 — Badminton Smash Contact — Torque vs Lift Tab Distance",
            "caption": (
                "Primary design plot. Elbow torque at racket-shuttlecock contact as a function "
                "of lift tab distance. Shaded band is the literature requirement (Ramasamy 2022). "
                "Minimum viable lift tab distance is where the curve first enters the shaded band."
            ),
            "source": "Ramasamy et al. 2022; Zhang et al. 2016",
            "refs":   [4, 7],
        },
    ]

    for plot in plots:
        img_path = os.path.join(OUT, plot["file"])

        # Title
        p_title = doc.add_paragraph()
        p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r_t = p_title.add_run(plot["title"])
        r_t.font.bold = True; r_t.font.name = "Calibri"; r_t.font.size = Pt(12)

        # Image
        if os.path.exists(img_path):
            p_img = doc.add_paragraph()
            p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p_img.add_run().add_picture(img_path, width=Cm(15))
        else:
            add_body(doc, f"[Plot not found: {os.path.basename(img_path)}]",
                     italic=True, color=RGBColor(0xC0, 0x00, 0x00))

        # Caption with inline citations
        p_cap = doc.add_paragraph()
        p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r_cap = p_cap.add_run(plot["caption"])
        r_cap.font.italic = True; r_cap.font.name = "Calibri"; r_cap.font.size = Pt(9)
        if plot["refs"]:
            add_citation(p_cap, plot["refs"])

        # Source annotation
        if plot.get("source"):
            r_src = p_cap.add_run(f"  [Source: {plot['source']}]")
            r_src.font.italic = True; r_src.font.name = "Calibri"
            r_src.font.size = Pt(8)
            r_src.font.color.rgb = RGBColor(0x70, 0x70, 0x70)

        p_cap.paragraph_format.space_after = Pt(10)
        add_page_break(doc)


def build_section4(doc):
    add_heading(doc, "4. Optimization Results — Badminton")
    add_heading(doc, "Optimal Parameters for Badminton Jump Smash", level=2)

    json_path = os.path.join(OUT, "optimization_results.json")
    if not os.path.exists(json_path):
        add_body(doc, "[optimization_results.json not found — re-run optimize.py]",
                 italic=True, color=RGBColor(0xC0, 0x00, 0x00))
        return

    with open(json_path) as f:
        data = json.load(f)

    best_mode   = data.get("badminton_best_mode", "N/A")
    best_score  = data.get("badminton_score", 0)
    bad_params  = data.get("badminton_params", {})
    spec_params = data.get("spec_params", {})

    add_body(doc, f"Best cable mode: {best_mode}   |   Composite score: {best_score:.4f}")

    # Default values from live CONFIG (must match config.py when report is built)
    sys.path.insert(0, BASE)
    from config import CONFIG
    param_meta = {
        "lift_tab_distance_mm": (
            f"{CONFIG['lift_tab_distance_mm']:.1f}",
            "mm",
            "Fryer 1992",
        ),
        "wrist_spring_stiffness_Nm_per_rad": (
            f"{CONFIG['wrist_spring_stiffness_Nm_per_rad']:.1f}",
            "Nm/rad",
            "Ramasamy 2022 (sized)",
        ),
        "elbow_spring_stiffness_Nm_per_rad": (
            f"{CONFIG['elbow_spring_stiffness_Nm_per_rad']:.1f}",
            "Nm/rad",
            "ESTIMATE",
        ),
        "harness_attachment_y_mm": (
            f"{CONFIG['harness_attachment_y_mm']:.1f}",
            "mm",
            "Anthropometric estimate",
        ),
        "shoulder_to_cable_moment_arm_mm": (
            f"{CONFIG['shoulder_to_cable_moment_arm_mm']:.1f}",
            "mm",
            "Geometric estimate",
        ),
    }

    headers = ["Parameter", "Default Value", "Optimized Value", "Units", "Source"]
    rows = []
    for k, (default, units, source) in param_meta.items():
        opt_val = f"{bad_params.get(k, 'N/A'):.2f}" if k in bad_params else "N/A"
        rows.append([k.replace("_", " "), default, opt_val, units, source])
    make_table(doc, headers, rows)

    doc.add_paragraph()
    add_body(doc, "Composite score components:")
    bm_elbow_nm = float(CONFIG["badminton_elbow_flexion_moment_Nm"])
    badminton_rom = float(CONFIG["badminton_elbow_ROM_required_deg"])
    max_user_n = float(CONFIG["validation_max_user_cable_force_N"])
    components = [
        (
            "Elbow torque ratio (w=0.30)",
            f"Torque delivered / badminton target torque ({bm_elbow_nm:.2f} Nm from config)",
        ),
        ("Wrist energy ratio (w=0.30)", "ESAR spring energy / target wrist energy"),
        ("Grip efficiency (w=0.20)",    "Prehensor grip force / cable input force"),
        (
            "ROM coverage (w=0.10)",
            f"Elbow ROM / required ROM ({badminton_rom:.1f}° from config)",
        ),
        (
            "Tension penalty (w=0.10)",
            f"SUBTRACTED: cable tension / max user capacity ({max_user_n:.0f} N from config)",
        ),
    ]
    for comp, desc in components:
        p = doc.add_paragraph(style="List Bullet")
        r1 = p.add_run(comp + ": ")
        r1.font.bold = True
        r1.font.name = "Calibri"
        r1.font.size = Pt(10)
        r2 = p.add_run(desc)
        r2.font.name = "Calibri"
        r2.font.size = Pt(10)

    doc.add_paragraph()
    add_body(doc,
        "Note: Optimization is quasi-static. Dynamic smash performance may differ.",
        italic=True)

    # Spec optimizer note
    spec_tension = data.get("spec_min_tension_N", None)
    if spec_tension is not None and spec_tension > 1000:
        add_body(doc,
            f"Note: Spec optimizer reported minimum tension = {spec_tension:.0f} N. "
            "This value is likely from a cached run with the old sweep starting at 1° "
            "(near-zero angle singularity). Re-run optimize.py to get the corrected value "
            "(expected ~30–60 N).",
            italic=True, color=RGBColor(0xBF, 0x86, 0x00))

    add_page_break(doc)


def build_section5(doc):
    add_heading(doc, "5. Sport Comparison Table")

    # Try CSV first, then fall back to JSON
    csv_path  = os.path.join(OUT, "sport_comparison.csv")
    json_path = os.path.join(OUT, "optimization_results.json")

    sport_data = None
    source_note = ""

    if os.path.exists(csv_path):
        try:
            import csv
            with open(csv_path, newline="") as f:
                reader = csv.DictReader(f)
                sport_data = {row[reader.fieldnames[0]]: row for row in reader}
            source_note = "Source: output/sport_comparison.csv"
        except Exception:
            sport_data = None

    if sport_data is None and os.path.exists(json_path):
        with open(json_path) as f:
            all_data = json.load(f)
        sport_data = all_data.get("sport_comparison", {})
        source_note = "Source: output/optimization_results.json"

    if not sport_data:
        add_body(doc, "[Sport comparison data not found — re-run optimize.py]",
                 italic=True, color=RGBColor(0xC0, 0x00, 0x00))
        return

    add_body(doc, source_note, italic=True, size=9)

    headers = ["Sport", "Cable Tension (N)", "Elbow ROM (°)", "Wrist Spring Energy (J)", "Spec Met?"]
    rows = []
    badminton_idx = None
    for idx, (sport, d) in enumerate(sport_data.items()):
        tension  = d.get("tension_N",      d.get("tension", "N/A"))
        rom      = d.get("elbow_ROM_deg",  d.get("elbow_ROM", "N/A"))
        energy   = d.get("wrist_energy_J", d.get("wrist_energy", "N/A"))
        specs    = d.get("specs",          "N/A")
        try:   tension = f"{float(tension):.1f}"
        except: pass
        try:   rom     = f"{float(rom):.1f}"
        except: pass
        try:   energy  = f"{float(energy):.3f}"
        except: pass
        rows.append([sport.capitalize(), tension, rom, energy, specs])
        if sport.lower() == "badminton":
            badminton_idx = idx

    make_table(doc, headers, rows, bold_row_idx=badminton_idx)

    doc.add_paragraph()
    add_body(doc,
        "All sports use JAWS VO prehensor. Wrist spring engaged only for badminton "
        "and racquet sports. Billiards and shuffleboard: wrist locked.",
        italic=True)
    add_page_break(doc)


def build_section6(doc):
    sys.path.insert(0, BASE)
    from config import CONFIG

    add_heading(doc, "6. Appendix — Unverified Parameters & Flags")
    add_body(doc,
        "The following parameters require verification before the simulation "
        "results should be used for clinical or engineering decisions.")

    td_mass_g = float(CONFIG["TD_mass_kg"]) * 1000.0
    headers = ["Parameter", "Issue", "What to Do"]
    rows = [
        ["spec_force_transfer_pct_BW",
         "Origin unknown, not found in prosthetics literature searched",
         "Clarify meaning with team before using in calculations"],
        ["TD_open_excursion_mm",
         "Based on hook (VO hook) literature data, NOT JAWS-specific",
         "Contact TRS/Fillauer for JAWS specification sheet"],
        ["TD_open_force_range_N",
         "Based on hook literature data, NOT JAWS-specific",
         "Contact TRS/Fillauer for JAWS force specification"],
        ["elbow_spring_stiffness_Nm_per_rad",
         "Engineering estimate, no primary citation found",
         "Sensitivity analysis performed in sim; verify with manufacturer"],
        ["grip_force_target_badminton_N",
         "Estimate only, no sport-specific body-powered TD measurement exists",
         "Experimental verification needed; consider grip tape friction test"],
        ["cable_friction_coeff",
         "Value attributed via Ayub 2016, who cite LeBlanc 1990 — not read directly",
         "Verify LeBlanc 1990 source; check if value applies to Bowden cable type"],
        ["prosthetic_forearm_mass_kg (shell + wrist)",
         f"JAWS prehensor mass in config ({td_mass_g:.0f} g from TRS spec sheet). Forearm shell "
         "and wrist unit masses are estimates",
         "Weigh physical components or obtain CAD mass properties from manufacturer"],
        ["harness_attachment_y_mm",
         "Needs anthropometric verification for user",
         "Measure from physical fitting; may vary significantly between users"],
        ["residual_limb_fraction",
         "Clinical convention used, no primary citation for this specific value",
         "Confirm with prosthetist; varies with amputation level"],
    ]
    make_table(doc, headers, rows)
    add_page_break(doc)


def build_section7(doc):
    add_heading(doc, "7. Bibliography")
    add_body(doc,
        "All citations are in APA 7th edition format. "
        "VERIFIED = directly read by simulation author. "
        "UNVERIFIED = cited via secondary source. "
        "DOIs and URLs are clickable hyperlinks.",
        italic=True, size=9)
    doc.add_paragraph()

    # Each entry: (ref_number, body_text_before_url, url, body_text_after_url, status)
    # body_text_before_url ends just before the DOI/URL; url is the clickable part.
    citations = [
        (1,
         "Ayub, R., Villarreal, D., & Gao, F. (2016). Evaluation of transradial body-powered "
         "prostheses using a robotic simulator. Prosthetics and Orthotics International, 41(2). ",
         "https://doi.org/10.1177/0309364616650077",
         "",
         "[VERIFIED]"),
        (2,
         "Fryer, C. M. (1992). Upper-limb prosthetics: Harnessing and controls for body-powered "
         "devices. In H. K. Bowker & J. W. Michael (Eds.), Atlas of limb prosthetics: Surgical, "
         "prosthetic, and rehabilitation principles (2nd ed., Chapter 6B). American Academy of "
         "Orthopaedic Surgeons. ",
         "http://www.oandplibrary.org/alp/chap06-02.asp",
         "",
         "[VERIFIED]"),
        (3,
         "National Academies of Sciences, Engineering, and Medicine. (2017). "
         "Upper-extremity prostheses. In The promise of assistive technology to enhance activity "
         "and work participation (Chapter 4). National Academies Press. ",
         "https://www.ncbi.nlm.nih.gov/books/NBK453290/",
         "",
         "[VERIFIED]"),
        (4,
         "Ramasamy, Y., Sundar, V., Usman, J., Razman, R., Towler, H., & King, M. A. (2022). "
         "Relationships between racket arm joint moments and racket head speed during the badminton "
         "jump smash performed by elite male Malaysian players. Applied Sciences, 12(2), 880. ",
         "https://doi.org/10.3390/app12020880",
         "",
         "[VERIFIED]"),
        (5,
         "Smit, G., Plettenburg, D. H., & van der Helm, F. C. T. (2018). Fatigue-free operation "
         "of most body-powered prostheses not feasible for majority of users with trans-radial "
         "deficiency. Journal of Rehabilitation and Assistive Technologies Engineering, 5, 1-10. ",
         "https://www.ncbi.nlm.nih.gov/pmc/articles/PMC5808823/",
         "",
         "[VERIFIED]"),
        (6,
         "Steeper Group / TRS Prosthetics. (n.d.). TRS prosthetic solutions range: Grip prehensors "
         "ordering information [Product specification document]. Steeper Group. Retrieved May 2026. "
         "[Physical file: TRS-Grip-Prehensors-Ordering-Information_1.pdf — no public URL]",
         "",
         "",
         "[VERIFIED — physical document]"),
        (None,
         "Waddell, D. B., & Gowitzke, B. A. (2000). Biomechanical principles applied to badminton "
         "power strokes. In Proceedings of XVIII International Symposium on Biomechanics in Sports. "
         "Hong Kong. [Conference proceedings — no DOI]",
         "",
         "",
         "[UNVERIFIED — cited via secondary source]"),
        (7,
         "Zhang, Z., Li, S., Wan, B., Visentin, P., Jiang, Q., Dyck, M., Li, H., & Shan, G. (2016). "
         "The influence of X-factor (trunk rotation) and experience on the quality of the badminton "
         "forehand smash. Journal of Human Kinetics, 53, 9-22. ",
         "https://doi.org/10.1515/hukin-2016-0006",
         "",
         "[VERIFIED]"),
        (9,
         "De Leva, P. (1996). Adjustments to Zatsiorsky-Seluyanov's segment inertia parameters. "
         "Journal of Biomechanics, 29(9), 1223-1230. ",
         "https://doi.org/10.1016/0021-9290(96)00011-2",
         "",
         "[VERIFIED]"),
        (11,
         "International Committee of the Red Cross, Physical Rehabilitation Programme. (2006). "
         "Trans-humeral prosthesis: Manufacturing guidelines. ICRC. ",
         "https://www.icrc.org/sites/default/files/external/doc/en/assets/files/other/eng-trans-humeral.pdf",
         " — Direct quote (Assembly section, p.8): \"The length of the forearm, including the hook, "
         "should be 1 to 2 cm shorter than the sound side.\"",
         "[VERIFIED]"),
    ]

    for seq, (ref_num, before, url, after, status) in enumerate(citations, 1):
        p = doc.add_paragraph()
        p.paragraph_format.left_indent = Cm(0.5)
        p.paragraph_format.space_after = Pt(6)

        # Number (bold)
        r_num = p.add_run(f"{seq}. ")
        r_num.font.bold = True
        r_num.font.name = "Calibri"
        r_num.font.size = Pt(10)

        # Body text before URL
        r_before = p.add_run(before)
        r_before.font.name = "Calibri"
        r_before.font.size = Pt(10)

        # Clickable URL (if present)
        if url:
            add_hyperlink_run(p, url, url, size=10)

        # Body text after URL (rare)
        if after:
            r_after = p.add_run(after)
            r_after.font.name = "Calibri"
            r_after.font.size = Pt(10)

        # Status badge
        r_status = p.add_run("  " + status)
        r_status.font.name   = "Calibri"
        r_status.font.size   = Pt(9)
        r_status.font.italic = True
        r_status.font.color.rgb = (
            RGBColor(0x00, 0x70, 0x00)
            if "VERIFIED" in status and "UN" not in status
            else RGBColor(0xBF, 0x86, 0x00)
        )


# ── main ───────────────────────────────────────────────────────────────

if __name__ == "__main__":
    print("Building prosthetic arm simulation report...")

    doc = setup_document()

    print("  Cover page...")
    build_cover(doc)

    print("  Section 1: What This Simulation Models...")
    build_section1(doc)

    print("  Section 2: Validation Results...")
    build_section2(doc)

    print("  Section 3: Plots (10 plots)...")
    build_section3(doc)

    print("  Section 4: Badminton Optimization Results...")
    build_section4(doc)

    print("  Section 5: Sport Comparison Table...")
    build_section5(doc)

    print("  Section 6: Appendix — Unverified Parameters...")
    build_section6(doc)

    print("  Section 7: Bibliography...")
    build_section7(doc)

    out_path = save_report_docx(doc, OUT, "prosthetic_arm_report.docx")
    rel = os.path.relpath(out_path, BASE)
    print(f"\nReport saved to {rel}")

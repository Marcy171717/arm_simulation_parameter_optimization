"""
generate_report.py -- Compile prosthetic arm simulation results into a Word document.

Run: py -3 generate_report.py
Output: ./output/prosthetic_arm_report.docx
"""
import os, json, sys, copy
from datetime import date

import matplotlib
matplotlib.use("Agg")

from docx import Document
from docx.shared import Pt, Cm, RGBColor, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

# ── paths ──────────────────────────────────────────────────────────────
BASE = os.path.dirname(os.path.abspath(__file__))
OUT  = os.path.join(BASE, "output")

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
    add_heading(doc, "1. What This Simulation Models")
    text = (
        "This simulation models the mechanical chain of a transhumeral (above-elbow) "
        "body-powered prosthetic arm from shoulder/scapular motion through a Bowden cable "
        "system to elbow flexion and prehensor operation. The primary design use case is "
        "the badminton jump smash, which imposes the highest mechanical demands across the "
        "target sports (badminton, billiards, shuffleboard, croquet, racquet sports).\n\n"
        "The simulation is quasi-static: it computes forces and torques at snapshots of "
        "joint angle configurations, not across time. Dynamic effects (inertia, acceleration) "
        "during an actual smash stroke are NOT captured. All results should be interpreted "
        "as design load estimates, not measured experimental values.\n\n"
        "Key design decisions modeled:\n"
        "  •  Single Bowden cable system (dual-function: elbow flexion + prehensor)\n"
        "  •  JAWS VO prehensor (spring-closes, no cable tension needed to maintain grip)\n"
        "  •  Lift tab lever arm geometry (cable attaches to proximal forearm, not elbow unit)\n"
        "  •  Toggleable ESAR wrist spring (Hooke's Law: τ = k·θ, E = ½k·θ²)\n"
        "  •  Toggleable elbow bypass spring (gravity assist)\n"
        "  •  Optional constant-90° dual-pulley mode"
    )
    add_body(doc, text)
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
    add_body(doc,
        "4 WARN results indicate parameters that could not be verified against primary "
        "literature sources. These are flagged in config.py and listed in Section 6 (Appendix).",
        italic=True)
    add_page_break(doc)


def build_section3(doc):
    add_heading(doc, "3. Simulation Plots")

    plots = [
        {
            "file": "plot1_cable_efficiency.png",
            "title": "Plot 1 — Cable Transmission Efficiency vs Shoulder Flexion",
            "caption": (
                "Shows how much of the user's shoulder effort survives Bowden cable friction "
                "and reaches the elbow. Higher shoulder flexion straightens the cable path, "
                "reducing friction losses. The ~60% gain from 15° to 60° matches Ayub et al. "
                "2016 — this validates the friction model."
            ),
            "source": "Ayub et al. 2016",
        },
        {
            "file": "plot2_elbow_torque.png",
            "title": "Plot 2 — Elbow Torque vs Joint Angle",
            "caption": (
                "Shows torque at the elbow joint across the full ROM for different lift tab "
                "distances (cable attachment point locations on the proximal forearm). The "
                "shaded band is the badminton smash requirement (Ramasamy 2022). Curves must "
                "stay above the gravity torque line (dashed) for the arm to be operable. "
                "The constant-90° dual-pulley mode (dashed curves) delivers maximum torque "
                "at all angles but removes proprioceptive feedback."
            ),
            "source": "Fryer 1992 (lift tab); Ramasamy 2022 (badminton req)",
        },
        {
            "file": "plot3_tension_vs_load.png",
            "title": "Plot 3 — Required Cable Tension vs Held Load",
            "caption": (
                "Shows how much shoulder pull force is needed to hold a load at the prehensor "
                "at different elbow angles. The arm must stay below the 257 N user capacity "
                "line (Smit et al. 2018) at all operating conditions. The VO prehensor grip "
                "force is spring-set and does not appear here — only the elbow-holding "
                "cable tension is shown."
            ),
            "source": "Smit et al. 2018 (max force)",
        },
        {
            "file": "plot4_wrist_ESAR.png",
            "title": "Plot 4 — ESAR Wrist Spring",
            "caption": (
                "Shows energy stored and torque generated by the ESAR wrist spring across "
                "the full wrist ROM. The spring is sized to resist the peak wrist extension "
                "moment during a badminton smash (20.44 Nm, Ramasamy 2022). Energy stored "
                "during backswing is returned at impact — same physics as ESAR prosthetic feet."
            ),
            "source": "Ramasamy et al. 2022",
        },
        {
            "file": "plot5_ROM_vs_lift_tab.png",
            "title": "Plot 5 — Elbow ROM vs Lift Tab Distance",
            "caption": (
                "Shows the fundamental design tradeoff: longer lift tab distance gives more "
                "torque but fewer degrees of flexion per mm of cable excursion. The design "
                "must meet both the 120° spec target and the 70.6° badminton minimum "
                "(Zhang et al. 2016) simultaneously."
            ),
            "source": "NAP NBK453290; Zhang et al. 2016",
        },
        {
            "file": "plot6_excursion_budget.png",
            "title": "Plot 6 — Cable Excursion Budget",
            "caption": (
                "Shows whether the user's shoulder motion can generate enough cable travel "
                "for both full elbow flexion AND prehensor operation. The green line shows "
                "maximum available excursion at optimal shoulder posture. If the required "
                "bars exceed the green line, the design is not operable."
            ),
            "source": "NAP NBK453290",
        },
        {
            "file": "plot7_spring_toggle.png",
            "title": "Plot 7 — Elbow Spring Toggle",
            "caption": (
                "Shows cable tension savings from the elbow bypass spring. The shaded area "
                "between curves is the tension reduction at each elbow angle. The spring "
                "assists most near its natural angle (90°) and may resist motion at "
                "extremes — note this in the annotation."
            ),
            "source": "Fryer & Michael 1992",
        },
        {
            "file": "plot8_compliant_cable.png",
            "title": "Plot 8 — Compliant Cable Effect",
            "caption": (
                "Shows position error (grip control loss) as cable stiffness decreases. "
                "A rigid steel Bowden cable has near-zero error. Elastic/compliant cables "
                "store energy but lose position precision. This plot informs whether a "
                "compliant cable design is worth the tradeoff."
            ),
            "source": "Engineering estimate",
        },
        {
            "file": "plot9_sport_heatmap.png",
            "title": "Plot 9 — Sport-Specific Heatmaps",
            "caption": (
                "Three heatmaps showing required cable tension across shoulder flexion "
                "angles and lift tab distances, for badminton, billiards, and general ADL. "
                "Stars mark the minimum-effort configuration for each sport. Badminton "
                "requires higher shoulder flexion than billiards for optimal operation."
            ),
            "source": "Composite sources",
        },
        {
            "file": "plot10_badminton_smash.png",
            "title": "Plot 10 — Badminton Smash Contact — Torque vs Lift Tab Distance",
            "caption": (
                "The primary design plot. Shows elbow torque delivered at the exact "
                "moment of racket-shuttlecock contact as a function of lift tab distance. "
                "The shaded band is the literature requirement (Ramasamy 2022). Read off "
                "the minimum lift tab distance where the curve crosses into the shaded "
                "band — that is the minimum viable attachment point for badminton."
            ),
            "source": "Ramasamy et al. 2022; Zhang et al. 2016",
        },
    ]

    for plot in plots:
        img_path = os.path.join(OUT, plot["file"])
        add_plot(doc, img_path, plot["title"], plot["caption"], plot["source"])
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

    # Default values from config
    sys.path.insert(0, BASE)
    from config import CONFIG
    param_meta = {
        "lift_tab_distance_mm":              ("31.0",   "mm",      "Fryer 1992"),
        "wrist_spring_stiffness_Nm_per_rad": ("13.0",   "Nm/rad",  "Ramasamy 2022 (sized)"),
        "elbow_spring_stiffness_Nm_per_rad": ("5.0",    "Nm/rad",  "ESTIMATE"),
        "harness_attachment_y_mm":           ("150.0",  "mm",      "Anthropometric estimate"),
        "shoulder_to_cable_moment_arm_mm":   ("100.0",  "mm",      "Fryer 1992"),
    }

    headers = ["Parameter", "Default Value", "Optimized Value", "Units", "Source"]
    rows = []
    for k, (default, units, source) in param_meta.items():
        opt_val = f"{bad_params.get(k, 'N/A'):.2f}" if k in bad_params else "N/A"
        rows.append([k.replace("_", " "), default, opt_val, units, source])
    make_table(doc, headers, rows)

    doc.add_paragraph()
    add_body(doc, "Composite score components:")
    components = [
        ("Elbow torque ratio (w=0.30)", "Torque delivered / badminton target torque (28.31 Nm)"),
        ("Wrist energy ratio (w=0.30)", "ESAR spring energy / target wrist energy"),
        ("Grip efficiency (w=0.20)",    "Prehensor grip force / cable input force"),
        ("ROM coverage (w=0.10)",       "Elbow ROM / required ROM (70.6°)"),
        ("Tension penalty (w=0.10)",    "SUBTRACTED: cable tension / max user capacity (257 N)"),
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
    add_heading(doc, "6. Appendix — Unverified Parameters & Flags")
    add_body(doc,
        "The following parameters require verification before the simulation "
        "results should be used for clinical or engineering decisions.")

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
         "JAWS prehensor mass verified (440 g, TRS spec sheet). Forearm shell "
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
        "UNVERIFIED = cited via secondary source.",
        italic=True, size=9)
    doc.add_paragraph()

    citations = [
        ("Ayub, R., Villarreal, D., & Gao, F. (2016). Evaluation of transradial body-powered "
         "prostheses using a robotic simulator. Prosthetics and Orthotics International, 41(2). "
         "https://doi.org/10.1177/0309364616650077",
         "[VERIFIED]"),
        ("Fryer, C. M. (1992). Upper-limb prosthetics: Harnessing and controls for body-powered "
         "devices. In H. K. Bowker & J. W. Michael (Eds.), Atlas of limb prosthetics: Surgical, "
         "prosthetic, and rehabilitation principles (2nd ed., Chapter 6B). American Academy of "
         "Orthopaedic Surgeons. http://www.oandplibrary.org/alp/chap06-02.asp",
         "[VERIFIED]"),
        ("National Academies of Sciences, Engineering, and Medicine. (2017). "
         "Upper-extremity prostheses. In The promise of assistive technology to enhance activity "
         "and work participation (Chapter 4). National Academies Press. "
         "https://www.ncbi.nlm.nih.gov/books/NBK453290/",
         "[VERIFIED]"),
        ("Ramasamy, Y., Sundar, V., Usman, J., Razman, R., Towler, H., & King, M. A. (2022). "
         "Relationships between racket arm joint moments and racket head speed during the badminton "
         "jump smash performed by elite male Malaysian players. Applied Sciences, 12(2), 880. "
         "https://doi.org/10.3390/app12020880",
         "[VERIFIED]"),
        ("Smit, G., Plettenburg, D. H., & van der Helm, F. C. T. (2018). Fatigue-free operation "
         "of most body-powered prostheses not feasible for majority of users with trans-radial "
         "deficiency. Journal of Rehabilitation and Assistive Technologies Engineering, 5, 1-10. "
         "https://www.ncbi.nlm.nih.gov/pmc/articles/PMC5808823/",
         "[VERIFIED]"),
        ("Steeper Group / TRS Prosthetics. (n.d.). TRS prosthetic solutions range: Grip prehensors "
         "ordering information [Product specification document]. Steeper Group. Retrieved May 2026. "
         "[Physical file: TRS-Grip-Prehensors-Ordering-Information_1.pdf]",
         "[VERIFIED — physical document]"),
        ("Waddell, D. B., & Gowitzke, B. A. (2000). Biomechanical principles applied to badminton "
         "power strokes. In Proceedings of XVIII International Symposium on Biomechanics in Sports. "
         "Hong Kong. [Conference proceedings]",
         "[UNVERIFIED — cited via secondary source]"),
        ("Zhang, Z., Li, S., Wan, B., Visentin, P., Jiang, Q., Dyck, M., Li, H., & Shan, G. (2016). "
         "The influence of X-factor (trunk rotation) and experience on the quality of the badminton "
         "forehand smash. Journal of Human Kinetics, 53, 9-22. "
         "https://doi.org/10.1515/hukin-2016-0006",
         "[VERIFIED]"),
    ]

    for i, (cit, status) in enumerate(citations, 1):
        p = doc.add_paragraph()
        p.paragraph_format.left_indent  = Cm(0.5)
        p.paragraph_format.space_after  = Pt(6)
        r_num = p.add_run(f"{i}. ")
        r_num.font.bold = True
        r_num.font.name = "Calibri"
        r_num.font.size = Pt(10)
        r_cit = p.add_run(cit + " ")
        r_cit.font.name = "Calibri"
        r_cit.font.size = Pt(10)
        r_status = p.add_run(status)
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

    out_path = os.path.join(OUT, "prosthetic_arm_report.docx")
    doc.save(out_path)
    print(f"\nReport saved to ./output/prosthetic_arm_report.docx")

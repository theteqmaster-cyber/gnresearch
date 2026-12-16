#!/usr/bin/env python3
"""
Generate a clean, dignified, black-and-white print-optimized, 100% editable 3-page
Word (.docx) Funeral Programme for Mrs Mable Mudzembwe nee Kasekera.

Designed for crisp A4 2-pages-per-sheet printing (clear typography, high contrast,
economical charcoal accents, zero overlapping floating boxes).
"""
from pathlib import Path
import docx
from docx.shared import Mm, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import qn, nsdecls

ROOT = Path("/home/mphatic/Desktop/gnresearch/burial plan")
PORTRAIT = ROOT / "assets" / "portrait_uniform_clean.jpg"
DOCX_OUT = ROOT / "Mrs_Mable_Mudzembwe_Funeral_Programme.docx"

CHARCOAL = RGBColor(0x2B, 0x2B, 0x2B)
DARK_TEXT = RGBColor(0x2B, 0x2B, 0x2B)
MUTED = RGBColor(0x59, 0x59, 0x59)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)

FONT_SERIF = "Georgia"
FONT_SANS = "Liberation Sans"


MM_TO_DXA = 56.6929133858


def set_fixed_table_widths(table, col_widths_mm: list[float]):
    """Enforce exact column widths in both Microsoft Word and LibreOffice Writer."""
    dxa_widths = [int(round(w * MM_TO_DXA)) for w in col_widths_mm]
    total_dxa = sum(dxa_widths)

    tbl = table._tbl
    tblPr = tbl.tblPr

    for tag in ("w:tblW", "w:tblLayout"):
        old = tblPr.find(qn(tag))
        if old is not None:
            tblPr.remove(old)

    tblW = OxmlElement("w:tblW")
    tblW.set(qn("w:w"), str(total_dxa))
    tblW.set(qn("w:type"), "dxa")
    tblPr.append(tblW)

    tblLayout = OxmlElement("w:tblLayout")
    tblLayout.set(qn("w:type"), "fixed")
    tblPr.append(tblLayout)

    old_grid = tbl.find(qn("w:tblGrid"))
    if old_grid is not None:
        tbl.remove(old_grid)
    tblGrid = OxmlElement("w:tblGrid")
    for w_dxa in dxa_widths:
        gc = OxmlElement("w:gridCol")
        gc.set(qn("w:w"), str(w_dxa))
        tblGrid.append(gc)
    tblPr.addnext(tblGrid)

    for row in table.rows:
        for idx, w_dxa in enumerate(dxa_widths):
            cell = row.cells[idx]
            tcPr = cell._tc.get_or_add_tcPr()
            old_tcW = tcPr.find(qn("w:tcW"))
            if old_tcW is not None:
                tcPr.remove(old_tcW)
            tcW = OxmlElement("w:tcW")
            tcW.set(qn("w:w"), str(w_dxa))
            tcW.set(qn("w:type"), "dxa")
            tcPr.append(tcW)


def set_cell_shading(cell, fill_hex: str):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>')
    tcPr.append(shd)


def set_cell_margins(cell, top=60, bottom=60, left=120, right=120):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement("w:tcMar")
    for side, val in (("top", top), ("bottom", bottom), ("left", left), ("right", right)):
        node = OxmlElement(f"w:{side}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tcMar.append(node)
    tcPr.append(tcMar)


def set_table_borders(table, top="none", bottom="none", left="none", right="none", insideH="none", insideV="none"):
    tblPr = table._tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for side, spec in (("top", top), ("bottom", bottom), ("left", left), ("right", right), ("insideH", insideH), ("insideV", insideV)):
        el = OxmlElement(f"w:{side}")
        if spec == "none":
            el.set(qn("w:val"), "none")
        else:
            val, sz, color = spec
            el.set(qn("w:val"), val)
            el.set(qn("w:sz"), str(sz))
            el.set(qn("w:space"), "0")
            el.set(qn("w:color"), color)
        borders.append(el)
    tblPr.append(borders)


def set_cell_borders(cell, **sides):
    tcPr = cell._tc.get_or_add_tcPr()
    tcBorders = OxmlElement("w:tcBorders")
    for side, spec in sides.items():
        el = OxmlElement(f"w:{side}")
        if spec == "none":
            el.set(qn("w:val"), "none")
        else:
            val, sz, color = spec
            el.set(qn("w:val"), val)
            el.set(qn("w:sz"), str(sz))
            el.set(qn("w:space"), "0")
            el.set(qn("w:color"), color)
        tcBorders.append(el)
    tcPr.append(tcBorders)


def add_run(p, text: str, font=FONT_SANS, size=10.5, bold=False, italic=False, color=DARK_TEXT):
    r = p.add_run(text)
    r.font.name = font
    r.font.size = Pt(size)
    r.bold = bold
    r.italic = italic
    r.font.color.rgb = color
    return r


def add_divider(doc, style="single", sz=6, color="444444", space_before=4, space_after=4):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(space_before)
    p.paragraph_format.space_after = Pt(space_after)
    pPr = p._p.get_or_add_pPr()
    pBdr = parse_xml(
        f'<w:pBdr {nsdecls("w")}><w:bottom w:val="{style}" w:sz="{sz}" w:space="1" w:color="{color}"/></w:pBdr>'
    )
    pPr.append(pBdr)
    return p


def add_section_banner(doc, title: str, space_before=8, space_after=4):
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    set_fixed_table_widths(tbl, [178])
    cell = tbl.cell(0, 0)
    set_cell_shading(cell, "EAEAEA")
    set_cell_margins(cell, top=65, bottom=65, left=150, right=150)
    set_table_borders(tbl, top=("single", 6, "A6A6A6"), bottom=("single", 6, "A6A6A6"))
    p = cell.paragraphs[0]
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)
    add_run(p, title, font=FONT_SANS, size=9.8, bold=True, color=CHARCOAL)

    # Tiny spacer after banner
    sp = doc.add_paragraph()
    sp.paragraph_format.space_before = Pt(0)
    sp.paragraph_format.space_after = Pt(space_after)
    sp.paragraph_format.line_spacing = Pt(2)


def add_schedule_rows(doc, rows_data: list[tuple[str, list[tuple[str, str]]]], compact: bool = False):
    """
    rows_data: list of (time_label, [(bold_title, regular_detail), ...])
    Produces a clean, editable 2-column schedule table with subtle hairline row dividers.
    """
    tbl = doc.add_table(rows=len(rows_data), cols=2)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    set_table_borders(tbl, insideH=("single", 4, "DCDCDC"))
    set_fixed_table_widths(tbl, [35, 143])

    pad_v = 56 if compact else 82

    for idx, (time_lbl, items) in enumerate(rows_data):
        row = tbl.rows[idx]
        c0, c1 = row.cells[0], row.cells[1]
        c0.vertical_alignment = WD_ALIGN_VERTICAL.TOP
        c1.vertical_alignment = WD_ALIGN_VERTICAL.TOP
        set_cell_margins(c0, top=pad_v, bottom=pad_v, left=70, right=60)
        set_cell_margins(c1, top=pad_v, bottom=pad_v, left=90, right=70)

        p0 = c0.paragraphs[0]
        p0.paragraph_format.space_before = Pt(0)
        p0.paragraph_format.space_after = Pt(0)
        add_run(p0, time_lbl, font=FONT_SANS, size=9.8 if compact else 10.5, bold=True, color=CHARCOAL)

        for i_idx, (lead, detail) in enumerate(items):
            p = c1.paragraphs[0] if i_idx == 0 else c1.add_paragraph()
            p.paragraph_format.space_before = Pt(0 if i_idx == 0 else (3.0 if compact else 4.5))
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.14
            if lead:
                add_run(p, lead, font=FONT_SANS, size=10.2 if compact else 10.8, bold=True, color=DARK_TEXT)
            if detail:
                sep = "  •  " if lead else ""
                add_run(p, sep + detail, font=FONT_SANS, size=9.8 if compact else 10.2, bold=False, color=MUTED)
    return tbl


def add_running_header(doc):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(4)
    add_run(p, "Mrs Mable Mudzembwe née Kasekera  •  Matshobana United Methodist Church", font=FONT_SERIF, size=8.5, italic=True, color=MUTED)


def build():
    doc = docx.Document()

    # A4 portrait (ideal for 2-pages-per-sheet printing!)
    sec = doc.sections[0]
    sec.page_width = Mm(210)
    sec.page_height = Mm(297)
    sec.top_margin = Mm(13)
    sec.bottom_margin = Mm(13)
    sec.left_margin = Mm(16)
    sec.right_margin = Mm(16)

    # Subtle light-gray page border across all pages (ink-saving for 100+ B&W copies)
    sectPr = sec._sectPr
    pgBorders = parse_xml(
        f'<w:pgBorders {nsdecls("w")} w:offsetFrom="page">'
        '  <w:top w:val="single" w:sz="4" w:space="18" w:color="A6A6A6"/>'
        '  <w:bottom w:val="single" w:sz="4" w:space="18" w:color="A6A6A6"/>'
        '  <w:left w:val="single" w:sz="4" w:space="18" w:color="A6A6A6"/>'
        '  <w:right w:val="single" w:sz="4" w:space="18" w:color="A6A6A6"/>'
        '</w:pgBorders>'
    )
    sectPr.append(pgBorders)

    # ═══════════════════════════════════════════════════════════════════════════
    # PAGE 1 — MEMORIAL COVER: PORTRAIT IN UNIFORM + SUNRISE & SUNSET ONLY
    # ═══════════════════════════════════════════════════════════════════════════
    p_top = doc.add_paragraph()
    p_top.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_top.paragraph_format.space_before = Pt(14)
    p_top.paragraph_format.space_after = Pt(6)
    add_run(p_top, "I N   L O V I N G   M E M O R Y   O F", font=FONT_SANS, size=10.5, bold=True, color=MUTED)

    p_name = doc.add_paragraph()
    p_name.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_name.paragraph_format.space_before = Pt(2)
    p_name.paragraph_format.space_after = Pt(2)
    add_run(p_name, "Mrs Mable Mudzembwe", font=FONT_SERIF, size=27, bold=True, color=DARK_TEXT)

    p_nee = doc.add_paragraph()
    p_nee.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_nee.paragraph_format.space_before = Pt(0)
    p_nee.paragraph_format.space_after = Pt(8)
    add_run(p_nee, "née Kasekera", font=FONT_SERIF, size=15, italic=True, color=MUTED)

    p_ch = doc.add_paragraph()
    p_ch.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_ch.paragraph_format.space_before = Pt(0)
    p_ch.paragraph_format.space_after = Pt(12)
    add_run(p_ch, "United Methodist Church\n", font=FONT_SERIF, size=11, italic=True, color=MUTED)
    add_run(p_ch, "Matshobana United Methodist Church", font=FONT_SANS, size=11, bold=True, color=CHARCOAL)

    # Framed Uniform Portrait (clean 1x1 centered cell with symmetrical monochrome matting)
    pic_tbl = doc.add_table(rows=1, cols=1)
    pic_tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    pic_tbl.autofit = False
    set_fixed_table_widths(pic_tbl, [106])
    pc = pic_tbl.cell(0, 0)
    set_cell_margins(pc, top=140, bottom=140, left=0, right=0)
    set_cell_borders(
        pc,
        top=("double", 8, "242424"),
        bottom=("double", 8, "242424"),
        left=("double", 8, "242424"),
        right=("double", 8, "242424"),
    )
    pp = pc.paragraphs[0]
    pp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pp.paragraph_format.space_before = Pt(0)
    pp.paragraph_format.space_after = Pt(0)
    pp.paragraph_format.left_indent = Pt(0)
    pp.paragraph_format.right_indent = Pt(0)
    pp.add_run().add_picture(str(PORTRAIT), width=Mm(101))

    # Small spacer
    sp1 = doc.add_paragraph()
    sp1.paragraph_format.space_before = Pt(10)
    sp1.paragraph_format.space_after = Pt(0)

    # Sunrise & Sunset Box directly beneath the portrait (high contrast, clean & editable)
    ss_tbl = doc.add_table(rows=1, cols=2)
    ss_tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    ss_tbl.autofit = False
    set_fixed_table_widths(ss_tbl, [74, 74])
    set_table_borders(
        ss_tbl,
        top=("single", 8, "333333"),
        bottom=("single", 8, "333333"),
        left=("single", 8, "333333"),
        right=("single", 8, "333333"),
        insideV=("single", 6, "999999"),
    )
    for idx, (lbl, dt) in enumerate([("SUNRISE", "29-02-1950"), ("SUNSET", "07-12-2026")]):
        c = ss_tbl.cell(0, idx)
        set_cell_shading(c, "F4F4F4")
        set_cell_margins(c, top=110, bottom=110, left=100, right=100)
        p = c.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(2)
        add_run(p, lbl, font=FONT_SANS, size=9, bold=True, color=MUTED)
        p2 = c.add_paragraph()
        p2.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p2.paragraph_format.space_before = Pt(0)
        p2.paragraph_format.space_after = Pt(0)
        add_run(p2, dt, font=FONT_SERIF, size=14, bold=True, color=DARK_TEXT)

    # Scripture & Funeral Dates Footer on Cover
    p_scr = doc.add_paragraph()
    p_scr.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_scr.paragraph_format.space_before = Pt(18)
    p_scr.paragraph_format.space_after = Pt(3)
    add_run(p_scr, "“Precious in the sight of the Lord is the death of His saints.”", font=FONT_SERIF, size=12, italic=True, color=CHARCOAL)

    p_ref = doc.add_paragraph()
    p_ref.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_ref.paragraph_format.space_before = Pt(0)
    p_ref.paragraph_format.space_after = Pt(14)
    add_run(p_ref, "— Psalm 116 : 15", font=FONT_SANS, size=9.5, bold=True, color=MUTED)

    add_divider(doc, style="single", sz=6, color="666666", space_before=2, space_after=6)

    p_dates = doc.add_paragraph()
    p_dates.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_dates.paragraph_format.space_before = Pt(2)
    p_dates.paragraph_format.space_after = Pt(0)
    add_run(p_dates, "FUNERAL PROGRAMME\n", font=FONT_SANS, size=10, bold=True, color=CHARCOAL)
    add_run(p_dates, "Wednesday 9 December 2026  •  Thursday 10 December 2026", font=FONT_SANS, size=10, color=MUTED)

    # ═══════════════════════════════════════════════════════════════════════════
    # PAGE 2 — AT A GLANCE, WEDNESDAY EVENING & THURSDAY SERVICE + SPEECHES LIST
    # ═══════════════════════════════════════════════════════════════════════════
    doc.add_page_break()
    add_running_header(doc)

    # AT A GLANCE
    add_section_banner(doc, "AT A GLANCE", space_before=2, space_after=2)
    g_tbl = doc.add_table(rows=1, cols=1)
    g_tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    g_tbl.autofit = False
    set_fixed_table_widths(g_tbl, [178])
    gc = g_tbl.cell(0, 0)
    set_cell_shading(gc, "F5F5F5")
    set_cell_margins(gc, top=75, bottom=75, left=130, right=130)
    set_table_borders(g_tbl, top=("single", 4, "CCCCCC"), bottom=("single", 4, "CCCCCC"), left=("single", 4, "CCCCCC"), right=("single", 4, "CCCCCC"))
    gp1 = gc.paragraphs[0]
    gp1.paragraph_format.space_before = Pt(0)
    gp1.paragraph_format.space_after = Pt(3)
    add_run(gp1, "Wednesday 9 Dec:  ", font=FONT_SANS, size=9.8, bold=True, color=DARK_TEXT)
    add_run(gp1, "4:00 PM Collection of Body & Laying in State  •  6:00 PM Evening Service", font=FONT_SANS, size=9.8, color=MUTED)
    gp2 = gc.add_paragraph()
    gp2.paragraph_format.space_before = Pt(0)
    gp2.paragraph_format.space_after = Pt(0)
    add_run(gp2, "Thursday 10 Dec:  ", font=FONT_SANS, size=9.8, bold=True, color=DARK_TEXT)
    add_run(gp2, "8:00 AM Funeral Service at Matshobana UMC  •  11:00 AM Burial  •  Lunch & Speeches", font=FONT_SANS, size=9.8, color=MUTED)

    sp2 = doc.add_paragraph()
    sp2.paragraph_format.space_before = Pt(6)
    sp2.paragraph_format.space_after = Pt(0)
    sp2.paragraph_format.line_spacing = Pt(2)

    # WEDNESDAY 9 DECEMBER 2026
    add_section_banner(doc, "WEDNESDAY 9 DECEMBER 2026 — COLLECTION & EVENING SERVICE", space_before=4, space_after=2)
    add_schedule_rows(
        doc,
        [
            ("4:00 PM", [
                ("Collection of Body", "Family & church to gather"),
                ("Body Laying in State", "Body received and laid in state for viewing"),
            ]),
            ("6:00 PM", [
                ("Evening Service Begins", ""),
                ("Opening Prayer & Hymn", ""),
                ("Sermon / Word of Comfort", "Pastor, United Methodist Church"),
                ("Announcements", "Thursday arrangements"),
                ("Closing Prayer & Hymn", ""),
            ]),
        ],
        compact=True,
    )

    sp3 = doc.add_paragraph()
    sp3.paragraph_format.space_before = Pt(7)
    sp3.paragraph_format.space_after = Pt(0)
    sp3.paragraph_format.line_spacing = Pt(2)

    # THURSDAY 10 DECEMBER 2026
    add_section_banner(doc, "THURSDAY 10 DECEMBER 2026 — FUNERAL SERVICE  •  8:00 AM", space_before=4, space_after=1)
    p_venue = doc.add_paragraph()
    p_venue.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_venue.paragraph_format.space_before = Pt(0)
    p_venue.paragraph_format.space_after = Pt(4)
    add_run(p_venue, "Matshobana United Methodist Church  •  Service begins at 8:00 AM  •  MC: Jonathan Mudzembwe", font=FONT_SANS, size=9, italic=True, color=MUTED)

    add_schedule_rows(
        doc,
        [
            ("8:00 AM", [
                ("Procession & Opening Hymn", "Congregation stands — UMC Central Circuit"),
                ("Opening Prayer", "Lay Leaders"),
            ]),
            ("8:30 – 9:30 AM", [
                ("Eulogy — Life of Mrs Mable Mudzembwe née Kasekera", "Family Representative (Ella)"),
                ("Speeches / Tributes", "Master of Ceremonies: Jonathan Mudzembwe"),
            ]),
        ],
        compact=True,
    )

    # SPEECHES LIST RIGHT AFTER EULOGY (Clean Editable 2-Column Speaker Table — 12 Speakers)
    p_sp_lbl = doc.add_paragraph()
    p_sp_lbl.paragraph_format.space_before = Pt(5)
    p_sp_lbl.paragraph_format.space_after = Pt(3)
    add_run(p_sp_lbl, "ORDER OF SPEECHES & TRIBUTES", font=FONT_SANS, size=9, bold=True, color=CHARCOAL)

    speakers_left = [
        ("1.  Baba", "Mr J. Mazai"),
        ("2.  Sekuru", "Mr Kajese"),
        ("3.  Amai", "Kajese"),
        ("4.  Husband", "Mr. M. Mudzembwe"),
        ("5.  Sister", "Mrs Mutsena"),
        ("6.  Brother", "Gift"),
    ]
    speakers_right = [
        ("7.  Muzukuru", "Mrs F. Mhiripi / Shamiso"),
        ("8.  Mukuwasha", "___________________"),
        ("9.  Muroora", "___________________"),
        ("10. Friend", "___________________"),
        ("11. RRW", "___________________"),
        ("12. MUMC Section", "___________________"),
    ]

    spk_tbl = doc.add_table(rows=6, cols=4)
    spk_tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    spk_tbl.autofit = False
    set_fixed_table_widths(spk_tbl, [30, 58, 34, 56])
    set_table_borders(
        spk_tbl,
        top=("single", 6, "444444"),
        bottom=("single", 6, "444444"),
        left=("single", 4, "BBBBBB"),
        right=("single", 4, "BBBBBB"),
        insideH=("single", 4, "E0E0E0"),
        insideV=("single", 4, "E0E0E0"),
    )
    for r_i in range(6):
        row = spk_tbl.rows[r_i]
        vals = [speakers_left[r_i][0], speakers_left[r_i][1], speakers_right[r_i][0], speakers_right[r_i][1]]
        for c_i, txt in enumerate(vals):
            cell = row.cells[c_i]
            if r_i % 2 == 1:
                set_cell_shading(cell, "F7F7F7")
            if c_i == 1:
                set_cell_borders(cell, right=("single", 6, "888888"))
            set_cell_margins(cell, top=50, bottom=50, left=75, right=60)
            p = cell.paragraphs[0]
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            is_role = c_i in (0, 2)
            add_run(p, txt, font=FONT_SANS, size=9.6, bold=is_role, color=CHARCOAL if is_role else DARK_TEXT)

    sp4 = doc.add_paragraph()
    sp4.paragraph_format.space_before = Pt(5)
    sp4.paragraph_format.space_after = Pt(0)
    sp4.paragraph_format.line_spacing = Pt(2)

    # Rest of Thursday Morning Service cleanly below Speeches
    add_schedule_rows(
        doc,
        [
            ("9:30 – 10:30 AM", [
                ("Sermon", "UMC Lay Leaders"),
            ]),
            ("10:30 – 11:00 AM", [
                ("Body Viewing / Final Farewell", ""),
            ]),
            ("11:00 AM", [
                ("Departure to Burial Site", "Procession departs from church"),
            ]),
        ],
        compact=True,
    )

    # ═══════════════════════════════════════════════════════════════════════════
    # PAGE 3 — BURIAL & AFTER BURIAL (STOPPING CLEANLY HERE AS REQUESTED)
    # ═══════════════════════════════════════════════════════════════════════════
    doc.add_page_break()
    add_running_header(doc)

    add_section_banner(doc, "BURIAL — 11:00 AM", space_before=4, space_after=4)
    add_schedule_rows(
        doc,
        [
            ("11:00 AM", [
                ("Departure to Burial Site", "Procession from church"),
            ]),
            ("Graveside", [
                ("Committal Service at the Graveside", "Pastor"),
                ("Speeches", "MP, Councillor, Community & Burial Societies"),
                ("Laying of Wreaths & Flowers", "Family & friends"),
                ("Closing Prayer", ""),
            ]),
        ],
        compact=False,
    )

    sp5 = doc.add_paragraph()
    sp5.paragraph_format.space_before = Pt(14)
    sp5.paragraph_format.space_after = Pt(0)
    sp5.paragraph_format.line_spacing = Pt(2)

    add_section_banner(doc, "AFTER BURIAL — LUNCH & SPEECHES", space_before=4, space_after=4)
    add_schedule_rows(
        doc,
        [
            ("Lunch", [
                ("Lunch at Home", "Family home — all mourners welcome"),
            ]),
            ("After Lunch", [
                ("Speeches Continue at Church", "After lunch, we return to Matshobana UMC for further speeches, tributes & thanksgiving"),
                ("Vote of Thanks", "Family"),
                ("Closing Prayer & Dismissal", "Pastor"),
            ]),
        ],
        compact=False,
    )

    # Clean, understated monochrome closing tribute (no redundant Order of Speeches / Thank You sections)
    sp6 = doc.add_paragraph()
    sp6.paragraph_format.space_before = Pt(34)
    sp6.paragraph_format.space_after = Pt(0)

    add_divider(doc, style="double", sz=6, color="444444", space_before=6, space_after=14)

    p_cross = doc.add_paragraph()
    p_cross.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_cross.paragraph_format.space_before = Pt(0)
    p_cross.paragraph_format.space_after = Pt(6)
    add_run(p_cross, "—  †  —", font=FONT_SERIF, size=13, color=MUTED)

    p_rip = doc.add_paragraph()
    p_rip.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_rip.paragraph_format.space_before = Pt(2)
    p_rip.paragraph_format.space_after = Pt(4)
    add_run(p_rip, "Rest in Peace, Mrs Mable Mudzembwe née Kasekera", font=FONT_SERIF, size=14.5, bold=True, color=DARK_TEXT)

    p_sub = doc.add_paragraph()
    p_sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_sub.paragraph_format.space_before = Pt(0)
    p_sub.paragraph_format.space_after = Pt(0)
    add_run(p_sub, "Forever loved. Forever remembered.", font=FONT_SERIF, size=11.5, italic=True, color=MUTED)

    doc.save(str(DOCX_OUT))
    print(f"[✓] Saved editable 3-page Word document -> {DOCX_OUT} ({DOCX_OUT.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    build()

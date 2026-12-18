"""Build the 21-slide English presentation and its matching speaker notes."""
from __future__ import annotations

import shutil
from pathlib import Path
from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.oxml.xmlchemy import OxmlElement
from pptx.util import Inches as I, Pt

ROOT = Path(__file__).resolve().parents[1]
KHDL_DOCS = ROOT.parent / "docs"
REPORTS = ROOT / "reports"
ASSETS = REPORTS / "slide_assets"
FIGS = REPORTS / "figures"
DOC_FIGS = DOC_EVID = ASSETS

# Exact PhishLens color palette
C_NAVY = "101947"
C_INDIGO = "151C69"
C_VIOLET = "5C3EDE"
C_ROYAL = "201F94"
C_TEAL = "036D72"
C_CRIMSON = "AE174F"
C_MUTED = "4F6187"
C_ICE = "F2F6FF"
C_ICE2 = "E6EEFF"
C_WHITE = "FFFFFF"
C_LIME = "EDFF30"
C_SKY = "CCEDFF"
C_CYAN = "38E8FF"
C_BORDER = "CBD5E1"


def rgb(hex_str: str) -> RGBColor:
    return RGBColor.from_string(hex_str)


def set_cell_border(cell, color_hex="CBD5E1", width_pt=0.75):
    tcPr = cell._tc.get_or_add_tcPr()
    w_emu = str(int(width_pt * 12700))
    for edge in ("lnL", "lnR", "lnT", "lnB"):
        ln = tcPr.find(qn(f"a:{edge}"))
        if ln is not None:
            tcPr.remove(ln)
        ln = OxmlElement(f"a:{edge}")
        ln.set("w", w_emu)
        ln.set("cap", "flat")
        ln.set("cmpd", "sng")
        ln.set("algn", "ctr")
        solidFill = OxmlElement("a:solidFill")
        srgbClr = OxmlElement("a:srgbClr")
        srgbClr.set("val", color_hex)
        solidFill.append(srgbClr)
        ln.append(solidFill)
        tcPr.append(ln)


def set_cell_margins(cell, l=0.07, r=0.07, t=0.04, b=0.04):
    cell.margin_left = I(l)
    cell.margin_right = I(r)
    cell.margin_top = I(t)
    cell.margin_bottom = I(b)


class DeckBuilder:
    def __init__(self) -> None:
        self.prs = Presentation()
        self.prs.slide_width = I(13.3333)
        self.prs.slide_height = I(7.5)
        self.prs.core_properties.title = "PhishLens: Phishing Website Detection Using Machine Learning"
        self.prs.core_properties.author = "Team N23DCAT034 (PTIT HCM)"
        self.blank = self.prs.slide_layouts[6]
        self.script_records: list[tuple] = []

    def add_bg(self, slide, img_path: Path):
        slide.shapes.add_picture(str(img_path), I(0), I(0), width=I(13.3333), height=I(7.5))

    def textbox(
        self,
        slide,
        x: float,
        y: float,
        w: float,
        h: float,
        text: str,
        size: float = 14,
        color: str = C_NAVY,
        bold: bool = False,
        italic: bool = False,
        font: str = "Segoe UI",
        align=PP_ALIGN.LEFT,
        valign=MSO_ANCHOR.MIDDLE,
        line_spacing: float = 1.18,
    ):
        tb = slide.shapes.add_textbox(I(x), I(y), I(w), I(h))
        tf = tb.text_frame
        tf.word_wrap = True
        tf.vertical_anchor = valign
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
        lines = text.split("\n")
        for idx, line in enumerate(lines):
            p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
            p.alignment = align
            p.space_before = Pt(0)
            p.space_after = Pt(2)
            p.line_spacing = line_spacing
            run = p.add_run()
            run.text = line
            run.font.name = font
            run.font.size = Pt(size)
            run.font.bold = bold
            run.font.italic = italic
            run.font.color.rgb = rgb(color)
        return tb

    def add_card(
        self,
        slide,
        x: float,
        y: float,
        w: float,
        h: float,
        fill: str = C_WHITE,
        border: str = C_NAVY,
        border_pt: float = 1.6,
        accent_top: str | None = None,
        radius: float = 0.08,
    ):
        shp = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, I(x), I(y), I(w), I(h))
        shp.adjustments[0] = radius
        shp.fill.solid()
        shp.fill.fore_color.rgb = rgb(fill)
        shp.line.color.rgb = rgb(border)
        shp.line.width = Pt(border_pt)
        shp.shadow.inherit = False
        if accent_top:
            bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, I(x + 0.06), I(y + 0.02), I(w - 0.12), I(0.065))
            bar.fill.solid()
            bar.fill.fore_color.rgb = rgb(accent_top)
            bar.line.fill.background()
            bar.shadow.inherit = False
        return shp

    def add_picture_fit(
        self,
        slide,
        img_path: Path,
        x: float,
        y: float,
        max_w: float,
        max_h: float,
        frame_border: str | None = C_NAVY,
        frame_bg: str | None = C_WHITE,
        pad: float = 0.07,
    ):
        if frame_bg or frame_border:
            bg = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, I(x), I(y), I(max_w), I(max_h))
            bg.adjustments[0] = 0.04
            if frame_bg:
                bg.fill.solid()
                bg.fill.fore_color.rgb = rgb(frame_bg)
            else:
                bg.fill.background()
            if frame_border:
                bg.line.color.rgb = rgb(frame_border)
                bg.line.width = Pt(1.4)
            else:
                bg.line.fill.background()
            bg.shadow.inherit = False

        with Image.open(img_path) as im:
            iw, ih = im.size
        avail_w = max_w - 2 * pad
        avail_h = max_h - 2 * pad
        scale = min(avail_w / iw, avail_h / ih)
        pw = iw * scale
        ph = ih * scale
        px = x + (max_w - pw) / 2
        py = y + (max_h - ph) / 2
        return slide.shapes.add_picture(str(img_path), I(px), I(py), width=I(pw), height=I(ph))

    def add_table(
        self,
        slide,
        x: float,
        y: float,
        w: float,
        h: float,
        headers: list[str],
        rows: list[list[str]],
        col_widths: list[float] | None = None,
        font_size: float = 10.5,
        header_bg: str = C_INDIGO,
        highlight_rows: dict[int, str] | None = None,
        highlight_cells: dict[tuple[int, int], tuple[str, str]] | None = None,
        right_align_cols: set[int] | None = None,
    ):
        nrows = 1 + len(rows)
        ncols = len(headers)
        tbl_shape = slide.shapes.add_table(nrows, ncols, I(x), I(y), I(w), I(h))
        tbl = tbl_shape.table
        if col_widths:
            total = sum(col_widths)
            for j, cw in enumerate(col_widths):
                tbl.columns[j].width = I(w * cw / total)
        right_align_cols = right_align_cols or set()
        highlight_rows = highlight_rows or {}
        highlight_cells = highlight_cells or {}

        for j, htxt in enumerate(headers):
            cell = tbl.cell(0, j)
            cell.fill.solid()
            cell.fill.fore_color.rgb = rgb(header_bg)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            set_cell_margins(cell, 0.06, 0.06, 0.04, 0.04)
            set_cell_border(cell, "39458C", 0.75)
            p = cell.text_frame.paragraphs[0]
            p.alignment = PP_ALIGN.RIGHT if j in right_align_cols else PP_ALIGN.LEFT
            r = p.add_run()
            r.text = htxt
            r.font.name = "Segoe UI"
            r.font.size = Pt(font_size)
            r.font.bold = True
            r.font.color.rgb = rgb(C_WHITE)

        for i, row in enumerate(rows):
            row_bg = highlight_rows.get(i, C_ICE if i % 2 == 1 else C_WHITE)
            is_hi_row = i in highlight_rows
            for j, val in enumerate(row):
                cell = tbl.cell(i + 1, j)
                cell.fill.solid()
                cbg, cfg = highlight_cells.get((i, j), (row_bg, C_NAVY))
                cell.fill.fore_color.rgb = rgb(cbg)
                cell.vertical_anchor = MSO_ANCHOR.MIDDLE
                set_cell_margins(cell, 0.06, 0.06, 0.035, 0.035)
                set_cell_border(cell, C_BORDER, 0.65)
                p = cell.text_frame.paragraphs[0]
                p.alignment = PP_ALIGN.RIGHT if j in right_align_cols else PP_ALIGN.LEFT
                r = p.add_run()
                r.text = val
                r.font.name = "Segoe UI"
                r.font.size = Pt(font_size)
                r.font.bold = is_hi_row or (j == 0) or ((i, j) in highlight_cells)
                r.font.color.rgb = rgb(cfg)
        return tbl_shape

    def attach_note(self, slide, slide_num, speaker, title, cue, body, reference):
        words = len(body.split())
        seconds = round(words * 60 / 131)
        slide.notes_slide.notes_text_frame.text = (
            f"[{speaker} | Slide {slide_num:02d}/21 | Approx. {seconds}s at 131 wpm]\n\n"
            f"{cue}\n\n{body}\n\nEvidence   {reference}"
        )
        self.script_records.append((speaker, title, words, seconds, cue, body, reference))

    def new_content_slide(
        self,
        num: int,
        speaker_tag: str,
        section: str,
        title: str,
        takeaway: str | None,
        footer: str,
        dark: bool = False,
    ):
        slide = self.prs.slides.add_slide(self.blank)
        if dark:
            self.add_bg(slide, ASSETS / "bg_dark_content.png")
            fg = C_WHITE
            brand_col = C_WHITE
            sec_col = C_LIME
            pill_y = 6.12
            pill_h = 0.72
        else:
            self.add_bg(slide, ASSETS / ("bg_light_pill.png" if takeaway else "bg_light_clean.png"))
            fg = C_NAVY
            brand_col = C_INDIGO
            sec_col = C_VIOLET
            pill_y = 6.20
            pill_h = 0.62

        self.textbox(slide, 1.07, 0.34, 1.88, 0.36, "PHISHLENS", size=16, color=brand_col, bold=True, font="Segoe UI Black")
        self.textbox(slide, 3.12, 0.34, 8.45, 0.36, f"{speaker_tag}   ·   {section}", size=12.5, color=sec_col, bold=True)
        self.textbox(slide, 11.76, 0.31, 0.93, 0.42, f"{num:02d}", size=14.5, color=C_NAVY, bold=True, font="Segoe UI Black", align=PP_ALIGN.CENTER)

        t_size = 24.0 if len(title) <= 52 else (21.5 if len(title) <= 64 else 19.5)
        self.textbox(slide, 0.73, 0.96, 11.92, 0.58, title, size=t_size, color=fg, bold=True, font="Segoe UI Black", line_spacing=1.05)

        if takeaway:
            self.textbox(slide, 1.32, pill_y, 11.12, pill_h, takeaway, size=14.2, color=C_WHITE, bold=True, italic=True, align=PP_ALIGN.CENTER, line_spacing=1.12)

        return slide

    def build_all(self) -> None:
        SP1 = "SPEAKER 1 · LƯƠNG CHÍ VINH"
        SP2 = "SPEAKER 2 · PHẠM MINH KHANG"
        SP3 = "SPEAKER 3 · DƯ HOÀNG PHI"

        # =====================================================================
        # SPEAKER 1: LƯƠNG CHÍ VINH (N23DCCN067 · 40% · Slides 1-7)
        # =====================================================================

        # --- SLIDE 01: DARK HERO COVER ---
        s1 = self.prs.slides.add_slide(self.blank)
        self.add_bg(s1, ASSETS / "bg_dark_hero.png")
        self.textbox(s1, 1.25, 0.74, 5.20, 0.44, "INTRODUCTION TO DATA SCIENCE   /   PTIT HCM", size=12.5, color=C_WHITE, bold=True, italic=True)
        self.textbox(s1, 0.74, 1.56, 7.60, 1.48, "PHISHLENS", size=64, color=C_WHITE, bold=True, font="Impact")
        self.textbox(s1, 0.74, 3.44, 7.80, 1.25, "Phishing Website Detection\nUsing Machine Learning", size=31, color=C_LIME, bold=True, font="Segoe UI Black", line_spacing=1.12)
        self.textbox(s1, 0.74, 4.86, 7.35, 0.85, "An Analysis of Data Leakage and Collection Bias", size=16.5, color=C_SKY, line_spacing=1.22)
        self.textbox(s1, 0.74, 6.26, 2.75, 0.36, "TEAM N23DCAT034", size=13.5, color=C_WHITE, bold=True, font="Segoe UI Black")
        self.textbox(s1, 3.25, 6.26, 8.80, 0.36, "Lương Chí Vinh (40%)  •  Phạm Minh Khang (30%)  •  Dư Hoàng Phi (30%)", size=13.0, color=C_WHITE, bold=True)
        self.textbox(s1, 0.74, 6.72, 7.40, 0.34, "Instructor: Nguyễn Thị Tuyết Hải   •   GitHub: chivinh123abc/WebsitePrediction", size=11.5, color=C_SKY)
        self.attach_note(
            s1, 1, SP1,
            "PhishLens",
            "Introduce the team and the research question.",
            "Good morning. I’m Lương Chí Vinh, presenting with Phạm Minh Khang and Dư Hoàng Phi. Our team built PhishLens for Introduction to Data Science at PTIT. We wanted to know what a high phishing detection score actually measures. Does the model recognize risky links, or does it recognize how the researchers collected those links? We started by checking the original URLs in PhiUSIIL and comparing their formats. We then tested several classifiers and investigated the cases they missed. Finally, we built a local application that gives separate scores for a host and a page path. I’ll start with the data.",
            "Course report N23DCAT034.pdf, pages 1–2. The speaking order is a presentation plan.",
        )

        # --- SLIDE 02: RESEARCH QUESTION & END-TO-END WORKFLOW ---
        s2 = self.new_content_slide(
            2, SP1, "01 / RESEARCH QUESTION & PIPELINE",
            "Can a host score tell us whether a specific page is safe?",
            "How many phishing URLs can the model detect when they look like legitimate homepages?",
            "Project overview · Phase 0-8 (PhiUSIIL UCI 967) → Multi-source Expansion → PhishLens v2.1 Local Demo",
        )
        self.add_card(s2, 0.73, 1.88, 5.75, 1.50, fill=C_WHITE, border=C_NAVY, accent_top=C_VIOLET)
        self.textbox(s2, 0.96, 2.02, 5.30, 0.42, "https://www.example.com", size=18.5, color=C_INDIGO, bold=True, font="Segoe UI Black")
        self.textbox(s2, 0.96, 2.48, 2.50, 0.36, "Homepage (Host only)", size=13.5, color=C_MUTED, bold=True)
        self.textbox(s2, 3.60, 2.48, 2.65, 0.36, "Host score 5.86/100", size=13.5, color=C_TEAL, bold=True, align=PP_ALIGN.RIGHT)
        self.textbox(s2, 0.96, 2.88, 5.30, 0.38, "A low host score cannot verify every page on that host.", size=11.5, color=C_MUTED)

        self.add_card(s2, 6.84, 1.88, 5.77, 1.50, fill=C_WHITE, border=C_NAVY, accent_top=C_CRIMSON)
        self.textbox(s2, 7.07, 2.02, 5.30, 0.42, "https://www.example.com/docs", size=18.5, color=C_INDIGO, bold=True, font="Segoe UI Black")
        self.textbox(s2, 7.07, 2.48, 2.50, 0.36, "Specific Page (+ Path)", size=13.5, color=C_MUTED, bold=True)
        self.textbox(s2, 9.65, 2.48, 2.75, 0.36, "Path review 28.64/100", size=13.5, color=C_CRIMSON, bold=True, align=PP_ALIGN.RIGHT)
        self.textbox(s2, 7.07, 2.88, 5.30, 0.38, "The path gets a separate risk score.", size=11.5, color=C_MUTED)

        for j, (title, stat, detail, color) in enumerate([
            ("Data audit", "235,795 URLs", "Raw labels", C_INDIGO),
            ("Group split", "231,747 URLs", "No shared groups", C_ROYAL),
            ("Validation", "19 URL features", "99.75% F1", C_VIOLET),
            ("Test", "99.71% F1", "49 misses", C_CRIMSON),
            ("SQLite", "5 neighbors", "per query", C_TEAL),
            ("PhishLens", "Host and path", "separate scores", C_TEAL),
        ]):
            x = 0.95 + j * 1.92
            self.add_card(s2, x, 3.88, 1.8, 1.61, fill=C_ICE, border=color)
            self.textbox(s2, x, 4.01, 1.8, .36, title, 14, color, True, align=PP_ALIGN.CENTER)
            self.textbox(s2, x, 4.54, 1.8, .73, stat + "\n" + detail, 11, align=PP_ALIGN.CENTER)
        self.attach_note(
            s2, 2, SP1,
            "Can a host score tell us whether a specific page is safe?",
            "Point to the shared host and then to /docs.",
            "Both links use the same host. The first points to its homepage, and the second adds the path /docs. In our demo, the host score stays at 5.86 out of 100 for both links. The second link also gets a path score of 28.64, which falls in the review band. These reserved examples illustrate what the application does. They do not establish the safety of a real page. The workflow below shows how we moved from auditing the dataset to testing a model, querying mistakes in SQLite and building the demo. The benchmark and the demo use different models.",
            "Report, Table 6. Demo examples in src/demo_server.py and web/smoke.mjs.",
        )

        # --- SLIDE 03: DATA SEARCH & COLLECTION (PHASE 0) ---
        s3 = self.new_content_slide(
            3, SP1, "02 / DATA SEARCH & COLLECTION (PHASE 0)",
            "Why we chose PhiUSIIL (UCI 967) as our core benchmark",
            "The SHA-256 check identifies the downloaded archive. The extracted CSV matched the project copy byte for byte.",
            "UCI Machine Learning Repository · Prasad & Chandra (2024), UCI ID 967 (CC BY 4.0) · src/download_data.py",
        )
        self.add_picture_fit(s3, DOC_EVID / "06-Tim-kiem-UCI.png", 0.73, 1.88, 5.45, 1.92, frame_border=C_NAVY, pad=0.04)
        self.add_picture_fit(s3, DOC_EVID / "08-UCI-967.png", 0.73, 3.92, 5.45, 1.92, frame_border=C_NAVY, pad=0.04)

        self.add_table(
            s3, 6.42, 1.88, 6.19, 2.38,
            headers=["UCI / Public Candidate", "Rows", "Raw URL?", "Role in Project"],
            rows=[
                ["PhiUSIIL (UCI 967)", "235,795", "Yes (56 cols)", "Core Benchmark (Ph. 0-8)"],
                ["Phishing Websites (UCI 327)", "11,055", "No (30 codes)", "Separate SSL Study"],
                ["Website Phishing (UCI 379)", "1,353", "No (9 codes)", "Smaller, no raw URL field"],
                ["Kaggle + Mendeley (3 sets)", "1,242,541", "Yes (paths)", "Training and evaluation"],
            ],
            col_widths=[2.45, 1.05, 1.15, 1.85],
            font_size=10.2,
            highlight_rows={0: "E6EEFF"},
            right_align_cols={1},
        )
        self.add_card(s3, 6.42, 4.40, 6.19, 1.44, fill=C_ICE, border=C_VIOLET, border_pt=1.5)
        self.textbox(s3, 6.62, 4.48, 5.80, 0.34, "Why this dataset fits the study", size=12.5, color=C_INDIGO, bold=True)
        self.textbox(
            s3, 6.62, 4.82, 5.80, 0.96,
            "• Raw URLs let us inspect the protocol, host and path.\n• CC BY 4.0 covers 134,850 legitimate and 100,945 phishing examples.\n• We checked the 15,376,007-byte ZIP and its 56,854,345-byte CSV.",
            size=10.8, color=C_NAVY, line_spacing=1.24,
        )
        self.attach_note(
            s3, 3, SP1,
            "Why we chose PhiUSIIL (UCI 967) as our core benchmark",
            "Compare the three UCI entries with the selected dataset.",
            "We looked for labeled examples with the original URL string. The other two UCI datasets in the table provide encoded features. PhiUSIIL preserves the URL, so we can check the protocol, host and path ourselves. Prasad and Chandra published the dataset in 2024. The CSV has 235,795 records and 56 columns, including an identifier and a label. We verified the downloaded archive with SHA-256 and compared the extracted CSV with our project copy. That check confirms the file version. Reproducing the model results also depends on the code, data splits and software environment. We discuss the external datasets later.",
            "UCI datasets 967, 327 and 379. src/download_data.py and data/raw/phiusiil_uci_967.zip.",
        )

        # --- SLIDE 04: RAW OBSERVATIONS & TARGET LEAKAGE (PHASE 1) ---
        s4 = self.new_content_slide(
            4, SP1, "02 / RAW OBSERVATIONS & LEAKAGE AUDIT (PHASE 1)",
            "Which fields could reveal the label?",
            "URLSimilarityIndex reached 100 for every legitimate record. Its reference list was unclear, so we excluded it.",
            "Phase 1 Data Quality Audit · src/phase1_audit.py · reports/figures/fig04_leakage_and_derived_features.png",
        )
        self.add_table(
            s4, 0.73, 1.86, 11.88, 1.66,
            headers=["Row", "URL (row 1 follows the header)", "URLLength", "IsHTTPS", "URLSimilarityIndex", "Raw Label → Target"],
            rows=[
                ["1", "https://www.southbankmosaics[.]com", "31", "1", "100.00", "1 Legit → target = 0"],
                ["2", "https://www.uni-mainz[.]de", "23", "1", "100.00", "1 Legit → target = 0"],
                ["12", "http://www.teramill[.]com", "22", "0", "82.64", "0 Phish → target = 1"],
                ["333", "https://www.faewood[.]com", "23", "1", "90.08", "0 Phish → target = 1"],
            ],
            col_widths=[0.65, 4.10, 1.15, 0.95, 1.75, 2.20],
            font_size=10.2,
            highlight_rows={3: "FCE7F3"},
            highlight_cells={(0, 4): ("E0F2FE", C_TEAL), (1, 4): ("E0F2FE", C_TEAL), (3, 5): ("FCE7F3", C_CRIMSON)},
            right_align_cols={0, 2, 3, 4},
        )
        self.add_picture_fit(s4, FIGS / "fig04_leakage_and_derived_features.png", 0.73, 3.66, 7.65, 2.18, frame_border=C_NAVY, pad=0.05)
        self.add_card(s4, 8.55, 3.66, 4.06, 2.18, fill=C_ICE, border=C_CRIMSON, border_pt=1.6)
        self.textbox(s4, 8.75, 3.74, 3.68, 0.34, "Two risks and one label change", size=12.5, color=C_CRIMSON, bold=True)
        self.textbox(
            s4, 8.75, 4.10, 3.68, 1.66,
            "1. The similarity index alone had an AUC of 0.9961. Its source needs verification.\n2. The prefix mw occurs in 36,286 of 100,945 phishing filenames (35.95%) and no legitimate ones.\n3. We set the model target to 1 for phishing.",
            size=10.5, color=C_NAVY, line_spacing=1.22,
        )
        self.attach_note(
            s4, 4, SP1,
            "Which fields could reveal the label?",
            "Compare CSV rows 2 and 333. Row 1 is the first observation after the header.",
            "Rows 2 and 333 have a recorded length of 23 and the same HTTPS flag, but their labels differ. We also checked two fields that could make classification artificially easy. Every legitimate URL had a similarity index of 100. Another 786 phishing URLs also had that value. We could not verify the reference list used to compute the index, so we excluded it. The filename prefix mw appeared in 36,286 of the 100,945 phishing records and in no legitimate records. We excluded filenames as well. Separately, we changed the target encoding so that one means phishing.",
            "Raw PhiUSIIL CSV, data rows 1, 2, 12 and 333, counted after the header, plus a full count of FILENAME starting with mw. reports/logs/phase1_audit_summary.json.",
        )

        # --- SLIDE 05: EDA — COLLECTION BIAS & HTML CRAWL BIAS (PHASE 2) ---
        s5 = self.new_content_slide(
            5, SP1, "03 / EDA: COLLECTION & HTML CRAWL BIAS (PHASE 2)",
            "All legitimate URLs shared one format in PhiUSIIL",
            "Restricting the data to records with at least 102 lines reduced the AUC of LargestLineLength from 0.8163 to 0.5201.",
            "Phase 2 EDA · src/phase2_eda.py · fig01_class_and_collection_bias.png & fig03_html_content_and_live_subset.png",
        )
        self.add_table(
            s5, 0.73, 1.84, 11.88, 1.38,
            headers=["Class (Raw PhiUSIIL)", "Total Rows", "https://www. Homepage (No Path)", "LineOfCode < 102", "LineOfCode == 2"],
            rows=[
                ["Legitimate (target = 0)", "134,850 (57.19%)", "134,850 / 134,850  (100.00%)", "0  (0.00%)", "0  (0.00%)"],
                ["Phishing (target = 1)", "100,945 (42.81%)", "1,038 / 100,945  (1.03%)", "77,508  (76.78%)", "26,357  (26.11%)"],
            ],
            col_widths=[2.50, 1.85, 3.05, 2.25, 2.15],
            font_size=10.5,
            highlight_cells={(0, 2): ("E0F2FE", C_TEAL), (1, 2): ("FCE7F3", C_CRIMSON), (1, 3): ("FEF3C7", "9A3412")},
            right_align_cols={1, 2, 3, 4},
        )
        self.add_picture_fit(s5, FIGS / "fig01_class_and_collection_bias.png", 0.73, 3.34, 5.82, 2.50, frame_border=C_NAVY, pad=0.04)
        self.add_picture_fit(s5, FIGS / "fig03_html_content_and_live_subset.png", 6.79, 3.34, 5.82, 2.50, frame_border=C_NAVY, pad=0.04)
        self.attach_note(
            s5, 5, SP1,
            "All legitimate URLs shared one format in PhiUSIIL",
            "Distinguish URL format from the recorded HTML length.",
            "Every legitimate URL in PhiUSIIL was an HTTPS homepage with a www prefix and no query or fragment. We allowed a trailing slash. Only 1,038 of 100,945 phishing URLs shared that format. We found another difference in the HTML records. None of the legitimate records had fewer than 102 lines, while 77,508 phishing records did. Exactly 26,357 phishing records had two lines. The dataset cannot tell us why each record was short or whether the site was offline. Restricting the comparison to records with at least 102 lines reduced the AUC of LargestLineLength from 0.8163 to 0.5201.",
            "Raw CSV, LineOfCode and URL. reports/logs/phase2_eda_summary.json. The original EDA figure uses the supplied IsHTTPS flag.",
        )

        # --- SLIDE 06: DARK HIGHLIGHT — DATA QUALITY AUDIT (493 HTTPS BUGS) ---
        s6 = self.new_content_slide(
            6, SP1, "03 / DATA QUALITY AUDIT",
            "The supplied IsHTTPS flag disagreed with 493 phishing URLs",
            "All 493 mismatches were HTTP links with “https” later in the string. We excluded IsHTTPS from both main tracks.",
            "Raw URL string audit · Report Table 3 · Counts refer to 100,945 raw phishing records",
            dark=True,
        )
        self.add_card(s6, 0.73, 1.92, 6.75, 1.04, fill=C_WHITE, border=C_LIME, border_pt=2.0)
        self.textbox(s6, 0.95, 2.02, 2.25, 0.84, "49,689", size=34, color=C_CRIMSON, bold=True, font="Segoe UI Black")
        self.textbox(s6, 3.25, 2.08, 4.05, 0.72, "Phishing records marked IsHTTPS = 1\nin the original PhiUSIIL CSV", size=13.5, color=C_NAVY, bold=True)

        self.add_card(s6, 0.73, 3.10, 6.75, 1.04, fill=C_WHITE, border=C_CYAN, border_pt=2.0)
        self.textbox(s6, 0.95, 3.20, 2.25, 0.84, "49,196", size=34, color=C_INDIGO, bold=True, font="Segoe UI Black")
        self.textbox(s6, 3.25, 3.26, 4.05, 0.72, "Phishing URLs that actually started\nwith the https:// protocol scheme", size=13.5, color=C_NAVY, bold=True)

        self.add_table(
            s6, 0.73, 4.30, 6.75, 1.40,
            headers=["Field Audited", "Discrepancy Count", "What the raw URLs show"],
            rows=[
                ["IsHTTPS = 1 on http://", "493 phishing rows", "305 contain https:// in the query"],
                ["URLLength vs len(URL)", "187,151 rows", "187,149 differ by one character"],
            ],
            col_widths=[2.10, 1.75, 2.90],
            font_size=10.2,
            header_bg=C_VIOLET,
            highlight_cells={(0, 1): ("FCE7F3", C_CRIMSON)},
        )

        # Right: Authentic 2D project figures (raw protocol/format breakdown + real pandas CSV sample)
        self.add_picture_fit(s6, DOC_FIGS / "Figure-1-format_raw.png", 7.66, 1.92, 4.95, 1.95, frame_border=C_CYAN, frame_bg=C_WHITE, pad=0.05)
        self.add_table(s6, 7.66, 3.98, 4.95, 1.74,
                       headers=["CSV row", "URLLength", "Actual length"],
                       rows=[["1", "31", "32"], ["2", "23", "24"], ["12", "22", "23"],
                             ["32", "91", "92"], ["333", "23", "23"]],
                       font_size=10, right_align_cols={0, 1, 2})
        self.attach_note(
            s6, 6, SP1,
            "The supplied IsHTTPS flag disagreed with 493 phishing URLs",
            "Contrast the field in the CSV with the protocol at the start of each URL.",
            "The supplied HTTPS flag was positive on 49,689 phishing records. Only 49,196 phishing URLs actually began with HTTPS. The remaining 493 started with HTTP and contained the letters https later in the URL. We found the literal string https followed by a colon and two slashes inside the query in 305 cases. That observation does not establish how the original extractor worked. We also found 187,151 discrepancies between URLLength and the raw string length. In 187,149 of those cases the raw string was one character longer. We excluded the HTTPS flag and documented the separate length issue.",
            "Raw CSV fields URL, URLLength, IsHTTPS and label. Report, Table 3. URLLength remains among the benchmark features.",
        )

        # --- SLIDE 07: CLEANING & eTLD+1 GROUP SPLIT (PHASE 3) ---
        s7 = self.new_content_slide(
            7, SP1, "04 / CLEANING & GROUP SPLITTING (PHASE 3)",
            "Separating related URLs by approximate domain group",
            "With a random split, 9,316 of 33,110 test rows shared a domain group with training data. Group splitting reduced this to zero.",
            "Phase 3 Preprocessing · src/phase3_cleaning_split.py · fig07_preprocessing_and_group_split.png & Figure-2-split.png",
        )
        self.add_table(
            s7, 0.73, 1.86, 6.25, 3.92,
            headers=["Stage / Partition", "Rows", "Domain groups", "Phishing % / Note"],
            rows=[
                ["Raw PhiUSIIL CSV", "235,795", "170,411", "42.81% raw"],
                ["Drop label conflicts (43 keys)", "-86", "n/a", "Same key, two labels"],
                ["Drop normalized duplicates", "-3,962", "n/a", "Deduplicated url_norm"],
                ["Clean Dataset", "231,747", "170,371", "41.83% phishing"],
                ["Train (5/7 folds)", "165,529", "121,702", "41.83% · Scaler fit here"],
                ["Validation (1/7 fold)", "33,108", "24,338", "41.83% · Model & thresh"],
                ["Test (1/7 fold · locked)", "33,110", "24,331", "41.83% · 0% overlap"],
            ],
            col_widths=[2.35, 1.05, 1.25, 1.80],
            font_size=9.8,
            highlight_rows={3: "E6EEFF", 6: "DCFCE7"},
            right_align_cols={1, 2},
        )
        self.add_picture_fit(s7, DOC_FIGS / "Figure-2-split.png", 7.18, 1.86, 5.43, 1.88, frame_border=C_NAVY, pad=0.04)
        self.add_picture_fit(s7, FIGS / "fig07_preprocessing_and_group_split.png", 7.18, 3.86, 5.43, 1.92, frame_border=C_NAVY, pad=0.04)
        self.attach_note(
            s7, 7, SP1,
            "Separating related URLs by approximate domain group",
            "Compare the row split with the grouped split, then hand over to Khang.",
            "We removed the scheme, the leading www and a trailing slash from lowercased URLs while keeping the path. We found 43 normalized keys with conflicting labels and removed all 86 affected rows. Dropping another 3,962 redundant rows left 231,747 records. In the random split, 9,316 test rows shared a domain group with a training example. We instead used seven stratified group folds, assigning five to training, one to validation and one to testing. The resulting splits shared no groups under the project’s approximate domain key. Related sites that the key fails to connect can still exist. Khang will explain feature selection.",
            "src/phase3_cleaning_split.py, reports/logs/phase3_cleaning_summary.json and phase8_bias_study.json.",
        )

        # =====================================================================
        # SPEAKER 2: PHẠM MINH KHANG (N23DCAT034 · 30% · Slides 8-14)
        # =====================================================================

        # --- SLIDE 08: FEATURE SELECTION & ABLATION (PHASE 4) ---
        s8 = self.new_content_slide(
            8, SP2, "05 / FEATURE SELECTION & ABLATION (PHASE 4)",
            "How removing webpage features changed validation F1",
            "In the same Random Forest experiment, validation F1 fell from 0.9985 to 0.9342 when we removed the webpage features.",
            "Phase 4 Feature Selection (Train/Val ONLY) · src/phase4_feature_selection.py · fig08 & fig05b",
        )
        self.add_table(
            s8, 0.73, 1.86, 5.75, 2.38,
            headers=["Feature Set", "# Feat", "Removed / Rationale", "Val RF F1"],
            rows=[
                ["Set 0 (All numeric)", "50", "Baseline numeric columns", "0.9999"],
                ["Set 1 (No SimIndex)", "49", "Drop similarity index", "0.9999"],
                ["Track A (Clean Core)", "46", "Drop IsHTTPS + 2 collinear*", "0.9985"],
                ["Track B (URL-Only)", "19", "Drop all 27 HTML crawl cols", "0.9342"],
            ],
            col_widths=[1.75, 0.65, 2.25, 1.10],
            font_size=9.8,
            highlight_rows={3: "E6EEFF"},
            right_align_cols={1, 3},
        )
        self.add_card(s8, 0.73, 4.38, 5.75, 1.44, fill=C_ICE, border=C_VIOLET, border_pt=1.4)
        self.textbox(s8, 0.92, 4.46, 5.38, 0.30, "Why we removed four fields", size=11.5, color=C_INDIGO, bold=True)
        self.textbox(
            s8, 0.92, 4.78, 5.38, 0.98,
            "• The similarity reference list could reveal information about the labels.\n• The HTTPS flag disagreed with 493 URLs. All legitimate URLs used HTTPS.\n• Two redundant fields had correlations above 0.95 with other inputs.",
            size=10.3, color=C_NAVY, line_spacing=1.22,
        )
        self.add_picture_fit(s8, FIGS / "fig08_phase4_feature_ranking_and_ablation.png", 6.66, 1.86, 5.95, 2.15, frame_border=C_NAVY, pad=0.04)
        self.add_picture_fit(s8, FIGS / "fig05b_url_only_correlation.png", 6.66, 4.10, 5.95, 1.72, frame_border=C_NAVY, pad=0.04)
        self.attach_note(
            s8, 8, SP2,
            "How removing webpage features changed validation F1",
            "Follow the Random Forest column without switching model families.",
            "Thank you, Vinh. I’m Phạm Minh Khang. We started with 50 numeric features. Removing the similarity index left 49. We then removed the HTTPS flag and two redundant fields to obtain the 46 features in Track A. The Random Forest still reached validation F1 of 0.9985. When we removed the 27 webpage features, the same experiment produced 0.9342 on the 19 URL features in Track B. That is the comparison in this table. The experiments on the next slide use different model settings. We also tested a 17-feature variant because two supplied probability features had uncertain provenance.",
            "reports/logs/phase4_feature_selection.json, ablation_validation. Phase 8 also excludes TLDLegitimateProb and URLCharProb.",
        )

        # --- SLIDE 09: MODEL DEVELOPMENT & VALIDATION (PHASE 5) ---
        s9 = self.new_content_slide(
            9, SP2, "05 / MODEL DEVELOPMENT & VALIDATION (PHASE 5)",
            "Non-linear boosted trees beat linear baselines on 19 URL features",
            "HistGradientBoosting reached 99.75% validation F1. We selected a threshold of 0.38 on the validation set.",
            "Phase 5 Model Selection (Validation n = 33,108) · src/phase5_modeling.py · fig09_phase5_validation_comparison.png",
        )
        # Left: Full 5-model Validation table + Why HistGradientBoosting Won card
        self.add_table(
            s9, 0.73, 1.86, 6.25, 2.38,
            headers=["Model (Track B · 19 URL)", "F1 @0.50", "Thresh", "Val F1", "PR-AUC"],
            rows=[
                ["DummyClassifier (Baseline)", "0.00%", "0.50", "0.00%", "0.4183"],
                ["LogisticRegression (Linear L2)", "95.09%", "0.42", "95.17%", "0.9831"],
                ["DecisionTreeClassifier", "98.33%", "0.50", "98.33%", "0.9958"],
                ["RandomForestClassifier (150t)", "99.46%", "0.48", "99.49%", "0.9994"],
                ["HistGradientBoosting (Winner)", "99.75%", "0.38", "99.75%", "0.9996"],
            ],
            col_widths=[2.45, 0.90, 0.85, 1.00, 1.05],
            font_size=9.8,
            highlight_rows={4: "DCFCE7"},
            highlight_cells={(4, 3): ("DCFCE7", C_TEAL), (4, 4): ("DCFCE7", C_TEAL)},
            right_align_cols={1, 2, 3, 4},
        )
        self.add_card(s9, 0.73, 4.38, 6.25, 1.50, fill=C_ICE, border=C_VIOLET, border_pt=1.5)
        self.textbox(s9, 0.93, 4.46, 5.86, 0.30, "Validation results on 19 URL features", size=12.2, color=C_INDIGO, bold=True)
        self.textbox(
            s9, 0.93, 4.78, 5.86, 1.02,
            "• Boosted trees can combine length, ratio and character features.\n• F1 exceeded logistic regression by 4.58 percentage points.\n• We set 150 iterations, 63 leaves, 30 samples per leaf and a learning rate of 0.1.",
            size=10.2, color=C_NAVY, line_spacing=1.2,
        )

        # Right: Authentic 2D project charts (Phase 5 validation comparison + URL lexical distributions)
        self.add_picture_fit(s9, FIGS / "fig09_phase5_validation_comparison.png", 7.16, 1.86, 5.45, 1.92, frame_border=C_NAVY, pad=0.04)
        self.add_picture_fit(s9, FIGS / "fig02_url_lexical_comparison.png", 7.16, 3.88, 5.45, 2.00, frame_border=C_NAVY, pad=0.04)
        self.attach_note(
            s9, 9, SP2,
            "Non-linear boosted trees beat linear baselines on 19 URL features",
            "Compare validation F1 at the selected thresholds.",
            "In Phase 5 we compared five classifiers using the same 19 URL features and 33,108 validation examples. The majority classifier predicted no phishing cases, so its phishing F1 was zero. Logistic regression reached 95.17 percent after threshold selection. The decision tree reached 98.33 percent, and the Random Forest reached 99.49 percent. HistGradientBoosting had the highest validation F1 at 99.75 percent. It can represent interactions among the URL features, although the experiment does not isolate why it won. We used a threshold of 0.38 for the subsequent test, based on the validation results.",
            "reports/logs/phase5_model_development.json, track_b_url_only_19. PR-AUC is the project label for average precision.",
        )

        # --- SLIDE 10: BENCHMARK TEST RESULTS (PHASE 6) ---
        s10 = self.new_content_slide(
            10, SP2, "05 / BENCHMARK TEST RESULTS (PHASE 6)",
            "Test results on 33,110 URLs from 24,331 domain groups",
            "Track B HistGradientBoosting achieved 99.71% F1 (99.77% Precision, 99.65% Recall), with only 32 FP and 49 FN.",
            "Phase 6 Locked Test Evaluation · src/phase6_evaluation_error_analysis.py · fig10_phase6_test_roc_pr_and_cm.png",
        )
        self.add_table(
            s10, 0.73, 1.86, 6.82, 3.96,
            headers=["Track · Model", "Thr", "Prec %", "Rec %", "F1 %", "PR-AUC", "FP / FN"],
            rows=[
                ["Baseline · Dummy", "0.50", "0.00", "0.00", "0.00", "0.4183", "0 / 13,850"],
                ["Track A(46) · LogReg", "0.48", "99.86", "99.73", "99.80", "0.9999", "19 / 37"],
                ["Track A(46) · DecTree", "0.46", "99.44", "99.51", "99.48", "0.9991", "77 / 68"],
                ["Track A(46) · RandForest", "0.50", "99.96", "99.71", "99.84", "1.0000", "5 / 40"],
                ["Track A(46) · HistGB", "0.44", "99.96", "99.86", "99.91", "1.0000", "5 / 20"],
                ["Track B(19) · LogReg", "0.42", "96.46", "94.35", "95.39", "0.9820", "480 / 783"],
                ["Track B(19) · DecTree", "0.50", "98.31", "98.55", "98.43", "0.9958", "234 / 201"],
                ["Track B(19) · RandForest", "0.48", "99.36", "99.53", "99.44", "0.9993", "89 / 65"],
                ["Track B (19) · HistGB", "0.38", "99.77", "99.65", "99.71", "0.9994", "32 / 49"],
            ],
            col_widths=[2.35, 0.55, 0.72, 0.72, 0.72, 0.84, 1.05],
            font_size=9.2,
            highlight_rows={4: "E6EEFF", 8: "DCFCE7"},
            highlight_cells={(8, 4): ("DCFCE7", C_TEAL), (8, 6): ("FEF3C7", "9A3412")},
            right_align_cols={1, 2, 3, 4, 5, 6},
        )
        self.add_picture_fit(s10, FIGS / "fig10_phase6_test_roc_pr_and_cm.png", 7.72, 1.86, 4.89, 3.96, frame_border=C_NAVY, pad=0.05)
        self.attach_note(
            s10, 10, SP2,
            "Test results on 33,110 URLs from 24,331 domain groups",
            "Point to the URL-only model and its confusion matrix.",
            "The test set contained 33,110 URLs from 24,331 approximate domain groups. With webpage features, HistGradientBoosting achieved 99.91 percent F1. Using the 19 URL features, it achieved 99.71 percent F1. The model detected 13,801 of the 13,850 phishing URLs and missed 49. It also flagged 32 legitimate URLs. The validation and test scores were close, but both sets came from the same collection. This comparison cannot rule out overfitting or establish how the model handles a different data source. To understand what the overall score might hide, we examined the 49 misses.",
            "reports/logs/phase6_test_evaluation.json, test_at_val_best_f1. SQLite test_scores, model url19. The reported metrics are rounded.",
        )

        # --- SLIDE 11: DARK HIGHLIGHT — ERROR ANALYSIS & 3D BIAS PROOF (PHASE 6 & 8) ---
        s11 = self.new_content_slide(
            11, SP2, "06 / ERROR ANALYSIS AND BIAS CHECKS (PHASE 8)",
            "43 of 49 misses (87.76%) were https://www. phishing homepages",
            "The 119 phishing homepages made up 0.86% of phishing test cases. Recall was 63.87% in this group (95% interval 53.51–73.11%).",
            "Phase 8 Controlled Bias Study · src/phase8_bias_study.py · 10,000 cluster-bootstrap resamples across 103 domains",
            dark=True,
        )
        # Left: Two authentic 2D project charts (Figure-5-recall.png + fig12_bias_study.png)
        self.add_picture_fit(s11, DOC_FIGS / "Figure-5-recall.png", 0.73, 1.86, 6.45, 1.66, frame_border=C_CYAN, frame_bg=C_WHITE, pad=0.05)
        self.add_picture_fit(s11, FIGS / "fig12_bias_study.png", 0.73, 3.62, 6.45, 2.22, frame_border=C_LIME, frame_bg=C_WHITE, pad=0.05)

        self.add_table(
            s11, 7.36, 1.86, 5.25, 2.38,
            headers=["Variant (Test 33.1k)", "Overall F1", "FP / FN", "119 www Recall"],
            rows=[
                ["Format Rule Only", "99.57%", "0 / 119", "0.00% (0/119)"],
                ["17 URL Features", "99.70%", "26 / 56", "62.18% (74/119)"],
                ["19 URL Features (Main)", "99.71%", "32 / 49", "63.87% (76/119)"],
                ["17 + similarity index", "99.97%", "0 / 9", "97.48% (116/119)"],
            ],
            col_widths=[1.85, 0.95, 0.95, 1.50],
            font_size=9.5,
            header_bg=C_VIOLET,
            highlight_rows={2: "FEF9C3"},
            highlight_cells={(0, 3): ("FCE7F3", C_CRIMSON), (2, 3): ("FEF9C3", "9A3412"), (3, 3): ("E0F2FE", C_TEAL)},
            right_align_cols={1, 2, 3},
        )
        self.add_card(s11, 7.36, 4.38, 5.25, 1.36, fill=C_WHITE, border=C_LIME, border_pt=1.8)
        self.textbox(s11, 7.56, 4.44, 4.86, 0.30, "What the overall F1 score hides", size=11.8, color=C_CRIMSON, bold=True)
        self.textbox(
            s11, 7.56, 4.74, 4.86, 0.94,
            "• The model missed 43 of the 119 phishing URLs that matched the homepage format.\n• A format rule reached 99.57% F1 overall while missing all 119.",
            size=10.1, color=C_NAVY, line_spacing=1.22,
        )
        self.attach_note(
            s11, 11, SP2,
            "43 of 49 misses (87.76%) were https://www. phishing homepages",
            "Contrast recall on the 119 matching homepages with recall on all other phishing URLs.",
            "Of the 1,038 phishing homepages in the raw data, 744 remained after cleaning. The test split contained 119. Our URL model detected 76 and missed 43, so recall for this group was 63.87 percent. We estimated an interval of 53.51 to 73.11 percent by resampling 103 domain groups. On the other 13,731 phishing URLs, recall was 99.96 percent. The format rule made the problem especially clear. It labeled every matching homepage legitimate, missed all 119 phishing homepages and still reached 99.57 percent overall F1. The shared format is observable. We did not establish the attack technique for every case.",
            "reports/logs/phase8_bias_study.json, 10,000 bootstrap repetitions. SQL test_scores. Report, Figure 5 and Table 9.",
        )

        # --- SLIDE 12: EXTERNAL DATA EXPANSION (MULTI-SOURCE) ---
        s12 = self.new_content_slide(
            12, SP2, "07 / MULTI-SOURCE DATA EXPANSION",
            "Three additional datasets supplied 1,242,541 raw rows",
            "We used both Kaggle sources for paths. Mendeley supplied test cases only.",
            "External Data Integration · reports/external_study.md & infrastructure_study.md · Group-disjoint eTLD+1 splits",
        )
        self.add_table(
            s12, 0.73, 1.86, 11.88, 2.15,
            headers=["Dataset Source", "Raw Rows", "Domain / Path Coverage", "Role in PhishLens v2.1"],
            rows=[
                ["PhiUSIIL (UCI 967 · 2024)", "235,795", "Legit = homepages only; Phish = mixed", "Host train/val/test (2,061 phish paths audited separately)"],
                ["Kaggle Malicious URLs", "651,191", "Keep benign and phishing records only", "Primary legitimate & phishing path + host expansion"],
                ["Kaggle URL Features (2026)", "579,920", "130,195 retained hosts with partial metadata", "Host and path models, plus the metadata study"],
                ["Mendeley Phishing v3", "11,430", "Separate test source", "No training or threshold selection"],
                ["Tranco JLPY (2019) & N4J7W (2026)", "1M each", "Offline Top-1M domain popularity ranks", "4 rank columns (host + parent at 2019 & 2026)"],
            ],
            col_widths=[2.85, 1.20, 3.65, 4.18],
            font_size=9.7,
            highlight_rows={3: "FCE7F3"},
            right_align_cols={1},
        )
        self.add_picture_fit(s12, DOC_FIGS / "Figure-3-flow.png", 0.73, 4.14, 6.25, 1.72, frame_border=C_NAVY, pad=0.04)
        self.add_card(s12, 7.15, 4.14, 5.46, 1.72)
        self.textbox(s12, 7.24, 4.31, 5.28, .38, "Which paths count toward F1?", 15, C_INDIGO, True, align=PP_ALIGN.CENTER)
        self.textbox(s12, 7.24, 4.80, 5.28, .78, "44,530 test paths came from Kaggle and Mendeley.\nWe evaluated 2,061 PhiUSIIL phishing paths separately\nbecause that source had no legitimate paths.", 11, align=PP_ALIGN.CENTER)
        self.attach_note(
            s12, 12, SP2,
            "Three additional datasets supplied 1,242,541 raw rows",
            "Distinguish the raw source counts from the final test populations.",
            "All legitimate URLs in PhiUSIIL were homepages. We needed examples of legitimate paths, so we added two Kaggle datasets. The table counts raw observations before filtering. The first Kaggle set also includes malware and defacement. We kept only benign and phishing records. The second set provided domain age and DNS fields for a separate experiment. We reserved Mendeley for testing. Its observations did not determine the training weights or thresholds. The path result pools 44,530 cases from Kaggle and Mendeley. We checked the 2,061 phishing paths from PhiUSIIL separately. A dataset’s publication year does not establish when each URL was collected.",
            "reports/external_study.md, infrastructure_study.md, scope_study.md and reports/logs/scope_study.json. The 130,195 hosts refer to infrastructure preparation.",
        )

        # --- SLIDE 13: INFRASTRUCTURE SIGNALS — AGE, DNS & SSL ---
        s13 = self.new_content_slide(
            13, SP2, "07 / INFRASTRUCTURE SIGNALS (AGE, DNS & SSL)",
            "What did the missing age and DNS records reveal?",
            "Age and DNS improved F1 by 1.54 percentage points on 8,818 complete test records. We used unrounded scores for the difference.",
            "Infrastructure & SSL Study · reports/infrastructure_study.md · Kaggle 2026 (n=8,818 complete) & UCI 327 (n=11,055)",
        )
        self.add_table(
            s13, 0.73, 1.86, 5.55, 1.65,
            headers=["19,196 Test Rows (With Missingness)", "2026 F1", "Interpretation"],
            rows=[
                ["Host features + Tranco 2026", "90.02%", "Baseline (no Age/DNS)"],
                ["+ 2 Missingness Flags ONLY", "96.37%", "+6.35 pp from availability"],
                ["+ Actual Age & DNS Values", "96.94%", "Confounded by missingness"],
            ],
            col_widths=[2.45, 0.90, 2.20],
            font_size=9.5,
            highlight_rows={1: "FCE7F3"},
            highlight_cells={(1, 1): ("FCE7F3", C_CRIMSON)},
            right_align_cols={1},
        )
        self.add_table(
            s13, 0.73, 3.66, 5.55, 2.15,
            headers=["Complete test cases (8,818)", "F1 Score", "Delta"],
            rows=[
                ["Host Structure + Text + Tranco", "88.84%", "Baseline"],
                ["+ Recorded domain age", "88.76%", "-0.08 pp"],
                ["+ Eight DNS fields", "89.93%", "+1.09 pp"],
                ["+ Both Domain Age & DNS (Best)", "90.37%", "+1.54 pp"],
            ],
            col_widths=[3.25, 1.10, 1.20],
            font_size=9.8,
            highlight_rows={3: "DCFCE7"},
            highlight_cells={(3, 2): ("DCFCE7", C_TEAL)},
            right_align_cols={1, 2},
        )
        self.add_picture_fit(s13, ASSETS / "chart_2d_infra_ssl.png", 6.46, 1.86, 6.15, 3.95, frame_border=C_NAVY, pad=0.05)
        self.attach_note(
            s13, 13, SP2,
            "What did the missing age and DNS records reveal?",
            "Keep the two age and DNS experiments separate from the SSL study.",
            "On 19,196 test records, the baseline using host features and Tranco reached 90.02 percent F1. Adding two indicators of whether age and DNS data were available raised F1 to 96.37 percent. Missing values alone carried information about the labels. To reduce that effect, we used complete cases, with 42,618 training records, 9,418 validation records and 8,818 test records. Adding age and DNS raised test F1 from 88.84 to 90.37 percent. The unrounded difference was 1.54 percentage points. Separately, adding the recorded SSL field on UCI 327 raised F1 from 78.45 to 90.53 percent. The demo does not check live certificates.",
            "reports/logs/infrastructure_study.json, experiments.new_test, matched and ssl_control. The SSL comparison uses five folds on UCI 327.",
        )

        # --- SLIDE 14: DUAL-SCOPE DESIGN & SUBDOMAIN v2.1 ---
        s14 = self.new_content_slide(
            14, SP2, "08 / DUAL-SCOPE ARCHITECTURE & SUBDOMAIN v2.1",
            "The subdomain model reduced false high-risk alerts by 74%",
            "Dedicated subdomain modeling (2/3 HGB + 1/3 Char TF-IDF) cut false high-risk alarms from 360 to 92 across 12,184 subdomains.",
            "PhishLens v2.1 Architecture · reports/scope_study.md & logs/scope_study.json · Public Suffix List (ICANN/PRIVATE)",
        )
        cards = [
            ("1. Host Model (Base)", "224,698 training hosts", "21 structural URL features +\n4 Tranco ranks (host & parent,\n2019 & 2026). Homepage labels only.", C_INDIGO),
            ("2. Subdomain Model (v2.1)", "49,136 training subdomains", "Two thirds tree model, one third\ncharacter TF-IDF logistic regression.\nParent rules apply only to eligible cases.", C_VIOLET),
            ("3. Path Model (Isolated)", "187,977 training paths", "18 features from paths and queries.\nThe model receives neither host\nscores nor Tranco ranks.", C_TEAL),
        ]
        for idx, (ctitle, cnum, cdesc, ccol) in enumerate(cards):
            cx = 0.73 + idx * 4.04
            self.add_card(s14, cx, 1.86, 3.80, 1.72, fill=C_WHITE, border=C_NAVY, accent_top=ccol)
            self.textbox(s14, cx + 0.16, 1.98, 3.48, 0.30, ctitle, size=12, color=ccol, bold=True)
            self.textbox(s14, cx + 0.16, 2.28, 3.48, 0.34, cnum, size=15.5, color=C_NAVY, bold=True, font="Segoe UI Black")
            self.textbox(s14, cx + 0.16, 2.66, 3.48, 0.86, cdesc, size=10.0, color=C_MUTED, line_spacing=1.18)

        self.add_table(
            s14, 0.73, 3.74, 11.88, 2.08,
            headers=["Model Version / Evaluation Scope", "Test Cases", "Binary F1", "Legit → High Risk", "Phish → Low Risk", "Sent to Review"],
            rows=[
                ["Subdomain Subset · Original Host v1", "12,184", "96.41%", "360", "52", "987"],
                ["Subdomain Subset · v2 Dedicated Subdomain", "12,184", "97.09%", "92  (-74%)", "15  (-71%)", "1,837"],
                ["Subdomain Subset · v2.1 Parent Rule (Final)", "12,184", "97.09%", "92", "15", "1,836 (-1→low)"],
                ["All Test Homepages · v1 → v2.1", "49,904", "81.14% → 81.42%", "667 → 399", "368 → 331", "21,874 → 22,723"],
                ["Separate Path Model (Multi-Source)", "44,530", "63.76%", "381", "1,473", "23,404"],
            ],
            col_widths=[3.65, 1.15, 1.65, 1.85, 1.80, 1.78],
            font_size=9.7,
            highlight_rows={2: "DCFCE7", 3: "E6EEFF"},
            highlight_cells={(1, 3): ("DCFCE7", C_TEAL), (1, 4): ("DCFCE7", C_TEAL), (4, 4): ("FCE7F3", C_CRIMSON)},
            right_align_cols={1, 2, 3, 4, 5},
        )
        self.attach_note(
            s14, 14, SP2,
            "The subdomain model reduced false high-risk alerts by 74%",
            "Separate the v2 effect from the v2.1 adjustment. Hand over to Phi.",
            "The base host model uses 21 structural features and four rank fields. The path model uses 18 features and receives no host score. For subdomains, we combine a tree model with character TF-IDF logistic regression. On 12,184 test subdomains, the separate v2 model cut false high-risk alerts from 360 to 92 but raised the review count from 987 to 1,837. Version 2.1 lets a low-risk parent influence eligible uncertain cases. Both historical ranks must be within the top 10,000, and shared platforms are excluded. The rule moved one legitimate case from review to low risk. We reviewed test results while refining it, so a fresh evaluation is needed. Phi will explain the SQL checks.",
            "src/subdomains.py, inherit. reports/logs/scope_study.json. Binary F1 uses a single threshold. The interface uses separate low and high cutoffs.",
        )

        # =====================================================================
        # SPEAKER 3: DƯ HOÀNG PHI (N23DCCI057 · 30% · Slides 15-21)
        # =====================================================================

        # --- SLIDE 15: SQLITE ANALYTICAL WAREHOUSE (CHAPTER 5) ---
        s15 = self.new_content_slide(
            15, SP3, "09 / SQLITE ANALYTICAL WAREHOUSE (CHAPTER 5)",
            "Auditing 231,747 cases & 132,440 predictions with relational SQL",
            "The test_scores view lets us count detections and misses for each model and URL group.",
            "Chapter 5 Databases & SQL · sql/schema.sql, bias.sql, metrics.sql, recommendations.sql · notebooks/03_sql_bias_and_recommendations.ipynb",
        )
        self.add_picture_fit(s15, DOC_EVID / "26-Truy-van-SQL.png", 0.73, 1.86, 6.25, 3.96, frame_border=C_NAVY, pad=0.05)

        self.add_table(
            s15, 7.16, 1.86, 5.45, 2.40,
            headers=["SQLite Table / View", "Rows", "Role & Relational Keys"],
            rows=[
                ["cases", "231,747", "PK id · split, domain_id, homepage, flags, target"],
                ["variants", "4", "PK name · threshold & feature set metadata"],
                ["predictions", "132,440", "FK (model, case_id) · 4 × 33,110 test scores"],
                ["recommendations", "5,510", "FK (query_id, reference_id) · Top-5 cosine"],
                ["VIEW test_scores", "132,440", "JOIN predictions + variants + cases (test)"],
            ],
            col_widths=[1.85, 0.95, 2.65],
            font_size=9.4,
            highlight_rows={4: "E6EEFF"},
            right_align_cols={1},
        )
        self.add_card(s15, 7.16, 4.38, 5.45, 1.44, fill=C_ICE, border=C_TEAL, border_pt=1.5)
        self.textbox(s15, 7.36, 4.46, 5.05, 0.30, "SQL Verification & Privacy Design", size=12.0, color=C_TEAL, bold=True)
        self.textbox(
            s15, 7.36, 4.78, 5.05, 0.98,
            "• The study database stores IDs and derived fields without raw URLs.\n• SQL checks for overlap and counts errors by model.\n• Local history keeps up to 100 host results.",
            size=10.2, color=C_NAVY, line_spacing=1.22,
        )
        self.attach_note(
            s15, 15, SP3,
            "Auditing 231,747 cases & 132,440 predictions with relational SQL",
            "Point to the recorded SQL result for the format rule and the URL model.",
            "Thank you, Khang. I’m Dư Hoàng Phi. We used SQLite to check the results independently of the charts. The cases table contains 231,747 cleaned records. Four variants each produced 33,110 test predictions, giving 132,440 prediction rows. The test_scores view joins the cases, variants and predictions. The query shown here counts detections and misses on the 119 phishing homepages. We verified that the format rule detected none and that the 19-feature model detected 76. The study database stores derived fields and identifiers. A separate database for the application keeps up to 100 host results.",
            "sql/schema.sql, sql/metrics.sql, src/phase8_bias_study.py and src/demo_server.py. Local study database data/processed/phiusiil.sqlite.",
        )

        # --- SLIDE 16: CONTENT-BASED RECOMMENDATIONS (CHAPTER 6) ---
        s16 = self.new_content_slide(
            16, SP3, "09 / CONTENT-BASED RETRIEVAL (CHAPTER 6)",
            "How often do the five nearest records share a label?",
            "Similar URL profiles can carry opposite labels (60.96% P@5 on phishing homepages), so neighbors give context only.",
            "Chapter 6 Recommender Systems · 121,702 unique-domain gallery · log1p + Z-score + L2 Cosine across 17 URL features",
        )
        self.add_table(
            s16, 0.73, 1.86, 7.15, 1.78,
            headers=["Validation Query Set", "Queries", "Pairs Checked", "Precision@5", "Expected at random"],
            rows=[
                ["Random Validation Sample", "1,000", "5,000", "97.80% (4,890)", "53.58%"],
                ["All Phishing www Homepages", "104", "520", "60.96% (317)", "25.12%"],
            ],
            col_widths=[2.45, 0.85, 1.05, 1.50, 1.30],
            font_size=10.2,
            highlight_cells={(0, 3): ("DCFCE7", C_TEAL), (1, 3): ("FEF3C7", "9A3412")},
            right_align_cols={1, 2, 3, 4},
        )
        self.add_card(s16, 8.06, 1.86, 4.55, 1.78, fill=C_ICE, border=C_CRIMSON, border_pt=1.5)
        self.textbox(s16, 8.26, 1.94, 4.16, 0.30, "Case Study · Phishing Profile #170345", size=11.8, color=C_CRIMSON, bold=True)
        self.textbox(
            s16, 8.26, 2.26, 4.16, 1.30,
            "• All five cosine similarities exceeded 0.99.\n• Only two neighbors had the phishing label.\n• Similarity alone cannot establish safety.\n• The demo uses 14 host features for context.",
            size=10.1, color=C_NAVY, line_spacing=1.22,
        )
        self.add_picture_fit(s16, DOC_FIGS / "Figure-4-retrieval.png", 0.73, 3.80, 11.88, 2.02, frame_border=C_NAVY, pad=0.05)
        self.attach_note(
            s16, 16, SP3,
            "How often do the five nearest records share a label?",
            "Compare the two query sets, then explain why examples do not decide the score.",
            "We selected one reference record from each of 121,702 training groups. After transforming and normalizing 17 URL features, we used cosine similarity to find five neighbors per query. Across 1,000 sampled validation queries, 4,890 of 5,000 pairs shared the same label. For the 104 phishing homepages, 317 of 520 pairs matched. That is 60.96 percent. Query 170345 illustrates the difference between similarity and classification. All five cosine scores exceeded 0.99, yet only two neighbors carried the phishing label. The application uses a separate 14-feature host comparison. Those example labels do not affect the risk score.",
            "src/case_recommendations.py, src/demo_model.py and recommendations joined to cases. Expected random values use the training gallery class distribution.",
        )

        # --- SLIDE 17: CROSS-SOURCE RESULTS & POPULARITY TRAP ---
        s17 = self.new_content_slide(
            17, SP3, "10 / APPLICATION RESULTS & POPULARITY LIMITATION",
            "Host F1 ranged from 60.33% to 93.05% across sources",
            "Mendeley had the lowest host F1. The separate top-10,000 check included only eight phishing cases.",
            "PhishLens v2.1 Evaluation · reports/logs/scope_study.json & scope_audit.json · Pooled Host n=49,904 · Path n=44,530",
        )
        # Left: Authentic 2D project Figure-6-source.png + two crisp real PhishLens UI screenshots side-by-side
        self.add_picture_fit(s17, DOC_FIGS / "Figure-6-source.png", 0.73, 1.86, 6.65, 2.06, frame_border=C_NAVY, pad=0.05)
        self.add_picture_fit(s17, DOC_EVID / "34-Doi-chieu.png", 0.73, 4.02, 3.26, 1.90, frame_border=C_VIOLET, pad=0.03)
        self.add_picture_fit(s17, DOC_EVID / "38-Ten-mien.png", 4.12, 4.02, 3.26, 1.90, frame_border=C_TEAL, pad=0.03)

        self.add_table(
            s17, 7.56, 1.86, 5.05, 2.38,
            headers=["Test Source (Host v2.1)", "Cases", "Phishing", "Binary F1"],
            rows=[
                ["PhiUSIIL (UCI 967)", "30,711", "11,451", "80.82%"],
                ["Kaggle Malicious URLs", "8,333", "2,949", "61.32%"],
                ["Kaggle URL Features 2026", "8,765", "7,028", "93.05%"],
                ["Mendeley v3 (Unseen)", "2,095", "403", "60.33%"],
                ["Pooled Host / Path", "49,904 / 44,530", "21,831 / 14,200", "81.42% / 63.76%"],
            ],
            col_widths=[2.15, 0.95, 0.95, 1.00],
            font_size=9.2,
            highlight_rows={3: "FCE7F3", 4: "E6EEFF"},
            right_align_cols={1, 2, 3},
        )
        self.add_card(s17, 7.56, 4.36, 5.05, 1.46, fill="FFF7ED", border=C_CRIMSON, border_pt=1.6)
        self.textbox(s17, 7.74, 4.44, 4.70, 0.30, "Top 10,000 in the 2026 Tranco list", size=11.5, color=C_CRIMSON, bold=True)
        self.textbox(
            s17, 7.74, 4.76, 4.70, 1.00,
            "• 320 of 323 legitimate homepages scored low risk.\n• Seven of eight phishing homepages also scored low risk.\n• Eight cases cannot establish a general error rate.",
            size=10.0, color=C_NAVY, line_spacing=1.2,
        )
        self.attach_note(
            s17, 17, SP3,
            "Host F1 ranged from 60.33% to 93.05% across sources",
            "Emphasize the small sample in the popularity check.",
            "Across 49,904 host test cases, F1 was 81.42 percent. It ranged from 60.33 percent on Mendeley to 93.05 percent on the Kaggle URL Features source. The path model achieved 63.76 percent on a different set of 44,530 test paths. We also looked at observed root homepages in the top 10,000 of the 2026 Tranco list. The low-risk band included 320 of 323 legitimate examples and seven of eight phishing examples. Eight cases are too few for a stable error estimate. This check shows that a popular host can receive a low score even when its archived label is phishing.",
            "reports/logs/scope_study.json and scope_audit.json, observed_homepages. src/audit_scopes.py. Test results were reviewed during development.",
        )

        # --- SLIDE 18: LIVE PHISHLENS WEB DEMO WALKTHROUGH ---
        s18 = self.new_content_slide(
            18, SP3, "10 / LIVE WEB APPLICATION DEMO (PHISHLENS v2.1)",
            "One URL produces separate host and path scores",
            "For a link with a path, the browser sends the origin and 18 numeric features to the local server without visiting the page.",
            "PhishLens Local Demo (PhishLens.cmd → http://127.0.0.1:8765) · DEMO.md · Real UI screenshots",
        )
        self.add_picture_fit(s18, DOC_EVID / "39-Duong-dan.png", 0.73, 1.84, 5.80, 2.75, frame_border=C_TEAL, pad=0.04)
        self.add_picture_fit(s18, DOC_EVID / "40-Ten-mien-phu.png", 6.81, 1.84, 5.80, 2.75, frame_border=C_CRIMSON, pad=0.04)

        self.add_table(
            s18, 0.73, 4.68, 11.88, 1.16,
            headers=["Demo Case", "Host Score & Band", "Path Score & Band", "Approximate cutoffs on the 0–100 scale"],
            rows=[
                ["www.example.com/docs", "5.86 / 100  (Low Risk)", "28.64 / 100  (Review)", "Low: <10.96 (Host) / <21.47 (Path) · High: ≥69.81 / ≥71.13"],
                ["secure-100098.example.org/login", "78.59 / 100  (High risk)", "32.72 / 100  (Review)", "Local scoring without destination requests. Up to 100 history entries."],
            ],
            col_widths=[2.75, 2.35, 2.15, 4.63],
            font_size=9.5,
            highlight_cells={(0, 1): ("DCFCE7", C_TEAL), (0, 2): ("FEF3C7", "9A3412"), (1, 1): ("FCE7F3", C_CRIMSON)},
        )
        self.attach_note(
            s18, 18, SP3,
            "One URL produces separate host and path scores",
            "Use the two reserved example addresses in the local demo.",
            "For the first example, the host score is 5.86 out of 100. The path /docs receives 28.64 and goes to review. Removing the path leaves the host score unchanged. In the second example, the subdomain scores 78.59 and the path scores 32.72. The interface therefore shows a high-risk host and a path that needs review. The table shows two decimals and the screen rounds to one. The application compares unrounded values with the cutoffs. In the browser workflow, the browser sends the origin and 18 numeric features to the local server. We checked that it omitted the raw path and query text and made no request to the destination.",
            "web/app.js (source), web/public/app.js (served), web/smoke.mjs, src/demo_server.py and reports/logs/scope_study.json. Synthetic examples, not independently labeled websites.",
        )

        # --- SLIDE 19: TEAM CONTRIBUTION, TESTING & REPRODUCIBILITY ---
        s19 = self.new_content_slide(
            19, SP3, "11 / TEAM CONTRIBUTION & VERIFICATION",
            "Team responsibilities and project checks",
            "All 31 Python tests passed. We also checked the browser workflow and verified the evidence files against their hashes.",
            "Team N23DCAT034 · Confirmed allocation in project report p. 2 · github.com/chivinh123abc/WebsitePrediction",
        )
        self.add_table(
            s19, 0.73, 1.86, 11.88, 1.88,
            headers=["Team Member", "Student ID", "Confirmed Responsibilities", "Presentation Slides", "Share"],
            rows=[
                ["Lương Chí Vinh", "N23DCCN067", "Coordination and data preparation", "Speaker 1 (Slides 01-07)", "40%"],
                ["Phạm Minh Khang", "N23DCAT034", "Machine learning models and GitHub", "Speaker 2 (Slides 08-14)", "30%"],
                ["Dư Hoàng Phi", "N23DCCI057", "SQL, user interface and testing", "Speaker 3 (Slides 15-21)", "30%"],
            ],
            col_widths=[2.20, 1.45, 4.75, 2.38, 0.90],
            font_size=10.3,
            highlight_rows={0: "E6EEFF"},
            right_align_cols={4},
        )
        vcards = [
            ("Automated Testing", "31 / 31 Passed", "• 7 unittest suites (test_demo, test_scopes,\n  test_study, test_external, test_popularity,\n  test_infrastructure, test_release).\n• Node + Chrome headless UI smoke test.", C_TEAL),
            ("Data & Code Integrity", "SHA-256 Checked", "• UCI archive verified with SHA-256.\n• Public Suffix List checked at load time.\n• Demo uses scikit-learn 1.8.0.\n• The launcher needs Python.", C_VIOLET),
            ("Project files", "Repo & Artifacts", "• GitHub  chivinh123abc/WebsitePrediction\n• Three executed notebooks and SQL scripts\n• Reports, evidence files and experiment logs\n• PhishLens.cmd starts the local application.", C_INDIGO),
        ]
        for idx, (vt, vbig, vdesc, vcol) in enumerate(vcards):
            vx = 0.73 + idx * 4.04
            self.add_card(s19, vx, 3.92, 3.80, 1.90, fill=C_WHITE, border=C_NAVY, accent_top=vcol)
            self.textbox(s19, vx + 0.16, 4.04, 3.48, 0.28, vt, size=11.5, color=vcol, bold=True)
            self.textbox(s19, vx + 0.16, 4.32, 3.48, 0.34, vbig, size=16.5, color=C_NAVY, bold=True, font="Segoe UI Black")
            self.textbox(s19, vx + 0.16, 4.68, 3.48, 1.08, vdesc, size=9.6, color=C_MUTED, line_spacing=1.18)
        self.attach_note(
            s19, 19, SP3,
            "Team responsibilities and project checks",
            "Use the report for the workload shares and distinguish them from speaking time.",
            "Our team confirmed the work allocation in the course report. Vinh coordinated the project and prepared the data, accounting for 40 percent. Khang worked on the models and GitHub, accounting for 30 percent. I handled SQL, the interface and testing for the remaining 30 percent. The speaking order is our presentation plan. We ran 31 Python tests across seven test modules and checked the browser workflow in Chrome. We also verified the evidence files against their recorded hashes. These checks cover specific behavior and reported results. They do not guarantee that every future installation will produce identical measurements.",
            "Course report, page 2. tests/, web/smoke.mjs, requirements-demo.txt, PhishLens.cmd and the evidence archive.",
        )

        # --- SLIDE 20: CURRENT LIMITATIONS AND FUTURE IMPROVEMENTS ---
        s20 = self.new_content_slide(
            20, SP3, "12 / LIMITATIONS AND NEXT STEPS",
            "Where could PhishLens improve?",
            "Can we send fewer links to review without marking more phishing links as low risk?",
            "Course report, pp. 10–11 and 15–17. Table 10 and Figure 6.",
        )
        # Each proposed test addresses the observation in the same row.
        comparisons = [
            ("The demo skips page content, live DNS lookups and certificate checks.",
             "Test archived HTML, DNS and TLS data while keeping the demo offline."),
            ("Host F1 ranged from 60.33% to 93.05% across the four sources.",
             "Test on a new source and report errors separately for each collection."),
            ("Some Tranco ranks came from a date later than the URL observation.",
             "Freeze the model before testing newer URLs. Use only ranks available on each date."),
            ("The demo sent 45.53% of hosts and 52.56% of paths to review.",
             "Tune cutoffs on validation data. Track both review rates and missed phishing cases."),
        ]
        for col, (x, heading, color) in enumerate([
            (0.73, "Current Limitations", C_CRIMSON),
            (6.84, "Future Improvements", C_TEAL),
        ]):
            self.add_card(s20, x, 1.84, 5.77, 4.02, fill=C_WHITE, border=C_NAVY, accent_top=color)
            self.textbox(s20, x + 0.21, 1.99, 5.35, 0.41, heading,
                         size=19, color=color, bold=True, font="Segoe UI Black")
            for j, pair in enumerate(comparisons):
                y = 2.49 + j * 0.81
                line = s20.shapes.add_shape(MSO_SHAPE.RECTANGLE, I(x + 0.20), I(y), I(5.37), Pt(0.8))
                line.fill.solid()
                line.fill.fore_color.rgb = rgb(C_BORDER)
                line.line.fill.background()
                line.shadow.inherit = False
                self.textbox(s20, x + 0.20, y + 0.04, 0.43, 0.72, f"{j+1:02d}",
                             size=14, color=color, bold=True, font="Segoe UI Black")
                self.textbox(s20, x + 0.72, y + 0.04, 4.86, 0.72, pair[col],
                             size=13.5, color=C_NAVY, line_spacing=1.08)
        self.attach_note(
            s20, 20, SP3,
            "Current Limitations & Future Improvements",
            "Read across each row. End with the trade-off between fewer reviews and missed phishing cases.",
            "Our demo can score a link without opening it. That also means it cannot see a fake sign-in form on the page. We could test whether archived page content and infrastructure records help us catch these cases. We also need a stronger test of how the model handles new data. Host F1 varied across sources, and some popularity ranks came from a later date than the URLs. We would freeze the model and use only information available at the time. Finally, more than half of the paths went to review. We want to reduce that workload while tracking how many phishing links receive a low score.",
            "Course report, Table 10 and Figure 6. Review counts were 22,723 of 49,904 hosts and 23,404 of 44,530 paths. See reports/logs/scope_study.json and reports/infrastructure_study.md. The right column lists proposals for future evaluation.",
        )

        # --- SLIDE 21: DARK CONCLUSION ---
        s21 = self.prs.slides.add_slide(self.blank)
        self.add_bg(s21, ASSETS / "bg_dark_conclusion.png")
        self.textbox(s21, 0.72, 0.63, 2.46, 0.44, "CONCLUSION", size=15.5, color=C_NAVY, bold=True, font="Segoe UI Black", align=PP_ALIGN.CENTER)
        self.textbox(s21, 0.72, 1.28, 7.65, 1.15, "A low score cannot verify\na website.", size=36, color=C_WHITE, bold=True, font="Segoe UI Black", line_spacing=1.08)

        bullets = [
            ("01 · Benchmark Bias Exposed", "Of the 49 missed phishing URLs, 43 matched the HTTPS www homepage format. A format rule scored 99.57% F1 while missing all 119 phishing cases in that group."),
            ("02 · Realistic Risk Framing", "The low-risk band included 331 phishing hosts and 1,473 phishing paths. The seven low-risk phishing cases from the popularity check are part of the host total."),
            ("03 · Proposed test on newer links", "Evaluate future URLs using only information available on the collection date. This would test whether performance holds up as URL patterns change."),
        ]
        for i, (bh, bd) in enumerate(bullets):
            by = 2.66 + i * 1.18
            self.add_card(s21, 0.72, by, 7.38, 1.04, fill="182575", border=C_CYAN if i < 2 else C_LIME, border_pt=1.5)
            self.textbox(s21, 0.92, by + 0.08, 7.00, 0.28, bh, size=12.5, color=C_LIME, bold=True)
            self.textbox(s21, 0.92, by + 0.36, 7.00, 0.62, bd, size=10.4, color=C_WHITE, line_spacing=1.18)

        # Right panel: Authentic 16:9 PhishLens web app explanation screenshot (tightly fitted, zero white bars)
        self.add_picture_fit(s21, DOC_EVID / "40-Ly-do.png", 8.32, 2.26, 4.52, 2.66, frame_border=C_LIME, frame_bg=C_WHITE, pad=0.05)
        self.textbox(s21, 8.32, 5.02, 4.52, 0.36, "PhishLens v2.1 · Live Risk Breakdown UI", size=11.5, color=C_SKY, bold=True, align=PP_ALIGN.CENTER)

        self.textbox(s21, 1.22, 6.56, 5.20, 0.38, "PHISHLENS   /   TEAM N23DCAT034", size=14, color=C_WHITE, bold=True, font="Segoe UI Black")
        self.textbox(s21, 8.20, 6.56, 4.45, 0.38, "Thank You! Questions & Live Demo", size=14, color=C_LIME, bold=True, align=PP_ALIGN.RIGHT)
        self.attach_note(
            s21, 21, SP3,
            "What a low risk score means",
            "Close with the distinction between an archived label and a current safety judgment.",
            "A low risk score cannot verify a website. On PhiUSIIL, 43 of our 49 missed phishing URLs shared the homepage format of legitimate examples. In the application tests, the low-risk band contained 331 phishing hosts and 1,473 phishing paths. The seven low-risk phishing examples from the popularity check are already included in the host count. We propose a future test using newer observations and only the information available on each collection date. This would address the risk of using later rank data to evaluate older URLs. Thank you for listening. We are ready for questions and the demo.",
            "Report, Tables 9–12, scope_audit.json and reports/scope_study.md. The time-based evaluation is a proposed next step.",
        )

    def save_and_export_script(self) -> None:
        records = self.script_records
        assert len(self.prs.slides) == len(records) == 21
        self.prs.core_properties.author = "Team N23DCAT034"
        output = REPORTS / "PhishLens_Final_3Speakers.pptx"
        self.prs.save(output)
        shutil.copy2(output, REPORTS / "PhishLens.pptx")
        lines = ["# PhishLens presentation script", "",
                 f"Team N23DCAT034 · {len(records)} slides · {sum(r[2] for r in records)} words. "
                 f"Estimated duration is {sum(r[3] for r in records)/60:.1f} minutes at 131 words per minute, excluding the demo and questions.", "",
                 "The speaking order is a plan. The workload shares appear on page 2 of the course report.", ""]
        for i, (speaker, title, words, seconds, cue, body, ref) in enumerate(records, 1):
            if i in (1, 8, 15):
                lines += ["## " + speaker, ""]
            lines += [f"### Slide {i:02d} · {title}", f"Approx. {seconds} seconds. {cue}", "", body, "", "*Evidence*  " + ref, ""]
        script = REPORTS / "PRESENTATION_SCRIPT_3_SPEAKERS.md"
        script.write_text("\n".join(lines), encoding="utf-8")
        if KHDL_DOCS.is_dir():
            for f in (output, script):
                shutil.copy2(f, KHDL_DOCS / f.name)
            shutil.copy2(output, KHDL_DOCS / "PhishLens_Verified_3Speakers.pptx")
            shutil.copy2(script, KHDL_DOCS / "PhishLens_Verified_3Speakers.md")


if __name__ == "__main__":
    builder = DeckBuilder()
    builder.build_all()
    builder.save_and_export_script()

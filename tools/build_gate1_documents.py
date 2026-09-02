"""Build the formal MedAI Gate 1 DOCX documents from controlled Markdown.

The Markdown sources remain the reviewable source of truth. This script creates
editable convenience copies with A4 layout, document-control headers, page
numbers, highlighted placeholders, tables, and a Word table of contents.
"""

from __future__ import annotations

import re
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_COLOR_INDEX
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Inches, Pt, RGBColor


ROOT = Path(__file__).resolve().parents[1]
SOURCE_DIR = ROOT / "docs" / "clinical" / "gate1"
OUTPUT_DIR = SOURCE_DIR / "generated"

DOCUMENTS = {
    "GATE1_INSTITUTIONAL_SUBMISSION_PACK_TH_EN.md": {
        "title_th": "ชุดเอกสารเสนอขอความร่วมมือระดับสถาบันเพื่อเข้าสู่ MedAI Gate 1",
        "title_en": "MedAI Gate 1 Institutional Collaboration and Authorization Submission Pack",
        "doc_id": "MEDAI-G1-SUB-001",
        "version": "0.1",
        "date": "2 September 2026",
        "status": "CONTROLLED DRAFT — FOR INSTITUTIONAL REVIEW",
        "skip_h1": 2,
    },
    "GATE1_REQUIRED_INFORMATION_FORM_TH_EN.md": {
        "title_th": "แบบรวบรวมข้อมูลเพื่อจัดทำคำขอ Gate 1",
        "title_en": "Gate 1 Required Information Form",
        "doc_id": "G1-FRM-001",
        "version": "0.1",
        "date": "2 September 2026",
        "status": "CONTROLLED DRAFT — COMPLETION IS NOT APPROVAL",
        "skip_h1": 1,
    },
}

NAVY = "17365D"
BLUE = "2F5597"
LIGHT_BLUE = "D9EAF7"
LIGHT_GREY = "E7E6E6"
PALE_YELLOW = "FFF2CC"
WHITE = "FFFFFF"
PLACEHOLDER = RGBColor(156, 87, 0)


def set_repeat_table_header(row) -> None:
    tr_pr = row._tr.get_or_add_trPr()
    tbl_header = OxmlElement("w:tblHeader")
    tbl_header.set(qn("w:val"), "true")
    tr_pr.append(tbl_header)


def shade_cell(cell, fill: str) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = tc_pr.find(qn("w:shd"))
    if shd is None:
        shd = OxmlElement("w:shd")
        tc_pr.append(shd)
    shd.set(qn("w:fill"), fill)


def set_cell_margins(cell, top=70, start=90, bottom=70, end=90) -> None:
    tc = cell._tc
    tc_pr = tc.get_or_add_tcPr()
    tc_mar = tc_pr.first_child_found_in("w:tcMar")
    if tc_mar is None:
        tc_mar = OxmlElement("w:tcMar")
        tc_pr.append(tc_mar)
    for margin, value in (("top", top), ("start", start), ("bottom", bottom), ("end", end)):
        node = tc_mar.find(qn(f"w:{margin}"))
        if node is None:
            node = OxmlElement(f"w:{margin}")
            tc_mar.append(node)
        node.set(qn("w:w"), str(value))
        node.set(qn("w:type"), "dxa")


def set_run_font(run, name="Tahoma", size: float | None = None, bold=None) -> None:
    run.font.name = name
    run._element.rPr.rFonts.set(qn("w:eastAsia"), name)
    run._element.rPr.rFonts.set(qn("w:cs"), name)
    if size is not None:
        run.font.size = Pt(size)
    if bold is not None:
        run.bold = bold


def add_field(run, instruction: str, fallback: str = "") -> None:
    begin = OxmlElement("w:fldChar")
    begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = instruction
    separate = OxmlElement("w:fldChar")
    separate.set(qn("w:fldCharType"), "separate")
    text = OxmlElement("w:t")
    text.text = fallback
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    run._r.extend((begin, instr, separate, text, end))


def add_hyperlink(paragraph, text: str, url: str) -> None:
    part = paragraph.part
    rel_id = part.relate_to(
        url,
        "http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink",
        is_external=True,
    )
    hyperlink = OxmlElement("w:hyperlink")
    hyperlink.set(qn("r:id"), rel_id)
    run = OxmlElement("w:r")
    r_pr = OxmlElement("w:rPr")
    color = OxmlElement("w:color")
    color.set(qn("w:val"), BLUE)
    underline = OxmlElement("w:u")
    underline.set(qn("w:val"), "single")
    fonts = OxmlElement("w:rFonts")
    fonts.set(qn("w:ascii"), "Tahoma")
    fonts.set(qn("w:hAnsi"), "Tahoma")
    fonts.set(qn("w:eastAsia"), "Tahoma")
    r_pr.extend((fonts, color, underline))
    run.append(r_pr)
    node = OxmlElement("w:t")
    node.text = text
    run.append(node)
    hyperlink.append(run)
    paragraph._p.append(hyperlink)


TOKEN_RE = re.compile(
    r"(\*\*.+?\*\*|\[\[[^\]]+\]\]|\[[^\]]+\]\(https?://[^)]+\)|https?://\S+)"
)


def add_inline(paragraph, value: str) -> None:
    pos = 0
    for match in TOKEN_RE.finditer(value):
        if match.start() > pos:
            run = paragraph.add_run(value[pos : match.start()])
            set_run_font(run)
        token = match.group(0)
        if token.startswith("**"):
            run = paragraph.add_run(token[2:-2])
            set_run_font(run, bold=True)
        elif token.startswith("[["):
            run = paragraph.add_run(token)
            set_run_font(run, bold=True)
            run.font.color.rgb = PLACEHOLDER
            run.font.highlight_color = WD_COLOR_INDEX.YELLOW
        elif token.startswith("[") and "](" in token:
            label, url = token[1:-1].split("](", 1)
            add_hyperlink(paragraph, label, url)
        else:
            add_hyperlink(paragraph, token.rstrip(".,;"), token.rstrip(".,;"))
            trailing = token[len(token.rstrip(".,;")) :]
            if trailing:
                run = paragraph.add_run(trailing)
                set_run_font(run)
        pos = match.end()
    if pos < len(value):
        run = paragraph.add_run(value[pos:])
        set_run_font(run)


def configure_styles(doc: Document) -> None:
    styles = doc.styles
    normal = styles["Normal"]
    normal.font.name = "Tahoma"
    normal._element.rPr.rFonts.set(qn("w:eastAsia"), "Tahoma")
    normal.font.size = Pt(10.5)
    normal.paragraph_format.space_after = Pt(5)
    normal.paragraph_format.line_spacing = 1.15

    heading_sizes = {1: 18, 2: 15, 3: 12.5, 4: 11.5}
    for level, size in heading_sizes.items():
        style = styles[f"Heading {level}"]
        style.font.name = "Tahoma"
        style._element.rPr.rFonts.set(qn("w:eastAsia"), "Tahoma")
        style.font.size = Pt(size)
        style.font.bold = True
        style.font.color.rgb = RGBColor.from_string(NAVY if level <= 2 else BLUE)
        style.paragraph_format.space_before = Pt(12 if level <= 2 else 8)
        style.paragraph_format.space_after = Pt(5)
        style.paragraph_format.keep_with_next = True

    for list_style in ("List Bullet", "List Number"):
        style = styles[list_style]
        style.font.name = "Tahoma"
        style._element.rPr.rFonts.set(qn("w:eastAsia"), "Tahoma")
        style.font.size = Pt(10.5)
        style.paragraph_format.space_after = Pt(3)

    if "Controlled Note" not in styles:
        note = styles.add_style("Controlled Note", WD_STYLE_TYPE.PARAGRAPH)
        note.font.name = "Tahoma"
        note._element.rPr.rFonts.set(qn("w:eastAsia"), "Tahoma")
        note.font.size = Pt(9.5)
        note.font.italic = True
        note.font.color.rgb = RGBColor.from_string("595959")
        note.paragraph_format.left_indent = Cm(0.7)
        note.paragraph_format.right_indent = Cm(0.7)
        note.paragraph_format.space_after = Pt(4)


def configure_page(doc: Document, meta: dict[str, str]) -> None:
    section = doc.sections[0]
    section.page_width = Cm(21)
    section.page_height = Cm(29.7)
    section.top_margin = Cm(2.1)
    section.bottom_margin = Cm(2.0)
    section.left_margin = Cm(2.35)
    section.right_margin = Cm(2.15)
    section.header_distance = Cm(0.8)
    section.footer_distance = Cm(0.8)

    settings = doc.settings._element
    update = settings.find(qn("w:updateFields"))
    if update is None:
        update = OxmlElement("w:updateFields")
        settings.append(update)
    update.set(qn("w:val"), "true")

    header = section.header
    header.is_linked_to_previous = False
    hp = header.paragraphs[0]
    hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    run = hp.add_run(f"{meta['doc_id']}  |  Version {meta['version']}  |  CONTROLLED DRAFT")
    set_run_font(run, size=8)
    run.font.color.rgb = RGBColor.from_string("666666")

    footer = section.footer
    footer.is_linked_to_previous = False
    fp = footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = fp.add_run("MedAI Gate 1 Institutional Submission Pack  |  Page ")
    set_run_font(run, size=8)
    page_run = fp.add_run()
    set_run_font(page_run, size=8)
    add_field(page_run, "PAGE", "1")
    run = fp.add_run(" of ")
    set_run_font(run, size=8)
    pages_run = fp.add_run()
    set_run_font(pages_run, size=8)
    add_field(pages_run, "NUMPAGES", "1")


def add_title_page(doc: Document, meta: dict[str, str]) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Cm(2.2)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run("MedAI")
    set_run_font(run, size=30, bold=True)
    run.font.color.rgb = RGBColor.from_string(NAVY)

    line = doc.add_paragraph()
    line.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = line.add_run("CLINICAL EVIDENCE AND GOVERNANCE PROGRAMME")
    set_run_font(run, size=10, bold=True)
    run.font.color.rgb = RGBColor.from_string(BLUE)

    p = doc.add_paragraph()
    p.paragraph_format.space_before = Cm(1.2)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run(meta["title_th"])
    set_run_font(run, size=21, bold=True)
    run.font.color.rgb = RGBColor.from_string(NAVY)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run(meta["title_en"])
    set_run_font(run, size=17, bold=True)
    run.font.color.rgb = RGBColor.from_string(BLUE)

    table = doc.add_table(rows=5, cols=2)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    table.columns[0].width = Cm(4.3)
    table.columns[1].width = Cm(9.8)
    values = [
        ("Document ID", meta["doc_id"]),
        ("Version", meta["version"]),
        ("Issue date", meta["date"]),
        ("Status", meta["status"]),
        ("Classification", "Institutional review — contains no patient data"),
    ]
    for row, (label, value) in zip(table.rows, values):
        for cell in row.cells:
            set_cell_margins(cell)
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
        shade_cell(row.cells[0], NAVY)
        p0 = row.cells[0].paragraphs[0]
        r0 = p0.add_run(label)
        set_run_font(r0, size=9.5, bold=True)
        r0.font.color.rgb = RGBColor.from_string(WHITE)
        p1 = row.cells[1].paragraphs[0]
        r1 = p1.add_run(value)
        set_run_font(r1, size=9.5, bold=value.startswith("CONTROLLED"))
        shade_cell(row.cells[1], LIGHT_BLUE if not value.startswith("CONTROLLED") else PALE_YELLOW)

    p = doc.add_paragraph()
    p.paragraph_format.space_before = Cm(1.2)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run(
        "This draft is not ethics approval, data-use authorization, regulatory clearance, "
        "or permission for clinical use."
    )
    set_run_font(run, size=10, bold=True)
    run.font.color.rgb = RGBColor(156, 0, 6)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run("Prepared for formal review by the clinical PI, institution, EC/IRB, data controller, DPO, and IT/security owners.")
    set_run_font(run, size=9)

    doc.add_page_break()

    heading = doc.add_paragraph(style="Heading 1")
    add_inline(heading, "สารบัญ / Table of Contents")
    toc = doc.add_paragraph()
    run = toc.add_run()
    set_run_font(run)
    add_field(run, 'TOC \\o "1-3" \\h \\z \\u', "Update fields in Word to populate the table of contents.")
    doc.add_page_break()


def split_table_row(line: str) -> list[str]:
    return [item.strip() for item in line.strip().strip("|").split("|")]


def is_separator_row(line: str) -> bool:
    values = split_table_row(line)
    return bool(values) and all(re.fullmatch(r":?-{3,}:?", value.replace(" ", "")) for value in values)


def add_markdown_table(doc: Document, rows: list[list[str]]) -> None:
    if not rows:
        return
    column_count = max(len(row) for row in rows)
    table = doc.add_table(rows=len(rows), cols=column_count)
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = True
    for row_index, values in enumerate(rows):
        row = table.rows[row_index]
        if row_index == 0:
            set_repeat_table_header(row)
        for col_index in range(column_count):
            cell = row.cells[col_index]
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            set_cell_margins(cell)
            value = values[col_index] if col_index < len(values) else ""
            paragraph = cell.paragraphs[0]
            paragraph.paragraph_format.space_after = Pt(0)
            add_inline(paragraph, value)
            if row_index == 0:
                shade_cell(cell, NAVY)
                for run in paragraph.runs:
                    run.font.color.rgb = RGBColor.from_string(WHITE)
                    run.bold = True
            elif row_index % 2 == 0:
                shade_cell(cell, "F4F7FA")
            if "[[" in value:
                shade_cell(cell, PALE_YELLOW)
    doc.add_paragraph().paragraph_format.space_after = Pt(1)


def add_horizontal_rule(paragraph) -> None:
    p_pr = paragraph._p.get_or_add_pPr()
    p_bdr = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), "8")
    bottom.set(qn("w:space"), "1")
    bottom.set(qn("w:color"), BLUE)
    p_bdr.append(bottom)
    p_pr.append(p_bdr)


def render_markdown(doc: Document, markdown: str, skip_h1: int) -> None:
    lines = markdown.splitlines()
    index = 0
    skipped_h1 = 0
    in_code = False
    while index < len(lines):
        raw = lines[index]
        stripped = raw.strip()

        if stripped == "<!-- PAGE BREAK -->":
            doc.add_page_break()
            index += 1
            continue

        if stripped.startswith("```"):
            in_code = not in_code
            index += 1
            continue
        if in_code:
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Cm(0.5)
            p.paragraph_format.space_after = Pt(0)
            run = p.add_run(raw)
            set_run_font(run, name="Consolas", size=8.5)
            index += 1
            continue

        if stripped.startswith("|") and index + 1 < len(lines) and is_separator_row(lines[index + 1]):
            rows = [split_table_row(stripped)]
            index += 2
            while index < len(lines) and lines[index].strip().startswith("|"):
                rows.append(split_table_row(lines[index]))
                index += 1
            add_markdown_table(doc, rows)
            continue

        heading = re.match(r"^(#{1,4})\s+(.+)$", stripped)
        if heading:
            level = len(heading.group(1))
            if level == 1 and skipped_h1 < skip_h1:
                skipped_h1 += 1
                index += 1
                continue
            p = doc.add_paragraph(style=f"Heading {level}")
            add_inline(p, heading.group(2))
            index += 1
            continue

        if stripped == "---":
            p = doc.add_paragraph()
            add_horizontal_rule(p)
            index += 1
            continue

        if not stripped:
            index += 1
            continue

        if stripped.startswith(">"):
            note_lines = []
            while index < len(lines) and (lines[index].strip().startswith(">") or not lines[index].strip()):
                if lines[index].strip().startswith(">"):
                    note_lines.append(lines[index].strip()[1:].lstrip())
                index += 1
            p = doc.add_paragraph(style="Controlled Note")
            add_inline(p, " ".join(note_lines))
            continue

        bullet = re.match(r"^-\s+(.+)$", stripped)
        if bullet:
            p = doc.add_paragraph(style="List Bullet")
            add_inline(p, bullet.group(1))
            index += 1
            continue

        numbered = re.match(r"^(\d+)\.\s+(.+)$", stripped)
        if numbered:
            # Keep the source number explicit. Word otherwise continues one
            # automatic numbering sequence across unrelated sections (for
            # example, making a reference list begin at 97 instead of 1).
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Cm(0.55)
            p.paragraph_format.first_line_indent = Cm(-0.4)
            number_run = p.add_run(f"{numbered.group(1)}. ")
            set_run_font(number_run, bold=False)
            add_inline(p, numbered.group(2))
            index += 1
            continue

        paragraph_lines = [stripped]
        index += 1
        while index < len(lines):
            candidate = lines[index].strip()
            if not candidate:
                break
            if (
                candidate.startswith(("#", "|", "- ", ">", "```", "<!-- PAGE BREAK -->"))
                or candidate == "---"
                or re.match(r"^\d+\.\s+", candidate)
            ):
                break
            paragraph_lines.append(candidate)
            index += 1
        p = doc.add_paragraph()
        add_inline(p, " ".join(paragraph_lines))


def set_core_properties(doc: Document, meta: dict[str, str]) -> None:
    props = doc.core_properties
    props.title = meta["title_en"]
    props.subject = "MedAI Gate 1 institutional research governance"
    props.author = "MedAI Project Coordination Team"
    props.keywords = "MedAI, Gate 1, retrospective evaluation, research governance, DICOM, PDPA"
    props.comments = "Controlled draft. Not approval for clinical use."


def build_document(source_path: Path, meta: dict[str, str]) -> Path:
    doc = Document()
    configure_styles(doc)
    configure_page(doc, meta)
    set_core_properties(doc, meta)
    add_title_page(doc, meta)
    render_markdown(doc, source_path.read_text(encoding="utf-8"), int(meta["skip_h1"]))

    for section in doc.sections:
        section.start_type = WD_SECTION.NEW_PAGE if section is not doc.sections[0] else section.start_type

    output = OUTPUT_DIR / f"{source_path.stem}.docx"
    doc.save(output)
    return output


def main() -> int:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    outputs = []
    for filename, meta in DOCUMENTS.items():
        source = SOURCE_DIR / filename
        if not source.exists():
            raise FileNotFoundError(source)
        outputs.append(build_document(source, meta))
    for output in outputs:
        print(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

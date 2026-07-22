import re
from pathlib import Path
import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn

ROOT = Path(__file__).resolve().parent
MD_PATH = ROOT / "FULL_PROJECT_DOCUMENTATION.md"
DOCX_PATH = ROOT / "FULL_PROJECT_DOCUMENTATION.docx"

def set_cell_background(cell, fill_hex):
    tcPr = cell._element.get_or_add_tcPr()
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>')
    tcPr.append(shd)

def set_cell_margins(cell, top=100, bottom=100, left=150, right=150):
    tcPr = cell._element.get_or_add_tcPr()
    tcMar = parse_xml(
        f'<w:tcMar {nsdecls("w")}>'
        f'<w:top w:w="{top}" w:type="dxa"/>'
        f'<w:bottom w:w="{bottom}" w:type="dxa"/>'
        f'<w:left w:w="{left}" w:type="dxa"/>'
        f'<w:right w:w="{right}" w:type="dxa"/>'
        f'</w:tcMar>'
    )
    tcPr.append(tcMar)

def set_table_borders(table, color="CBD5E1", sz="4", val="single"):
    tblPr = table._element.xpath('w:tblPr')
    if tblPr:
        borders = parse_xml(
            f'<w:tblBorders {nsdecls("w")}>'
            f'<w:top w:val="{val}" w:sz="{sz}" w:space="0" w:color="{color}"/>'
            f'<w:bottom w:val="{val}" w:sz="{sz}" w:space="0" w:color="{color}"/>'
            f'<w:insideH w:val="{val}" w:sz="{sz}" w:space="0" w:color="{color}"/>'
            f'<w:insideV w:val="none"/>'
            f'<w:left w:val="none"/>'
            f'<w:right w:val="none"/>'
            f'</w:tblBorders>'
        )
        tblPr[0].append(borders)

def format_run_inline(p, text, is_bold=False, is_italic=False, font_name="Calibri", font_size=10.5, color_rgb=(51,65,85)):
    # Parse markdown inline formatting (**bold**, *italic*, `code`)
    pattern = r"(\*\*\*.*?\*\*\*|\*\*.*?\*\*|\*.*?\*|`.*?`)"
    tokens = re.split(pattern, text)
    
    for token in tokens:
        if not token:
            continue
        run = p.add_run()
        run.font.name = font_name
        run.font.size = Pt(font_size)
        
        b = is_bold
        it = is_italic
        cur_text = token
        
        if token.startswith("***") and token.endswith("***"):
            b = True
            it = True
            cur_text = token[3:-3]
        elif token.startswith("**") and token.endswith("**"):
            b = True
            cur_text = token[2:-2]
        elif token.startswith("*") and token.endswith("*"):
            it = True
            cur_text = token[1:-1]
        elif token.startswith("`") and token.endswith("`"):
            cur_text = token[1:-1]
            run.font.name = "Consolas"
            run.font.size = Pt(9.5)
            run.font.color.rgb = RGBColor(225, 29, 72) # Reddish code inline
            run.text = cur_text
            continue

        run.bold = b
        run.italic = it
        run.font.color.rgb = RGBColor(*color_rgb)
        run.text = cur_text

def build_docx():
    print("Reading markdown file...")
    with open(MD_PATH, "r", encoding="utf-8") as f:
        lines = f.readlines()

    doc = docx.Document()
    
    # Page setup
    section = doc.sections[0]
    section.top_margin = Inches(1)
    section.bottom_margin = Inches(1)
    section.left_margin = Inches(1)
    section.right_margin = Inches(1)
    
    # Base Document Colors
    NAVY = (15, 23, 42)        # #0F172A
    DARK_BLUE = (30, 58, 138)  # #1E3A8A
    SLATE = (51, 65, 85)       # #334155
    MUTED = (100, 116, 139)    # #64748B
    ACCENT = (37, 99, 235)     # #2563EB
    
    in_code_block = False
    code_lines = []
    in_table = False
    table_lines = []
    
    def flush_code_block():
        nonlocal code_lines
        if not code_lines:
            return
        code_text = "".join(code_lines)
        table = doc.add_table(rows=1, cols=1)
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        cell = table.cell(0, 0)
        set_cell_background(cell, "F8FAFC")
        set_cell_margins(cell, top=140, bottom=140, left=200, right=200)
        
        # Border XML
        tcPr = cell._element.get_or_add_tcPr()
        borders = parse_xml(
            f'<w:tcBorders {nsdecls("w")}>'
            f'<w:left w:val="single" w:sz="24" w:space="0" w:color="2563EB"/>'
            f'<w:top w:val="none"/>'
            f'<w:right w:val="none"/>'
            f'<w:bottom w:val="none"/>'
            f'</w:tcBorders>'
        )
        tcPr.append(borders)
        
        p = cell.paragraphs[0]
        p.paragraph_format.space_before = Pt(2)
        p.paragraph_format.space_after = Pt(2)
        p.paragraph_format.line_spacing = 1.15
        
        run = p.add_run(code_text.rstrip())
        run.font.name = "Consolas"
        run.font.size = Pt(9.0)
        run.font.color.rgb = RGBColor(30, 41, 59)
        code_lines = []

    def flush_table():
        nonlocal table_lines
        if not table_lines:
            return
        # Parse table rows
        rows_data = []
        for tl in table_lines:
            raw_cells = [c.strip() for c in tl.strip().strip("|").split("|")]
            if all(re.match(r"^:?-+:?$", c) for c in raw_cells if c):
                continue # Header separator row
            rows_data.append(raw_cells)
            
        if not rows_data:
            table_lines = []
            return
            
        col_count = max(len(r) for r in rows_data)
        table = doc.add_table(rows=len(rows_data), cols=col_count)
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        set_table_borders(table, color="CBD5E1", sz="4", val="single")
        
        for row_idx, r_data in enumerate(rows_data):
            row = table.rows[row_idx]
            is_header = (row_idx == 0)
            
            # Prevent row split across pages
            trPr = row._element.get_or_add_trPr()
            trPr.append(parse_xml(f'<w:cantSplit {nsdecls("w")}/>'))
            if is_header:
                trPr.append(parse_xml(f'<w:tblHeader {nsdecls("w")}/>'))
                
            for col_idx in range(col_count):
                cell_text = r_data[col_idx] if col_idx < len(r_data) else ""
                cell = row.cells[col_idx]
                set_cell_margins(cell, top=120, bottom=120, left=140, right=140)
                
                if is_header:
                    set_cell_background(cell, "0F172A")
                elif row_idx % 2 == 1:
                    set_cell_background(cell, "FFFFFF")
                else:
                    set_cell_background(cell, "F8FAFC")
                    
                p = cell.paragraphs[0]
                p.paragraph_format.space_before = Pt(2)
                p.paragraph_format.space_after = Pt(2)
                
                txt_color = (255, 255, 255) if is_header else SLATE
                format_run_inline(p, cell_text, is_bold=is_header, font_size=9.5, color_rgb=txt_color)
                
        # Add spacing after table
        p_space = doc.add_paragraph()
        p_space.paragraph_format.space_before = Pt(0)
        p_space.paragraph_format.space_after = Pt(6)
        table_lines = []

    print("Converting markdown elements to formatted Word document...")
    
    i = 0
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()
        
        # Check code block toggle
        if stripped.startswith("```"):
            if in_code_block:
                in_code_block = False
                flush_code_block()
            else:
                if in_table:
                    in_table = False
                    flush_table()
                in_code_block = True
            i += 1
            continue
            
        if in_code_block:
            code_lines.append(line)
            i += 1
            continue
            
        # Check table line
        if "|" in line and not stripped.startswith(">"):
            if not in_table:
                in_table = True
            table_lines.append(line)
            i += 1
            continue
        else:
            if in_table:
                in_table = False
                flush_table()
                
        # Blank line
        if not stripped:
            i += 1
            continue
            
        # Horizontal Rule
        if stripped in ["---", "***", "___"]:
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(8)
            p.paragraph_format.space_after = Pt(8)
            pBdr = parse_xml(f'<w:pBdr {nsdecls("w")}><w:bottom w:val="single" w:sz="6" w:space="1" w:color="CBD5E1"/></w:pBdr>')
            p._element.get_or_add_pPr().append(pBdr)
            i += 1
            continue

        # Headings
        if stripped.startswith("# "):
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(18)
            p.paragraph_format.space_after = Pt(6)
            p.paragraph_format.keep_with_next = True
            format_run_inline(p, stripped[2:].strip(), is_bold=True, font_size=20, color_rgb=NAVY)
            # Bottom accent border
            pBdr = parse_xml(f'<w:pBdr {nsdecls("w")}><w:bottom w:val="single" w:sz="12" w:space="4" w:color="0F172A"/></w:pBdr>')
            p._element.get_or_add_pPr().append(pBdr)
            i += 1
            continue
            
        elif stripped.startswith("## "):
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(14)
            p.paragraph_format.space_after = Pt(4)
            p.paragraph_format.keep_with_next = True
            format_run_inline(p, stripped[3:].strip(), is_bold=True, font_size=14, color_rgb=DARK_BLUE)
            i += 1
            continue

        elif stripped.startswith("### "):
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(10)
            p.paragraph_format.space_after = Pt(3)
            p.paragraph_format.keep_with_next = True
            format_run_inline(p, stripped[4:].strip(), is_bold=True, font_size=12, color_rgb=SLATE)
            i += 1
            continue

        elif stripped.startswith("#### "):
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(8)
            p.paragraph_format.space_after = Pt(2)
            p.paragraph_format.keep_with_next = True
            format_run_inline(p, stripped[5:].strip(), is_bold=True, font_size=11, color_rgb=MUTED)
            i += 1
            continue

        # Blockquote / Callout
        if stripped.startswith(">"):
            text = stripped.lstrip(">").strip()
            table = doc.add_table(rows=1, cols=1)
            table.alignment = WD_TABLE_ALIGNMENT.CENTER
            cell = table.cell(0, 0)
            set_cell_background(cell, "F8FAFC")
            set_cell_margins(cell, top=100, bottom=100, left=160, right=160)
            
            # Left border styling
            tcPr = cell._element.get_or_add_tcPr()
            borders = parse_xml(
                f'<w:tcBorders {nsdecls("w")}>'
                f'<w:left w:val="single" w:sz="18" w:space="0" w:color="2563EB"/>'
                f'<w:top w:val="none"/>'
                f'<w:right w:val="none"/>'
                f'<w:bottom w:val="none"/>'
                f'</w:tcBorders>'
            )
            tcPr.append(borders)
            
            p = cell.paragraphs[0]
            p.paragraph_format.space_before = Pt(2)
            p.paragraph_format.space_after = Pt(2)
            format_run_inline(p, text, is_italic=True, font_size=10, color_rgb=SLATE)
            
            p_space = doc.add_paragraph()
            p_space.paragraph_format.space_before = Pt(0)
            p_space.paragraph_format.space_after = Pt(4)
            i += 1
            continue

        # Bullet List Items
        if stripped.startswith(("- ", "* ", "+ ")) or re.match(r"^\d+\.\s", stripped):
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Inches(0.25)
            p.paragraph_format.space_before = Pt(1)
            p.paragraph_format.space_after = Pt(3)
            
            if stripped.startswith(("- ", "* ", "+ ")):
                content = stripped[2:].strip()
                run_bullet = p.add_run("•  ")
                run_bullet.font.name = "Calibri"
                run_bullet.font.size = Pt(10.5)
                run_bullet.font.color.rgb = RGBColor(*ACCENT)
                run_bullet.bold = True
            else:
                m = re.match(r"^(\d+\.)\s*(.*)$", stripped)
                prefix = m.group(1)
                content = m.group(2)
                run_num = p.add_run(f"{prefix}  ")
                run_num.font.name = "Calibri"
                run_num.font.size = Pt(10.5)
                run_num.font.color.rgb = RGBColor(*ACCENT)
                run_num.bold = True

            format_run_inline(p, content, font_size=10.5, color_rgb=SLATE)
            i += 1
            continue

        # Standard Body Paragraph
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(2)
        p.paragraph_format.space_after = Pt(6)
        p.paragraph_format.line_spacing = 1.15
        format_run_inline(p, stripped, font_size=10.5, color_rgb=SLATE)
        
        i += 1

    # Flush any remaining buffer
    if in_table:
        flush_table()
    if in_code_block:
        flush_code_block()

    print(f"Saving Word Document to {DOCX_PATH}...")
    doc.save(DOCX_PATH)
    print("SUCCESS: Document converted and saved cleanly!")

if __name__ == "__main__":
    build_docx()

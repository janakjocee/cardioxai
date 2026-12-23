#!/usr/bin/env python3
"""
Core OOXML Dissertation Builder for York St John University MSc (Level 7).
Implements:
  - Standard UK A4 page geometry (8.27" x 11.69") with 1.0" margins (6.27" content width)
  - Times New Roman 12pt body prose, 1.5 line spacing, justified alignment
  - Dual-section numbering: Uppercase Roman (I, II, ...) for Front Matter;
    restarted Arabic (1, 2, ...) for Chapter 1 onwards; suppressed on Title Page
  - Bookmark anchors on all Headings, Figures, and Tables
  - Native PAGEREF + dot-leader Tab Stops for Table of Contents, List of Figures, and List of Tables
  - Automatic updateFields flag in word/settings.xml plus two-pass page estimation
  - Strictly normalized 6.27" tables with repeating headers and cantSplit rows
"""

import os
import re
import math
import docx
from PIL import Image
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT, WD_TAB_LEADER
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.enum.section import WD_SECTION_START
from docx.oxml import parse_xml
from docx.oxml.ns import nsdecls

NAVY = RGBColor(0x1E, 0x3A, 0x8A)
DARK_BLUE = RGBColor(0x1E, 0x40, 0xAF)
BODY_TEXT = RGBColor(0x11, 0x18, 0x27)
MUTED = RGBColor(0x47, 0x55, 0x69)

HEX_NAVY = "1E3A8A"
HEX_ALT = "F8FAFC"
HEX_BORDER = "CBD5E1"
USABLE_WIDTH = 6.27  # A4 8.27" - 2.0" margins
FONT_BODY = "Times New Roman"
FONT_TABLE = "Times New Roman"


def set_cell_margins(cell, top=75, bottom=75, left=95, right=95):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = parse_xml(
        f'<w:tcMar {nsdecls("w")}>'
        f'<w:top w:w="{top}" w:type="dxa"/>'
        f'<w:bottom w:w="{bottom}" w:type="dxa"/>'
        f'<w:left w:w="{left}" w:type="dxa"/>'
        f'<w:right w:w="{right}" w:type="dxa"/>'
        f'</w:tcMar>'
    )
    tcPr.append(tcMar)


def set_cell_bg(cell, hex_color):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{hex_color}"/>')
    tcPr.append(shd)


def set_table_borders(table):
    tblPr = table._tbl.tblPr
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        f'<w:top w:val="single" w:sz="6" w:space="0" w:color="{HEX_BORDER}"/>'
        f'<w:bottom w:val="single" w:sz="8" w:space="0" w:color="{HEX_NAVY}"/>'
        f'<w:insideH w:val="single" w:sz="4" w:space="0" w:color="{HEX_BORDER}"/>'
        f'<w:left w:val="none"/><w:right w:val="none"/><w:insideV w:val="none"/>'
        f'</w:tblBorders>'
    )
    tblPr.append(borders)


def add_field(run, field_instr, cached_text="1"):
    fldChar1 = parse_xml(r'<w:fldChar %s w:fldCharType="begin"/>' % nsdecls('w'))
    instrText = parse_xml(r'<w:instrText %s xml:space="preserve"> %s </w:instrText>' % (nsdecls('w'), field_instr))
    fldChar2 = parse_xml(r'<w:fldChar %s w:fldCharType="separate"/>' % nsdecls('w'))
    t_node = parse_xml(r'<w:t %s>%s</w:t>' % (nsdecls('w'), str(cached_text)))
    fldChar3 = parse_xml(r'<w:fldChar %s w:fldCharType="end"/>' % nsdecls('w'))
    run._r.append(fldChar1)
    run._r.append(instrText)
    run._r.append(fldChar2)
    run._r.append(t_node)
    run._r.append(fldChar3)


def add_bookmark(paragraph, bm_id, bm_name):
    start = parse_xml(f'<w:bookmarkStart {nsdecls("w")} w:id="{bm_id}" w:name="{bm_name}"/>')
    end = parse_xml(f'<w:bookmarkEnd {nsdecls("w")} w:id="{bm_id}"/>')
    paragraph._p.insert(0, start)
    paragraph._p.append(end)


def normalize_widths(col_widths):
    if not col_widths:
        return None
    s = sum(col_widths)
    return [round(w * USABLE_WIDTH / s, 3) for w in col_widths]


def int_to_roman(num):
    val = [1000, 900, 500, 400, 100, 90, 50, 40, 10, 9, 5, 4, 1]
    syb = ["M", "CM", "D", "CD", "C", "XC", "L", "XL", "X", "IX", "V", "IV", "I"]
    roman_num = ""
    i = 0
    while num > 0:
        for _ in range(num // val[i]):
            roman_num += syb[i]
            num -= val[i]
        i += 1
    return roman_num


class DocBuilder:
    def __init__(self, root_dir, page_map=None):
        self.root_dir = root_dir
        self.page_map = page_map or {}
        self.doc = docx.Document()
        self.bm_counter = 100

        # Track layout estimates in points (A4 height = 11.69" = 841.7pt; margins = 144pt -> 697.7pt usable)
        self.usable_h_pt = 697.0
        self.section_num = 1  # 1 = Front Matter (Roman), 2 = Body (Arabic)
        self.cur_page_in_sec = 1
        self.cur_y_pt = 0.0

        self.toc_entries = []     # (level, label, bm_name, est_page_str)
        self.fig_entries = []     # (label, bm_name, est_page_str)
        self.tab_entries = []     # (label, bm_name, est_page_str)
        self.recorded_pages = {}  # bm_name -> est_page_str

        # Enable Word auto-update fields on open
        settings = self.doc.settings.element
        if settings.find('{http://schemas.openxmlformats.org/wordprocessingml/2006/main}updateFields') is None:
            settings.append(parse_xml(f'<w:updateFields {nsdecls("w")} w:val="true"/>'))

        self._configure_styles()
        self._configure_section_one()

    def _configure_styles(self):
        normal = self.doc.styles['Normal']
        normal.font.name = FONT_BODY
        normal.font.size = Pt(12)
        normal.font.color.rgb = BODY_TEXT
        normal.paragraph_format.line_spacing = 1.5
        normal.paragraph_format.space_after = Pt(6)

        for style_name, sz, col in [
            ('Heading 1', 16, NAVY),
            ('Heading 2', 13.5, DARK_BLUE),
            ('Heading 3', 12, BODY_TEXT),
        ]:
            st = self.doc.styles[style_name]
            st.font.name = FONT_BODY
            st.font.size = Pt(sz)
            st.font.bold = True
            st.font.color.rgb = col

    def _configure_section_one(self):
        sec = self.doc.sections[0]
        sec.page_width = Inches(8.27)
        sec.page_height = Inches(11.69)
        sec.top_margin = Inches(1.0)
        sec.bottom_margin = Inches(1.0)
        sec.left_margin = Inches(1.0)
        sec.right_margin = Inches(1.0)
        sec.different_first_page_header_footer = True

        # Roman page numbering in Front Matter starting at I (Cover page is I, Declaration is II)
        sectPr = sec._sectPr
        pgNumType = parse_xml(f'<w:pgNumType {nsdecls("w")} w:fmt="upperRoman" w:start="1"/>')
        sectPr.append(pgNumType)

        # Header for Front Matter (pages II+)
        hdr = sec.header.paragraphs[0]
        hdr.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        hdr.paragraph_format.space_after = Pt(4)
        hr = hdr.add_run("Early-Stage CVD Prediction via Late-Fusion Explainable ML  |  Sarjan Bahadur Thapa (260043443)")
        hr.font.name = FONT_BODY
        hr.font.size = Pt(9)
        hr.font.color.rgb = MUTED
        hdr._p.get_or_add_pPr().append(
            parse_xml(f'<w:pBdr {nsdecls("w")}><w:bottom w:val="single" w:sz="4" w:space="4" w:color="{HEX_BORDER}"/></w:pBdr>')
        )

        # Footer for Front Matter: uppercase Roman page number
        ftr = sec.footer.paragraphs[0]
        ftr.alignment = WD_ALIGN_PARAGRAPH.CENTER
        ftr.paragraph_format.space_before = Pt(4)
        for chunk, fld in [
            ("York St John University  |  MSc Data Science (Level 7)     —     ", None),
            (None, "PAGE"),
            (" | Page", None),
        ]:
            fr = ftr.add_run(chunk or "")
            fr.font.name = FONT_BODY
            fr.font.size = Pt(9)
            fr.font.color.rgb = MUTED
            if fld:
                add_field(fr, fld, "II")

    def start_main_body_section(self):
        """Starts Section 2 (Chapter 1 onwards) with restarted Arabic page numbering (Page 1)."""
        sec2 = self.doc.add_section(WD_SECTION_START.NEW_PAGE)
        sec2.page_width = Inches(8.27)
        sec2.page_height = Inches(11.69)
        sec2.top_margin = Inches(1.0)
        sec2.bottom_margin = Inches(1.0)
        sec2.left_margin = Inches(1.0)
        sec2.right_margin = Inches(1.0)
        sec2.different_first_page_header_footer = False

        sec2.header.is_linked_to_previous = False
        sec2.footer.is_linked_to_previous = False

        sectPr = sec2._sectPr
        for old_pg in sectPr.findall('{http://schemas.openxmlformats.org/wordprocessingml/2006/main}pgNumType'):
            sectPr.remove(old_pg)
        pgNumType = parse_xml(f'<w:pgNumType {nsdecls("w")} w:fmt="decimal" w:start="1"/>')
        sectPr.append(pgNumType)

        hdr = sec2.header.paragraphs[0]
        hdr.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        hdr.paragraph_format.space_after = Pt(4)
        hr = hdr.add_run("Early-Stage CVD Prediction via Late-Fusion Explainable ML  |  Sarjan Bahadur Thapa (260043443)")
        hr.font.name = FONT_BODY
        hr.font.size = Pt(9)
        hr.font.color.rgb = MUTED
        hdr._p.get_or_add_pPr().append(
            parse_xml(f'<w:pBdr {nsdecls("w")}><w:bottom w:val="single" w:sz="4" w:space="4" w:color="{HEX_BORDER}"/></w:pBdr>')
        )

        ftr = sec2.footer.paragraphs[0]
        ftr.alignment = WD_ALIGN_PARAGRAPH.CENTER
        ftr.paragraph_format.space_before = Pt(4)
        for chunk, fld in [
            ("York St John University  |  MSc Data Science (Level 7)     —     Page ", None),
            (None, "PAGE"),
            (" of ", None),
            (None, "NUMPAGES"),
        ]:
            fr = ftr.add_run(chunk or "")
            fr.font.name = FONT_BODY
            fr.font.size = Pt(9)
            fr.font.color.rgb = MUTED
            if fld:
                add_field(fr, fld, "1")

        self.section_num = 2
        self.cur_page_in_sec = 1
        self.cur_y_pt = 0.0

    def _advance_y(self, height_pt):
        self.cur_y_pt += height_pt
        while self.cur_y_pt > self.usable_h_pt:
            self.cur_page_in_sec += 1
            self.cur_y_pt -= self.usable_h_pt

    def _new_page_est(self):
        self.cur_page_in_sec += 1
        self.cur_y_pt = 0.0

    def _cur_page_str(self):
        if self.section_num == 1:
            return int_to_roman(self.cur_page_in_sec)
        return str(self.cur_page_in_sec)

    def _next_bm(self, prefix):
        self.bm_counter += 1
        return self.bm_counter, f"{prefix}_{self.bm_counter}"

    def _est_lines(self, text, font_pt=12.0, width_in=USABLE_WIDTH):
        chars_per_line = max(25, int((width_in * 72.0) / (font_pt * 0.48)))
        lines = 0
        for block in str(text).split('\n'):
            lines += max(1, math.ceil(len(block) / chars_per_line))
        return lines

    def page_break(self):
        self.doc.add_page_break()
        self._new_page_est()

    def h1(self, text, break_before=True, in_toc=True):
        if break_before:
            self.doc.add_page_break()
            self._new_page_est()
        p = self.doc.add_paragraph(style='Heading 1')
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.space_before = Pt(4)
        p.paragraph_format.space_after = Pt(10)
        p.paragraph_format.keep_with_next = True
        r = p.add_run(text)
        r.font.name = FONT_BODY
        r.font.size = Pt(16)
        r.font.bold = True
        r.font.color.rgb = NAVY
        p._p.get_or_add_pPr().append(
            parse_xml(f'<w:pBdr {nsdecls("w")}><w:bottom w:val="single" w:sz="10" w:space="4" w:color="{HEX_NAVY}"/></w:pBdr>')
        )
        bm_id, bm_name = self._next_bm("_Toc")
        add_bookmark(p, bm_id, bm_name)
        pg = self._cur_page_str()
        self.recorded_pages[bm_name] = pg
        if in_toc:
            self.toc_entries.append((1, text, bm_name, self.page_map.get(bm_name, pg)))
        self._advance_y(36.0)
        return p

    def h2(self, text, in_toc=True):
        self._advance_y(34.0)
        p = self.doc.add_paragraph(style='Heading 2')
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.space_before = Pt(14)
        p.paragraph_format.space_after = Pt(6)
        p.paragraph_format.keep_with_next = True
        r = p.add_run(text)
        r.font.name = FONT_BODY
        r.font.size = Pt(13.5)
        r.font.bold = True
        r.font.color.rgb = DARK_BLUE
        bm_id, bm_name = self._next_bm("_Toc")
        add_bookmark(p, bm_id, bm_name)
        pg = self._cur_page_str()
        self.recorded_pages[bm_name] = pg
        if in_toc:
            self.toc_entries.append((2, text, bm_name, self.page_map.get(bm_name, pg)))
        return p

    def h3(self, text, in_toc=True):
        self._advance_y(28.0)
        p = self.doc.add_paragraph(style='Heading 3')
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.space_before = Pt(10)
        p.paragraph_format.space_after = Pt(4)
        p.paragraph_format.keep_with_next = True
        r = p.add_run(text)
        r.font.name = FONT_BODY
        r.font.size = Pt(12)
        r.font.bold = True
        r.font.color.rgb = BODY_TEXT
        bm_id, bm_name = self._next_bm("_Toc")
        add_bookmark(p, bm_id, bm_name)
        pg = self._cur_page_str()
        self.recorded_pages[bm_name] = pg
        if in_toc:
            self.toc_entries.append((3, text, bm_name, self.page_map.get(bm_name, pg)))
        return p

    def p(self, text, align='justify', space_after=6):
        par = self.doc.add_paragraph()
        par.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY if align == 'justify' else (
            WD_ALIGN_PARAGRAPH.CENTER if align == 'center' else WD_ALIGN_PARAGRAPH.LEFT
        )
        par.paragraph_format.line_spacing = 1.5
        par.paragraph_format.space_after = Pt(space_after)
        r = par.add_run(text)
        r.font.name = FONT_BODY
        r.font.size = Pt(12)
        r.font.color.rgb = BODY_TEXT
        lines = self._est_lines(text, 12.0, USABLE_WIDTH)
        self._advance_y(lines * 18.0 + space_after)
        return par

    def bullet(self, lead, text):
        par = self.doc.add_paragraph(style='List Bullet')
        par.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        par.paragraph_format.line_spacing = 1.5
        par.paragraph_format.space_after = Pt(4)
        if lead:
            r1 = par.add_run(lead + " ")
            r1.font.name = FONT_BODY
            r1.font.size = Pt(12)
            r1.font.bold = True
            r1.font.color.rgb = BODY_TEXT
        r2 = par.add_run(text)
        r2.font.name = FONT_BODY
        r2.font.size = Pt(12)
        r2.font.color.rgb = BODY_TEXT
        lines = self._est_lines((lead + " " + text).strip(), 12.0, USABLE_WIDTH - 0.35)
        self._advance_y(lines * 18.0 + 4)
        return par

    def table(self, caption, headers, rows, col_widths=None, font_size=9.5, in_list=True):
        norm_w = normalize_widths(col_widths)
        total_dxa = int(round(USABLE_WIDTH * 1440))
        dxa_widths = (
            [int(round(w * 1440)) for w in norm_w]
            if norm_w
            else [int(total_dxa // len(headers)) for _ in headers]
        )

        # Estimate table height to see if caption + first rows fit on page
        est_row_pts = 0
        for row_data in rows:
            max_lines = 1
            for j, val in enumerate(row_data):
                cw = norm_w[j] if norm_w else USABLE_WIDTH / len(headers)
                max_lines = max(max_lines, self._est_lines(str(val), font_size, max(0.4, cw - 0.15)))
            est_row_pts += max_lines * (font_size * 1.25) + 10
        cap_lines = self._est_lines(caption, 10.5, USABLE_WIDTH)
        total_h = cap_lines * 14 + 26 + est_row_pts + 10
        # Keep short tables (<= 8 rows) from stranding across page breaks cleanly
        keep_whole = len(rows) <= 8
        if self.cur_y_pt > 80 and self.cur_y_pt + (total_h if keep_whole else min(total_h, 180)) > self.usable_h_pt:
            self._new_page_est()

        tbl = self.doc.add_table(rows=len(rows) + 1, cols=len(headers))
        tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
        tbl.autofit = False
        set_table_borders(tbl)

        # Enforce explicit fixed table width + exact gridCol geometry (prevents Word/PDF column/row clipping)
        tblPr = tbl._tbl.tblPr
        for tag in ('tblW', 'tblLayout'):
            for old in tblPr.findall(f'{{http://schemas.openxmlformats.org/wordprocessingml/2006/main}}{tag}'):
                tblPr.remove(old)
        tblPr.append(parse_xml(f'<w:tblW {nsdecls("w")} w:w="{total_dxa}" w:type="dxa"/>'))
        tblPr.append(parse_xml(f'<w:tblLayout {nsdecls("w")} w:type="fixed"/>'))

        tblGrid = tbl._tbl.tblGrid
        for gc in list(tblGrid):
            tblGrid.remove(gc)
        for wdxa in dxa_widths:
            tblGrid.append(parse_xml(f'<w:gridCol {nsdecls("w")} w:w="{wdxa}"/>'))

        hdr_row = tbl.rows[0]
        trPr = hdr_row._tr.get_or_add_trPr()
        trPr.append(parse_xml(f'<w:tblHeader {nsdecls("w")}/>'))
        trPr.append(parse_xml(f'<w:cantSplit {nsdecls("w")}/>'))
        for j, h in enumerate(headers):
            cell = hdr_row.cells[j]
            if norm_w:
                cell.width = Inches(norm_w[j])
            tcPr = cell._tc.get_or_add_tcPr()
            for old_tcw in tcPr.findall('{http://schemas.openxmlformats.org/wordprocessingml/2006/main}tcW'):
                tcPr.remove(old_tcw)
            tcPr.append(parse_xml(f'<w:tcW {nsdecls("w")} w:w="{dxa_widths[j]}" w:type="dxa"/>'))
            set_cell_bg(cell, HEX_NAVY)
            set_cell_margins(cell, top=80, bottom=80, left=90, right=90)
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            cp = cell.paragraphs[0]
            cp.alignment = WD_ALIGN_PARAGRAPH.LEFT
            cp.paragraph_format.space_before = Pt(0)
            cp.paragraph_format.space_after = Pt(0)
            cp.paragraph_format.line_spacing = 1.1
            cp.paragraph_format.keep_with_next = True
            run = cp.add_run(str(h))
            run.font.name = FONT_TABLE
            run.font.size = Pt(font_size)
            run.font.bold = True
            run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)

        for i, row_data in enumerate(rows):
            row = tbl.rows[i + 1]
            rPr = row._tr.get_or_add_trPr()
            rPr.append(parse_xml(f'<w:cantSplit {nsdecls("w")}/>'))
            is_last_row = (i == len(rows) - 1)
            for j, val in enumerate(row_data):
                cell = row.cells[j]
                if norm_w:
                    cell.width = Inches(norm_w[j])
                tcPr = cell._tc.get_or_add_tcPr()
                for old_tcw in tcPr.findall('{http://schemas.openxmlformats.org/wordprocessingml/2006/main}tcW'):
                    tcPr.remove(old_tcw)
                tcPr.append(parse_xml(f'<w:tcW {nsdecls("w")} w:w="{dxa_widths[j]}" w:type="dxa"/>'))
                if i % 2 == 1:
                    set_cell_bg(cell, HEX_ALT)
                set_cell_margins(cell, top=65, bottom=65, left=90, right=90)
                cell.vertical_alignment = WD_ALIGN_VERTICAL.TOP
                cp = cell.paragraphs[0]
                cp.alignment = WD_ALIGN_PARAGRAPH.LEFT
                cp.paragraph_format.space_before = Pt(0)
                cp.paragraph_format.space_after = Pt(0)
                cp.paragraph_format.line_spacing = 1.12
                if is_last_row or keep_whole:
                    cp.paragraph_format.keep_with_next = True
                run = cp.add_run(str(val))
                run.font.name = FONT_TABLE
                run.font.size = Pt(font_size)
                run.font.color.rgb = BODY_TEXT
                if j == 0:
                    run.font.bold = True

        # Place Table caption cleanly BELOW the table (consistent with Figure captions)
        cap = self.doc.add_paragraph()
        cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
        cap.paragraph_format.space_before = Pt(4)
        cap.paragraph_format.space_after = Pt(10)
        rc = cap.add_run(caption)
        rc.font.name = FONT_TABLE
        rc.font.size = Pt(10.0)
        rc.font.bold = True
        rc.font.color.rgb = NAVY

        if in_list:
            bm_id, bm_name = self._next_bm("_Tab")
            add_bookmark(tbl.rows[0].cells[0].paragraphs[0], bm_id, bm_name)
            pg = self._cur_page_str()
            self.recorded_pages[bm_name] = pg
            self.tab_entries.append((caption, bm_name, self.page_map.get(bm_name, pg)))

        self._advance_y(total_h)

    def figure(self, rel_path, caption_title, description, width_in=5.95):
        full_p = os.path.join(self.root_dir, rel_path)
        if not os.path.exists(full_p):
            self.p(f"[Missing figure file: {rel_path}]")
            return
        w_capped = min(width_in, USABLE_WIDTH)
        with Image.open(full_p) as im:
            iw, ih = im.size
        img_h_pt = (w_capped * (ih / iw)) * 72.0
        cap_lines = self._est_lines(caption_title + ". " + description, 10.0, USABLE_WIDTH)
        total_h = img_h_pt + cap_lines * 14.0 + 26.0
        if self.cur_y_pt > 40 and self.cur_y_pt + total_h > self.usable_h_pt:
            self._new_page_est()

        img_p = self.doc.add_paragraph()
        img_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        img_p.paragraph_format.space_before = Pt(8)
        img_p.paragraph_format.space_after = Pt(4)
        img_p.paragraph_format.keep_with_next = True
        run = img_p.add_run()
        run.add_picture(full_p, width=Inches(w_capped))

        cap_p = self.doc.add_paragraph()
        cap_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        cap_p.paragraph_format.space_after = Pt(10)
        bm_id, bm_name = self._next_bm("_Fig")
        add_bookmark(cap_p, bm_id, bm_name)
        pg = self._cur_page_str()
        self.recorded_pages[bm_name] = pg
        self.fig_entries.append((caption_title, bm_name, self.page_map.get(bm_name, pg)))

        r1 = cap_p.add_run(caption_title + ". ")
        r1.font.name = FONT_BODY
        r1.font.size = Pt(10)
        r1.font.bold = True
        r1.font.color.rgb = NAVY
        r2 = cap_p.add_run(description)
        r2.font.name = FONT_BODY
        r2.font.size = Pt(10)
        r2.font.italic = True
        r2.font.color.rgb = MUTED

        self._advance_y(total_h)

    def add_dot_leader_index_line(self, title, bm_name, cached_page, level=1):
        p = self.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.line_spacing = 1.25
        p.paragraph_format.space_after = Pt(3 if level == 1 else 2)
        if level == 2:
            p.paragraph_format.left_indent = Inches(0.22)
        elif level == 3:
            p.paragraph_format.left_indent = Inches(0.44)
        p.paragraph_format.tab_stops.add_tab_stop(
            Inches(USABLE_WIDTH), WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS
        )
        r_title = p.add_run(title + "\t")
        r_title.font.name = FONT_BODY
        r_title.font.size = Pt(11 if level == 1 else 10.5)
        r_title.font.bold = (level == 1)
        r_title.font.color.rgb = NAVY if level == 1 else BODY_TEXT

        r_pg = p.add_run()
        r_pg.font.name = FONT_BODY
        r_pg.font.size = Pt(11 if level == 1 else 10.5)
        r_pg.font.bold = (level == 1)
        r_pg.font.color.rgb = BODY_TEXT
        add_field(r_pg, f"PAGEREF {bm_name} \\h", cached_page)

        self._advance_y(17.0)
        return p

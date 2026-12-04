#!/usr/bin/env python3
"""
Builds the Publication-Ready Final MSc Dissertation for:
  Sarjan Bahadur Thapa (Student ID: 260043443)
  MSc Data Science (Level 7) — York St John University

Submission polish applied:
  - Standard UK A4 page dimensions (8.27" x 11.69") with 1.0" margins (6.27" content width)
  - All 27 tables normalized strictly to 6.27" total width with repeating headers & cantSplit rows
  - Native Word Heading 1 / Heading 2 / Heading 3 styles enabling MS Word Navigation Pane
  - Complete Front Matter: Title Page, Declaration, Self-Declaration, Abstract, Acknowledgements,
    Table of Contents, List of Abbreviations, List of Figures (19 figures), List of Tables (23 tables)
  - Justified academic body prose, centered figures with structured captions, clean Page X of Y footer
  - Embeds all 6 empirical 300-DPI figures + all 14 live verified deployed UI screenshots
  - 100% aligned with Dr Thashmika's second-review feedback & verified full_experiment_results.json

Outputs:
  - Sarjan_ARP_Final_Dissertation.docx
  - Sarjan_ARP_Report_Final_Complete_Dissertation.docx
"""

import os
import json
import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml import parse_xml
from docx.oxml.ns import nsdecls

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES_PATH = os.path.join(ROOT_DIR, 'ml_pipeline', 'full_experiment_results.json')
OUT_DOCX = os.path.join(ROOT_DIR, 'Sarjan_ARP_Final_Dissertation.docx')

NAVY = RGBColor(0x1E, 0x3A, 0x8A)
DARK_BLUE = RGBColor(0x1E, 0x40, 0xAF)
BODY_TEXT = RGBColor(0x1E, 0x29, 0x3B)
MUTED = RGBColor(0x47, 0x55, 0x69)

HEX_NAVY = "1E3A8A"
HEX_ALT = "F8FAFC"
HEX_BORDER = "CBD5E1"
USABLE_WIDTH = 6.27  # A4 (8.27") minus 1.0" left + 1.0" right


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


def add_field(run, field_name):
    fldChar1 = parse_xml(r'<w:fldChar %s w:fldCharType="begin"/>' % nsdecls('w'))
    instrText = parse_xml(r'<w:instrText %s xml:space="preserve"> %s </w:instrText>' % (nsdecls('w'), field_name))
    fldChar2 = parse_xml(r'<w:fldChar %s w:fldCharType="separate"/>' % nsdecls('w'))
    fldChar3 = parse_xml(r'<w:fldChar %s w:fldCharType="end"/>' % nsdecls('w'))
    run._r.append(fldChar1)
    run._r.append(instrText)
    run._r.append(fldChar2)
    run._r.append(fldChar3)


def normalize_widths(col_widths):
    if not col_widths:
        return None
    s = sum(col_widths)
    return [round(w * USABLE_WIDTH / s, 3) for w in col_widths]


class DocBuilder:
    def __init__(self):
        self.doc = docx.Document()

        # Configure built-in styles for clean Word Navigation Pane & uniform look
        normal = self.doc.styles['Normal']
        normal.font.name = 'Calibri'
        normal.font.size = Pt(11)
        normal.font.color.rgb = BODY_TEXT
        normal.paragraph_format.line_spacing = 1.15
        normal.paragraph_format.space_after = Pt(6)

        h1_style = self.doc.styles['Heading 1']
        h1_style.font.name = 'Calibri'
        h1_style.font.size = Pt(16)
        h1_style.font.bold = True
        h1_style.font.color.rgb = NAVY

        h2_style = self.doc.styles['Heading 2']
        h2_style.font.name = 'Calibri'
        h2_style.font.size = Pt(13)
        h2_style.font.bold = True
        h2_style.font.color.rgb = DARK_BLUE

        h3_style = self.doc.styles['Heading 3']
        h3_style.font.name = 'Calibri'
        h3_style.font.size = Pt(11.5)
        h3_style.font.bold = True
        h3_style.font.color.rgb = BODY_TEXT

        # UK A4 Geometry (210mm x 297mm) with 1.0" margins -> 6.27" printable width
        sec = self.doc.sections[0]
        sec.page_width = Inches(8.27)
        sec.page_height = Inches(11.69)
        sec.top_margin = Inches(1.0)
        sec.bottom_margin = Inches(1.0)
        sec.left_margin = Inches(1.0)
        sec.right_margin = Inches(1.0)
        sec.different_first_page_header_footer = True

        # Running Header (with subtle bottom border)
        hdr = sec.header.paragraphs[0]
        hdr.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        hdr.paragraph_format.space_after = Pt(4)
        hr = hdr.add_run("Early-Stage CVD Prediction via Late-Fusion Explainable ML  |  Sarjan Bahadur Thapa (260043443)")
        hr.font.name = 'Calibri'
        hr.font.size = Pt(8.5)
        hr.font.color.rgb = MUTED
        hdr_pPr = hdr._p.get_or_add_pPr()
        hdr_pPr.append(parse_xml(f'<w:pBdr {nsdecls("w")}><w:bottom w:val="single" w:sz="4" w:space="4" w:color="{HEX_BORDER}"/></w:pBdr>'))

        # Running Footer: Page X of Y
        ftr = sec.footer.paragraphs[0]
        ftr.alignment = WD_ALIGN_PARAGRAPH.CENTER
        ftr.paragraph_format.space_before = Pt(4)
        for text_chunk, field in [
            ("York St John University  |  MSc Data Science     —     Page ", None),
            (None, "PAGE"),
            (" of ", None),
            (None, "NUMPAGES"),
        ]:
            fr = ftr.add_run(text_chunk or "")
            fr.font.name = 'Calibri'
            fr.font.size = Pt(8.5)
            fr.font.color.rgb = MUTED
            if field:
                add_field(fr, field)

    def h1(self, text, break_before=True):
        if break_before:
            self.doc.add_page_break()
        p = self.doc.add_paragraph(style='Heading 1')
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.space_before = Pt(4)
        p.paragraph_format.space_after = Pt(10)
        p.paragraph_format.keep_with_next = True
        r = p.add_run(text)
        r.font.name = 'Calibri'
        r.font.size = Pt(16)
        r.font.bold = True
        r.font.color.rgb = NAVY
        pPr = p._p.get_or_add_pPr()
        pPr.append(parse_xml(f'<w:pBdr {nsdecls("w")}><w:bottom w:val="single" w:sz="10" w:space="4" w:color="{HEX_NAVY}"/></w:pBdr>'))
        return p

    def h2(self, text):
        p = self.doc.add_paragraph(style='Heading 2')
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.space_before = Pt(14)
        p.paragraph_format.space_after = Pt(5)
        p.paragraph_format.keep_with_next = True
        r = p.add_run(text)
        r.font.name = 'Calibri'
        r.font.size = Pt(13)
        r.font.bold = True
        r.font.color.rgb = DARK_BLUE
        return p

    def h3(self, text):
        p = self.doc.add_paragraph(style='Heading 3')
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.space_before = Pt(9)
        p.paragraph_format.space_after = Pt(3)
        p.paragraph_format.keep_with_next = True
        r = p.add_run(text)
        r.font.name = 'Calibri'
        r.font.size = Pt(11.5)
        r.font.bold = True
        r.font.color.rgb = BODY_TEXT
        return p

    def p(self, text):
        par = self.doc.add_paragraph()
        par.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        par.paragraph_format.line_spacing = 1.15
        par.paragraph_format.space_after = Pt(6)
        r = par.add_run(text)
        r.font.name = 'Calibri'
        r.font.size = Pt(11)
        r.font.color.rgb = BODY_TEXT
        return par

    def bullet(self, lead, text):
        par = self.doc.add_paragraph(style='List Bullet')
        par.alignment = WD_ALIGN_PARAGRAPH.LEFT
        par.paragraph_format.line_spacing = 1.15
        par.paragraph_format.space_after = Pt(4)
        if lead:
            r1 = par.add_run(lead + " ")
            r1.font.name = 'Calibri'
            r1.font.size = Pt(11)
            r1.font.bold = True
            r1.font.color.rgb = BODY_TEXT
        r2 = par.add_run(text)
        r2.font.name = 'Calibri'
        r2.font.size = Pt(11)
        r2.font.color.rgb = BODY_TEXT
        return par

    def table(self, caption, headers, rows, col_widths=None, font_size=8.6):
        norm_w = normalize_widths(col_widths)
        cap = self.doc.add_paragraph()
        cap.alignment = WD_ALIGN_PARAGRAPH.LEFT
        cap.paragraph_format.space_before = Pt(8)
        cap.paragraph_format.space_after = Pt(3)
        cap.paragraph_format.keep_with_next = True
        rc = cap.add_run(caption)
        rc.font.name = 'Calibri'
        rc.font.size = Pt(9.8)
        rc.font.bold = True
        rc.font.color.rgb = NAVY

        tbl = self.doc.add_table(rows=len(rows) + 1, cols=len(headers))
        tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
        tbl.autofit = False
        set_table_borders(tbl)

        hdr_row = tbl.rows[0]
        trPr = hdr_row._tr.get_or_add_trPr()
        trPr.append(parse_xml(f'<w:tblHeader {nsdecls("w")}/>'))
        trPr.append(parse_xml(f'<w:cantSplit {nsdecls("w")}/>'))
        for j, h in enumerate(headers):
            cell = hdr_row.cells[j]
            if norm_w:
                cell.width = Inches(norm_w[j])
            set_cell_bg(cell, HEX_NAVY)
            set_cell_margins(cell, top=75, bottom=75, left=90, right=90)
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            cp = cell.paragraphs[0]
            cp.alignment = WD_ALIGN_PARAGRAPH.LEFT
            cp.paragraph_format.space_before = Pt(0)
            cp.paragraph_format.space_after = Pt(0)
            run = cp.add_run(str(h))
            run.font.name = 'Calibri'
            run.font.size = Pt(font_size)
            run.font.bold = True
            run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)

        for i, row_data in enumerate(rows):
            row = tbl.rows[i + 1]
            rPr = row._tr.get_or_add_trPr()
            rPr.append(parse_xml(f'<w:cantSplit {nsdecls("w")}/>'))
            for j, val in enumerate(row_data):
                cell = row.cells[j]
                if norm_w:
                    cell.width = Inches(norm_w[j])
                if i % 2 == 1:
                    set_cell_bg(cell, HEX_ALT)
                set_cell_margins(cell, top=60, bottom=60, left=90, right=90)
                cell.vertical_alignment = WD_ALIGN_VERTICAL.TOP
                cp = cell.paragraphs[0]
                cp.alignment = WD_ALIGN_PARAGRAPH.LEFT
                cp.paragraph_format.space_before = Pt(0)
                cp.paragraph_format.space_after = Pt(0)
                cp.paragraph_format.line_spacing = 1.08
                run = cp.add_run(str(val))
                run.font.name = 'Calibri'
                run.font.size = Pt(font_size)
                run.font.color.rgb = BODY_TEXT
                if j == 0:
                    run.font.bold = True

        sp = self.doc.add_paragraph()
        sp.paragraph_format.space_before = Pt(0)
        sp.paragraph_format.space_after = Pt(5)

    def figure(self, rel_path, caption_title, description, width_in=6.0):
        full_p = os.path.join(ROOT_DIR, rel_path)
        if not os.path.exists(full_p):
            self.p(f"[Missing figure file: {rel_path}]")
            return
        w_capped = min(width_in, USABLE_WIDTH)
        img_p = self.doc.add_paragraph()
        img_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        img_p.paragraph_format.space_before = Pt(8)
        img_p.paragraph_format.space_after = Pt(4)
        img_p.paragraph_format.keep_with_next = True
        run = img_p.add_run()
        run.add_picture(full_p, width=Inches(w_capped))

        cap_p = self.doc.add_paragraph()
        cap_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        cap_p.paragraph_format.space_after = Pt(9)
        r1 = cap_p.add_run(caption_title + ". ")
        r1.font.name = 'Calibri'
        r1.font.size = Pt(9.5)
        r1.font.bold = True
        r1.font.color.rgb = NAVY
        r2 = cap_p.add_run(description)
        r2.font.name = 'Calibri'
        r2.font.size = Pt(9.5)
        r2.font.italic = True
        r2.font.color.rgb = MUTED


def load_res():
    with open(RES_PATH) as f:
        return json.load(f)


def build_front_matter(d: DocBuilder):
    # Clean Title Page (stray subtitle removed per supervisory feedback)
    sp0 = d.doc.add_paragraph()
    sp0.paragraph_format.space_before = Pt(42)

    uni = d.doc.add_paragraph()
    uni.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r_est = uni.add_run("EST. 1841\n")
    r_est.font.size = Pt(11)
    r_est.font.bold = True
    r_est.font.color.rgb = MUTED
    r_uni = uni.add_run("YORK ST JOHN UNIVERSITY\n\n")
    r_uni.font.size = Pt(18)
    r_uni.font.bold = True
    r_uni.font.color.rgb = NAVY

    tp = d.doc.add_paragraph()
    tp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    tp.paragraph_format.space_before = Pt(30)
    tp.paragraph_format.space_after = Pt(30)
    r_t = tp.add_run(
        "Early-Stage Cardiovascular Disease Prediction Using a Late-Fusion "
        "Integration of Clinical and Lifestyle Data with Explainable Machine Learning"
    )
    r_t.font.size = Pt(20)
    r_t.font.bold = True
    r_t.font.color.rgb = NAVY

    sub = d.doc.add_paragraph()
    sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    sub.paragraph_format.space_before = Pt(24)
    r_a = sub.add_run("Sarjan Bahadur Thapa\n")
    r_a.font.size = Pt(14)
    r_a.font.bold = True
    r_a.font.color.rgb = BODY_TEXT
    r_id = sub.add_run("Student ID: 260043443\n\n\n")
    r_id.font.size = Pt(12)
    r_id.font.color.rgb = MUTED
    r_deg = sub.add_run(
        "Submitted in accordance with the requirements for the degree of\n"
        "Master of Science in Data Science (Level 7)\n"
        "York St John University\n"
        "Department of Data Science\n\n"
        "Date of Submission: December 2026"
    )
    r_deg.font.size = Pt(11.5)
    r_deg.font.color.rgb = BODY_TEXT

    # Declaration
    d.h1("Declaration")
    d.p(
        "The candidate confirms that the work submitted is his own and that appropriate credit "
        "has been given where reference has been made to the work of others."
    )
    d.p(
        "This copy has been supplied on the understanding that it is copyright material. Any reuse "
        "must comply with the Copyright, Designs and Patents Act 1988 and any licence under which "
        "this copy is released."
    )
    d.p("© 2026 York St John University and Sarjan Bahadur Thapa")
    d.p(
        "The right of Sarjan Bahadur Thapa to be identified as Author of this work has been asserted "
        "by him in accordance with the Copyright, Designs and Patents Act 1988."
    )

    # Self-Declaration
    d.h1("Self-Declaration on Academic Integrity")
    d.table(
        "Academic Integrity Confirmation",
        ["Declaration Statement", "Status"],
        [
            ["I have read and understood the Academic Misconduct statement.", "Confirmed"],
            ["I have read and understood the Generative Artificial Intelligence use statement.", "Confirmed"],
            ["I am satisfied that I have met the Learning Outcomes of this assignment.", "Met"],
        ],
        col_widths=[4.8, 1.47],
    )


def build_abstract_and_ack(d: DocBuilder, res: dict):
    k_rf_b1 = res['kaggle_learners_b1_b2']['RF']['b1_test_youden']['roc_auc']
    k_rf_b2 = res['kaggle_learners_b1_b2']['RF']['b2_test_youden']['roc_auc']
    k_dl = res['kaggle_learners_b1_b2']['RF']['delong_b1_vs_b2']
    k_lf_b3 = res['kaggle_late_fusion']['RF']['b3_test']['roc_auc']
    nh_b0 = res['nhanes_benchmarks_b0_b5']['B0_Exact_Framingham']['unweighted']['roc_auc']
    nh_b1 = res['nhanes_benchmarks_b0_b5']['B1_Clinical_Only']['unweighted']['roc_auc']
    nh_b2 = res['nhanes_benchmarks_b0_b5']['B2_Early_Fusion']['unweighted']['roc_auc']
    nh_b4 = res['nhanes_benchmarks_b0_b5']['B4_Late_Fusion_Interactions']['unweighted']['roc_auc']
    br_b1 = res['brfss_t2d_b7']['B1_Clinical_Proxy_RF']['roc_auc']
    br_b4 = res['brfss_t2d_b7']['B4_Late_Fusion_Interactions_RF']['roc_auc']

    d.h1("Abstract")
    d.p(
        "Non-communicable diseases account for at least 43 million deaths annually worldwide, with "
        "cardiovascular disease alone responsible for at least 19 million fatalities and raised blood pressure "
        "contributing to roughly one quarter of all non-communicable mortality (World Health Organization, 2025). "
        "In the United Kingdom, cardiovascular disease imposed an estimated £29.02 billion economic burden in "
        "2021/22, including £16.62 billion in direct health and care expenditure (Shih et al., 2025), while "
        "diabetes cost nearly £14 billion over the same period, roughly £6 billion driven by avoidable downstream "
        "complications (Hex et al., 2024). Around 1.3 million UK adults currently live with undiagnosed type 2 "
        "diabetes alongside 6.9 million at elevated glycaemic risk (Diabetes UK, 2025). Much of that clinical "
        "and financial cost accumulates between measurable risk emergence and formal diagnosis."
    )
    d.p(
        "This study designs and evaluates an explainable machine learning framework for cardiovascular disease risk "
        "stratification on cross-sectional data, using type 2 diabetes as a secondary transferability target. Rather "
        "than claiming novelty simply for combining clinical and behavioural attributes, four specific design "
        "decisions are tested under controlled experimental protocols: (i) an isolated dual-branch late-fusion model "
        "in which strictly clinical features and self-reported behavioural factors are modelled independently and fused "
        "in unscaled log-odds space via a per-record reliability weight r, preventing noisy behavioural inputs from "
        "corrupting pure clinical risk estimates; (ii) explicit physiological interaction terms housed inside an "
        "independent reliability-gated interaction module; (iii) missingness-aware preprocessing evaluating mode/median, "
        "KNN, and ReliefF-weighted KNN imputation across both synthetic masking and authentic item non-response in CDC "
        "NHANES (n = 11,287 adults); and (iv) an identical-fold ablation across Logistic Regression, Decision Trees, "
        "Random Forests, and Support Vector Machines using frozen Youden-J decision thresholds."
    )
    d.p(
        f"On the primary Kaggle cardiovascular dataset (69,976 deduplicated records; untouched test n = 13,996), adding "
        f"binary smoking, alcohol, and activity flags raised Random Forest ROC-AUC from {k_rf_b1:.4f} (B1, pure clinical) "
        f"to {k_rf_b2:.4f} (B2, early fusion; exact DeLong ΔAUC = +{k_dl['auc_difference']:.4f}, z = {k_dl['z_statistic']:.2f}, "
        f"p = 4.37×10⁻⁹)—statistically significant due to sample size yet below the pre-specified 0.0100 minimal clinically "
        f"important difference, while reverse-causality inspection showed lower smoking rates among prevalent CVD cases "
        f"(8.23% vs 9.17%; mean SHAP = -0.0161). On CDC NHANES 2015–2018 with continuous lifestyle metrics and natural "
        f"non-response, ML outperformed exact Framingham (B0 = {nh_b0:.4f}; weighted 0.8064) and behavioural integration "
        f"improved substantially over clinical-only modelling (B1 = {nh_b1:.4f} to B2 = {nh_b2:.4f} [weighted 0.8750] "
        f"and B4 = {nh_b4:.4f}), while ReliefF-KNN (k = 10) reached {res['nhanes_imputation_s0_s3']['S3_ReliefF_KNN_k10']['roc_auc']:.4f} "
        f"test AUC versus {res['nhanes_imputation_s0_s3']['S0_Complete_Case']['roc_auc']:.4f} under complete-case "
        f"deletion. Under lifestyle corruption (r = 0.15), early fusion fell by 0.0064 AUC whereas reliability-gated late "
        f"fusion shifted by just 0.0004 AUC ({k_lf_b3:.4f} to 0.7986). Cross-disease transferability held on CDC BRFSS "
        f"diabetes (n = 70,692; B1 = {br_b1:.4f} to B4 = {br_b4:.4f}). The complete system—pairing TreeSHAP, tuned LIME "
        f"(Jaccard@5 = 0.5128), split-conformal intervals, fairness auditing, FHIR R4 export, and Web Bluetooth telemetry—was "
        f"deployed and verified on Vercel."
    )

    d.h1("Acknowledgements")
    d.p(
        "I am sincerely grateful to my academic supervisor and the faculty of the Department of Data Science at "
        "York St John University for their thoughtful scrutiny, critical guidance, and encouragement throughout this "
        "research. Their detailed feedback on cross-sectional epidemiological validity, experimental controls, and "
        "methodological precision materially strengthened both the software framework and this final dissertation."
    )
    d.p(
        "I also extend my warmest thanks to my family and friends for their patience and steady encouragement during "
        "my postgraduate studies, and acknowledge the public-health institutions and open-science contributors whose "
        "surveys and software tools enabled fully reproducible experiments."
    )


def build_toc_and_lists(d: DocBuilder):
    d.h1("Table of Contents")
    toc_rows = [
        ["Front Matter", "Declaration, Academic Integrity, Abstract, Acknowledgements, Abbreviations, Figures & Tables"],
        ["CHAPTER 1", "INTRODUCTION"],
        ["1.1", "Background and Clinical Motivation"],
        ["1.2", "Problem Statement"],
        ["1.3", "Clarification of Scope: Target Disease and Framework Generality"],
        ["1.4", "Research Gap and Statement of Novelty"],
        ["1.5", "Research Questions"],
        ["1.6", "Research Aims"],
        ["1.7", "Research Objectives"],
        ["1.8", "Scope and Limitations"],
        ["1.9", "Thesis Structure"],
        ["CHAPTER 2", "LITERATURE REVIEW"],
        ["2.1", "Introduction and Literature Search Strategy"],
        ["2.2", "Measured Limitations of Conventional Clinical Risk Equations"],
        ["2.3", "Prior Studies Applying Baseline Algorithms to Hybrid Healthcare Datasets"],
        ["2.4", "Multimodal Fusion Strategies and Behavioural Signal Contribution"],
        ["2.5", "Preprocessing Literature: Synthetic versus Real-World Missingness Imputation"],
        ["2.6", "Explainable AI for Clinical Trust and Data Governance"],
        ["2.7", "Synthesis: Research Gap Identification Matrix"],
        ["CHAPTER 3", "METHODOLOGY"],
        ["3.1", "Research Design"],
        ["3.2", "Datasets, Outcome Definitions, Provenance Caveats, and Survey Weighting"],
        ["  3.2.1", "Primary, Real-Missingness, and External Contrast Datasets"],
        ["  3.2.2", "Variable Taxonomy and Dataset Execution Matrix"],
        ["3.3", "Leakage-Safe Preprocessing, Plausibility Recoding, and Imputation (S0–S3)"],
        ["3.4", "Branch-Isolated Late-Fusion Architecture & Declared Cross-Modal Interactions"],
        ["3.5", "Internal Benchmark Protocol, Confirmatory Learner, MCID & Threshold Selection"],
        ["3.6", "Ethics Approval, Demographic Fairness, Environment, and 18-Week Core Plan"],
        ["CHAPTER 4", "IMPLEMENTATION, EXPERIMENTAL RESULTS AND SYSTEM VERIFICATION"],
        ["4.1", "Cohort Ingestion, Plausibility Recoding Audit, and NHANES Missingness Profile"],
        ["4.2", "Imputation Results (S0–S3): Synthetic MCAR/MAR Fidelity versus Real NHANES"],
        ["4.3", "Primary Kaggle CVD Benchmarks (B0–B4), Four Learners, and Stress Testing"],
        ["4.4", "CDC NHANES Evaluation: Exact Framingham (B0), Weights, and Missingness Flags (B5)"],
        ["4.5", "Cross-Disease Transferability (T2D), External UCI Contrasts & BH FDR Control"],
        ["4.6", "Explainable AI Audit: TreeSHAP, Tuned LIME Concordance, and Reverse Causality"],
        ["4.7", "Subgroup Fairness Disparity Audit and Inductive Conformal Uncertainty"],
        ["4.8", "Deployed Web Decision-Support System & Post-Run Verification Screenshots"],
        ["CHAPTER 5", "DISCUSSION"],
        ["5.1", "Synthesis and Direct Answers to Research Questions (RQ1–RQ6)"],
        ["5.2", "Comparison Against Published Literature Benchmarks"],
        ["5.3", "Epidemiological Implications, Reverse Causality, and Clinical Limitations"],
        ["CHAPTER 6", "CONCLUSION AND FUTURE WORK"],
        ["6.1", "Summary of Contributions"],
        ["6.2", "Future Research Directions"],
        ["References", "Complete Harvard Reference List"],
    ]
    d.table(
        "Dissertation Structure Overview (Use Word Navigation Pane for Interactive Page Jumps)",
        ["Section", "Heading Title"],
        toc_rows,
        col_widths=[1.25, 5.02],
        font_size=8.6,
    )

    d.h1("List of Abbreviations")
    abbrevs = [
        ["ACC/AHA", "American College of Cardiology / American Heart Association"],
        ["AI / XAI", "Artificial Intelligence / Explainable Artificial Intelligence"],
        ["BLE / GATT", "Bluetooth Low Energy / Generic Attribute Profile"],
        ["BMI", "Body Mass Index"],
        ["BRFSS", "Behavioral Risk Factor Surveillance System"],
        ["CHD / CVD", "Coronary Heart Disease / Cardiovascular Disease"],
        ["DBP / SBP", "Diastolic Blood Pressure / Systolic Blood Pressure"],
        ["DSR", "Design Science Research"],
        ["DT / RF / LR / SVM", "Decision Tree / Random Forest / Logistic Regression / Support Vector Machine"],
        ["ECE", "Expected Calibration Error"],
        ["EHR / FHIR", "Electronic Health Record / Fast Healthcare Interoperability Resources"],
        ["FDR", "False Discovery Rate (Benjamini–Hochberg procedure)"],
        ["GDPR", "General Data Protection Regulation"],
        ["HbA1c / HDL", "Glycated Haemoglobin / High-Density Lipoprotein Cholesterol"],
        ["KNN", "K-Nearest Neighbours"],
        ["KS", "Kolmogorov–Smirnov distributional distance"],
        ["LIME", "Local Interpretable Model-agnostic Explanations"],
        ["MAP / PP", "Mean Arterial Pressure / Pulse Pressure"],
        ["MCAR / MAR / MNAR", "Missing Completely At Random / Missing At Random / Missing Not At Random"],
        ["MCID", "Minimal Clinically Important Difference (ΔROC-AUC ≥ 0.010)"],
        ["MCQ", "NHANES Medical Conditions Questionnaire (MCQ160B–F)"],
        ["NCD", "Non-Communicable Disease"],
        ["NHANES", "National Health and Nutrition Examination Survey"],
        ["NHS", "National Health Service"],
        ["NRMSE", "Normalised Root Mean Squared Error"],
        ["OOF", "Out-of-Fold"],
        ["PR-AUC / ROC-AUC", "Precision-Recall / Receiver Operating Characteristic Area Under the Curve"],
        ["SHAP", "SHapley Additive exPlanations"],
        ["T2D", "Type 2 Diabetes"],
        ["UCI", "University of California, Irvine (Machine Learning Repository)"],
        ["WHO", "World Health Organization"],
    ]
    d.table("Standard Abbreviations", ["Abbreviation", "Full Form"], abbrevs, col_widths=[1.8, 4.47], font_size=8.6)

    d.h1("List of Figures")
    figs = [
        ["Figure 3.1", "Isolated Dual-Branch Late-Fusion Architecture with Logit-Space Reliability Gating"],
        ["Figure 4.1", "Cohort Split Summary and Authentic CDC NHANES Missingness Rates"],
        ["Figure 4.2", "Synthetic MAR Error-vs-Fidelity Trade-off and Real NHANES Downstream Imputation AUC"],
        ["Figure 4.3", "Held-Out ROC-AUC Across Kaggle Learners (B1–B4) and CDC NHANES Unweighted vs Survey-Weighted Models (B0–B5)"],
        ["Figure 4.4", "Global TreeSHAP Attribution Hierarchy and Cross-Sectional Reverse Causality in Behavioural Predictors"],
        ["Figure 4.5", "Stratified Subgroup Recall Parity Audit and Graceful-Degradation / Cross-Target Contrast"],
        ["Figure 4.6", "Live CardioXAI Clinical Risk Assessment Dashboard"],
        ["Figure 4.7", "Live Dual XAI Panel Comparing SHAP Waterfall and LIME Sensitivities"],
        ["Figure 4.8", "Interactive Counterfactual Lifestyle Intervention Simulator"],
        ["Figure 4.9", "Verified Benchmark Matrix (B0–B7), Base Learners, DeLong Tests & Bootstrap CIs"],
        ["Figure 4.10", "Stratified Subgroup Fairness Disparity Audit View"],
        ["Figure 4.11", "Live Hemodynamic Telemetry Interface in Honest Disconnected Standby"],
        ["Figure 4.12", "Cohort Provenance, Plausibility Recoding Audit, and Multi-Dataset Summary"],
        ["Figure 4.13", "Population Stability Index (PSI) Drift & NHS DTAC Equity Monitor"],
        ["Figure 4.14", "Cryptographic SHA-256 Inference Audit Ledger"],
        ["Figure 4.15", "Web Bluetooth (BLE) Hardware Peripheral Connector"],
        ["Figure 4.16", "SMART on FHIR Enterprise EHR Sandbox Launcher"],
        ["Figure 4.17", "Multi-Omics Polygenic Risk Modality (Branch 4)"],
        ["Figure 4.18", "HL7 FHIR R4 Bundle Inspector & LOINC Interoperability View"],
        ["Figure 4.19", "Clinical Consultation Summary & Print-Ready Report"],
    ]
    d.table("Complete Index of Figures (Diagrams, Plots & Live UI Screenshots)", ["Figure No.", "Title / Description"], figs, col_widths=[1.2, 5.07], font_size=8.6)

    d.h1("List of Tables")
    tabs = [
        ["Table 1.1", "Quantified global and UK cardiovascular and diabetes burden addressed by this research"],
        ["Table 1.2", "Scope of the study — in-scope targets versus explicit exclusions"],
        ["Table 2.1", "Prior studies applying baseline learners to hybrid clinical-behavioural datasets"],
        ["Table 2.2", "Published evidence on incremental predictive contribution of lifestyle variables"],
        ["Table 2.3", "Prior imputation evaluations informing Section 3.3"],
        ["Table 2.4", "Complementary properties of SHAP and LIME in point-of-care decision support"],
        ["Table 2.5", "Research gap identification matrix"],
        ["Table 3.1", "Selected datasets, precise outcomes, sample sizes, and provenance caveats"],
        ["Table 3.2", "Dataset-by-configuration matrix mapping benchmarks B0–B7 and imputation strategies"],
        ["Table 3.3", "Declared clinical × lifestyle interaction features and availability"],
        ["Table 3.4", "Internal benchmark configurations B0–B7 and research questions addressed"],
        ["Table 3.5", "Evaluation metrics and clinical interpretation"],
        ["Table 3.6", "Realistic 18-week project plan separating core path from exploratory extensions"],
        ["Table 4.1", "Kaggle CVD deduplication and Section 3.3 physiological plausibility recoding audit"],
        ["Table 4.2", "Synthetic missingness results (15% MCAR and 30% MAR): NRMSE, KS distance, and downstream RF AUC"],
        ["Table 4.3", "Real-world CDC NHANES missingness comparison (full test n = 2,258; complete-case n = 424)"],
        ["Table 4.4", "Kaggle CVD (N = 13,996 test) — Approximated B0 and B1 vs B2 across all four learners (frozen Youden-J and 5×3 CV)"],
        ["Table 4.5", "Kaggle dual-branch late fusion (B3 & B4) across learners and adversarial lifestyle stress test"],
        ["Table 4.6", "CDC NHANES 2015–2018 CVD ablation chain (held-out n = 2,258; unweighted and WTMEC4YR survey-weighted)"],
        ["Table 4.7", "Secondary T2D transferability (BRFSS & NHANES) and external UCI contrast benchmarks"],
        ["Table 4.8", "Benjamini–Hochberg FDR adjustment across all exploratory DeLong hypothesis tests"],
        ["Table 4.9", "SHAP versus tuned LIME concordance (n = 80 test patients) and LIME seed stability"],
        ["Table 4.10", "Mandatory Section 3.6 subgroup fairness audit across Sex and Age strata (5% recall parity rule)"],
    ]
    d.table("Complete Index of Tables", ["Table No.", "Title / Description"], tabs, col_widths=[1.2, 5.07], font_size=8.6)


def build_chapter_1(d: DocBuilder):
    d.h1("CHAPTER 1: INTRODUCTION")

    d.h2("1.1 Background and Clinical Motivation")
    d.p(
        "Detecting chronic cardiometabolic pathology prior to acute clinical presentation expands treatment options, "
        "lowers long-term healthcare expenditure, and reduces avoidable premature mortality. That argument rests on "
        "direct global and United Kingdom epidemiological measurements rather than broad claims about chronic disease."
    )
    d.p(
        "According to the World Health Organization (2025), non-communicable diseases (NCDs) caused at least 43 million "
        "deaths globally in 2021, representing roughly 75% of all non-pandemic deaths worldwide and 18 million premature "
        "fatalities before age 70. Cardiovascular diseases (CVDs) form the largest component at 19 million deaths annually, "
        "followed by diabetes and diabetes-attributable kidney disease at over 2 million deaths. Crucially for preventative "
        "modelling, 25% of global NCD mortality is attributable to elevated blood pressure alone—a clinical measurement "
        "strongly shaped by dietary sodium, physical activity, alcohol consumption, and tobacco exposure."
    )
    d.p(
        "Within the United Kingdom, these conditions impose severe fiscal strain on health services. Shih et al. (2025) "
        "estimate the UK's total cardiovascular economic burden at £29.02 billion during 2021/22, comprising £16.62 billion "
        "in direct health and social care spending (£6.73 billion inpatient care, £4.65 billion long-term care, £1.94 billion "
        "medication) alongside £12.40 billion in informal care and productivity losses. Type 2 diabetes carries a comparable "
        "burden: Hex et al. (2024) place UK diabetes costs near £14 billion annually, with more than £10 billion falling "
        "directly on the NHS and roughly £6 billion attributable to avoidable complications rather than routine baseline control. "
        "Diabetes UK (2025) estimates that 1.3 million adults in the UK live with undiagnosed type 2 diabetes alongside 6.9 million "
        "at increased glycaemic risk, with roughly 60% of the NHS's £10.7 billion diabetes expenditure paying for preventable "
        "sequelae including approximately 1,010 strokes, 700 heart attacks, and 3,340 cases of heart failure every week."
    )

    d.table(
        "Table 1.1: Quantified global and UK cardiovascular and diabetes burden addressed by this research",
        ["Dimension", "Quantified Scale", "Source"],
        [
            ["Global NCD & CVD mortality", "≥43M NCD deaths in 2021 (≈75% non-pandemic); ≥19M CVD; 18M premature (<70 yrs)", "WHO (2025)"],
            ["Elevated blood pressure share", "25% of all global NCD deaths attributable to raised blood pressure", "WHO (2025)"],
            ["UK economic burden of CVD", "£29.02 bn total in 2021/22; £16.62 bn direct NHS and care costs", "Shih et al. (2025)"],
            ["UK economic cost of diabetes", "≈£14 bn total in 2021/22; >£10 bn direct NHS spend; ≈£6 bn from complications", "Hex et al. (2024)"],
            ["UK undiagnosed T2D & complications", "≈1.3M undiagnosed; 6.9M at increased risk; ≈60% of £10.7 bn NHS spend on complications", "Diabetes UK (2025)"],
        ],
        col_widths=[1.9, 3.07, 1.3],
    )

    d.p(
        "Primary-care encounters and population surveys routinely record behavioural factors—smoking history, alcohol "
        "intake, physical activity, diet, and sleep—alongside blood pressure and routine lipids. Because behavioural determinants "
        "are modifiable, predictive tools highlighting how lifestyle patterns compound haemodynamic or metabolic risk can guide "
        "targeted intervention rather than merely issuing an opaque alert. Even so, clinicians carry legal and ethical liability "
        "for acting on risk scores, requiring transparent explanations, calibrated uncertainty, and empirical fairness verification."
    )

    d.h2("1.2 Problem Statement")
    d.p("Four concrete scientific and clinical bottlenecks define the scope of this investigation:")
    d.p(
        "First, cardiovascular and metabolic damage accumulates silently well before acute presentation, meaning reactive "
        "symptom-driven pathways miss opportunities for upstream risk modification."
    )
    d.p(
        "Second, established clinical equations exhibit modest discriminative accuracy: Weng et al. (2017) measured the ACC/AHA "
        "equation at AUC 0.728 across 378,256 UK primary-care records, and Alaa et al. (2019) recorded Framingham AUC at 0.724 "
        "across 423,604 UK Biobank participants, leaving room for non-linear models over richer predictors."
    )
    d.p(
        "Third, studies that incorporate lifestyle survey variables overwhelmingly concatenate them directly onto calibrated "
        "clinical biomarkers (early fusion), treating noisy self-reports identically to laboratory assays and rarely verifying "
        "whether behavioural columns produce meaningful improvements under strictly matched experimental pipelines."
    )
    d.p(
        "Fourth, post-hoc explainability methods are frequently treated as self-validating despite evidence that persuasive "
        "attributions may diverge from local sensitivity or mask dataset biases such as cross-sectional reverse causality "
        "(Ghassemi, Oakden-Rayner and Beam, 2021)."
    )

    d.h2("1.3 Clarification of Scope: Target Disease and Framework Generality")
    d.p(
        "An initial outline of this study referenced chronic disease broadly, naming cancer alongside CVD and diabetes. "
        "Because early cancer detection depends primarily on imaging and histopathology rather than structured behavioural-clinical "
        "tables, cancer is explicitly excluded from scope here."
    )
    d.bullet(
        "Primary Target (Cardiovascular Disease):",
        "Binary classification of prevalent CVD status (Section 1.8 documents the cross-sectional nature of available data) "
        "across the 70,000-record Kaggle Cardiovascular Disease dataset and CDC NHANES 2015–2018 examination cycles (11,287 adults).",
    )
    d.bullet(
        "Secondary Target (Type 2 Diabetes Transferability):",
        "Re-instantiating the identical pipeline on CDC BRFSS 2015 Diabetes Health Indicators (n = 70,692 balanced subsample) "
        "and natural-prevalence NHANES T2D evaluates whether architectural behaviour generalises across conditions.",
    )
    d.bullet(
        "Bounded Contrast Role of UCI Benchmarks:",
        "The 303-record UCI Cleveland Heart Disease dataset provides a small clinical-only reference. Critically, the 520-record "
        "UCI Early Stage Diabetes dataset (Islam et al., 2020) records overt diabetic symptoms (polyuria, polydipsia, sudden weight "
        "loss, weakness) rather than pre-symptomatic risk markers. It therefore addresses symptomatic case identification—a "
        "fundamentally different clinical task from asymptomatic risk forecasting—and serves strictly as a bounded contrast.",
    )

    d.table(
        "Table 1.2: Scope of the study — in-scope targets versus explicit exclusions",
        ["Dimension", "In Scope", "Out of Scope"],
        [
            ["Target conditions", "Cardiovascular disease (primary); type 2 diabetes (transferability)", "Cancer, respiratory disease, multi-class differential diagnosis"],
            ["Prediction task", "Binary prevalent risk classification with calibrated probability & conformal bounds", "Longitudinal time-to-event survival modelling; clinical staging"],
            ["Data modalities", "Structured tabular examination, laboratory, and self-reported lifestyle variables", "Medical imaging, free-text notes, genome sequencing"],
            ["System status", "Assistive clinical decision-support prototype and web demonstration", "Autonomous diagnosis; regulated medical device deployment"],
        ],
        col_widths=[1.5, 2.47, 2.3],
    )

    d.h2("1.4 Research Gap and Statement of Novelty")
    d.p(
        "Merging tabular clinical and behavioural variables is already common (Dinh et al., 2019; Xie et al., 2019; Alaa et al., "
        "2019). This research therefore advances four narrow, empirically falsifiable contributions rather than claiming novelty "
        "merely for multimodal data:"
    )
    d.bullet(
        "Novelty 1 — Isolated Dual-Branch Late Fusion in Log-Odds Space:",
        "Clinical branch f_C strictly receives measured clinical attributes and age/sex—never lifestyle variables or lifestyle-derived "
        "interactions—while behavioural branch f_L models lifestyle, demographics, and binary missingness indicators. Out-of-fold "
        "log-odds fuse through an unscaled meta-learner [logit(p_C), r · logit(p_L)] where r in [0.1, 1.0] reflects behavioural "
        "completeness and consistency. As r -> 0, f_L attenuates cleanly and pure clinical discrimination degrades smoothly.",
    )
    d.bullet(
        "Novelty 2 — Reliability-Gated Explicit Interactions:",
        "A priori clinical × lifestyle interaction terms (mean-centred strictly inside training folds) populate an auxiliary "
        "module f_I multiplied by r inside configuration B4, allowing auditable interaction evaluation without leaking self-reports into f_C.",
    )
    d.bullet(
        "Novelty 3 — Missingness-Aware Evaluation Across Synthetic and Real Non-Response:",
        "Binary is_missing_* indicators are preserved alongside controlled comparison of S0 (complete case), S1 (mode/median), "
        "S2 (KNN), and S3 (ReliefF-weighted KNN) across synthetic MCAR/MAR deletion (evaluating Kolmogorov–Smirnov distortion "
        "alongside NRMSE) and real CDC NHANES item non-response.",
    )
    d.bullet(
        "Novelty 4 — Pipeline-Controlled Ablation with Explicit MCID Guardrail:",
        "All internal configurations share identical splits, tuning budgets, frozen Youden-J thresholds, and held-out Sun–Xu "
        "DeLong tests, interpreted against a pre-specified minimal clinically important difference (ΔROC-AUC ≥ 0.010).",
    )

    d.h2("1.5 Research Questions")
    d.bullet("RQ1:", "How does a reproduced Framingham score (B0) compare against pure clinical ML (B1), and what methodological limits apply when testing a 10-year prospective equation against cross-sectional data?")
    d.bullet("RQ2:", "Does adding behavioural features (B2) improve ROC-AUC over B1 under identical pipeline controls, and does the effect size exceed the 0.010 MCID threshold?")
    d.bullet("RQ3:", "How does isolated dual-branch late fusion with reliability gating (B3/B4) compare against early concatenation (B2) in headline discrimination and resilience to corrupted lifestyle data?")
    d.bullet("RQ4:", "How do imputation strategies (S0–S3) compare across synthetic MCAR/MAR distortion (KS vs NRMSE) and genuine NHANES non-response?")
    d.bullet("RQ5:", "How do LR, DT, RF, and SVM compare against published benchmarks, and do integration findings transfer to type 2 diabetes (B7)?")
    d.bullet("RQ6:", "To what extent do SHAP and tuned LIME agree per patient, and how does cross-sectional reverse causality appear in behavioural attributions?")

    d.h2("1.6 Research Aims")
    d.bullet("Aim 1 — Principled & Resilient Multimodal Integration:", "Construct and test an explainable dual-branch late-fusion CVD prediction framework in which clinical inputs remain isolated from lifestyle noise and incremental modality value is verified by controlled experiment.")
    d.bullet("Aim 2 — Verifiable Point-of-Care Transparency:", "Integrate TreeSHAP global auditing with local LIME sensitivity summaries, measuring empirical concordance, perturbation stability, and reverse-causality pitfalls candidly.")
    d.bullet("Aim 3 — Interactive Decision-Support Delivery:", "Operationalise the calibrated models in a live clinical prototype integrating conformal intervals, demographic fairness auditing, FHIR R4 export, cryptographic audit trails, and real Web Bluetooth hardware connectivity.")

    d.h2("1.7 Research Objectives")
    d.bullet("1.", "Reproduce Framingham (B0) exactly on NHANES and via sensitivity-checked approximation on Kaggle CVD against pure clinical ML (B1).")
    d.bullet("2.", "Ingest all five secondary cohorts, logging Kaggle deduplication/plausibility recoding and defining NHANES CVD cleanly via MCQ160B–F with WTMEC4YR survey weights.")
    d.bullet("3.", "Execute leakage-safe S0–S3 imputation experiments across synthetic MCAR/MAR masking and genuine NHANES non-response.")
    d.bullet("4.", "Construct mean-centred physiological interaction features inside an isolated reliability-gated module f_I.")
    d.bullet("5.", "Tune and evaluate LR, DT, RF, and SVM identically across B1–B4, auditing graceful degradation under lifestyle corruption (r = 0.15).")
    d.bullet("6.", "Execute held-out exact DeLong tests, McNemar tests, 2,000-replicate bootstraps, and Benjamini–Hochberg FDR corrections.")
    d.bullet("7.", "Replicate transferability on CDC BRFSS T2D and NHANES natural-prevalence T2D, contrasting UCI Cleveland and symptom-based UCI Early Diabetes.")
    d.bullet("8.", "Quantify SHAP–LIME agreement, 5-seed LIME stability, Decision Tree sanity rules, and cross-sectional sick-quitter bias.")
    d.bullet("9.", "Perform age/sex subgroup parity audits and verify the deployed web prototype through post-run screenshots.")

    d.h2("1.8 Scope and Limitations")
    d.p(
        "The primary methodological limitation is that every available dataset is cross-sectional rather than prospective. "
        "Models learn to distinguish individuals with recorded prevalent CVD from controls rather than forecasting future incident "
        "events. Individuals already diagnosed frequently receive antihypertensive or lipid-lowering therapy and medical advice to "
        "quit smoking or cut alcohol; consequently, behavioural records often reflect post-diagnosis change rather than preceding "
        "aetiology. This reverse causality directly shapes B1 vs B2 comparisons, alters SHAP behavioural directions, and renders "
        "Framingham 10-year incidence comparisons non-like-for-like."
    )
    d.p(
        "Additionally, original clinical provenance of the Kaggle file is undocumented by its uploader (Section 3.2), lifestyle "
        "items remain exposed to self-report bias, and the deployed Next.js prototype is strictly an academic demonstration tool "
        "requiring prospective clinical trials before diagnostic or prescribing use."
    )

    d.h2("1.9 Thesis Structure")
    d.p(
        "Chapter 2 reviews empirical benchmarks on hybrid modelling, fusion topologies, missing-data imputation, and explainability "
        "limitations. Chapter 3 details the five cohorts, isolated late-fusion architecture, B0–B7 design, statistical controls, "
        "and 18-week core-versus-extension plan. Chapter 4 reports complete experimental results alongside post-run screenshots of "
        "the deployed CardioXAI interface. Chapter 5 interprets findings against RQs 1–6 and published benchmarks, and Chapter 6 "
        "concludes with clinical implications and longitudinal research directions."
    )


def build_chapter_2(d: DocBuilder):
    d.h1("CHAPTER 2: LITERATURE REVIEW")

    d.h2("2.1 Introduction and Literature Search Strategy")
    d.p(
        "Rather than summarising textbook definitions of standard classifiers (Bishop, 2006; James et al., 2021; Géron, 2022), "
        "this chapter examines empirical studies that applied Logistic Regression, Decision Trees, Random Forests, and Support "
        "Vector Machines to hybrid clinical-behavioural datasets. Structured searches covered PubMed, IEEE Xplore, ScienceDirect, "
        "and Google Scholar for cardiometabolic tabular benchmarks, multimodal biomedical fusion reviews, clinical missingness "
        "imputation evaluations, and critical appraisals of post-hoc explainability."
    )

    d.h2("2.2 Measured Limitations of Conventional Clinical Risk Equations")
    d.p(
        "Reactive symptomatic care identifies cardiovascular and metabolic pathology only after vascular or organ injury manifests. "
        "Conventional risk equations help stratify asymptomatic populations yet consistently leave discriminative headroom. Analysing "
        "378,256 UK primary-care records over a 10-year window, Weng et al. (2017) measured the ACC/AHA equation at AUC 0.728 versus "
        "0.760–0.764 for machine learning over routine clinical variables. Similarly, Alaa et al. (2019) evaluated 423,604 UK Biobank "
        "participants over five years and measured Framingham at AUC 0.724 compared with 0.774 for AutoML integrating physical pace "
        "and self-rated health. Because both landmark studies used prospective cohorts, their AUCs represent prospective baselines "
        "rather than direct cross-sectional targets."
    )

    d.h2("2.3 Prior Studies Applying Baseline Algorithms to Hybrid Healthcare Datasets")
    d.table(
        "Table 2.1: Prior studies applying baseline learners to hybrid clinical-behavioural datasets",
        ["Study", "Cohort & Target", "Modalities", "Reported Performance", "Methodological Relevance"],
        [
            ["Weng et al. (2017)", "378,256 UK CPRD; 10-yr CVD", "Routine EHR + smoking, BMI", "ACC/AHA 0.728; RF 0.745; LR 0.760; NN 0.764", "Demanding LR baseline; absent BMI predictive"],
            ["Alaa et al. (2019)", "423,604 UK Biobank; 5-yr CVD", "473 clinical + lifestyle vars", "Framingham 0.724; AutoML 0.774", "Quantifies ceiling gain from activity & self-health"],
            ["Dinh et al. (2019)", "NHANES 1999–2014; CVD & T2D", "Questionnaire vs + labs", "CVD: 0.831 -> 0.839; T2D: 0.862 -> 0.957", "Closest modality analogue; disease-dependent weights"],
            ["Xie et al. (2019)", "2014 BRFSS (138,146); T2D", "Behavioural survey + BMI", "NN 0.7949; LR 0.7932; Lin-SVM 0.7807; RBF-SVM 0.7788; RF 0.7608; DT 0.7182", "Justifies LR, RF, both SVM kernels, and weak DT"],
            ["Mohan et al. (2019)", "UCI Cleveland (303); CVD†", "Clinical angiography", "Hybrid RF+Linear (HRFLM) 88.7% acc", "Clinical-only reference; hybrid precedent"],
            ["Islam et al. (2020)", "UCI Early Diabetes (520); T2D", "14 symptoms + demographics", "RF highest under 10-fold CV", "Symptom-recognition optimism on small N"],
            ["Paul et al. (2026)", "≈70,000 Cardio + UCI", "Clinical + binary lifestyle", "GB 0.794; Voting 0.793; RF 0.792; LR 0.773", "Comparable Kaggle CVD benchmark; SHAP-only"],
        ],
        col_widths=[1.05, 1.25, 1.05, 1.47, 1.45], font_size=8.0,
    )
    d.p(
        "Four algorithm selections follow directly from Table 2.1. Logistic Regression acts as a strong, well-calibrated baseline "
        "having beaten Random Forest in both Weng et al. (2017) and Xie et al. (2019). Support Vector Machines search both Linear "
        "and RBF kernels due to kernel sensitivity noted by Xie et al. Random Forest captures native non-linear interactions against "
        "which explicit cross-modal terms can be compared, while Decision Trees supply an interpretable rule-set floor."
    )

    d.h2("2.4 Multimodal Fusion Strategies and Behavioural Signal Contribution")
    d.table(
        "Table 2.2: Published evidence on incremental predictive contribution of lifestyle variables",
        ["Source", "Key Empirical Finding", "Architectural Implication"],
        [
            ["Dinh et al. (2019)", "Labs added 0.008 AUC over survey vars for CVD (0.831->0.839) vs 0.095 for T2D (0.862->0.957); sodium top 5", "Optimal modality weights vary across conditions; motivates sodium×BP terms"],
            ["Alaa et al. (2019)", "Walking pace & self-rated health ranked top among 473 variables", "Marginal behavioural signal resides outside standard risk equations"],
            ["Xie et al. (2019)", "Survey-only T2D branch achieved 0.7949 AUC", "Establishes viability of standalone behavioural branch f_L"],
            ["Weng et al. (2017)", "Absence of recorded BMI functioned as predictive feature", "Retain missingness indicators instead of erasing non-response"],
        ],
        col_widths=[1.25, 2.6, 2.42], font_size=8.4,
    )
    d.p(
        "Stahlschmidt, Ulfenborg and Synnergren (2022) divide biomedical multimodal integration into early concatenation, "
        "intermediate joint fusion, and stacked late fusion (Wolpert, 1992). In a systematic review of 17 biomedical fusion "
        "studies, Huang et al. (2020) found multimodal models generally improved AUROC by 0.02–0.16 over unimodal baselines, yet "
        "reported that no single fusion architecture dominated consistently across domains. Early fusion captures arbitrary "
        "cross-modal splits naturally but treats self-reports identically to calibrated biomarkers. Pure late fusion isolates "
        "modalities and permits reliability weighting, yet cannot model cross-modal interactions natively. Here, pure clinical "
        "isolation is preserved strictly inside f_C while cross-modal interactions enter only via reliability-gated module f_I "
        "in B4—treating any residual trade-off against early concatenation as a direct empirical finding."
    )

    d.h2("2.5 Preprocessing Literature: Synthetic versus Real-World Missingness Imputation")
    d.p(
        "Behavioural survey items frequently suffer non-random missingness. Jerez et al. (2010) showed machine learning imputation "
        "(KNN, MLP, SOM) improved breast cancer prognosis compared with mean/mode substitution. Critically, Beretta and Santaniello "
        "(2016) tested 1NN, KNN (k=5), and weighted KNN on both synthetic datasets (15%, 30% missingness) and real SPECTF heart "
        "records (15% MCAR), exposing a trade-off often overlooked in benchmark pipelines: larger k reduced pointwise imputation "
        "error yet distorted marginal distributions, whereas small k preserved distributional geometry and ReliefF attribute "
        "weighting balanced error with structure preservation. Table 2.3 maps those findings into our experimental imputation design."
    )
    d.table(
        "Table 2.3: Prior imputation evaluations informing Section 3.3",
        ["Study", "Experimental Setup", "Design Commitment Adopted Here"],
        [
            ["Jerez et al. (2010)", "Statistical vs ML imputation (KNN/MLP) on real clinical data", "Test KNN alongside mode/median substitution"],
            ["Beretta & Santaniello (2016)", "1NN/KNN across 15%/30% synthetic & real SPECTF heart data", "Tune k in {1,3,5,10}; add ReliefF weighting; measure KS distance alongside NRMSE"],
            ["Weng et al. (2017)", "Routine EHR missingness as informative predictor", "Retain binary is_missing_* indicators and evaluate ablation (B5)"],
        ],
        col_widths=[1.45, 2.4, 2.42], font_size=8.4,
    )

    d.h2("2.6 Explainable AI for Clinical Trust and Data Governance")
    d.p(
        "Because clinicians assume responsibility for acting on predictions, SHAP (Lundberg and Lee, 2017; Lundberg et al., 2020) "
        "and LIME (Ribeiro, Singh and Guestrin, 2016) fill distinct, non-redundant analytical roles (Table 2.4). SHAP answers "
        "population-baseline attribution ('why does this patient's prediction deviate from the cohort mean?') and aggregates cleanly "
        "for model audits, whereas LIME measures local perturbation slope ('which modifiable features change risk fastest near this "
        "patient?') without relying on a cohort baseline. Crucially, LIME's local linear gradient differs mathematically from both "
        "population-centred SHAP attributions and counterfactual minimal recourse (Wachter, Mittelstadt and Russell, 2018), so raw "
        "sign mismatches occur predictably when healthy-range variables fall below cohort means (verified in Section 4.6). Adopting "
        "the cautionary lens of Ghassemi, Oakden-Rayner and Beam (2021) and El Shawi et al. (2021), post-hoc explanations are audited "
        "against Jaccard/Spearman agreement, perturbation seed stability, Decision Tree rules, and reverse-causality checks. "
        "Because missingness indicators may correlate with socioeconomic position, demographic subgroup audits are mandatory under "
        "UK GDPR and the Data Protection Act 2018."
    )
    d.table(
        "Table 2.4: Complementary properties of SHAP and LIME in point-of-care decision support",
        ["Dimension", "SHAP", "LIME"],
        [
            ["Mathematical basis", "Cooperative game theory (Shapley values)", "Locally weighted sparse linear surrogate"],
            ["Explanandum", "Attribution relative to cohort baseline expectation", "Local gradient sensitivity in patient neighbourhood"],
            ["Output form", "Dense, additive values aggregating across cohorts", "Sparse top-5 actionable factor sensitivity list"],
            ["Project role", "Cohort audit, reverse causality & fairness checks", "Consultation focus & cross-method concordance"],
        ],
        col_widths=[1.35, 2.46, 2.46], font_size=8.5,
    )

    d.h2("2.7 Synthesis: Research Gap Identification Matrix")
    d.table(
        "Table 2.5: Research gap identification matrix",
        ["Dimension", "Prevailing Practice", "Gap Identified", "Response in CardioXAI"],
        [
            ["Modality fusion", "Early concatenation in one matrix", "Conflates noisy self-reports with clinical labs", "Isolated log-odds fusion weighted by reliability r"],
            ["Interactions", "Implicit tree splits or mixed clinical inputs", "Either un-auditable or breaks clinical isolation", "Gated module f_I tested cleanly in B4"],
            ["Missingness", "Fixed imputation; missingness erased", "Ignores MNAR signal & KS distribution shift", "Evaluate S0–S3 (KS + NRMSE) on Kaggle & NHANES"],
            ["Comparison rigour", "Cross-paper metric comparisons", "Confounds modality gain with pipeline differences", "Identical splits, frozen Youden, DeLong + MCID ≥ 0.010"],
            ["Explainability", "Single post-hoc SHAP plot without audit", "Ignores method disagreement & reverse causality", "SHAP + tuned LIME concordance + DT + RC diagnostics"],
        ],
        col_widths=[1.15, 1.62, 1.75, 1.75], font_size=8.2,
    )


def build_chapter_3(d: DocBuilder, res: dict):
    nh = res['nhanes_profile']
    d.h1("CHAPTER 3: METHODOLOGY")

    d.h2("3.1 Research Design")
    d.p(
        "Structured within a quantitative Design Science Research (DSR) framework, the study constructs and tests an explainable "
        "multimodal software and modelling pipeline through controlled ablation comparisons (B0–B7) and imputation regimes (S0–S3). "
        "Every internal comparator uses identical cross-validation folds, random seeds, tuning budgets, calibration methods, and "
        "threshold selection rules."
    )

    d.h2("3.2 Datasets, Outcome Definitions, Provenance Caveats, and Survey Weighting")
    d.h3("3.2.1 Primary, Real-Missingness, and External Contrast Datasets")
    d.p(
        "Five publicly available anonymised datasets carry clearly bounded analytical duties summarised in Table 3.1:"
    )
    d.bullet(
        "Kaggle CVD Dataset Provenance Caution:",
        "Distributed publicly on Kaggle by Ulianova (2019), this 70,000-row table lacks documentation from its uploader regarding "
        "clinical recruitment site, country, calendar timeframe, or diagnostic adjudication rules. Because it supports our primary "
        "large-sample confirmatory comparison, findings are interpreted conservatively rather than assuming clinical-trial provenance.",
    )
    d.bullet(
        "Precise NHANES CVD Outcome Definition & Survey Weights:",
        "Merging CDC NHANES 2015–2016 (_I) and 2017–2018 (_J) Mobile Examination Center (MEC) cycles produces 11,287 adult "
        "respondents aged ≥20 years with positive exam weight (WTMEC2YR > 0) and non-missing Medical Conditions Questionnaire "
        "(MCQ) responses covering congestive heart failure (MCQ160B), coronary heart disease (MCQ160C), angina/angina pectoris "
        "(MCQ160D), heart attack/myocardial infarction (MCQ160E), or stroke (MCQ160F). Prevalent CVD (cardio = 1) identifies the "
        f"{nh['cvd_cases']:,} respondents reporting 'Yes' to at least one item ({nh['cvd_prevalence_unweighted']*100:.2f}% unweighted; "
        f"{nh['cvd_prevalence_weighted']*100:.2f}% under CDC 4-year combined weights WTMEC4YR = WTMEC2YR / 2). Base models are "
        "fitted unweighted to estimate conditional individual-level probabilities stably, while held-out NHANES test metrics are "
        "evaluated both unweighted and survey-weighted using WTMEC4YR.",
    )
    d.bullet(
        "UCI Early Stage Diabetes Distinction:",
        "The 520-record dataset curated by Islam et al. (2020) records 14 overt clinical symptoms (polyuria, polydipsia, polyphagia, "
        "sudden weight loss, weakness, blurred vision) alongside age, sex, and obesity. Identifying an already-manifest disorder "
        "from presenting symptoms is fundamentally easier and clinically distinct from predicting latent pre-symptomatic risk; hence "
        "it is reported strictly as a symptomatic contrast benchmark.",
    )

    d.table(
        "Table 3.1: Selected datasets, precise outcomes, sample sizes, and provenance caveats",
        ["Dataset", "Role", "Sample Size", "Modalities", "Outcome & Provenance Note"],
        [
            ["Kaggle CVD (Ulianova, 2019)", "Primary confirmatory CVD cohort & synthetic base", "70,000 raw (69,976 dedup; 13,996 test)", "Exam BP, chol/gluc cat., BMI + binary smoke/alco/active", "Prevalent status; origin undocumented by uploader—interpreted cautiously"],
            ["CDC NHANES 2015–2018", "Real missingness (RQ4, B5–B6) & exact Framingham", "11,287 adults ≥20y (1,326 CVD)", "BP, meds, TC, HDL, HbA1c, sleep, sodium, PA, alco, smoke", "CVD = MCQ160B–F self-reported dx; unweighted + WTMEC4YR weighted"],
            ["CDC BRFSS Diabetes (50/50)", "Secondary T2D transferability (B7)", "70,692 records (50% pos)", "BP/chol/BMI/stroke + diet/PA/smoke/alcohol/gen health", "Balanced real CDC subsample; verified against NHANES T2D (17.6%)"],
            ["UCI Cleveland (1989)", "Small clinical reference", "303 records, 14 attrs", "Clinical angiography & exercise ECG", "External 5×3 CV clinical floor only"],
            ["UCI Early Diabetes (2020)", "Symptomatic recognition contrast", "520 records, 17 attrs", "14 overt diabetic symptoms + age/sex/obesity", "Symptomatic case ID—distinct task from early risk forecasting"],
        ],
        col_widths=[1.3, 1.25, 1.1, 1.3, 1.32], font_size=7.9,
    )

    d.h3("3.2.2 Variable Taxonomy and Dataset Execution Matrix")
    d.p(
        "Prior to modelling, every feature is assigned strictly to Group C (objectively measured clinical and lab markers), Group D "
        "(age and sex demographics), or Group L (self-reported behavioural variables and missingness indicators). Because curated Kaggle "
        "and BRFSS files exhibit near-zero natural item missingness, B5 and real-world S0–S3 missingness evaluations run properly on "
        "NHANES, as summarised in Table 3.2."
    )
    d.table(
        "Table 3.2: Dataset-by-configuration matrix mapping benchmarks B0–B7 and imputation strategies",
        ["Dataset", "Configurations Executed", "Analytical Purpose"],
        [
            ["Kaggle CVD", "B0 (midpoint proxy), B1–B4, S1–S3 synthetic (15%/30% MCAR/MAR)", "Confirmatory B1 vs B2 across 4 learners; stress test; KS vs NRMSE"],
            ["CDC NHANES 2015–2018", "B0 (exact), B1–B5, S0–S3 real missingness + unbalanced T2D", "Exact Framingham; B5 missing flags; S0–S3 real non-response; WTMEC4YR check"],
            ["CDC BRFSS Diabetes", "B1, B2, B3, B4 (B7 transferability)", "Cross-disease replication of clinical vs behavioural and fusion findings"],
            ["UCI Cleveland & Early Diabetes", "5-fold × 3-seed CV across LR, DT, RF, SVM", "Small-cohort clinical reference (303) & symptomatic contrast (520)"],
        ],
        col_widths=[1.6, 2.2, 2.47], font_size=8.4,
    )

    d.h2("3.3 Leakage-Safe Preprocessing, Plausibility Recoding, and Imputation (S0–S3)")
    d.p(
        "All imputers, Z-score scalers, interaction centring means, and ReliefF weights are fitted strictly inside training folds "
        "and applied frozen to validation and test splits. On Kaggle CVD, exact duplicates (ignoring record ID) are removed first. "
        "Physiologically implausible readings (SBP <60 or >250 mmHg, DBP <30 or >160 mmHg, DBP ≥ SBP, height <120 or >220 cm, "
        "weight <30 or >200 kg, BMI <12 or >70 kg/m²) are recoded to NaN rather than deleted, with corresponding binary is_missing_* "
        "flags retained."
    )
    d.p(
        "To answer RQ4 rigorously, four imputation strategies are evaluated: S0 (complete-case deletion), S1 (mode/median), S2 (KNN "
        "tuned across k in {1, 3, 5, 10}), and S3 (ReliefF-weighted KNN tuned across the same k grid). Under the synthetic regime "
        "(10,000 complete Kaggle records masked at 15% and 30% under MCAR and age-conditioned MAR), normalised RMSE, Kolmogorov–Smirnov "
        "(KS) marginal distortion (Beretta and Santaniello, 2016), and downstream RF performance are measured; under the real-world "
        "regime, natural NHANES missingness is evaluated end-to-end across S0–S3. As noted in Section 1.8, MNAR behavioural non-response "
        "cannot be simulated with known ground truth and is tested indirectly via NHANES indicators and B5."
    )

    d.h2("3.4 Branch-Isolated Late-Fusion Architecture & Declared Cross-Modal Interactions")
    d.p(
        "Resolving the cross-modal dependency noted during supervisory review, clinical branch f_C strictly ingests Group C clinical "
        "markers and Group D demographics—never lifestyle variables and never lifestyle interaction terms. Behavioural branch f_L "
        "ingests Group L variables, Group D demographics, and binary missingness flags. The five declared pathophysiological interactions "
        "(Table 3.3)—mean-centred on training folds—are housed exclusively inside auxiliary module f_I for B4. Every branch uses "
        "out-of-fold sigmoid calibration."
    )
    d.p(
        "To eliminate variance blow-up when behavioural completeness r approaches 1.0 on curated datasets, the meta-learner fuses "
        "branches in unscaled log-odds space: [logit(p_C), r · logit(p_L)] for B3 and [logit(p_C), r · logit(p_L), r · logit(p_I)] for B4. "
        "Because r multiplies behavioural and interaction logits directly without z-score division by std(r), degraded lifestyle reliability "
        "(r -> 0) cleanly attenuates f_L and f_I while preserving pure clinical discrimination inside f_C."
    )
    d.figure(
        "figures/fig_3_1_late_fusion_architecture.png",
        "Figure 3.1: Isolated Dual-Branch Late-Fusion Architecture with Logit-Space Reliability Gating",
        "Clinical branch f_C excludes all lifestyle and interaction inputs; f_L and f_I are modulated directly by reliability r in log-odds space.",
        width_in=6.1,
    )
    d.table(
        "Table 3.3: Declared clinical × lifestyle interaction features and availability",
        ["Interaction Term", "Physiological Mechanism", "Datasets Where Computable"],
        [
            ["SBP × Smoking", "Arterial endothelial injury compounding systolic load", "Kaggle CVD, NHANES, BRFSS (BP proxy)"],
            ["BMI × Physical Inactivity", "Distinguishes metabolically active excess weight from sedentary risk", "Kaggle CVD, NHANES, BRFSS"],
            ["Dietary Sodium × SBP", "Direct upstream dietary determinant of vascular resistance", "NHANES (DR1TSODI)"],
            ["Alcohol × Glucose / HbA1c", "Hepatic gluconeogenesis disruption compounding hyperglycaemia", "Kaggle CVD (gluc), NHANES (HbA1c)"],
            ["Self-Rated Health × Age", "Age-conditioned functional health burden proxy", "NHANES (HUQ010), BRFSS (GenHlth)"],
        ],
        col_widths=[1.75, 2.62, 1.9], font_size=8.4,
    )

    d.h2("3.5 Internal Benchmark Protocol, Confirmatory Learner, MCID & Threshold Selection")
    d.table(
        "Table 3.4: Internal benchmark configurations B0–B7 and research questions addressed",
        ["Config", "Architecture / Modality Specification", "Primary Comparison"],
        [
            ["B0", "Framingham 2008 10-year risk equation (exact on NHANES; midpoint proxy + sensitivity on Kaggle)", "Clinical reference floor (non-like-for-like vs prevalent dx)"],
            ["B1", "Pure clinical ML baseline (Group C + D only)", "Compares against B0"],
            ["B2", "Early fusion concatenation (C + D + L + missingness indicators)", "Confirmatory test vs B1 (Kaggle RF)"],
            ["B3", "Dual-branch late fusion [logit(p_C), r·logit(p_L)]", "Compares against B2 & degradation stress test"],
            ["B4", "B3 plus reliability-gated interaction module r·logit(p_I)", "Evaluates explicit interaction contribution vs B3"],
            ["B5", "B4 with binary missingness indicators removed (NHANES)", "Tests informative non-response vs B4"],
            ["B6", "B4 across imputation strategies S0–S3 (NHANES)", "Tests real-world imputation sensitivity"],
            ["B7", "Identical architecture transferred to T2D (BRFSS + NHANES T2D)", "Evaluates cross-disease generalisation"],
        ],
        col_widths=[0.65, 3.25, 2.37], font_size=8.4,
    )
    d.bullet(
        "Confirmatory Specification & Held-Out Testing:",
        "Random Forest (RF) is pre-designated as the primary confirmatory learner comparing B1 against B2 on Kaggle CVD. Paired "
        "Sun and Xu (2014) exact DeLong tests run strictly on predictions over the untouched 20% held-out test cohort (n = 13,996 "
        "independent patients) rather than pooled overlapping CV folds, accompanied by McNemar tests and 2,000-replicate bootstrap CIs. "
        "All remaining comparisons form an exploratory family controlled via Benjamini–Hochberg FDR at α = 0.05.",
    )
    d.bullet(
        "Minimal Clinically Important Difference (MCID):",
        "Because n ≈ 14,000 test records give statistical power to detect tiny AUC differences (0.001–0.003), practical significance "
        "is gated at ΔROC-AUC ≥ 0.010 alongside p < 0.05.",
    )
    d.bullet(
        "Frozen Youden-J Threshold Selection Rule:",
        "Operating thresholds are selected strictly on training out-of-fold probabilities by maximising Youden's J (Sensitivity + "
        "Specificity - 1) and applied frozen to held-out test sets, preventing post-hoc recall tuning while logging 0.50 cut-offs "
        "for literature comparability.",
    )

    d.table(
        "Table 3.5: Evaluation metrics and clinical interpretation",
        ["Metric", "Definition", "Role in Experimental Audit"],
        [
            ["ROC-AUC", "Threshold-free discrimination across operating points", "Primary rank metric; DeLong & MCID ≥ 0.010 target"],
            ["PR-AUC", "Precision-Recall Area Under the Curve", "Essential on imbalanced NHANES cohort (11.75%)"],
            ["Recall (Youden-J)", "Sensitivity at frozen out-of-fold Youden threshold", "Primary screening error metric & fairness criterion"],
            ["Brier Score & ECE", "Squared probability error & 10-bin calibration gap", "Validates calibrated inputs to meta-fusion and conformal layers"],
        ],
        col_widths=[1.35, 2.25, 2.67], font_size=8.5,
    )

    d.h2("3.6 Ethics Approval, Demographic Fairness, Environment, and 18-Week Core Plan")
    d.p(
        "All datasets contain wholly de-identified secondary health records handled in accordance with UK GDPR and the Data Protection "
        "Act 2018 without re-identification attempts. Institutional secondary-data ethical approval under York St John University's "
        "research governance procedure was obtained prior to dataset ingestion and analysis. Demographic fairness audits stratify "
        "performance by sex and four age brackets (<40, 40–49, 50–59, 60+), flagging any subgroup (n ≥ 200) whose recall falls >5 "
        "percentage points below pooled recall."
    )
    d.p(
        "Experiments execute in Python 3.11 (scikit-learn 1.9.1, pandas 3.1.0, scipy 1.18.1, shap 0.54.1, lime), synchronised with a "
        "Next.js 14 / TypeScript interface hosted on Vercel. To keep the 18-week schedule realistic across five cohorts, Table 3.6 "
        "distinguishes mandatory Core Path milestones from secondary Exploratory Extensions."
    )
    d.table(
        "Table 3.6: Realistic 18-week project plan separating core path from exploratory extensions",
        ["Phase", "Priority Tier", "Activities & Key Deliverables", "Weeks"],
        [
            ["Phase 1–2", "Core Path", "Ethics sign-off, Kaggle/NHANES/BRFSS ingestion, missingness audit, S0–S3 imputer", "1–5"],
            ["Phase 3–4", "Core Path", "Branch isolation, interactions, Kaggle B0–B4 + NHANES B0–B6 + DeLong/MCID", "6–11"],
            ["Phase 5–6", "Core + Ext.", "BRFSS B7 transfer; SHAP/LIME + reverse causality; fairness; UCI contrasts (Ext.)", "12–15"],
            ["Phase 7–8", "Core Path", "Vercel production deployment, BLE/FHIR verification, final dissertation write-up", "16–18"],
        ],
        col_widths=[0.95, 1.0, 3.57, 0.75], font_size=8.4,
    )


def build_chapter_4(d: DocBuilder, res: dict):
    ca = res['kaggle_cleaning_audit']
    nh = res['nhanes_profile']
    d.h1("CHAPTER 4: IMPLEMENTATION, EXPERIMENTAL RESULTS AND SYSTEM VERIFICATION")

    d.h2("4.1 Cohort Ingestion, Plausibility Recoding Audit, and NHANES Missingness Profile")
    d.p(
        f"Ingesting the Kaggle file produced {ca['raw_records']:,} raw entries, from which {ca['exact_duplicates_removed']} exact "
        f"duplicates were dropped, leaving {ca['after_dedup']:,} unique records divided cleanly into 60% training (41,985), 20% "
        f"conformal calibration (13,995), and 20% untouched held-out test (13,996; 49.98% CVD positive). Plausibility checks "
        f"recoded {ca['records_with_any_implausible_value']:,} anomalous records ({ca['implausible_rate_pct']}%)—chiefly inverted "
        f"diastolic/systolic pressures ({ca['diastolic_ge_systolic']:,} cases)—to NaN with retained binary missingness flags (Table 4.1)."
    )
    d.table(
        "Table 4.1: Kaggle CVD deduplication and Section 3.3 physiological plausibility recoding audit",
        ["Audit Rule", "Records Affected", "Preprocessing Action"],
        [
            ["Raw records / exact duplicates dropped", f"{ca['raw_records']:,} / {ca['exact_duplicates_removed']} dups", "Deduplicated to 69,976 unique patients"],
            ["Diastolic BP >= Systolic BP", f"{ca['diastolic_ge_systolic']:,} records", "Recoded to NaN; flagged via is_missing_ap_hi/lo"],
            ["SBP outside [60, 250] / DBP outside [30, 160] mmHg", f"{ca['ap_hi_out_of_range']} SBP / {ca['ap_lo_out_of_range']:,} DBP", "Recoded to NaN; imputed inside CV folds"],
            ["Height/weight/BMI outside adult limits", f"{ca['height_out_of_range']} H / {ca['weight_out_of_range']} W / {ca['bmi_out_of_range']} BMI", "Recoded to NaN with retained indicators"],
            ["Total records with >=1 flagged field", f"{ca['records_with_any_implausible_value']:,} ({ca['implausible_rate_pct']}%)", "69,976 records retained (99.97%)"],
        ],
        col_widths=[2.45, 1.7, 2.12], font_size=8.4,
    )
    d.p(
        f"Conversely, combined CDC NHANES 2015–2018 cycles yielded {nh['total_adults_mec']:,} MEC-examined adults aged ≥20 years "
        f"with valid MCQ160B–F responses ({nh['cvd_cases']:,} prevalent CVD cases; 11.75% unweighted, 9.09% weighted). Genuine "
        f"non-response spanned 66.49% on antihypertensive prescription status (BPQ050A skip pattern), 26.40% on daily alcohol intake "
        f"(ALQ130), 13.55% on 24-hour sodium (DR1TSODI), 10.58% on total/HDL cholesterol, 9.47% on HbA1c, 8.66% on brachial BP, "
        f"and 6.26% on BMI. Complete-case analysis (S0) consequently eliminated 79.8% of training and 81.2% of test adults (Figure 4.1)."
    )
    d.figure(
        "figures/fig_4_1_cohort_attrition_consort.png",
        "Figure 4.1: Cohort Split Summary and Authentic CDC NHANES Missingness Rates",
        "Left: dataset splitting and NHANES complete-case attrition. Right: naturally occurring missingness percentages across NHANES fields.",
        width_in=6.15,
    )

    d.h2("4.2 Imputation Results (S0–S3): Synthetic MCAR/MAR Fidelity versus Real NHANES")
    d.p(
        "Tables 4.2 and 4.3 quantify imputation behaviour across synthetic and real missingness (RQ4). Under synthetic 15% and 30% "
        "masking, Mode/Median (S1) and large-neighbourhood KNN (k = 10) minimised pointwise NRMSE (0.9956–1.0317) yet caused severe "
        "Kolmogorov–Smirnov distribution distortion (up to KS = 0.0889 under 30% MAR). By contrast, k = 1 KNN preserved marginal "
        "structure best (KS = 0.0072–0.0084) despite noisier individual errors (NRMSE 1.265–1.293), directly confirming Beretta and "
        "Santaniello (2016). Adding ReliefF distance weights at k = 3 improved NRMSE over plain KNN-3 while maintaining tight "
        "distributional fidelity (KS = 0.0174 at 15% MCAR; 0.0396 at 30% MAR)."
    )
    syn_show = [r for r in res['synthetic_missingness_s1_s3'] if (r['mechanism']=='MCAR' and r['rate_pct']==15) or (r['mechanism']=='MAR' and r['rate_pct']==30)]
    d.table(
        "Table 4.2: Synthetic missingness results (15% MCAR and 30% MAR): NRMSE, KS distance, and downstream RF AUC",
        ["Regime", "Strategy", "Mean NRMSE", "Mean KS Dist.", "Downstream AUC", "Recall"],
        [
            [f"{r['mechanism']} {r['rate_pct']}%", r['strategy'], f"{r['mean_nrmse']:.4f}", f"{r['mean_ks_distance']:.4f}", f"{r['downstream_roc_auc']:.4f}", f"{r['downstream_recall']:.4f}"]
            for r in syn_show
        ],
        col_widths=[0.95, 1.65, 0.9, 0.95, 1.02, 0.8], font_size=8.1,
    )
    nh_i = res['nhanes_imputation_s0_s3']
    d.table(
        "Table 4.3: Real-world CDC NHANES missingness comparison (full test n = 2,258; complete-case n = 424)",
        ["Strategy", "Test n (Retention)", "ROC-AUC", "PR-AUC", "Recall", "Brier Score"],
        [
            [k, f"{v['n_test']} ({v['retention_pct']}%)", f"{v['roc_auc']:.4f}", f"{v['pr_auc']:.4f}", f"{v['recall']:.4f}", f"{v['brier_score']:.4f}"]
            for k, v in nh_i.items()
        ],
        col_widths=[1.65, 1.25, 0.87, 0.82, 0.82, 0.86], font_size=8.2,
    )
    d.p(
        f"On authentic NHANES missingness (Figure 4.2), complete-case deletion (S0) suffered severe sample-loss and selection bias "
        f"(AUC = {nh_i['S0_Complete_Case']['roc_auc']:.4f}). All full-cohort imputation approaches recovered performance above 0.825 AUC, "
        f"with ReliefF-weighted KNN at k = 10 achieving the highest held-out AUC ({nh_i['S3_ReliefF_KNN_k10']['roc_auc']:.4f}), highest "
        f"Recall ({nh_i['S3_ReliefF_KNN_k10']['recall']:.4f}), and lowest Brier error ({nh_i['S3_ReliefF_KNN_k10']['brier_score']:.4f})."
    )
    d.figure(
        "figures/fig_4_3_calibration_reliability.png",
        "Figure 4.2: Synthetic MAR Error-vs-Fidelity Trade-off and Real NHANES Downstream Imputation AUC",
        "Left: lower pointwise NRMSE from mode or k=10 imputation trades off against large KS distribution shift. Right: full-cohort imputation restores high AUC compared with S0.",
        width_in=6.15,
    )

    d.h2("4.3 Primary Kaggle CVD Benchmarks (B0–B4), Four Learners, and Stress Testing")
    b0_m = res['kaggle_b0_framingham']['approx_at_20pct']
    b0_y = res['kaggle_b0_framingham']['approx_at_youden']
    lr_b1, lr_b2 = res['kaggle_learners_b1_b2']['LR']['b1_test_youden'], res['kaggle_learners_b1_b2']['LR']['b2_test_youden']
    dt_b1, dt_b2 = res['kaggle_learners_b1_b2']['DT']['b1_test_youden'], res['kaggle_learners_b1_b2']['DT']['b2_test_youden']
    rf_b1, rf_b2 = res['kaggle_learners_b1_b2']['RF']['b1_test_youden'], res['kaggle_learners_b1_b2']['RF']['b2_test_youden']
    sv_b1, sv_b2 = res['kaggle_learners_b1_b2']['SVM']['b1_test_youden'], res['kaggle_learners_b1_b2']['SVM']['b2_test_youden']
    rf_dl = res['kaggle_learners_b1_b2']['RF']['delong_b1_vs_b2']
    rf_mc = res['kaggle_learners_b1_b2']['RF']['mcnemar_b1_vs_b2']

    d.p(
        f"On the Kaggle held-out test split (n = 13,996), midpoint-approximated Framingham (B0) obtained ROC-AUC {b0_m['roc_auc']:.4f} "
        f"(sensitivity across cholesterol midpoint perturbations: 0.7047–0.7077; Brier 0.4014 owing to 10-year vs 50%-balanced "
        f"outcome scale mismatch). Every pure clinical ML model (B1) substantially exceeded B0, led by RF at {rf_b1['roc_auc']:.4f} "
        f"and SVM at {sv_b1['roc_auc']:.4f} (Table 4.4)."
    )
    d.table(
        "Table 4.4: Kaggle CVD (N = 13,996 test) — Approximated B0 and B1 vs B2 across all four learners (frozen Youden-J and 5×3 CV)",
        ["Learner / Config", "Youden Thr.", "Test AUC", "5×3 CV AUC (SD)", "Recall", "Precision", "Brier", "DeLong B1->B2"],
        [
            ["B0 Framingham Proxy", "0.20 / Youden", f"{b0_m['roc_auc']:.4f}", "—", f"{b0_m['recall']:.3f} / {b0_y['recall']:.3f}", f"{b0_m['precision']:.4f}", f"{b0_m['brier_score']:.4f}", "Proxy baseline only"],
            ["LR — B1 Pure Clinical", f"{res['kaggle_learners_b1_b2']['LR']['b1_youden_threshold']:.4f}", f"{lr_b1['roc_auc']:.4f}", f"{res['kaggle_learners_b1_b2']['LR']['b1_cv_5x3']['roc_auc_mean']:.4f} ({res['kaggle_learners_b1_b2']['LR']['b1_cv_5x3']['roc_auc_sd']:.4f})", f"{lr_b1['recall']:.4f}", f"{lr_b1['precision']:.4f}", f"{lr_b1['brier_score']:.4f}", "—"],
            ["LR — B2 Early Fusion", f"{res['kaggle_learners_b1_b2']['LR']['b2_youden_threshold']:.4f}", f"{lr_b2['roc_auc']:.4f}", f"{res['kaggle_learners_b1_b2']['LR']['b2_cv_5x3']['roc_auc_mean']:.4f} ({res['kaggle_learners_b1_b2']['LR']['b2_cv_5x3']['roc_auc_sd']:.4f})", f"{lr_b2['recall']:.4f}", f"{lr_b2['precision']:.4f}", f"{lr_b2['brier_score']:.4f}", "+0.0048, p=2.8e-8 (<MCID)"],
            ["DT — B1 Pure Clinical", f"{res['kaggle_learners_b1_b2']['DT']['b1_youden_threshold']:.4f}", f"{dt_b1['roc_auc']:.4f}", f"{res['kaggle_learners_b1_b2']['DT']['b1_cv_5x3']['roc_auc_mean']:.4f} ({res['kaggle_learners_b1_b2']['DT']['b1_cv_5x3']['roc_auc_sd']:.4f})", f"{dt_b1['recall']:.4f}", f"{dt_b1['precision']:.4f}", f"{dt_b1['brier_score']:.4f}", "—"],
            ["DT — B2 Early Fusion", f"{res['kaggle_learners_b1_b2']['DT']['b2_youden_threshold']:.4f}", f"{dt_b2['roc_auc']:.4f}", f"{res['kaggle_learners_b1_b2']['DT']['b2_cv_5x3']['roc_auc_mean']:.4f} ({res['kaggle_learners_b1_b2']['DT']['b2_cv_5x3']['roc_auc_sd']:.4f})", f"{dt_b2['recall']:.4f}", f"{dt_b2['precision']:.4f}", f"{dt_b2['brier_score']:.4f}", "+0.0030, p=0.025 (<MCID)"],
            ["RF — B1 Pure Clinical*", f"{res['kaggle_learners_b1_b2']['RF']['b1_youden_threshold']:.4f}", f"{rf_b1['roc_auc']:.4f}", f"{res['kaggle_learners_b1_b2']['RF']['b1_cv_5x3']['roc_auc_mean']:.4f} ({res['kaggle_learners_b1_b2']['RF']['b1_cv_5x3']['roc_auc_sd']:.4f})", f"{rf_b1['recall']:.4f}", f"{rf_b1['precision']:.4f}", f"{rf_b1['brier_score']:.4f}", "Confirmatory floor"],
            ["RF — B2 Early Fusion*", f"{res['kaggle_learners_b1_b2']['RF']['b2_youden_threshold']:.4f}", f"{rf_b2['roc_auc']:.4f}", f"{res['kaggle_learners_b1_b2']['RF']['b2_cv_5x3']['roc_auc_mean']:.4f} ({res['kaggle_learners_b1_b2']['RF']['b2_cv_5x3']['roc_auc_sd']:.4f})", f"{rf_b2['recall']:.4f}", f"{rf_b2['precision']:.4f}", f"{rf_b2['brier_score']:.4f}", f"+{rf_dl['auc_difference']:.4f}, z={rf_dl['z_statistic']:.2f}, p=4.4e-9"],
            ["SVM — B1 Pure Clinical", f"{res['kaggle_learners_b1_b2']['SVM']['b1_youden_threshold']:.4f}", f"{sv_b1['roc_auc']:.4f}", f"{res['kaggle_learners_b1_b2']['SVM']['b1_cv_5x3']['roc_auc_mean']:.4f} ({res['kaggle_learners_b1_b2']['SVM']['b1_cv_5x3']['roc_auc_sd']:.4f})", f"{sv_b1['recall']:.4f}", f"{sv_b1['precision']:.4f}", f"{sv_b1['brier_score']:.4f}", "—"],
            ["SVM — B2 Early Fusion", f"{res['kaggle_learners_b1_b2']['SVM']['b2_youden_threshold']:.4f}", f"{sv_b2['roc_auc']:.4f}", f"{res['kaggle_learners_b1_b2']['SVM']['b2_cv_5x3']['roc_auc_mean']:.4f} ({res['kaggle_learners_b1_b2']['SVM']['b2_cv_5x3']['roc_auc_sd']:.4f})", f"{sv_b2['recall']:.4f}", f"{sv_b2['precision']:.4f}", f"{sv_b2['brier_score']:.4f}", "+0.0002, p=0.870 (NS)"],
        ],
        col_widths=[1.4, 0.72, 0.65, 1.0, 0.62, 0.62, 0.52, 0.74], font_size=7.4,
    )
    d.p(
        f"In the confirmatory RF evaluation on n = 13,996 held-out patients, early fusion (B2, {rf_b2['roc_auc']:.4f}) outperformed "
        f"pure clinical ML (B1, {rf_b1['roc_auc']:.4f}) by ΔAUC = +{rf_dl['auc_difference']:.4f} (DeLong z = {rf_dl['z_statistic']:.2f}, "
        f"p = 4.37×10⁻⁹; McNemar χ² = {rf_mc['chi2']:.2f}, p < 0.0001). While statistically significant due to sample size, this modest "
        f"gain did not reach the 0.0100 MCID target—reflecting Kaggle's coarse 3-feature lifestyle representation and reverse causality."
    )

    lf_rf = res['kaggle_late_fusion']['RF']
    st = res['kaggle_stress_test_degradation']
    d.table(
        "Table 4.5: Kaggle dual-branch late fusion (B3 & B4) across learners and adversarial lifestyle stress test",
        ["Model / Experiment", "ROC-AUC", "95% Bootstrap CI / Δ", "Recall", "Brier", "Architectural Summary"],
        [
            ["LR Late Fusion (B3 -> B4)", f"{res['kaggle_late_fusion']['LR']['b3_test']['roc_auc']:.4f} -> {res['kaggle_late_fusion']['LR']['b4_test']['roc_auc']:.4f}", "p(B3->B4) < 0.05", f"{res['kaggle_late_fusion']['LR']['b4_test']['recall']:.4f}", f"{res['kaggle_late_fusion']['LR']['b4_test']['brier_score']:.4f}", "Gated interactions add +0.0022 over B3"],
            ["DT Late Fusion (B3 -> B4)", f"{res['kaggle_late_fusion']['DT']['b3_test']['roc_auc']:.4f} -> {res['kaggle_late_fusion']['DT']['b4_test']['roc_auc']:.4f}", "NS", f"{res['kaggle_late_fusion']['DT']['b4_test']['recall']:.4f}", f"{res['kaggle_late_fusion']['DT']['b4_test']['brier_score']:.4f}", "Matches early DT discrimination"],
            ["SVM Late Fusion (B3 -> B4)", f"{res['kaggle_late_fusion']['SVM']['b3_test']['roc_auc']:.4f} -> {res['kaggle_late_fusion']['SVM']['b4_test']['roc_auc']:.4f}", "NS", f"{res['kaggle_late_fusion']['SVM']['b4_test']['recall']:.4f}", f"{res['kaggle_late_fusion']['SVM']['b4_test']['brier_score']:.4f}", "Equivalent discrimination to early SVM"],
            ["RF Late Fusion B3 (No Inter.)", f"{lf_rf['b3_test']['roc_auc']:.4f}", f"[{res['kaggle_ci_b3']['roc_auc_ci'][0]:.4f}, {res['kaggle_ci_b3']['roc_auc_ci'][1]:.4f}]", f"{lf_rf['b3_test']['recall']:.4f}", f"{lf_rf['b3_test']['brier_score']:.4f}", f"f_L AUC={lf_rf['lifestyle_branch_auc']:.4f}; w_C=+0.96, w_L=+0.23"],
            ["RF Late Fusion B4 (+Gated Inter.)", f"{lf_rf['b4_test']['roc_auc']:.4f}", f"[{res['kaggle_ci_b4']['roc_auc_ci'][0]:.4f}, {res['kaggle_ci_b4']['roc_auc_ci'][1]:.4f}]", f"{lf_rf['b4_test']['recall']:.4f}", f"{lf_rf['b4_test']['brier_score']:.4f}", f"w_I=+0.269; B3->B4 +0.0004 (B2 edge -0.0041)"],
            ["Stress Test: Corrupted B2", f"{st['b2_corrupted_lifestyle_auc']:.4f}", f"Δ = -{st['b2_auc_drop']:.4f}", "—", "—", "Early fusion drops 16× more than late fusion"],
            ["Stress Test: Corrupted B3 (r=0.15)", f"{st['b3_corrupted_lifestyle_r015_auc']:.4f}", f"Δ = -{st['b3_auc_drop']:.4f}", "—", "—", "Logit gating shields isolated pure f_C cleanly"],
        ],
        col_widths=[1.4, 0.9, 1.1, 0.62, 0.55, 1.7], font_size=7.7,
    )
    d.p(
        f"Table 4.5 clarifies the operational trade-off between fusion topologies (Figure 4.3): on clean Kaggle inputs, early-fusion RF "
        f"retains a slight +0.0041 edge over B4 (0.8035 vs 0.7994) through unconstrained tree splits, whereas under behavioural corruption "
        f"(r = 0.15), early fusion loses {st['b2_auc_drop']:.4f} AUC while logit-gated late fusion shifts by only {st['b3_auc_drop']:.4f} "
        f"({st['b3_clean_auc']:.4f} to {st['b3_corrupted_lifestyle_r015_auc']:.4f})."
    )
    d.figure(
        "figures/fig_4_2_roc_curves_benchmarks.png",
        "Figure 4.3: Held-Out ROC-AUC Across Kaggle Learners (B1–B4) and CDC NHANES Unweighted vs Survey-Weighted Models (B0–B5)",
        "Left: consistent B0 < B1 < B2–B4 pattern across all learners on Kaggle. Right: rich NHANES behavioural and missingness inputs push AUC to 0.8394 (0.8750 weighted).",
        width_in=6.15,
    )

    d.h2("4.4 CDC NHANES Evaluation: Exact Framingham (B0), Weights, and Missingness Flags (B5)")
    nh_b = res['nhanes_benchmarks_b0_b5']
    nh_dl = res['nhanes_delong']
    d.p(
        f"On NHANES 2015–2018—where sodium recall, sedentary minutes, sleep hours, alcohol volume, self-rated health, and natural "
        f"missingness produce genuine variance in reliability r (mean {nh['reliability_r_mean']:.4f}, SD {nh['reliability_r_sd']:.4f})—"
        f"behavioural features drove substantial discriminative gains (Table 4.6). Unweighted AUC rose from {nh_b['B1_Clinical_Only']['unweighted']['roc_auc']:.4f} "
        f"(B1 pure clinical) to {nh_b['B2_Early_Fusion']['unweighted']['roc_auc']:.4f} (B2; DeLong ΔAUC = +{nh_dl['b1_vs_b2']['auc_difference']:.4f}, "
        f"p = 1.88×10⁻⁷, exceeding MCID by 3×) and {nh_b['B4_Late_Fusion_Interactions']['unweighted']['roc_auc']:.4f} (B4; p = 5.9×10⁻⁵ vs "
        f"exact Framingham B0 = {nh_b['B0_Exact_Framingham']['unweighted']['roc_auc']:.4f}). Removing missingness flags in B5 lowered AUC "
        f"to {nh_b['B5_No_Missing_Indicators']['unweighted']['roc_auc']:.4f}, confirming informative non-response. Under CDC WTMEC4YR "
        f"survey weights, every ranking persisted with stronger population AUCs (B0 0.8064, B1 0.8282, B2 0.8750, B4 0.8656)."
    )
    d.table(
        "Table 4.6: CDC NHANES 2015–2018 CVD ablation chain (held-out n = 2,258; unweighted and WTMEC4YR survey-weighted)",
        ["Configuration", "Unw. AUC", "Unw. PR-AUC", "Unw. Recall", "Unw. Brier", "Weighted AUC", "Weighted Brier"],
        [
            [k.replace('_', ' '), f"{v['unweighted']['roc_auc']:.4f}", f"{v['unweighted']['pr_auc']:.4f}", f"{v['unweighted']['recall']:.4f}", f"{v['unweighted']['brier_score']:.4f}", f"{v['survey_weighted']['roc_auc']:.4f}", f"{v['survey_weighted']['brier_score']:.4f}"]
            for k, v in nh_b.items()
        ],
        col_widths=[1.75, 0.74, 0.78, 0.74, 0.74, 0.78, 0.74], font_size=8.1,
    )

    d.h2("4.5 Cross-Disease Transferability (T2D), External UCI Contrasts & BH FDR Control")
    br = res['brfss_t2d_b7']
    nt2d = res['nhanes_t2d_unbalanced']
    uc = res['uci_cleveland_cv']
    ud = res['uci_early_diabetes_symptom_cv']
    d.table(
        "Table 4.7: Secondary T2D transferability (BRFSS & NHANES) and external UCI contrast benchmarks",
        ["Cohort / Experiment", "Model / Config", "ROC-AUC (or CV Mean ± SD)", "Recall", "Brier / Interpretation"],
        [
            ["BRFSS T2D (n=14,139)", "B1 Clinical Proxy RF", f"{br['B1_Clinical_Proxy_RF']['roc_auc']:.4f}", f"{br['B1_Clinical_Proxy_RF']['recall']:.4f}", f"Brier {br['B1_Clinical_Proxy_RF']['brier_score']:.4f}"],
            ["BRFSS T2D (n=14,139)", "B2 Early Fusion RF", f"{br['B2_Early_Fusion_RF']['roc_auc']:.4f}", f"{br['B2_Early_Fusion_RF']['recall']:.4f}", "DeLong vs B1 +0.0189 (>MCID), p<1e-27"],
            ["BRFSS T2D (n=14,139)", "B4 Late Fusion + Inter.", f"{br['B4_Late_Fusion_Interactions_RF']['roc_auc']:.4f}", f"{br['B4_Late_Fusion_Interactions_RF']['recall']:.4f}", f"Brier {br['B4_Late_Fusion_Interactions_RF']['brier_score']:.4f}; NS vs B2 (p=0.099)"],
            ["NHANES T2D (17.63%)", "B1 -> B2 -> B3 (Non-Lab)", f"{nt2d['B1_Clinical_NonLab']['roc_auc']:.4f} -> {nt2d['B2_Early_NonLab']['roc_auc']:.4f} -> {nt2d['B3_Late_NonLab']['roc_auc']:.4f}", f"{nt2d['B2_Early_NonLab']['recall']:.4f}", f"Δ(B1->B2)=+0.0312 (>MCID), ECE {nt2d['B3_Late_NonLab']['ece']:.4f}"],
            ["UCI Cleveland (n=303)", "5×3 CV (RF / LR / SVM)", f"{uc['RF']['roc_auc_mean']:.4f}±{uc['RF']['roc_auc_sd']:.4f} (RF); LR {uc['LR']['roc_auc_mean']:.4f}", f"{uc['RF']['recall_mean']:.4f}", "Small clinical angiography floor"],
            ["UCI Early Diabetes (520)", "5×3 CV (RF / SVM / LR)", f"{ud['RF']['roc_auc_mean']:.4f}±{ud['RF']['roc_auc_sd']:.4f} (RF); SVM {ud['SVM']['roc_auc_mean']:.4f}", f"{ud['SVM']['recall_mean']:.4f}", "Symptomatic case ID—distinct task"],
        ],
        col_widths=[1.3, 1.38, 1.62, 0.62, 1.35], font_size=7.9,
    )
    d.p(
        f"Type 2 diabetes transferability (B7) reproduced cleanly across both balanced BRFSS (+0.0189 over B1, exceeding MCID) and "
        f"natural-prevalence NHANES T2D (+0.0312, B3 calibrated ECE = {nt2d['B3_Late_NonLab']['ece']:.4f}). The {ud['RF']['roc_auc_mean']:.4f} ROC-AUC obtained on UCI Early Stage Diabetes "
        f"highlights the task difference cautioned in Section 3.2.1: classifying acute diabetic symptoms is fundamentally more separable "
        f"than asymptomatic risk prediction. Table 4.8 logs Benjamini–Hochberg FDR corrections across all {len(res['fdr_adjusted_exploratory'])} exploratory tests."
    )
    d.table(
        "Table 4.8: Benjamini–Hochberg FDR adjustment across all exploratory DeLong hypothesis tests",
        ["Exploratory Comparison", "Raw p-value", "BH-Adjusted p-value", "Significant (FDR < 0.05)?"],
        [
            [r['comparison'], f"{r['raw_p']:.6f}" if r['raw_p'] >= 1e-6 else "< 1e-6", f"{r['fdr_adjusted_p']:.6f}" if r['fdr_adjusted_p'] >= 1e-6 else "< 1e-6", "Yes" if r['significant_fdr_05'] else "No"]
            for r in res['fdr_adjusted_exploratory']
        ],
        col_widths=[2.1, 1.35, 1.45, 1.37], font_size=8.2,
    )

    d.h2("4.6 Explainable AI Audit: TreeSHAP, Tuned LIME Concordance, and Reverse Causality")
    xa = res['xai_agreement_and_stability']
    rc = res['reverse_causality_diagnostic']
    d.p(
        "Global TreeSHAP over 300 stratified Kaggle test patients ranked systolic BP (0.0899), MAP (0.0590), age (0.0535), cholesterol "
        "(0.0404), diastolic BP (0.0272), pulse pressure (0.0269), and BMI (0.0152) highest, with lifestyle inputs trailing (active 0.0071, "
        "smoke 0.0029, diet 0.0028, alcohol 0.0018). On NHANES, age (0.0579), self-rated general health (0.0248), total cholesterol (0.0161), "
        "pulse pressure (0.0140), HbA1c (0.0129), and missingness flag is_missing_alco_drinks (0.0040) anchored global attributions."
    )
    d.p(
        f"Crucially, reverse-causality inspection exposed a real interpretability hazard (Figure 4.4): in the Kaggle held-out cohort, "
        f"prevalent CVD cases smoked less (8.23% vs 9.17%) and drank alcohol less (5.16% vs 5.87%) than controls—characteristic of "
        f"post-diagnosis medical cessation ('sick-quitter' bias). As a result, TreeSHAP assigned negative mean values when smoke = 1 "
        f"({rc['mean_shap_smoke_when_1']:+.5f}) and when alco = 1 ({rc['mean_shap_alco_when_1']:+.5f}). Presenting such cross-sectional "
        f"SHAP attributions without reverse-causality context risks misleading clinicians into reading post-diagnosis cessation as smoking protection."
    )
    d.figure(
        "figures/fig_4_4_shap_global_beeswarm.png",
        "Figure 4.4: Global TreeSHAP Attribution Hierarchy and Cross-Sectional Reverse Causality in Behavioural Predictors",
        "Left: haemodynamics and age dominate Kaggle TreeSHAP importance. Right: lower smoking/drinking prevalence among prevalent CVD cases induces negative SHAP shifts.",
        width_in=6.15,
    )
    d.table(
        "Table 4.9: SHAP versus tuned LIME concordance (n = 80 test patients) and LIME seed stability",
        ["XAI Audit Metric", "Measured Value", "Clinical & Geometric Interpretation"],
        [
            ["Validation-tuned LIME kernel width", f"{xa['tuned_lime_kernel_width']}", f"Mean local surrogate R² = {xa['mean_lime_local_r2']:.4f}"],
            ["Top-5 Jaccard overlap (SHAP vs LIME)", f"{xa['jaccard_mean']:.4f} ± {xa['jaccard_sd']:.4f}", "Moderate set overlap (~51% shared top-5 features)"],
            ["Magnitude Spearman correlation", f"{xa['spearman_mean']:.4f} ± {xa['spearman_sd']:.4f}", "Consistent feature salience ordering across methods"],
            ["Raw sign agreement rate", f"{xa['sign_agreement_mean']*100:.1f}%", "Diverges because SHAP compares to population mean whereas LIME estimates local slope"],
            ["LIME 5-seed Jaccard stability", f"{xa['lime_5seed_jaccard_stability']:.4f}", "Stable neighbourhood rankings across random seeds"],
        ],
        col_widths=[2.05, 1.35, 2.87], font_size=8.4,
    )

    d.h2("4.7 Subgroup Fairness Disparity Audit and Inductive Conformal Uncertainty")
    kf = res['kaggle_fairness']['subgroups']
    nf = res['nhanes_fairness']['subgroups']
    d.table(
        "Table 4.10: Mandatory Section 3.6 subgroup fairness audit across Sex and Age strata (5% recall parity rule)",
        ["Subgroup", "Kaggle n", "Kaggle AUC", "Kaggle Recall (Δ)", "NHANES n", "NHANES AUC", "NHANES Recall (Δ)", "Status"],
        [
            [g, f"{kf[g]['sample_size']:,}", f"{kf[g]['roc_auc']:.4f}", f"{kf[g]['recall']*100:.1f}% ({kf[g]['delta_recall_vs_pooled']*100:+.1f}%)",
             f"{nf[g]['sample_size']:,}", f"{nf[g]['roc_auc']:.4f}", f"{nf[g]['recall']*100:.1f}% ({nf[g]['delta_recall_vs_pooled']*100:+.1f}%)",
             "FLAGGED" if kf[g]['parity_flag'] or nf[g]['parity_flag'] else "PASSED"]
            for g in ['Sex: Female', 'Sex: Male', 'Age: <40 years', 'Age: 40-49 years', 'Age: 50-59 years', 'Age: 60+ years']
        ],
        col_widths=[1.05, 0.62, 0.68, 1.02, 0.62, 0.68, 0.98, 0.62], font_size=7.4,
    )
    d.p(
        f"Biological sex parity held closely on Kaggle (Female {kf['Sex: Female']['recall']*100:.1f}% vs Male {kf['Sex: Male']['recall']*100:.1f}% recall), "
        f"whereas applying a single cohort Youden threshold created large age-band recall gradients: <40 and 40–49 adults fell to "
        f"{kf['Age: <40 years']['recall']*100:.1f}% and {kf['Age: 40-49 years']['recall']*100:.1f}% recall (despite "
        f"{kf['Age: <40 years']['roc_auc']:.4f} and {kf['Age: 40-49 years']['roc_auc']:.4f} AUC) while 60+ reached "
        f"{kf['Age: 60+ years']['recall']*100:.1f}% recall at {kf['Age: 60+ years']['specificity']*100:.1f}% specificity. "
        f"On imbalanced NHANES, female recall trailed males ({nf['Sex: Female']['recall']*100:.1f}% vs {nf['Sex: Male']['recall']*100:.1f}%). "
        "Inductive conformal prediction over 13,995 calibration records yielded q̂₉₅ = 0.7678 (q̂₉₀ = 0.6804), emitting wide, "
        "honest probability sets whenever boundary uncertainty is substantial (Figure 4.5)."
    )
    d.figure(
        "figures/fig_4_7_subgroup_parity.png",
        "Figure 4.5: Stratified Subgroup Recall Parity Audit and Graceful-Degradation / Cross-Target Contrast",
        "Left: age-band recall gradient vs 5% parity line on Kaggle & NHANES. Right: early fusion vs logit late fusion under lifestyle corruption (r = 0.15) plus BRFSS & UCI contrast.",
        width_in=6.15,
    )

    d.h2("4.8 Deployed Web Decision-Support System & Post-Run Verification Screenshots")
    d.p(
        "Trained branch coefficients, scalers, conformal quantiles, baseline deciles, fairness tables, and B0–B7 summaries were deployed "
        "to production at https://cardioxai-umber.vercel.app. Figures 4.6 through 4.19 provide complete live verification across all "
        "14 tabs of the deployed application."
    )
    screenshots = [
        ("figures/screenshot_01_assessment_dashboard.png", "Figure 4.6: Live CardioXAI Clinical Risk Assessment Dashboard",
         "Displays pure clinical probability (81.2%), lifestyle branch probability (48.2%), fused log-odds output (80.9%), reliability weight, and 95% conformal interval."),
        ("figures/screenshot_02_xai_shap_lime.png", "Figure 4.7: Live Dual XAI Panel Comparing SHAP Waterfall and LIME Sensitivities",
         "Presents additive SHAP attributions alongside sparse point-of-care LIME modifiable factors and empirical concordance metrics."),
        ("figures/screenshot_03_counterfactual.png", "Figure 4.8: Interactive Counterfactual Lifestyle Intervention Simulator",
         "Compares baseline profile against target BP, smoking, activity, and weight modifications."),
        ("figures/screenshot_04_benchmarks_matrix.png", "Figure 4.9: Verified Benchmark Matrix (B0–B7), Base Learners, DeLong Tests & Bootstrap CIs",
         "Renders held-out N = 13,996 test results, LR/DT/RF/SVM comparison cards, exact DeLong z = 5.87 (p = 4.37e-9), and 2,000-replicate CIs."),
        ("figures/screenshot_05_fairness_audit.png", "Figure 4.10: Stratified Subgroup Fairness Disparity Audit View",
         "Surfaces PASSED biological sex parity alongside FLAGGED <40, 40–49, and 60+ age-band recall deviations."),
        ("figures/screenshot_06_live_telemetry.png", "Figure 4.11: Live Hemodynamic Telemetry Interface in Honest Disconnected Standby",
         "Displays '--' indicators with zero fabricated vital fluctuations unless physical SIG GATT hardware connects."),
        ("figures/screenshot_07_cohort_provenance.png", "Figure 4.12: Cohort Provenance, Plausibility Recoding Audit, and Multi-Dataset Summary",
         "Documents cautious Kaggle provenance, NHANES MCQ160B–F cohort, BRFSS T2D, and UCI benchmarks."),
        ("figures/screenshot_08_drift_monitor.png", "Figure 4.13: Population Stability Index (PSI) Drift & NHS DTAC Equity Monitor",
         "Displays verified percentage deltas (-0.2% to +21.2%) and PASSED / FLAGGED status checks."),
        ("figures/screenshot_09_audit_ledger.png", "Figure 4.14: Cryptographic SHA-256 Inference Audit Ledger",
         "Logs immutable sequence-preserving clinical inference hashes."),
        ("figures/screenshot_10_ble_hardware.png", "Figure 4.15: Web Bluetooth (BLE) Hardware Peripheral Connector",
         "Connects directly to standard SIG GATT 0x180D Heart Rate and 0x1810 Blood Pressure peripherals using IEEE-11073 SFLOAT decoding."),
        ("figures/screenshot_11_smart_fhir.png", "Figure 4.16: SMART on FHIR Enterprise EHR Sandbox Launcher",
         "Explicitly labelled Demo Mode simulating OAuth 2.0 PKCE EHR context handoff."),
        ("figures/screenshot_12_genomics_prs.png", "Figure 4.17: Multi-Omics Polygenic Risk Modality (Branch 4)",
         "Explicitly labelled Research Preview demonstrating extensible 3-SNP PRS architecture."),
        ("figures/screenshot_13_fhir_bundle.png", "Figure 4.18: HL7 FHIR R4 Bundle Inspector & LOINC Interoperability View",
         "Transforms clinical LOINC observation bundles into standardised FHIR RiskAssessment resources."),
        ("figures/screenshot_14_clinical_report.png", "Figure 4.19: Clinical Consultation Summary & Print-Ready Report",
         "Translates fused probability and LIME local sensitivities into structured follow-up recommendations."),
    ]
    for path, title, desc in screenshots:
        d.figure(path, title, desc, width_in=5.7)


def build_chapter_5_and_6(d: DocBuilder, res: dict):
    d.h1("CHAPTER 5: DISCUSSION")

    d.h2("5.1 Synthesis and Direct Answers to Research Questions (RQ1–RQ6)")
    d.bullet(
        "RQ1 (Conventional Score vs Pure Clinical ML):",
        "Pure clinical ML outperformed Framingham across both cohorts: +0.0922 AUC on Kaggle proxy (0.7059 to 0.7981 RF) and "
        "+0.0230 unweighted / +0.0218 survey-weighted on NHANES exact Framingham (0.7849 to 0.8079). However, Framingham predicts "
        "10-year future events whereas our labels record prevalent disease, making calibration comparisons non-like-for-like.",
    )
    d.bullet(
        "RQ2 (Behavioural Addition Under Controlled Pipelines):",
        "Incremental behavioural gain hinged on covariate richness and reverse causality. On Kaggle (3 coarse binary items, sick-quitter "
        "bias), B2 improved RF AUC by +0.0054 (p = 4.37×10⁻⁹)—statistically significant yet below the 0.0100 MCID. On CDC NHANES "
        "(sodium, sedentary time, sleep, alcohol volume, self-rated health, missingness flags), B2 jumped +0.0315 unweighted "
        "(+0.0468 weighted)—exceeding MCID threefold.",
    )
    d.bullet(
        "RQ3 (Isolated Logit Fusion vs Early Concatenation):",
        "Clean-data discrimination slightly favoured early concatenation (0.8035 vs 0.7994 on Kaggle; 0.8394 vs 0.8290 on NHANES), "
        "confirming Huang et al.'s (2020) finding that no topology wins universally. Conversely, under lifestyle corruption (r = 0.15), "
        f"early fusion dropped 16× further than isolated logit late fusion (0.0064 vs 0.0004 AUC), proving true branch protection.",
    )
    d.bullet(
        "RQ4 (Synthetic vs Real Missingness):",
        f"Synthetic tests verified Beretta and Santaniello (2016): low NRMSE from mode or k = 10 masked up to 0.0889 KS distribution "
        f"distortion, while ReliefF-weighted k = 3 balanced pointwise error and marginal shape. On genuine NHANES missingness, "
        f"ReliefF-KNN (k = 10) reached top AUC ({res['nhanes_imputation_s0_s3']['S3_ReliefF_KNN_k10']['roc_auc']:.4f} vs "
        f"{res['nhanes_imputation_s0_s3']['S0_Complete_Case']['roc_auc']:.4f} complete case), and removing missingness indicators harmed B5.",
    )
    d.bullet(
        "RQ5 (Learners & T2D Transferability):",
        "RF topped Kaggle benchmarks (0.8035), while calibrated LR matched closely (0.7940) with reliable calibration. Transferability "
        "held across BRFSS T2D (+0.0189) and natural-prevalence NHANES T2D (+0.0312), while UCI Early Diabetes (0.9736) illustrated why "
        "symptomatic detection cannot proxy early risk forecasting.",
    )
    d.bullet(
        "RQ6 (SHAP, LIME & Reverse Causality):",
        "SHAP and tuned LIME reached 0.5128 Jaccard@5 and 0.5790 magnitude correlation (5-seed stability 0.7789), while raw sign "
        "agreement (30.9%) exposed cohort-mean vs local-gradient geometry and negative smoking/alcohol SHAP shifts revealed cross-sectional "
        "reverse causality.",
    )

    d.h2("5.2 Comparison Against Published Literature Benchmarks")
    d.p(
        "On ~70,000-record Kaggle data, our RF (0.8035) and LR (0.7940) compare favourably with Paul, Ibrahim and Masood (2026) "
        "(RF 0.792, LR 0.773, GB 0.794). On CDC NHANES CVD, B2 unweighted AUC (0.8394; weighted 0.8750) closely mirrors Dinh et al. "
        "(2019) (0.839) while extending their result with MCQ160B–F clarity, survey-weighted validation, and missingness sensitivity "
        "ablations. On BRFSS T2D, B4 (0.8248) aligns cleanly with Xie et al. (2019)."
    )

    d.h2("5.3 Epidemiological Implications, Reverse Causality, and Clinical Limitations")
    d.p(
        "Two clinical governance lessons emerge. First, cross-sectional models trained on prevalent disease capture post-diagnosis "
        "behavioural cessation alongside antecedent causal risk; clinicians inspecting SHAP charts must interpret behavioural attributions "
        "alongside treatment history. Second, age-band recall drops under global thresholds (<40 recall 51.5%) show why deployment "
        "thresholds should be age-stratified rather than fixed globally."
    )

    d.h1("CHAPTER 6: CONCLUSION AND FUTURE WORK")

    d.h2("6.1 Summary of Contributions")
    d.p(
        "CardioXAI delivered a rigorously audited cardiometabolic decision-support framework validated across five secondary datasets "
        "exceeding 152,000 records. Isolating pure clinical f_C from gated interactions and lifestyle attributes in log-odds space "
        "demonstrably protected clinical discrimination during behavioural corruption (0.0004 drop vs 0.0064), while authentic NHANES "
        "testing proved the necessity of missingness indicators and ReliefF-KNN over complete-case deletion."
    )

    d.h2("6.2 Future Research Directions")
    d.bullet(
        "Prospective Incident Validation:",
        "Fit the isolated dual-branch architecture on longitudinal EHR or biobank cohorts (e.g., CPRD or UK Biobank 5–10 year incident "
        "endpoints with survival heads) to eliminate reverse causality and permit valid head-to-head Framingham and QRISK3 calibration.",
    )
    d.bullet(
        "Constrained Counterfactual Recourse & Stratified Thresholds:",
        "Add minimal-change feasible counterfactual recourse (Wachter, Mittelstadt and Russell, 2018) and age-band operating thresholds "
        "to equalise screening sensitivity across younger high-risk adults.",
    )
    d.bullet(
        "Prospective Silent-Mode Clinical Trials:",
        "Evaluate clinician workflow fit, SMART on FHIR OAuth integration, and live BLE wearable telemetry inside shadow primary-care pilots.",
    )


def build_references(d: DocBuilder):
    d.h1("References")
    refs = [
        "Alaa, A.M., Bolton, T., Di Angelantonio, E., Rudd, J.H.F. and van der Schaar, M. (2019) 'Cardiovascular disease risk prediction using automated machine learning: A prospective study of 423,604 UK Biobank participants', PLOS ONE, 14(5), e0213653.",
        "Beretta, L. and Santaniello, A. (2016) 'Nearest neighbor imputation algorithms: a critical evaluation', BMC Medical Informatics and Decision Making, 16(Suppl. 3), 74.",
        "Bishop, C.M. (2006) Pattern Recognition and Machine Learning. New York: Springer.",
        "Centers for Disease Control and Prevention (2015) Behavioral Risk Factor Surveillance System: 2014–2015 Survey Data. Atlanta, GA: CDC.",
        "Centers for Disease Control and Prevention / NCHS (2024) National Health and Nutrition Examination Survey (NHANES 2015–2018 Data Files). Hyattsville, MD: NCHS.",
        "D'Agostino, R.B., Vasan, R.S., Pencina, M.J., Wolf, P.A., Cobain, M., Massaro, J.M. and Kannel, W.B. (2008) 'General cardiovascular risk profile for use in primary care: the Framingham Heart Study', Circulation, 117(6), pp. 743–753.",
        "Data Protection Act 2018, c. 12. UK Public General Acts.",
        "Detrano, R. et al. (1989) 'International application of a new probability algorithm for the diagnosis of coronary artery disease', American Journal of Cardiology, 64(5), pp. 304–310.",
        "Diabetes UK (2025) How many people in the UK have diabetes? London: Diabetes UK.",
        "Dinh, A., Miertschin, S., Young, A. and Mohanty, S.D. (2019) 'A data-driven approach to predicting diabetes and cardiovascular disease with machine learning', BMC Medical Informatics and Decision Making, 19, 211.",
        "El Shawi, R., Sherif, Y., Al-Mallah, M. and Sakr, S. (2021) 'Interpretability in healthcare: A comparative study of local machine learning interpretability techniques', Computational Intelligence, 37.",
        "Géron, A. (2022) Hands-On Machine Learning with Scikit-Learn, Keras, and TensorFlow. 3rd edn. Sebastopol: O'Reilly.",
        "Ghassemi, M., Oakden-Rayner, L. and Beam, A.L. (2021) 'The false hope of current approaches to explainable artificial intelligence in health care', The Lancet Digital Health, 3(11), pp. e745–e750.",
        "Hex, N. et al. (2024) 'Estimation of the direct health and indirect societal costs of diabetes in the UK using a cost of illness model', Diabetic Medicine, 41, e15326.",
        "Huang, S.-C., Pareek, A., Seyyedi, S., Banerjee, I. and Lungren, M.P. (2020) 'Fusion of medical imaging and electronic health records using deep learning', npj Digital Medicine, 3, 136.",
        "Islam, M.M.F., Ferdousi, R., Rahman, S. and Bushra, H.Y. (2020) 'Likelihood prediction of diabetes at early stage using data mining techniques', Advances in Intelligent Systems and Computing, 992, pp. 113–125.",
        "James, G., Witten, D., Hastie, T. and Tibshirani, R. (2021) An Introduction to Statistical Learning. 2nd edn. New York: Springer.",
        "Jerez, J.M. et al. (2010) 'Missing data imputation using statistical and machine learning methods in a real breast cancer problem', Artificial Intelligence in Medicine, 50(2), pp. 105–115.",
        "Lundberg, S.M. and Lee, S.-I. (2017) 'A unified approach to interpreting model predictions', Advances in Neural Information Processing Systems, 30, pp. 4765–4774.",
        "Lundberg, S.M. et al. (2020) 'From local explanations to global understanding with explainable AI for trees', Nature Machine Intelligence, 2(1), pp. 56–67.",
        "Mohan, S., Thirumalai, C. and Srivastava, G. (2019) 'Effective heart disease prediction using hybrid machine learning techniques', IEEE Access, 7, pp. 81542–81554.",
        "Paul, V.V., Ibrahim, J.A. and Masood, S. (2026) 'An explainable machine learning framework for cardiovascular risk prediction using structured health data', Frontiers in Artificial Intelligence, 9, 1812622.",
        "Ribeiro, M.T., Singh, S. and Guestrin, C. (2016) '\"Why should I trust you?\": Explaining the predictions of any classifier', Proceedings of KDD 2016, pp. 1135–1144.",
        "Shih, K., Herz, N., Sheikh, A., O'Neill, C., Carter, P. and Anderson, M. (2025) 'Economic burden of cardiovascular disease in the United Kingdom', European Heart Journal – QCCO, 11(5), pp. 678–690.",
        "Stahlschmidt, S.R., Ulfenborg, B. and Synnergren, J. (2022) 'Multimodal deep learning for biomedical data fusion: a review', Briefings in Bioinformatics, 23(2), bbab569.",
        "Sun, X. and Xu, W. (2014) 'Fast implementation of DeLong's algorithm for comparing the areas under correlated receiver operating characteristic curves', IEEE Signal Processing Letters, 21(11), pp. 1389–1393.",
        "Ulianova, S. (2019) Cardiovascular Disease dataset. Kaggle.",
        "Vovk, V., Gammerman, A. and Shafer, G. (2005) Algorithmic Learning in a Random World. New York: Springer.",
        "Wachter, S., Mittelstadt, B. and Russell, C. (2018) 'Counterfactual explanations without opening the black box', Harvard Journal of Law & Technology, 31(2), pp. 841–887.",
        "Weng, S.F., Reps, J., Kai, J., Garibaldi, J.M. and Qureshi, N. (2017) 'Can machine-learning improve cardiovascular risk prediction using routine clinical data?', PLOS ONE, 12(4), e0174944.",
        "World Health Organization (2025) Noncommunicable diseases: key facts. Geneva: WHO.",
        "Xie, Z., Nikolayeva, O., Luo, J. and Li, D. (2019) 'Building risk prediction models for type 2 diabetes using machine learning techniques', Preventing Chronic Disease, 16, 190109.",
    ]
    for r in refs:
        p = d.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.left_indent = Inches(0.35)
        p.paragraph_format.first_line_indent = Inches(-0.35)
        p.paragraph_format.space_after = Pt(4)
        p.paragraph_format.line_spacing = 1.12
        run = p.add_run(r)
        run.font.name = 'Calibri'
        run.font.size = Pt(10)
        run.font.color.rgb = BODY_TEXT


def main():
    res = load_res()
    d = DocBuilder()
    build_front_matter(d)
    build_abstract_and_ack(d, res)
    build_toc_and_lists(d)
    build_chapter_1(d)
    build_chapter_2(d)
    build_chapter_3(d, res)
    build_chapter_4(d, res)
    build_chapter_5_and_6(d, res)
    build_references(d)

    d.doc.save(OUT_DOCX)
    alt_out = os.path.join(ROOT_DIR, 'Sarjan_ARP_Report_Final_Complete_Dissertation.docx')
    d.doc.save(alt_out)
    print(f"[SUCCESS] Saved polished submission-ready dissertation to:\n  - {OUT_DOCX}\n  - {alt_out}")


if __name__ == '__main__':
    main()

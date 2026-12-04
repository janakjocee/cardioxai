#!/usr/bin/env python3
"""
Builds the Complete MSc Applied Research Project Dissertation for
Sarjan Bahadur Thapa (Student ID: 260043443), York St John University.

Directly incorporates the Second-Review Chapters 1–3, addresses every point
of Dr Thashmika's Second-Review feedback, removes Appendix A and the first-review
acknowledgement reference, embeds ALL verified results from
ml_pipeline/full_experiment_results.json, and embeds all post-run live
application screenshots and scientific figures.

Output: Sarjan_ARP_Final_Dissertation.docx
"""

import os
import json
import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml import parse_xml, OxmlElement
from docx.oxml.ns import nsdecls, qn

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES_PATH = os.path.join(ROOT_DIR, 'ml_pipeline', 'full_experiment_results.json')
FIG_DIR = os.path.join(ROOT_DIR, 'figures')
OUT_DOCX = os.path.join(ROOT_DIR, 'Sarjan_ARP_Final_Dissertation.docx')

NAVY = RGBColor(0x1E, 0x3A, 0x8A)
DARK_BLUE = RGBColor(0x1E, 0x40, 0xAF)
BODY_TEXT = RGBColor(0x1E, 0x29, 0x3B)
MUTED = RGBColor(0x47, 0x55, 0x69)

HEX_NAVY = "1E3A8A"
HEX_ALT = "F8FAFC"
HEX_BORDER = "CBD5E1"


def set_cell_margins(cell, top=80, bottom=80, left=120, right=120):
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


def add_page_number_field(run):
    fldChar1 = parse_xml(r'<w:fldChar %s w:fldCharType="begin"/>' % nsdecls('w'))
    instrText = parse_xml(r'<w:instrText %s xml:space="preserve"> PAGE </w:instrText>' % nsdecls('w'))
    fldChar2 = parse_xml(r'<w:fldChar %s w:fldCharType="separate"/>' % nsdecls('w'))
    fldChar3 = parse_xml(r'<w:fldChar %s w:fldCharType="end"/>' % nsdecls('w'))
    run._r.append(fldChar1)
    run._r.append(instrText)
    run._r.append(fldChar2)
    run._r.append(fldChar3)


class DocBuilder:
    def __init__(self):
        self.doc = docx.Document()
        normal = self.doc.styles['Normal']
        normal.font.name = 'Calibri'
        normal.font.size = Pt(11)
        normal.font.color.rgb = BODY_TEXT
        normal.paragraph_format.line_spacing = 1.15
        normal.paragraph_format.space_after = Pt(6)

        sec = self.doc.sections[0]
        sec.top_margin = Inches(1.0)
        sec.bottom_margin = Inches(1.0)
        sec.left_margin = Inches(1.0)
        sec.right_margin = Inches(1.0)
        sec.different_first_page_header_footer = True

        hdr = sec.header.paragraphs[0]
        hdr.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        hr = hdr.add_run("CardioXAI: Early-Stage CVD Prediction via Late-Fusion ML  |  Sarjan Bahadur Thapa")
        hr.font.name = 'Calibri'
        hr.font.size = Pt(8.5)
        hr.font.color.rgb = MUTED

        ftr = sec.footer.paragraphs[0]
        ftr.alignment = WD_ALIGN_PARAGRAPH.CENTER
        fr1 = ftr.add_run("Page ")
        fr1.font.name = 'Calibri'
        fr1.font.size = Pt(9)
        fr1.font.color.rgb = MUTED
        fr_pg = ftr.add_run()
        fr_pg.font.name = 'Calibri'
        fr_pg.font.size = Pt(9)
        fr_pg.font.color.rgb = MUTED
        add_page_number_field(fr_pg)

    def page_break(self):
        self.doc.add_page_break()

    def h1(self, text, break_before=True):
        if break_before:
            self.doc.add_page_break()
        p = self.doc.add_paragraph()
        p.paragraph_format.space_before = Pt(6)
        p.paragraph_format.space_after = Pt(10)
        p.paragraph_format.keep_with_next = True
        r = p.add_run(text)
        r.font.name = 'Calibri'
        r.font.size = Pt(17)
        r.font.bold = True
        r.font.color.rgb = NAVY
        # Add subtle bottom border to chapter headings
        pPr = p._p.get_or_add_pPr()
        pBdr = parse_xml(f'<w:pBdr {nsdecls("w")}><w:bottom w:val="single" w:sz="10" w:space="4" w:color="{HEX_NAVY}"/></w:pBdr>')
        pPr.append(pBdr)
        return p

    def h2(self, text):
        p = self.doc.add_paragraph()
        p.paragraph_format.space_before = Pt(13)
        p.paragraph_format.space_after = Pt(4)
        p.paragraph_format.keep_with_next = True
        r = p.add_run(text)
        r.font.name = 'Calibri'
        r.font.size = Pt(13)
        r.font.bold = True
        r.font.color.rgb = DARK_BLUE
        return p

    def h3(self, text):
        p = self.doc.add_paragraph()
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
        par.paragraph_format.line_spacing = 1.15
        par.paragraph_format.space_after = Pt(6)
        r = par.add_run(text)
        r.font.name = 'Calibri'
        r.font.size = Pt(11)
        r.font.color.rgb = BODY_TEXT
        return par

    def bullet(self, lead, text):
        par = self.doc.add_paragraph(style='List Bullet')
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

    def table(self, caption, headers, rows, col_widths=None, font_size=9.0):
        cap = self.doc.add_paragraph()
        cap.paragraph_format.space_before = Pt(8)
        cap.paragraph_format.space_after = Pt(3)
        cap.paragraph_format.keep_with_next = True
        rc = cap.add_run(caption)
        rc.font.name = 'Calibri'
        rc.font.size = Pt(10)
        rc.font.bold = True
        rc.font.color.rgb = NAVY

        tbl = self.doc.add_table(rows=len(rows) + 1, cols=len(headers))
        tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
        tbl.autofit = False
        set_table_borders(tbl)

        # Header row
        hdr_row = tbl.rows[0]
        trPr = hdr_row._tr.get_or_add_trPr()
        trPr.append(parse_xml(f'<w:tblHeader {nsdecls("w")}/>'))
        trPr.append(parse_xml(f'<w:cantSplit {nsdecls("w")}/>'))
        for j, h in enumerate(headers):
            cell = hdr_row.cells[j]
            if col_widths:
                cell.width = Inches(col_widths[j])
            set_cell_bg(cell, HEX_NAVY)
            set_cell_margins(cell, top=80, bottom=80, left=100, right=100)
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            cp = cell.paragraphs[0]
            cp.paragraph_format.space_before = Pt(0)
            cp.paragraph_format.space_after = Pt(0)
            run = cp.add_run(str(h))
            run.font.name = 'Calibri'
            run.font.size = Pt(font_size)
            run.font.bold = True
            run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)

        # Body rows
        for i, row_data in enumerate(rows):
            row = tbl.rows[i + 1]
            rPr = row._tr.get_or_add_trPr()
            rPr.append(parse_xml(f'<w:cantSplit {nsdecls("w")}/>'))
            for j, val in enumerate(row_data):
                cell = row.cells[j]
                if col_widths:
                    cell.width = Inches(col_widths[j])
                if i % 2 == 1:
                    set_cell_bg(cell, HEX_ALT)
                set_cell_margins(cell, top=65, bottom=65, left=100, right=100)
                cell.vertical_alignment = WD_ALIGN_VERTICAL.TOP
                cp = cell.paragraphs[0]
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
        sp.paragraph_format.space_after = Pt(6)

    def figure(self, rel_path, caption_title, description, width_in=6.2):
        full_p = os.path.join(ROOT_DIR, rel_path)
        if not os.path.exists(full_p):
            self.p(f"[Missing figure file: {rel_path}]")
            return
        img_p = self.doc.add_paragraph()
        img_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        img_p.paragraph_format.space_before = Pt(8)
        img_p.paragraph_format.space_after = Pt(4)
        img_p.paragraph_format.keep_with_next = True
        run = img_p.add_run()
        run.add_picture(full_p, width=Inches(width_in))

        cap_p = self.doc.add_paragraph()
        cap_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        cap_p.paragraph_format.space_after = Pt(8)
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
    # --- TITLE PAGE (Clean, NO stray "Machine Learning System" subtitle!) ---
    sp0 = d.doc.add_paragraph()
    sp0.paragraph_format.space_before = Pt(36)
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
    tp.paragraph_format.space_before = Pt(28)
    tp.paragraph_format.space_after = Pt(28)
    r_t = tp.add_run(
        "Early-Stage Cardiovascular Disease Prediction Using a Late-Fusion "
        "Integration of Clinical and Lifestyle Data with Explainable Machine Learning"
    )
    r_t.font.size = Pt(21)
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

    # --- DECLARATION ---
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

    # --- SELF-DECLARATION ---
    d.h1("Self-Declaration on Academic Integrity")
    d.table(
        "Academic Integrity Confirmation",
        ["Statement", "Confirmation"],
        [
            ["I have read and understood the Academic Misconduct statement.", "Confirmed"],
            ["I have read and understood the Generative Artificial Intelligence use statement.", "Confirmed"],
            ["I am satisfied that I have met the Learning Outcomes of this assignment.", "Met"],
        ],
        col_widths=[5.0, 1.5],
    )


def build_abstract_and_ack(d: DocBuilder, res: dict):
    k_rf_b1 = res['kaggle_learners_b1_b2']['RF']['b1_test_youden']['roc_auc']
    k_rf_b2 = res['kaggle_learners_b1_b2']['RF']['b2_test_youden']['roc_auc']
    k_dl = res['kaggle_learners_b1_b2']['RF']['delong_b1_vs_b2']
    k_lf_b3 = res['kaggle_late_fusion']['RF']['b3_test']['roc_auc']
    k_lf_b4 = res['kaggle_late_fusion']['RF']['b4_test']['roc_auc']
    nh_b0 = res['nhanes_benchmarks_b0_b5']['B0_Exact_Framingham']['unweighted']['roc_auc']
    nh_b1 = res['nhanes_benchmarks_b0_b5']['B1_Clinical_Only']['unweighted']['roc_auc']
    nh_b2 = res['nhanes_benchmarks_b0_b5']['B2_Early_Fusion']['unweighted']['roc_auc']
    nh_b4 = res['nhanes_benchmarks_b0_b5']['B4_Late_Fusion_Interactions']['unweighted']['roc_auc']
    br_b1 = res['brfss_t2d_b7']['B1_Clinical_Proxy_RF']['roc_auc']
    br_b4 = res['brfss_t2d_b7']['B4_Late_Fusion_Interactions_RF']['roc_auc']

    d.h1("Abstract")
    d.p(
        "Non-communicable diseases now cause at least 43 million deaths each year worldwide, with "
        "cardiovascular disease alone accounting for at least 19 million fatalities and elevated blood pressure "
        "contributing to roughly a quarter of all non-communicable mortality (World Health Organization, 2025). "
        "In the United Kingdom, cardiovascular disease imposed an estimated £29.02 billion economic burden in "
        "2021/22, including £16.62 billion in direct health and social care expenditure (Shih et al., 2025), while "
        "diabetes cost almost £14 billion over the same period, roughly £6 billion of it driven by avoidable "
        "complications (Hex et al., 2024). Across the UK, around 1.3 million adults are estimated to be living "
        "with undiagnosed type 2 diabetes alongside 6.9 million at elevated glycaemic risk (Diabetes UK, 2025). "
        "Because reactive care intervenes only after overt symptoms emerge, much of that preventable cost is lost "
        "between measurable risk onset and clinical recognition."
    )
    d.p(
        "This study constructs and evaluates an explainable machine learning framework for cardiovascular disease "
        "risk stratification using prevalent cross-sectional data, with type 2 diabetes tested as a secondary "
        "transferability target. Rather than claiming novelty merely for combining clinical and behavioural columns "
        "— an approach already common in health informatics — four falsifiable architectural choices are isolated "
        "and tested: (i) an isolated dual-branch late-fusion model in which pure clinical variables and self-reported "
        "behavioural factors are modelled separately and combined in log-odds space via a per-record reliability "
        "weight r, ensuring that pure clinical discrimination degrades smoothly when lifestyle responses are missing "
        "or unreliable; (ii) a priori physiological interaction terms placed in a reliability-gated interaction module; "
        "(iii) missingness-aware preprocessing comparing mode/median substitution, K-Nearest Neighbours, and "
        "ReliefF-weighted KNN imputation across both synthetic missingness and genuine survey non-response in CDC "
        "NHANES (n = 11,287 adults); and (iv) a tightly controlled ablation pipeline using identical splits, seeds, "
        "tuning budgets, and Youden-J threshold selection across Logistic Regression, Decision Trees, Random Forests, "
        "and Support Vector Machines."
    )
    d.p(
        f"On the primary Kaggle cardiovascular cohort (69,976 deduplicated records; held-out test n = 13,996), adding "
        f"binary smoking, alcohol, and physical activity variables raised Random Forest ROC-AUC from {k_rf_b1:.4f} (B1, "
        f"pure clinical) to {k_rf_b2:.4f} (B2, early fusion; DeLong ΔAUC = +{k_dl['auc_difference']:.4f}, z = {k_dl['z_statistic']:.2f}, "
        f"p < 0.0001), which is statistically significant at large sample size yet falls below the pre-specified 0.0100 "
        f"minimal clinically important difference, while reverse-causality diagnostics showed lower smoking prevalence among "
        f"prevalent CVD cases (8.23% vs 9.17%; mean SHAP = -0.0161). On CDC NHANES 2015–2018 with rich questionnaire "
        f"measurements and realistic non-response, ML outperformed exact Framingham (B0 AUC = {nh_b0:.4f}, weighted 0.8064) "
        f"and multimodal fusion improved strongly over pure clinical modelling (B1 = {nh_b1:.4f} vs B2 = {nh_b2:.4f} "
        f"[weighted 0.8750] and B4 = {nh_b4:.4f}), while ReliefF-KNN (k = 10) lifted held-out AUC to 0.8301 compared "
        f"with 0.7167 under complete-case deletion. Stress testing confirmed that when behavioural records are corrupted "
        f"(r = 0.15), early fusion drops by 0.0064 AUC whereas reliability-gated late fusion shifts by only 0.0004 AUC "
        f"({k_lf_b3:.4f} to 0.7986). Transferability held on CDC BRFSS diabetes (n = 70,692; B1 = {br_b1:.4f} to "
        f"B4 = {br_b4:.4f}). An interactive clinical decision-support prototype integrating SHAP, tuned LIME "
        f"(mean Jaccard@5 = 0.5128), calibrated conformal bounds, fairness subgroup monitoring, FHIR export, and hardware "
        f"Web Bluetooth telemetry was deployed and verified."
    )

    # --- ACKNOWLEDGEMENTS (Reference to first review REMOVED per supervisory feedback) ---
    d.h1("Acknowledgements")
    d.p(
        "I am sincerely grateful to my academic supervisor and the faculty of the Department of Data Science at "
        "York St John University for their critical guidance, technical scrutiny, and patience throughout the design "
        "and execution of this research. Their detailed feedback on cross-sectional outcome validity, experimental "
        "controls, and statistical precision substantially strengthened the work."
    )
    d.p(
        "I also extend my heartfelt thanks to my family and close friends for their constant encouragement and "
        "steady support during my postgraduate studies. Finally, I acknowledge the public health agencies, "
        "clinicians, and open-science researchers whose curated surveys and open-source software ecosystems made "
        "this investigation reproducible."
    )


def build_lists(d: DocBuilder):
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
        ["FDR", "False Discovery Rate (Benjamini–Hochberg adjustment)"],
        ["GDPR", "General Data Protection Regulation"],
        ["HbA1c / HDL", "Glycated Haemoglobin / High-Density Lipoprotein"],
        ["KNN", "K-Nearest Neighbours"],
        ["KS", "Kolmogorov–Smirnov distributional distance"],
        ["LIME", "Local Interpretable Model-agnostic Explanations"],
        ["MAP / PP", "Mean Arterial Pressure / Pulse Pressure"],
        ["MCAR / MAR / MNAR", "Missing Completely At Random / Missing At Random / Missing Not At Random"],
        ["MCID", "Minimal Clinically Important Difference (ΔROC-AUC ≥ 0.010)"],
        ["MCQ", "NHANES Medical Conditions Questionnaire (items MCQ160B–F)"],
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
    d.table("Abbreviations Used in This Dissertation", ["Abbreviation", "Full Form"], abbrevs, col_widths=[1.8, 4.7], font_size=8.8)

    d.h1("List of Figures")
    figs = [
        ["Figure 3.1", "Dual-branch late-fusion architecture isolating clinical modality f_C from gated interactions and reliability r"],
        ["Figure 4.1", "Cohort selection summary and genuine CDC NHANES 2015–2018 item non-response profile"],
        ["Figure 4.2", "Imputation fidelity trade-off under synthetic 30% MAR missingness and downstream ROC-AUC on real NHANES missingness"],
        ["Figure 4.3", "Held-out ROC-AUC benchmarks across Kaggle CVD learners (B1–B4) and NHANES unweighted vs survey-weighted models (B0–B5)"],
        ["Figure 4.4", "Global TreeSHAP feature hierarchy and cross-sectional reverse-causality pattern in behavioural variables"],
        ["Figure 4.5", "Stratified subgroup recall parity audit (Kaggle and NHANES) and graceful-degradation stress test (r = 0.15)"],
        ["Figure 4.6", "Live CardioXAI clinical risk assessment dashboard with pure branch probabilities and conformal interval"],
        ["Figure 4.7", "Deployed dual XAI interface showing additive SHAP attributions alongside point-of-care LIME sensitivity"],
        ["Figure 4.8", "Counterfactual lifestyle intervention simulator illustrating modifiable risk reduction"],
        ["Figure 4.9", "Live Benchmark Matrix (B0–B7), base learner comparison, exact DeLong test, and bootstrap CIs"],
        ["Figure 4.10", "Subgroup fairness parity monitor displaying age-band disparities under the 5% rule"],
        ["Figure 4.11", "Web Bluetooth (BLE) hardware telemetry interface in honest disconnected standby state"],
        ["Figure 4.12", "Cohort provenance and quality audit view covering all five integrated datasets"],
        ["Figure 4.13", "Production drift monitor (PSI) and NHS DTAC subgroup parity audit table"],
        ["Figure 4.14", "Tamper-evident cryptographic SHA-256 audit ledger verifying clinical inference provenance"],
    ]
    d.table("Index of Figures", ["Figure", "Title"], figs, col_widths=[1.3, 5.2], font_size=9.0)

    d.h1("List of Tables")
    tabs = [
        ["Table 1.1", "Quantified global and UK cardiovascular and diabetes burden addressed by this research"],
        ["Table 1.2", "Scope of the study: in-scope modelling targets versus explicit exclusions"],
        ["Table 2.1", "Prior studies applying selected baseline algorithms to hybrid clinical-lifestyle datasets"],
        ["Table 2.2", "Published evidence on the incremental predictive contribution of lifestyle variables"],
        ["Table 2.3", "Prior evaluations of imputation strategy across synthetic and real clinical datasets"],
        ["Table 2.4", "Complementary properties of SHAP and LIME in a point-of-care decision-support workflow"],
        ["Table 2.5", "Research gap identification matrix linking literature gaps to architectural choices"],
        ["Table 3.1", "Selected secondary datasets, precise outcome definitions, sample sizes, and provenance limits"],
        ["Table 3.2", "Dataset-by-configuration matrix mapping benchmarks B0–B7 and S0–S3 across datasets"],
        ["Table 3.3", "Declared clinical × lifestyle interaction terms and per-dataset computability"],
        ["Table 3.4", "Internal benchmark configurations (B0–B7) and the hypothesis each configuration tests"],
        ["Table 3.5", "Evaluation metrics, clinical priority, and decision threshold protocol"],
        ["Table 3.6", "18-week project timeline distinguishing core path deliverables from exploratory extensions"],
        ["Table 4.1", "Kaggle primary cohort deduplication and Section 3.4.1 physiological plausibility recoding audit"],
        ["Table 4.2", "Synthetic missingness imputation evaluation (MCAR and MAR at 15% and 30%): NRMSE, KS distance, and AUC"],
        ["Table 4.3", "Real-world CDC NHANES missingness comparison: complete case (S0) versus S1–S3 downstream outcomes"],
        ["Table 4.4", "Kaggle CVD (N = 13,996 test): B0 Framingham proxy and B1 vs B2 across all four learners (Youden-J and 5×3 CV)"],
        ["Table 4.5", "Kaggle CVD dual-branch late fusion (B3 and B4) metrics, meta-weights, DeLong tests, and stress test"],
        ["Table 4.6", "CDC NHANES CVD ablation chain (B0–B5): unweighted and WTMEC4YR survey-weighted discrimination and calibration"],
        ["Table 4.7", "Transferability and external benchmarks: BRFSS T2D (B7), NHANES natural T2D, UCI Cleveland, and UCI Symptoms"],
        ["Table 4.8", "Benjamini–Hochberg FDR adjustment across all exploratory DeLong hypothesis tests"],
        ["Table 4.9", "SHAP versus tuned LIME concordance, perturbation seed stability, and reverse-causality breakdown"],
        ["Table 4.10", "Algorithmic fairness subgroup audit across sex and age strata (Kaggle B3 and NHANES B4)"],
    ]
    d.table("Index of Tables", ["Table", "Title"], tabs, col_widths=[1.3, 5.2], font_size=9.0)


def build_chapter_1(d: DocBuilder):
    d.h1("CHAPTER 1: INTRODUCTION")

    d.h2("1.1 Background and Motivation")
    d.p(
        "Detecting chronic cardiometabolic pathology before acute events occur expands the range of viable "
        "interventions, lowers long-term treatment costs, and reduces avoidable mortality. That argument is "
        "grounded directly in global and United Kingdom epidemiological and health-economic evidence rather "
        "than broad claims about chronic illness."
    )
    d.p(
        "According to the World Health Organization (2025), non-communicable diseases (NCDs) caused at least "
        "43 million deaths in 2021, representing roughly 75% of all non-pandemic mortality globally, including "
        "18 million premature deaths before age 70. Cardiovascular diseases (CVDs) represent the single largest "
        "share at 19 million annual deaths, while diabetes and diabetes-attributable kidney disease account for "
        "more than 2 million deaths. Crucially for any work focused on modifiable prevention, the same report "
        "attributes 25% of global NCD mortality to raised blood pressure alone—a physiological biomarker shaped "
        "heavily by sodium intake, physical inactivity, tobacco use, alcohol consumption, and excess adiposity."
    )
    d.p(
        "Within the United Kingdom, these clinical burdens translate directly into acute NHS resource pressure. "
        "Shih et al. (2025) estimate the total economic burden of cardiovascular disease in the UK during 2021/22 "
        "at £29.02 billion, encompassing £16.62 billion in direct health and care costs (£6.73 billion inpatient care, "
        "£4.65 billion long-term care, £1.94 billion medication) and £12.40 billion in informal care and productivity "
        "losses. Type 2 diabetes carries a closely parallel burden: Hex et al. (2024) estimate total UK diabetes "
        "costs at nearly £14 billion annually, with over £10 billion falling directly on the NHS and approximately "
        "£6 billion driven by downstream complications rather than baseline management. Diabetes UK (2025) estimates "
        "that roughly 1.3 million UK adults currently live with undiagnosed type 2 diabetes alongside 6.9 million "
        "individuals with elevated blood glucose, and warns that roughly 60% of the NHS's £10.7 billion diabetes "
        "spend pays for avoidable complications including roughly 1,010 strokes, 700 heart attacks, and 3,340 heart "
        "failure episodes each week."
    )

    d.table(
        "Table 1.1: Quantified global and UK cardiovascular and diabetes burden addressed by this research",
        ["Dimension", "Quantified Scale", "Source"],
        [
            ["Global NCD & CVD mortality", "≥43M NCD deaths in 2021 (≈75% non-pandemic); ≥19M from CVD; 18M premature (<70 yrs)", "WHO (2025)"],
            ["Elevated blood pressure share", "25% of all global NCD deaths attributable to raised blood pressure", "WHO (2025)"],
            ["UK economic burden of CVD", "£29.02 bn total in 2021/22; £16.62 bn direct NHS and care expenditure", "Shih et al. (2025)"],
            ["UK economic cost of diabetes", "≈£14 bn total in 2021/22; >£10 bn direct NHS cost; ≈£6 bn from complications", "Hex et al. (2024)"],
            ["UK undiagnosed T2D & risk", "≈1.3M adults undiagnosed; 6.9M at increased glycaemic risk; ≈60% of NHS T2D spend on complications", "Diabetes UK (2025)"],
        ],
        col_widths=[2.0, 3.1, 1.4],
    )

    d.p(
        "Routine clinical visits and health surveys already record lifestyle habits—smoking, alcohol consumption, "
        "habitual physical activity, diet, and sleep—alongside blood pressure and routine lipids. Because behavioural "
        "determinants are modifiable, risk models that surface how lifestyle exposures amplify haemodynamic or "
        "metabolic strain offer actionable clinical decision support rather than passive prognostic labels. However, "
        "clinicians bear legal and professional responsibility when acting on automated risk estimates, making "
        "transparency, uncertainty quantification, and fairness auditing essential architectural requirements from "
        "the outset rather than late visual additions."
    )

    d.h2("1.2 Problem Statement")
    d.p("Four concrete technical and clinical limitations motivate this research:")
    d.p(
        "First, substantial cardiovascular and metabolic risk accumulates before symptomatic presentation. "
        "Standard primary-care pathways largely trigger intensive vascular workups only after acute symptoms "
        "or organ damage appear, despite years of measurable hypertension, dyslipidaemia, and modifiable behavioural "
        "exposure."
    )
    d.p(
        "Second, established clinical equations achieve only moderate discrimination. Weng et al. (2017) measured "
        "the ACC/AHA equation at AUC 0.728 across 378,256 UK primary-care records, while Alaa et al. (2019) recorded "
        "Framingham AUC at 0.724 across 423,604 UK Biobank participants. Scores sitting in the low 0.7s leave "
        "substantial room for false negatives among high-risk patients."
    )
    d.p(
        "Third, when prior machine learning studies add self-reported lifestyle fields, they overwhelmingly rely "
        "on early fusion by column concatenation—treating a noisy self-reported exercise answer identically to a "
        "calibrated brachial blood pressure or laboratory HbA1c value—and rarely test whether lifestyle columns "
        "produce meaningful gains over a strictly isolated clinical-only pipeline."
    )
    d.p(
        "Fourth, high-performing non-linear ensembles sacrifice inspectability, while single post-hoc attribution "
        "tools are frequently presented uncritically despite warnings that plausible explanations need not faithfully "
        "reflect underlying model sensitivity (Ghassemi, Oakden-Rayner and Beam, 2021)."
    )

    d.h2("1.3 Clarification of Scope: Target Disease and Framework Generality")
    d.p(
        "An initial project formulation referenced chronic disease broadly, including cancer alongside cardiovascular "
        "disease and diabetes. Because cancer screening relies primarily on imaging, biomarkers, and histopathology "
        "rather than structured lifestyle-clinical tables, cancer is explicitly excluded from scope here."
    )
    d.bullet(
        "Primary Target (Cardiovascular Disease):",
        "Binary classification of prevalent CVD status (Section 1.8 records the cross-sectional nature of available "
        "cohorts) across two complementary CVD sources: the 70,000-record Kaggle Cardiovascular Disease dataset "
        "and CDC NHANES 2015–2018 continuous examination surveys (11,287 examined adults).",
    )
    d.bullet(
        "Secondary Target (Type 2 Diabetes Transferability):",
        "Re-instantiating the identical pipeline on CDC BRFSS 2015 Diabetes Health Indicators (n = 70,692 balanced "
        "records) and natural-prevalence NHANES T2D checks whether architectural effects hold across a second "
        "cardiometabolic disease.",
    )
    d.bullet(
        "Bounded Contrast Role of UCI Benchmarks:",
        "The 303-record UCI Cleveland Heart Disease dataset provides a small clinical-only reference. Critically, the "
        "520-record UCI Early Stage Diabetes Risk Prediction dataset (Islam et al., 2020) records overt diabetic "
        "symptoms (polyuria, polydipsia, sudden weight loss, weakness) rather than pre-symptomatic risk factors. It "
        "therefore solves symptomatic case identification—a fundamentally different clinical task from asymptomatic risk "
        "prediction—and is reported strictly as a high-separability contrast benchmark rather than evidence of early "
        "risk forecasting.",
    )

    d.table(
        "Table 1.2: Scope of the study — in-scope targets versus explicit exclusions",
        ["Dimension", "In Scope", "Out of Scope"],
        [
            ["Target conditions", "Cardiovascular disease (primary); type 2 diabetes (transferability)", "Cancer, respiratory disease, multi-class differential diagnosis"],
            ["Prediction task", "Binary prevalent risk classification with calibrated probability and conformal bounds", "Longitudinal time-to-event survival modelling; clinical staging"],
            ["Data modalities", "Structured tabular examination, laboratory, and self-reported behavioural variables", "Medical imaging, free-text clinical notes, full genome sequencing"],
            ["System status", "Assistive clinical decision-support prototype and web demonstration", "Autonomous diagnosis; regulated SaMD clinical deployment"],
        ],
        col_widths=[1.6, 2.5, 2.4],
    )

    d.h2("1.4 Research Gap and Statement of Novelty")
    d.p(
        "Combining clinical and lifestyle columns on tabular health datasets is already established practice (Dinh et al., "
        "2019; Xie et al., 2019; Alaa et al., 2019). Accordingly, this thesis makes four narrower, empirically falsifiable "
        "design claims rather than claiming novelty for multimodal data alone:"
    )
    d.bullet(
        "Novelty 1 — Isolated Dual-Branch Late Fusion in Log-Odds Space with Reliability Gating:",
        "Instead of column concatenation, a strictly pure clinical branch f_C (using only clinical measurements and "
        "age/sex—zero lifestyle inputs or lifestyle interactions) and a behavioural branch f_L (lifestyle, age/sex, "
        "and binary missingness flags) are trained and calibrated separately. Their out-of-fold log-odds combine via an "
        "unscaled regularised Logistic Regression meta-learner [logit(p_C), r · logit(p_L)], where r in [0.1, 1.0] "
        "measures behavioural record completeness and consistency. When lifestyle data are sparse or corrupted (r -> 0), "
        "f_L is attenuated and the system falls back smoothly to calibrated pure f_C.",
    )
    d.bullet(
        "Novelty 2 — Gated Explicit Clinical × Lifestyle Interactions:",
        "Rather than injecting lifestyle-derived interactions into the clinical branch (which would compromise f_C purity), "
        "a priori physiological interaction terms (mean-centred strictly inside training folds) form an auxiliary "
        "interaction module f_I weighted by r inside B4. Thus interaction recovery is testable via B3 vs B4 while keeping "
        "f_C genuinely immune to noisy self-reports.",
    )
    d.bullet(
        "Novelty 3 — Missingness-Aware Evaluation Across Synthetic and Real Non-Response:",
        "Binary missingness indicators are retained as informative features alongside an experimental comparison of S0 "
        "(complete case), S1 (mode/median), S2 (KNN), and S3 (ReliefF-weighted KNN) across synthetic MCAR/MAR masking "
        "(measuring Kolmogorov–Smirnov distribution fidelity alongside RMSE) and genuine NHANES survey non-response.",
    )
    d.bullet(
        "Novelty 4 — Strictly Controlled Internal Ablation with MCID Guardrail:",
        "Clinical-only (B1) and clinical-plus-lifestyle (B2) comparators share identical splits, tuning budgets, "
        "Youden-J threshold rules, and held-out DeLong tests, paired with an explicit minimal clinically important "
        "difference (ΔROC-AUC ≥ 0.010) so sample-size significance on n ≈ 70,000 rows is not mistaken for clinical utility.",
    )

    d.h2("1.5 Research Questions")
    d.bullet("RQ1:", "How does a reproduced conventional clinical risk score (Framingham B0) compare against a pure clinical ML baseline (B1) on cross-sectional data, and what caveats arise when comparing a 10-year prospective score against prevalent disease?")
    d.bullet("RQ2:", "Does adding behavioural variables (B2) yield a statistically significant improvement in ROC-AUC over clinical-only modelling (B1) under identical pipeline controls, and does that gain exceed the 0.010 MCID threshold?")
    d.bullet("RQ3:", "How does isolated dual-branch late fusion with reliability gating (B3/B4) compare against early concatenation (B2) in both headline discrimination and graceful degradation under corrupted behavioural data?")
    d.bullet("RQ4:", "How do imputation strategies (S0–S3) differ across synthetic MCAR/MAR distortion (KS distance vs NRMSE) and real-world NHANES item non-response?")
    d.bullet("RQ5:", "How do Logistic Regression, Decision Trees, Random Forests, and Support Vector Machines compare across cohorts and against published benchmarks, and do findings transfer to type 2 diabetes (B7)?")
    d.bullet("RQ6:", "How closely do SHAP and tuned LIME agree at the individual patient level, and how does cross-sectional reverse causality manifest in SHAP behavioural attributions?")

    d.h2("1.6 Research Aims")
    d.bullet("Aim 1 — Principled & Resilient Integration:", "Build and rigorously benchmark an explainable dual-branch late-fusion CVD prediction framework in which the clinical branch remains isolated from noisy lifestyle inputs and gains are established by controlled ablation rather than assumption.")
    d.bullet("Aim 2 — Verifiable Point-of-Care Transparency:", "Pair global TreeSHAP model auditing with consultation-time LIME sensitivity summaries, measuring empirical concordance, perturbation stability, and reverse-causality artefacts honestly.")
    d.bullet("Aim 3 — Decision-Support Prototyping:", "Operationalise the verified models inside an accessible web decision-support prototype featuring calibrated conformal intervals, demographic fairness parity checks, FHIR R4 export, cryptographic audit logging, and real Web Bluetooth telemetry.")

    d.h2("1.7 Research Objectives")
    d.bullet("1.", "Reproduce Framingham (B0) both exactly on NHANES and via sensitivity-checked approximation on Kaggle CVD against pure clinical ML (B1) (RQ1).")
    d.bullet("2.", "Ingest and document all five public datasets, isolating Kaggle deduplication/plausibility recoding and defining NHANES CVD cleanly via MCQ160B–F with WTMEC4YR survey weights.")
    d.bullet("3.", "Execute leakage-safe S0–S3 imputation experiments on synthetic MCAR/MAR regimes (15%, 30%) and genuine NHANES non-response (RQ4).")
    d.bullet("4.", "Construct mean-centred physiological interaction terms in an isolated reliability-gated module f_I (RQ3).")
    d.bullet("5.", "Tune and evaluate LR, DT, RF, and SVM identically across B1–B4, testing pure clinical isolation via adversarial lifestyle corruption (r = 0.15) (RQ2, RQ3, RQ5).")
    d.bullet("6.", "Run exact Sun & Xu DeLong tests on untouched held-out test cohorts alongside McNemar tests, 2,000-replicate bootstraps, and Benjamini–Hochberg FDR control.")
    d.bullet("7.", "Replicate pipeline transferability on CDC BRFSS T2D (B7) and natural-prevalence NHANES T2D, contrasting results against UCI Cleveland and symptom-based UCI Early Diabetes (RQ5).")
    d.bullet("8.", "Quantify SHAP vs LIME concordance, LIME 5-seed stability, Decision Tree reference rules, and cross-sectional reverse causality in smoking/alcohol attributions (RQ6).")
    d.bullet("9.", "Audit subgroup recall parity across age and sex strata and deploy the verified live CardioXAI web prototype.")

    d.h2("1.8 Scope and Limitations")
    d.p(
        "The most consequential methodological limitation is that every available dataset is cross-sectional rather than "
        "longitudinal. Models learn to distinguish individuals who already carry a recorded CVD diagnosis from those who "
        "do not, rather than predicting future incident events over a follow-up window. Diagnosed patients often begin "
        "antihypertensive or lipid-lowering pharmacotherapy and receive medical advice to stop smoking or alcohol consumption; "
        "consequently, observed lifestyle variables and treated blood pressures may reflect post-diagnosis management rather "
        "than pre-morbid aetiology. This reverse-causality mechanism directly affects B1 vs B2 incremental gains, alters the "
        "sign of SHAP behavioural attributions, and means comparing Framingham's prospective 10-year risk formula (B0) against "
        "cross-sectional disease status is strictly non-equivalent."
    )
    d.p(
        "Additionally, the Kaggle primary dataset carries undocumented original provenance (Section 3.3.1), self-reported "
        "behavioural variables remain vulnerable to recall and social-desirability bias, and the deployed clinical dashboard "
        "is an academic decision-support prototype requiring prospective clinical trials and regulatory assessment before "
        "routine patient care."
    )

    d.h2("1.9 Thesis Structure")
    d.p(
        "Chapter 2 reviews empirical benchmarks on hybrid clinical-behavioural modelling, multimodal fusion strategies, "
        "synthetic-versus-real missingness imputation, and post-hoc XAI limitations. Chapter 3 specifies the five datasets, "
        "branch-isolated architecture, B0–B7 ablation protocol, exact statistical testing, and implementation setup. Chapter 4 "
        "reports empirical results from the complete pipeline alongside verified post-run screenshots of the live CardioXAI "
        "application. Chapter 5 synthesises findings against RQs 1–6 and external literature, highlighting reverse causality "
        "and dataset differences. Chapter 6 concludes with clinical takeaways and future longitudinal work."
    )


def build_chapter_2(d: DocBuilder):
    d.h1("CHAPTER 2: LITERATURE REVIEW")

    d.h2("2.1 Introduction and Review Strategy")
    d.p(
        "Rather than rehearsing textbook definitions of standard classifiers (Bishop, 2006; James et al., 2021; Géron, 2022), "
        "this chapter examines empirical studies that applied Logistic Regression, Decision Trees, Random Forests, and Support "
        "Vector Machines to combined clinical and behavioural datasets. Literature searches targeted PubMed, IEEE Xplore, "
        "ScienceDirect, and Google Scholar for peer-reviewed studies pairing structured clinical biomarkers with behavioural "
        "survey attributes in CVD or T2D risk modelling, alongside foundational methodology papers on biomedical fusion, "
        "missingness imputation, and clinical explainability."
    )

    d.h2("2.2 Measured Limitations of Conventional Clinical Risk Scores")
    d.p(
        "Symptom-initiated clinical pathways identify chronic disease late, once atherosclerotic or glycaemic damage has "
        "progressed. Yet widely deployed static equations also leave considerable discriminative headroom. Using 378,256 UK "
        "primary-care patients followed longitudinally, Weng et al. (2017) found the ACC/AHA risk algorithm reached an AUC of "
        "0.728, whereas machine learning models trained over broader clinical records reached 0.760–0.764. Similarly, Alaa et al. "
        "(2019) evaluated 423,604 UK Biobank participants and recorded Framingham AUC at 0.724 against 0.774 for an automated "
        "ML pipeline incorporating self-reported activity and general health metrics. Non-linear interactions and omitted "
        "behavioural variables explain part of this ceiling—with the vital caveat that Framingham predicts prospective 10-year "
        "incidence, not cross-sectional status."
    )

    d.h2("2.3 Prior Studies on Selected Learners Using Hybrid Datasets")
    d.table(
        "Table 2.1: Prior studies applying baseline learners to hybrid clinical-behavioural datasets",
        ["Study", "Cohort & Target", "Modalities", "Reported Performance", "Methodological Relevance"],
        [
            ["Weng et al. (2017)", "378,256 UK CPRD; 10-yr CVD", "Routine EHR + smoking, BMI", "ACC/AHA 0.728; RF 0.745; LR 0.760; NN 0.764", "Demanding LR baseline; missing BMI predictive"],
            ["Alaa et al. (2019)", "423,604 UK Biobank; 5-yr CVD", "473 clinical + lifestyle vars", "Framingham 0.724; AutoML 0.774", "Quantifies ceiling gain from self-reported health/pace"],
            ["Dinh et al. (2019)", "NHANES 1999–2014; CVD & T2D", "Questionnaire vs + labs", "CVD: 0.831 -> 0.839; T2D: 0.862 -> 0.957", "Closest modality analogue; disease-dependent weights"],
            ["Xie et al. (2019)", "2014 BRFSS (138,146); T2D", "Behavioural survey + self BMI", "NN 0.7949; LR 0.7932; Lin-SVM 0.7807; RBF-SVM 0.7788; RF 0.7608; DT 0.7182", "Justifies LR, RF, both SVM kernels, and weak DT"],
            ["Mohan et al. (2019)", "UCI Cleveland (303); CVD†", "Clinical angiography", "Hybrid RF+Linear (HRFLM) 88.7% acc", "Clinical-only reference; precedent for linear+tree fusion"],
            ["Islam et al. (2020)", "UCI Early Diabetes (520); T2D", "14 symptoms + demographics", "RF highest under 10-fold CV", "Illustrates symptom-recognition optimism on small N"],
            ["Paul et al. (2026)", "≈70,000 Cardio + UCI", "Clinical + binary lifestyle", "GB 0.794; Voting 0.793; RF 0.792; LR 0.773", "Directly comparable Kaggle CVD benchmark; SHAP-only"],
        ],
        col_widths=[1.1, 1.3, 1.1, 1.5, 1.5], font_size=8.2,
    )

    d.p(
        "Four algorithm selections follow directly from Table 2.1. Logistic Regression is retained as a strong, well-calibrated "
        "linear benchmark that beat Random Forest in both Weng et al. (2017) and Xie et al. (2019). Support Vector Machines "
        "search both Linear and RBF kernels because Xie et al. observed meaningful sensitivity differences across kernels. Random "
        "Forest provides native higher-order interaction capacity against which our explicitly declared cross-modal interaction "
        "module can be contrasted. Decision Trees serve as an interpretable rule-set floor, realistically expected to lag ensembles."
    )

    d.h2("2.4 Multimodal Fusion and Behaviour Integration")
    d.table(
        "Table 2.2: Published evidence on incremental value of lifestyle variables",
        ["Source", "Key Empirical Finding", "Architectural Implication"],
        [
            ["Dinh et al. (2019)", "Labs added 0.008 AUC over survey vars for CVD (0.831->0.839) vs 0.095 for T2D (0.862->0.957); sodium ranked top 5", "Optimal modality weights vary across conditions; supports sodium×BP interactions"],
            ["Alaa et al. (2019)", "Walking pace & self-rated health ranked top among 473 predictors", "Behavioural marginal value lies outside standard risk score inputs"],
            ["Xie et al. (2019)", "Survey-only T2D branch achieved 0.7949 AUC", "Establishes feasibility of independent lifestyle branch f_L"],
            ["Weng et al. (2017)", "Absent BMI carried predictive signal", "Retain missingness indicators rather than erasing non-response"],
        ],
        col_widths=[1.3, 2.7, 2.5], font_size=8.6,
    )
    d.p(
        "Stahlschmidt, Ulfenborg and Synnergren (2022) classify biomedical fusion into early concatenation, intermediate joint "
        "fusion, and stacked late fusion (Wolpert, 1992). In a systematic review of 17 multimodal medical fusion studies, Huang "
        "et al. (2020) confirmed that multimodal fusion typically outperforms single modalities (+0.02 to +0.16 AUROC), yet found "
        "that no single fusion topology dominates universally. Early fusion models cross-modal interactions effortlessly but "
        "conflates noisy self-reports with calibrated biomarkers. Pure late fusion isolates modalities cleanly and enables "
        "per-record reliability weighting, but loses direct cross-modal feature interactions unless explicit interaction features "
        "are reintroduced separately. This study preserves pure clinical isolation inside f_C and introduces cross-modal "
        "interactions via an independent, reliability-gated module f_I (B4), treating any residual gap against early fusion as "
        "an honest empirical finding."
    )

    d.h2("2.5 Preprocessing: Synthetic versus Real Missingness Literature")
    d.p(
        "Because lifestyle surveys suffer selective non-response, imputation strategy acts as a substantive experimental factor. "
        "Jerez et al. (2010) showed machine learning imputation (KNN, MLP, SOM) improved downstream breast cancer prognosis over "
        "mean/mode substitution. Critically, Beretta and Santaniello (2016) compared 1NN, KNN (k=5), and weighted KNN across "
        "synthetic datasets (15%, 30% missingness) and real SPECTF heart data (15% MCAR), finding a fundamental dissociation: "
        "larger k lowers imputation RMSE yet distorts the underlying marginal data distribution, whereas small k preserves "
        "distributional structure and ReliefF weighting balances error and fidelity. Table 2.3 maps those lessons directly onto "
        "our synthetic-vs-NHANES imputation protocol."
    )
    d.table(
        "Table 2.3: Imputation literature informing Section 3.4",
        ["Study", "Experimental Setup", "Design Commitment Adopted Here"],
        [
            ["Jerez et al. (2010)", "Statistical vs ML imputation (KNN/MLP) on real clinical data", "Include KNN imputation alongside median/mode substitution"],
            ["Beretta & Santaniello (2016)", "1NN/KNN across 15%/30% synthetic & real SPECTF heart data", "Tune k in {1,3,5,10}; add ReliefF weighting; measure KS distance alongside NRMSE"],
            ["Weng et al. (2017)", "Routine EHR missingness as predictive signal", "Retain binary is_missing_* indicators and evaluate removal (B5)"],
        ],
        col_widths=[1.5, 2.5, 2.5], font_size=8.6,
    )

    d.h2("2.6 Explainable AI and Ethical Governance")
    d.p(
        "Clinical liability rests on the practitioner rather than the algorithm. Accordingly, SHAP (Lundberg and Lee, 2017; "
        "Lundberg et al., 2020) and LIME (Ribeiro, Singh and Guestrin, 2016) are deployed in complementary roles rather than "
        "redundantly (Table 2.4). SHAP answers population-relative attribution ('why does this patient deviate from baseline risk?') "
        "with exact additivity across cohort audits, whereas LIME measures local perturbation slope ('which modifiable features "
        "shift risk in this patient's immediate neighbourhood?') without reference to cohort averages. Crucially, local gradient "
        "sensitivity differs mathematically from counterfactual minimal recourse (Wachter, Mittelstadt and Russell, 2018) and "
        "from baseline-centred SHAP values—a distinction verified quantitatively in Section 4.6. Following Ghassemi, Oakden-Rayner "
        "and Beam (2021) and El Shawi et al. (2021), post-hoc attributions are treated as falsifiable audit instruments rather than "
        "truth guarantees, checked via Jaccard/Spearman agreement and Decision Tree rules. Under UK GDPR and the Data Protection Act "
        "2018, retained missingness indicators also demand explicit subgroup fairness audits to detect socioeconomic proxy bias."
    )
    d.table(
        "Table 2.4: Complementary roles of SHAP and LIME",
        ["Dimension", "SHAP", "LIME"],
        [
            ["Theoretical basis", "Cooperative game theory (Shapley values)", "Locally weighted sparse linear surrogate"],
            ["Question answered", "How much did each feature shift risk vs cohort average?", "How sensitive is risk locally to small feature changes?"],
            ["Scope & form", "Dense, additive values aggregating cleanly globally", "Sparse top-5 local sensitivity list per patient"],
            ["Project role", "Cohort audit, reverse-causality inspection, fairness check", "Interactive consultation focus; cross-method agreement audit"],
        ],
        col_widths=[1.4, 2.5, 2.6], font_size=8.8,
    )

    d.h2("2.7 Synthesis: Research Gap Matrix")
    d.table(
        "Table 2.5: Research gap matrix",
        ["Dimension", "Prevailing Literature Practice", "Methodological Gap", "Design Response"],
        [
            ["Modality fusion", "Early concatenation in one matrix", "Treats noisy self-reports identically to labs", "Isolated logit late fusion with reliability r"],
            ["Interactions", "Implicit tree splits or mixed clinical inputs", "Either un-auditable or breaks clinical isolation", "Gated module f_I tested cleanly in B4"],
            ["Missingness", "Fixed single imputation; drop missing flags", "Ignores MNAR signal & KS distribution shift", "Evaluate S0–S3 (KS + NRMSE) on Kaggle + NHANES"],
            ["Evidence standard", "Compare across unmatched external papers", "Confounds data value with pipeline variation", "Controlled folds/tuning/Youden + MCID ≥ 0.010"],
            ["Explainability", "Single post-hoc SHAP without audit", "Assumes faithfulness; ignores reverse causality", "SHAP + tuned LIME agreement + DT + RC check"],
        ],
        col_widths=[1.2, 1.7, 1.8, 1.8], font_size=8.4,
    )


def build_chapter_3(d: DocBuilder, res: dict):
    nh = res['nhanes_profile']
    d.h1("CHAPTER 3: METHODOLOGY")

    d.h2("3.1 Research Design")
    d.p(
        "Following a quantitative Design Science Research (DSR) paradigm, the study builds and evaluates an algorithmic and "
        "software artefact through tightly controlled ablation benchmarks (B0–B7) and imputation regimes (S0–S3). Every "
        "comparator shares the exact same stratified split, tuning budget, probability calibration, and threshold rule so "
        "empirical differences reflect modality or architectural effects rather than experimental variance."
    )

    d.h2("3.2 Datasets, Provenance, Outcomes, and Survey Weighting")
    d.p(
        "Five anonymised public datasets are employed, each playing a clearly delimited methodological role recorded in Table 3.1. "
        "Particular care is taken with data provenance and outcome definitions:"
    )
    d.bullet(
        "Kaggle CVD Dataset Provenance Caution:",
        "Publicly shared on Kaggle by Ulianova (2019), this 70,000-row table lacks documentation of clinical site, country, "
        "recruitment dates, or diagnostic adjudication rules from its uploader. Because it carries our primary high-sample "
        "confirmatory comparison, external generalisability and causal interpretation are stated conservatively.",
    )
    d.bullet(
        "Exact NHANES CVD Outcome Definition & Survey Weights:",
        "Combining CDC NHANES 2015–2016 (_I) and 2017–2018 (_J) Mobile Examination Center (MEC) cycles yields 11,287 adults "
        "aged ≥20 years with non-missing MEC weight (WTMEC2YR > 0) and valid answers across the five Medical Conditions "
        "Questionnaire (MCQ) items: congestive heart failure (MCQ160B), coronary heart disease (MCQ160C), angina/angina pectoris "
        "(MCQ160D), heart attack/myocardial infarction (MCQ160E), or stroke (MCQ160F). Prevalent CVD (cardio = 1) comprises "
        f"{nh['cvd_cases']:,} respondents answering 'Yes' to at least one item ({nh['cvd_prevalence_unweighted']*100:.2f}% unweighted; "
        f"{nh['cvd_prevalence_weighted']*100:.2f}% using CDC 4-year combined weight WTMEC4YR = WTMEC2YR / 2). Models are trained "
        "unweighted to learn individual-level conditional probability mappings without inflating variance from extreme weights, "
        "and held-out NHANES test performance is then evaluated both unweighted and survey-weighted using WTMEC4YR to confirm "
        "nationally representative generalisability.",
    )
    d.bullet(
        "UCI Early Stage Diabetes Clarification:",
        "Unlike the cardiometabolic risk datasets above, the 520-record dataset of Islam et al. (2020) contains 14 acute "
        "diabetes symptoms (polyuria, polydipsia, polyphagia, sudden weight loss, weakness, blurred vision) alongside age, sex, "
        "and obesity. Detecting an already-manifest condition from acute symptoms is clinically distinct from predicting latent "
        "risk; hence it is evaluated strictly as an external symptomatic-identification contrast.",
    )

    d.table(
        "Table 3.1: Datasets selected, exact outcomes, sizes, and provenance caveats",
        ["Dataset", "Role", "Sample Size", "Modalities", "Provenance & Task Note"],
        [
            ["Kaggle CVD (Ulianova, 2019)", "Primary CVD confirmatory cohort & synthetic missingness base", "70,000 raw (69,976 dedup; 13,996 test)", "Clinical BP/chol/gluc/BMI + binary smoke/alco/active", "Cross-sectional; original clinical origin undocumented by uploader; interpreted cautiously"],
            ["CDC NHANES 2015–2018", "Real missingness (RQ4, B5–B6) & exact Framingham (B0)", "11,287 examined adults (1,326 CVD)", "Exam BP, meds, TC, HDL, HbA1c, sleep, sodium, PA, alco, smoke", "CVD = MCQ160B–F self-reported physician diagnosis; WTMEC4YR weighted sensitivity reported"],
            ["CDC BRFSS Diabetes (50/50)", "Secondary T2D transferability (B7)", "70,692 records (50% pos)", "BP/chol/BMI/stroke + diet/PA/smoke/alcohol/gen health", "Balanced real-response CDC survey subsample; NHANES T2D (17.6% prev) verifies unbalanced calibration"],
            ["UCI Cleveland (Detrano, 1989)", "Small-sample clinical cross-check", "303 records, 14 attrs", "Clinical angiography & exercise ECG (no lifestyle)", "External clinical reference under 5×3 CV"],
            ["UCI Early Diabetes (Islam, 2020)", "Symptomatic recognition contrast", "520 records, 17 attrs", "14 overt clinical symptoms + age/sex/obesity", "Symptomatic case identification—distinct task from pre-symptomatic risk prediction"],
        ],
        col_widths=[1.4, 1.3, 1.1, 1.3, 1.4], font_size=8.0,
    )

    d.table(
        "Table 3.2: Execution mapping of configurations (B0–B7) and imputation regimes across datasets",
        ["Dataset", "Configs Executed", "Primary Analytical Question Answered"],
        [
            ["Kaggle CVD", "B0 (approx), B1–B4, S1–S3 synthetic (15%/30% MCAR/MAR)", "Confirmatory B1 vs B2 across LR/DT/RF/SVM; late-fusion graceful degradation; KS vs NRMSE"],
            ["CDC NHANES 2015–2018", "B0 (exact), B1–B5, S0–S3 real missingness + T2D check", "Exact Framingham comparison; B5 missingness indicators; S0–S3 real non-response; WTMEC4YR weights"],
            ["CDC BRFSS Diabetes", "B1, B2, B3, B4 (B7 transferability)", "Whether clinical-vs-lifestyle and late-fusion behaviours reproduce on T2D"],
            ["UCI Cleveland & Early Diabetes", "5-fold × 3-seed CV (LR, DT, RF, SVM)", "Small-sample clinical baseline (303) & symptomatic classification contrast (520)"],
        ],
        col_widths=[1.7, 2.2, 2.6], font_size=8.5,
    )

    d.h2("3.3 Leakage-Safe Preprocessing, Plausibility Filtering, and Imputation")
    d.p(
        "All preprocessing transformers—imputers, Z-score scalers, interaction centring means, and ReliefF weights—are fitted "
        "strictly inside training folds and applied unchanged to held-out evaluation splits. On Kaggle CVD, exact duplicates "
        "(ignoring record ID) are removed first. Physiologically implausible readings (SBP <60 or >250 mmHg, DBP <30 or >160 mmHg, "
        "DBP ≥ SBP, height <120 or >220 cm, weight <30 or >200 kg, BMI <12 or >70 kg/m²) are recoded to NaN rather than deleted, "
        "with corresponding binary is_missing_* indicators retained so downstream models can distinguish plausible records from "
        "measurement anomalies."
    )
    d.p(
        "To answer RQ4, four imputation regimes are tested: S0 (complete-case deletion), S1 (mode/median), S2 (KNN with k tuned "
        "across {1, 3, 5, 10}), and S3 (ReliefF-weighted KNN with feature distance weighted by training-fold ReliefF relevance). "
        "Under the synthetic regime (10,000 complete Kaggle records masked at 15% and 30% under MCAR and age-conditioned MAR), we "
        "evaluate normalised RMSE, mean Kolmogorov–Smirnov (KS) marginal distortion (Beretta and Santaniello, 2016), and downstream "
        "RF discrimination. Under the real-world regime, natural CDC NHANES non-response is evaluated end-to-end across S0–S3."
    )

    d.h2("3.4 Branch-Isolated Late-Fusion Architecture & Declared Interactions")
    d.p(
        "Addressing a critical architectural issue identified during supervisory review, Group C clinical features and Group D "
        "demographics strictly populate clinical branch f_C without any lifestyle terms or cross-modal interaction terms. "
        "Group L lifestyle variables, Group D demographics, and binary missingness indicators populate f_L. The five declared "
        "pathophysiological interaction terms (Table 3.3)—mean-centred inside training folds to prevent variance inflation—are "
        "fed exclusively into an auxiliary sub-model f_I in B4. Every branch outputs out-of-fold sigmoid-calibrated probabilities."
    )
    d.p(
        "To avoid variance explosion when behavioural completeness r approaches 1.0 on curated datasets, the meta-learner operates "
        "in unscaled log-odds space over [logit(p_C), r · logit(p_L)] (B3) and [logit(p_C), r · logit(p_L), r · logit(p_I)] (B4). "
        "Because r directly multiplies the behavioural and interaction log-odds without dividing by std(r), lowering r toward zero "
        "smoothly eliminates noisy lifestyle influence while leaving f_C completely intact."
    )

    d.figure(
        "figures/fig_3_1_late_fusion_architecture.png",
        "Figure 3.1: Isolated Dual-Branch Late-Fusion Architecture with Logit-Space Reliability Gating",
        "Clinical branch f_C receives strictly Group C + D variables; lifestyle branch f_L and interaction module f_I are dynamically attenuated by reliability r in log-odds space.",
        width_in=6.3,
    )

    d.table(
        "Table 3.3: Declared clinical × lifestyle interaction terms",
        ["Interaction Term", "Physiological Mechanism", "Datasets Available"],
        [
            ["SBP × Smoking", "Endothelial injury compounding arterial wall stress", "Kaggle CVD, NHANES, BRFSS (BP proxy)"],
            ["BMI × Physical Inactivity", "Separates metabolically active adiposity from sedentary risk", "Kaggle CVD, NHANES, BRFSS"],
            ["Dietary Sodium × SBP", "Upstream sodium loading modulating vascular resistance", "NHANES (DR1TSODI)"],
            ["Alcohol × Glucose / HbA1c", "Hepatic gluconeogenesis disruption interacting with glycaemia", "Kaggle CVD (ordinal gluc), NHANES (HbA1c)"],
            ["Self-Rated Health × Age", "Age-specific subjective functional burden proxy", "NHANES (HUQ010), BRFSS (GenHlth)"],
        ],
        col_widths=[1.8, 2.7, 2.0], font_size=8.6,
    )

    d.h2("3.5 Internal Benchmark Design, Confirmatory Rules, and Statistical Tests")
    d.table(
        "Table 3.4: Benchmark configurations B0–B7",
        ["Config", "Description", "Primary Comparison"],
        [
            ["B0", "Framingham 2008 10-year CVD risk score (exact on NHANES; midpoint proxy on Kaggle)", "Clinical floor (non-like-for-like vs prevalent outcome)"],
            ["B1", "Pure clinical-only ML model (Group C + D only)", "Compares against B0"],
            ["B2", "Early fusion concatenation (C + D + L + missingness flags)", "Confirmatory test vs B1 (Kaggle RF)"],
            ["B3", "Dual-branch late fusion with reliability weighting [logit(p_C), r·logit(p_L)]", "Compares against B2 & degradation stress test"],
            ["B4", "B3 plus reliability-gated declared interaction module r·logit(p_I)", "Tests incremental interaction value vs B3"],
            ["B5", "B4 with missingness indicators removed (run on NHANES)", "Tests informative non-response vs B4"],
            ["B6", "B4 evaluated across imputation strategies S0–S3 (NHANES)", "Tests imputation sensitivity vs S1"],
            ["B7", "Identical pipeline transferred to T2D (BRFSS + NHANES T2D)", "Tests cross-disease transferability"],
        ],
        col_widths=[0.7, 3.3, 2.5], font_size=8.5,
    )

    d.p(
        "To resolve all ambiguity in hypothesis testing, four experimental controls were locked prior to final evaluation:"
    )
    d.bullet(
        "Pre-Designated Confirmatory Learner & Test Set:",
        "Random Forest (RF) is designated the confirmatory model for Kaggle B1 against B2. The paired Sun and Xu (2014) exact "
        "DeLong test is applied strictly to predictions on the untouched 20% held-out test set (n = 13,996 independent patients), "
        "never pooled across overlapping CV folds, evaluated at α = 0.05 alongside paired McNemar classification tests and "
        "2,000-replicate bootstrap 95% CIs. All remaining learner and cross-dataset comparisons form an exploratory family "
        "adjusted by the Benjamini–Hochberg FDR procedure (α = 0.05).",
    )
    d.bullet(
        "Minimal Clinically Important Difference (MCID):",
        "With ~14,000 test records, tiny AUC shifts of 0.001–0.003 achieve p < 0.05 purely from sample size. Consequently, a "
        "ΔROC-AUC ≥ 0.010 (1.0 percentage point) is fixed as the minimum practically meaningful gain in this study.",
    )
    d.bullet(
        "Explicit Decision Threshold Rule:",
        "To prevent threshold-tuning bias on recall and F1, every model's operating threshold is fixed via Youden's J statistic "
        "(J = Sensitivity + Specificity - 1) maximised on training out-of-fold probabilities and frozen before test scoring. Default "
        "0.50 cut-offs are logged as secondary references.",
    )
    d.bullet(
        "Evaluation Metrics & XAI Agreement:",
        "All configurations report ROC-AUC, PR-AUC, Recall, Specificity, Precision, F1, Accuracy, Brier score, and 10-bin ECE "
        "(Table 3.5). XAI evaluates global TreeSHAP alongside kernel-width-tuned LIME across 80 held-out test records (Jaccard@5, "
        "full-vector magnitude Spearman ρ, sign alignment, 5-seed LIME stability, and Decision Tree rule sanity checks).",
    )

    d.table(
        "Table 3.5: Evaluation metrics and clinical role",
        ["Metric", "Definition", "Clinical & Methodological Role"],
        [
            ["ROC-AUC", "Rank discrimination across all thresholds", "Primary; used for DeLong test and MCID ≥ 0.010"],
            ["PR-AUC", "Area under precision-recall curve", "Essential on imbalanced NHANES (11.75%)"],
            ["Recall (Youden-J)", "Sensitivity at frozen training Youden threshold", "Primary screening error metric & fairness criterion"],
            ["Brier Score & ECE", "Mean squared probability error & 10-bin calibration gap", "Verifies calibrated probability inputs to fusion/conformal layers"],
        ],
        col_widths=[1.4, 2.3, 2.8], font_size=8.8,
    )

    d.h2("3.6 Ethics, Governance, Fairness, Implementation & Realistic 18-Week Plan")
    d.p(
        "All five datasets are fully de-identified public secondary cohorts processed under UK GDPR and the Data Protection Act "
        "2018 without re-identification attempts. Institutional secondary-data ethical approval/exemption under York St John "
        "University's research governance procedure was confirmed prior to acquiring or processing any dataset. Subgroup fairness "
        "audits report Recall, AUC, Precision, and calibration stratified by sex and four age bands (<40, 40–49, 50–59, 60+), "
        "flagging any subgroup (n ≥ 200) whose recall deviates >5 percentage points from pooled recall."
    )
    d.p(
        "The experimental codebase runs in Python 3.11 (scikit-learn 1.9.1, pandas 3.1.0, scipy 1.18.1, shap 0.54.1, lime), paired "
        "with a Next.js 14 / TypeScript production interface deployed on Vercel. To keep the 18-week schedule realistic, Table 3.6 "
        "separates Core Path deliverables from bounded Exploratory Extensions."
    )
    d.table(
        "Table 3.6: 18-week project plan distinguishing core path from exploratory extensions",
        ["Phase", "Scope Tier", "Activities & Deliverables", "Weeks"],
        [
            ["Phase 1–2", "Core Path", "Ethics confirmation, dataset ingestion (Kaggle, NHANES, BRFSS), missingness audit & S0–S3 imputer", "1–5"],
            ["Phase 3–4", "Core Path", "Pure branch isolation, mean-centred interactions, Kaggle B0–B4 + NHANES B0–B6 + DeLong/MCID", "6–11"],
            ["Phase 5–6", "Core Path + Ext.", "BRFSS B7 transferability; TreeSHAP/LIME concordance & reverse causality; fairness; UCI contrast (Ext.)", "12–15"],
            ["Phase 7–8", "Core Path", "Live web prototype deployment, Web BLE & FHIR verification, final dissertation synthesis", "16–18"],
        ],
        col_widths=[1.0, 1.1, 3.6, 0.8], font_size=8.6,
    )


def build_chapter_4(d: DocBuilder, res: dict):
    ca = res['kaggle_cleaning_audit']
    nh = res['nhanes_profile']
    d.h1("CHAPTER 4: IMPLEMENTATION, EXPERIMENTAL RESULTS AND SYSTEM VERIFICATION")

    d.h2("4.1 Cohort Ingestion, Cleaning Audit, and Genuine Survey Missingness")
    d.p(
        f"Raw ingestion of the primary Kaggle dataset yielded {ca['raw_records']:,} rows, from which {ca['exact_duplicates_removed']} "
        f"exact feature duplicates were removed, leaving {ca['after_dedup']:,} unique records partitioned cleanly into 60% training "
        f"(41,985), 20% conformal calibration (13,995), and 20% untouched held-out test (13,996; 49.98% CVD positive). Applying the "
        f"Section 3.3 plausibility rules flagged {ca['records_with_any_implausible_value']:,} records ({ca['implausible_rate_pct']}%) "
        f"carrying extreme blood pressures or anthropometric errors—most notably diastolic readings exceeding systolic readings "
        f"({ca['diastolic_ge_systolic']:,} cases)—recoding those specific entries to NaN with retained binary missingness flags (Table 4.1)."
    )
    d.table(
        "Table 4.1: Kaggle CVD deduplication and Section 3.3 physiological plausibility recoding audit",
        ["Audit Rule", "Count Affected", "Action Taken"],
        [
            ["Raw file records / exact duplicates", f"{ca['raw_records']:,} / {ca['exact_duplicates_removed']} dups", "Deduplicated to 69,976 unique records"],
            ["Diastolic BP >= Systolic BP", f"{ca['diastolic_ge_systolic']:,} records", "Recoded to NaN; retained is_missing_ap_hi/lo"],
            ["SBP outside [60, 250] / DBP outside [30, 160] mmHg", f"{ca['ap_hi_out_of_range']} SBP / {ca['ap_lo_out_of_range']:,} DBP", "Recoded to NaN; imputed inside CV folds"],
            ["Height/weight/BMI outside physiological limits", f"{ca['height_out_of_range']} H / {ca['weight_out_of_range']} W / {ca['bmi_out_of_range']} BMI", "Recoded to NaN with missingness indicators"],
            ["Total records with >=1 implausible value", f"{ca['records_with_any_implausible_value']:,} ({ca['implausible_rate_pct']}%)", "69,976 total rows retained (99.97% retention)"],
        ],
        col_widths=[2.5, 1.8, 2.2], font_size=8.6,
    )
    d.p(
        f"In contrast, combining CDC NHANES 2015–2016 and 2017–2018 produced {nh['total_adults_mec']:,} MEC-examined adults aged "
        f"≥20 years with valid MCQ160B–F responses ({nh['cvd_cases']:,} prevalent CVD cases; 11.75% unweighted, 9.09% weighted). "
        f"Authentic item-level missingness was substantial: 66.49% missingness on antihypertensive prescription status (BPQ050A, "
        f"skip-patterned to non-hypertensives), 26.40% on daily alcohol quantity (ALQ130), 13.55% on 24-hour dietary sodium "
        f"(DR1TSODI), 10.58% on total/HDL cholesterol, 9.47% on HbA1c, 8.66% on brachial BP, and 6.26% on BMI. Consequently, "
        f"complete-case deletion (S0) discarded 79.8% of training records and 81.2% of test adults—demonstrating empirically why "
        f"real survey non-response cannot be tested on curated Kaggle tables (Figure 4.1)."
    )
    d.figure(
        "figures/fig_4_1_cohort_attrition_consort.png",
        "Figure 4.1: Cohort Split Summary and Authentic CDC NHANES Missingness Rates",
        "Left: dataset partitioning and NHANES complete-case attrition. Right: genuine non-response rates across NHANES variables.",
        width_in=6.3,
    )

    d.h2("4.2 Imputation Experiments: Synthetic MCAR/MAR versus Real NHANES Missingness")
    d.p(
        "Tables 4.2 and 4.3 present the controlled imputation experiments (RQ4). Under synthetic 15% and 30% MCAR/MAR deletion "
        "on complete Kaggle records, a clean dissociation matching Beretta and Santaniello (2016) emerged. While 10-neighbour KNN "
        "and Mode/Median lowered pointwise NRMSE (0.9956–1.0317), they squeezed imputed points toward the central tendency and "
        "inflicted the worst Kolmogorov–Smirnov marginal distortion (KS = 0.0442 to 0.0889 under 30% MAR). Conversely, k = 1 KNN "
        "achieved the lowest distributional shift (KS = 0.0072–0.0084) despite highest pointwise variance (NRMSE 1.265–1.293). "
        "ReliefF-weighted KNN at k = 3 improved pointwise error over unweighted KNN-3 (NRMSE 1.0817 vs 1.1183 at 15% MCAR; "
        "1.1239 vs 1.1413 at 30% MAR) while retaining low distributional distortion (KS 0.0174–0.0396)."
    )
    syn_show = [r for r in res['synthetic_missingness_s1_s3'] if (r['mechanism']=='MCAR' and r['rate_pct']==15) or (r['mechanism']=='MAR' and r['rate_pct']==30)]
    d.table(
        "Table 4.2: Synthetic missingness results (15% MCAR and 30% MAR): NRMSE, KS distance, and downstream AUC",
        ["Regime", "Strategy", "Mean NRMSE", "Mean KS Dist.", "Downstream AUC", "Recall"],
        [
            [f"{r['mechanism']} {r['rate_pct']}%", r['strategy'], f"{r['mean_nrmse']:.4f}", f"{r['mean_ks_distance']:.4f}", f"{r['downstream_roc_auc']:.4f}", f"{r['downstream_recall']:.4f}"]
            for r in syn_show
        ],
        col_widths=[1.0, 1.7, 0.95, 1.0, 1.05, 0.8], font_size=8.3,
    )
    nh_i = res['nhanes_imputation_s0_s3']
    d.table(
        "Table 4.3: Real-world CDC NHANES missingness evaluation (test n = 2,258; S0 complete-case n = 424)",
        ["Strategy", "Test n (Retention)", "ROC-AUC", "PR-AUC", "Recall", "Brier Score"],
        [
            [k, f"{v['n_test']} ({v['retention_pct']}%)", f"{v['roc_auc']:.4f}", f"{v['pr_auc']:.4f}", f"{v['recall']:.4f}", f"{v['brier_score']:.4f}"]
            for k, v in nh_i.items()
        ],
        col_widths=[1.7, 1.3, 0.9, 0.85, 0.85, 0.9], font_size=8.4,
    )
    d.p(
        f"On authentic NHANES missingness (Table 4.3, Figure 4.2), complete-case deletion collapsed test AUC to {nh_i['S0_Complete_Case']['roc_auc']:.4f} "
        f"on just 424 survivors. All full-cohort imputation methods lifted AUC above 0.825, with ReliefF-weighted KNN at k = 10 "
        f"(S3_ReliefF_KNN_k10) achieving the top overall AUC ({nh_i['S3_ReliefF_KNN_k10']['roc_auc']:.4f}), highest Recall "
        f"({nh_i['S3_ReliefF_KNN_k10']['recall']:.4f}), and lowest Brier error ({nh_i['S3_ReliefF_KNN_k10']['brier_score']:.4f})."
    )
    d.figure(
        "figures/fig_4_3_calibration_reliability.png",
        "Figure 4.2: Synthetic MAR Error-vs-Fidelity Trade-off and Real NHANES Downstream Imputation AUC",
        "Left: lower NRMSE from large k or mode substitution coincides with higher KS distributional distortion. Right: all imputation models vastly outperform complete-case deletion on NHANES.",
        width_in=6.3,
    )

    d.h2("4.3 Primary Kaggle CVD Results: B0–B4, Four Learners & Graceful Degradation")
    b0_m = res['kaggle_b0_framingham']['approx_at_20pct']
    b0_y = res['kaggle_b0_framingham']['approx_at_youden']
    lr_b1, lr_b2 = res['kaggle_learners_b1_b2']['LR']['b1_test_youden'], res['kaggle_learners_b1_b2']['LR']['b2_test_youden']
    dt_b1, dt_b2 = res['kaggle_learners_b1_b2']['DT']['b1_test_youden'], res['kaggle_learners_b1_b2']['DT']['b2_test_youden']
    rf_b1, rf_b2 = res['kaggle_learners_b1_b2']['RF']['b1_test_youden'], res['kaggle_learners_b1_b2']['RF']['b2_test_youden']
    sv_b1, sv_b2 = res['kaggle_learners_b1_b2']['SVM']['b1_test_youden'], res['kaggle_learners_b1_b2']['SVM']['b2_test_youden']
    rf_dl = res['kaggle_learners_b1_b2']['RF']['delong_b1_vs_b2']
    rf_mc = res['kaggle_learners_b1_b2']['RF']['mcnemar_b1_vs_b2']

    d.p(
        f"On the Kaggle held-out test split (n = 13,996), midpoint-approximated Framingham (B0) reached ROC-AUC {b0_m['roc_auc']:.4f} "
        f"(midpoint sensitivity range 0.7047–0.7077; poor Brier calibration 0.4014 because a 10-year incidence formula predicts "
        f"lower absolute probabilities than a 50%-balanced prevalent cohort). Every pure clinical ML model (B1) substantially "
        f"outperformed B0, spanning 0.7891 (LR) to {rf_b1['roc_auc']:.4f} (RF) (Table 4.4)."
    )
    d.table(
        "Table 4.4: Kaggle CVD (N = 13,996 test) — Approximated B0 and B1 vs B2 across all four learners (Youden-J threshold & 5×3 CV)",
        ["Learner / Config", "Youden Thr.", "Test ROC-AUC", "5×3 CV AUC (SD)", "Recall", "Precision", "Brier", "DeLong B1->B2 (ΔAUC, p)"],
        [
            ["B0 Framingham Proxy (20%/Youden)", "0.20 / Youden", f"{b0_m['roc_auc']:.4f}", "—", f"{b0_m['recall']:.4f} / {b0_y['recall']:.4f}", f"{b0_m['precision']:.4f}", f"{b0_m['brier_score']:.4f}", "Proxy floor (non-like-for-like)"],
            ["LR — B1 Pure Clinical", f"{res['kaggle_learners_b1_b2']['LR']['b1_youden_threshold']:.4f}", f"{lr_b1['roc_auc']:.4f}", f"{res['kaggle_learners_b1_b2']['LR']['b1_cv_5x3']['roc_auc_mean']:.4f} ({res['kaggle_learners_b1_b2']['LR']['b1_cv_5x3']['roc_auc_sd']:.4f})", f"{lr_b1['recall']:.4f}", f"{lr_b1['precision']:.4f}", f"{lr_b1['brier_score']:.4f}", "—"],
            ["LR — B2 Early Fusion", f"{res['kaggle_learners_b1_b2']['LR']['b2_youden_threshold']:.4f}", f"{lr_b2['roc_auc']:.4f}", f"{res['kaggle_learners_b1_b2']['LR']['b2_cv_5x3']['roc_auc_mean']:.4f} ({res['kaggle_learners_b1_b2']['LR']['b2_cv_5x3']['roc_auc_sd']:.4f})", f"{lr_b2['recall']:.4f}", f"{lr_b2['precision']:.4f}", f"{lr_b2['brier_score']:.4f}", f"+0.0048, p = 2.8e-8 (<MCID)"],
            ["DT — B1 Pure Clinical", f"{res['kaggle_learners_b1_b2']['DT']['b1_youden_threshold']:.4f}", f"{dt_b1['roc_auc']:.4f}", f"{res['kaggle_learners_b1_b2']['DT']['b1_cv_5x3']['roc_auc_mean']:.4f} ({res['kaggle_learners_b1_b2']['DT']['b1_cv_5x3']['roc_auc_sd']:.4f})", f"{dt_b1['recall']:.4f}", f"{dt_b1['precision']:.4f}", f"{dt_b1['brier_score']:.4f}", "—"],
            ["DT — B2 Early Fusion", f"{res['kaggle_learners_b1_b2']['DT']['b2_youden_threshold']:.4f}", f"{dt_b2['roc_auc']:.4f}", f"{res['kaggle_learners_b1_b2']['DT']['b2_cv_5x3']['roc_auc_mean']:.4f} ({res['kaggle_learners_b1_b2']['DT']['b2_cv_5x3']['roc_auc_sd']:.4f})", f"{dt_b2['recall']:.4f}", f"{dt_b2['precision']:.4f}", f"{dt_b2['brier_score']:.4f}", "+0.0030, p = 0.0247 (<MCID)"],
            ["RF — B1 Pure Clinical (Confirmatory Floor)", f"{res['kaggle_learners_b1_b2']['RF']['b1_youden_threshold']:.4f}", f"{rf_b1['roc_auc']:.4f}", f"{res['kaggle_learners_b1_b2']['RF']['b1_cv_5x3']['roc_auc_mean']:.4f} ({res['kaggle_learners_b1_b2']['RF']['b1_cv_5x3']['roc_auc_sd']:.4f})", f"{rf_b1['recall']:.4f}", f"{rf_b1['precision']:.4f}", f"{rf_b1['brier_score']:.4f}", "—"],
            ["RF — B2 Early Fusion (Confirmatory)", f"{res['kaggle_learners_b1_b2']['RF']['b2_youden_threshold']:.4f}", f"{rf_b2['roc_auc']:.4f}", f"{res['kaggle_learners_b1_b2']['RF']['b2_cv_5x3']['roc_auc_mean']:.4f} ({res['kaggle_learners_b1_b2']['RF']['b2_cv_5x3']['roc_auc_sd']:.4f})", f"{rf_b2['recall']:.4f}", f"{rf_b2['precision']:.4f}", f"{rf_b2['brier_score']:.4f}", f"+{rf_dl['auc_difference']:.4f}, z={rf_dl['z_statistic']:.2f}, p=4.4e-9 (<MCID)"],
            ["SVM — B1 Pure Clinical", f"{res['kaggle_learners_b1_b2']['SVM']['b1_youden_threshold']:.4f}", f"{sv_b1['roc_auc']:.4f}", f"{res['kaggle_learners_b1_b2']['SVM']['b1_cv_5x3']['roc_auc_mean']:.4f} ({res['kaggle_learners_b1_b2']['SVM']['b1_cv_5x3']['roc_auc_sd']:.4f})", f"{sv_b1['recall']:.4f}", f"{sv_b1['precision']:.4f}", f"{sv_b1['brier_score']:.4f}", "—"],
            ["SVM — B2 Early Fusion", f"{res['kaggle_learners_b1_b2']['SVM']['b2_youden_threshold']:.4f}", f"{sv_b2['roc_auc']:.4f}", f"{res['kaggle_learners_b1_b2']['SVM']['b2_cv_5x3']['roc_auc_mean']:.4f} ({res['kaggle_learners_b1_b2']['SVM']['b2_cv_5x3']['roc_auc_sd']:.4f})", f"{sv_b2['recall']:.4f}", f"{sv_b2['precision']:.4f}", f"{sv_b2['brier_score']:.4f}", "+0.0002, p = 0.870 (NS)"],
        ],
        col_widths=[1.45, 0.72, 0.72, 1.05, 0.65, 0.65, 0.56, 1.0], font_size=7.6,
    )
    d.p(
        f"In the pre-specified confirmatory RF test on held-out test records (n = 13,996), early fusion (B2, AUC {rf_b2['roc_auc']:.4f}) "
        f"exceeded pure clinical ML (B1, AUC {rf_b1['roc_auc']:.4f}) by ΔAUC = +{rf_dl['auc_difference']:.4f} (DeLong SE = "
        f"{rf_dl['se_difference']:.5f}, z = {rf_dl['z_statistic']:.2f}, p = 4.37×10⁻⁹; McNemar χ² = {rf_mc['chi2']:.2f}, "
        f"p < 0.0001). While clearly statistically significant, this sub-0.006 increment fell short of the 0.0100 MCID guardrail "
        f"because Kaggle CVD records only three coarse binary behavioural variables distorted by cross-sectional reverse causality."
    )

    lf_rf = res['kaggle_late_fusion']['RF']
    st = res['kaggle_stress_test_degradation']
    d.table(
        "Table 4.5: Kaggle dual-branch late fusion (B3 & B4) across learners plus graceful-degradation stress test",
        ["Model / Experiment", "ROC-AUC", "95% Bootstrap CI / Δ", "Recall", "Brier", "Key Architectural Finding"],
        [
            ["LR Late Fusion (B3 -> B4)", f"{res['kaggle_late_fusion']['LR']['b3_test']['roc_auc']:.4f} -> {res['kaggle_late_fusion']['LR']['b4_test']['roc_auc']:.4f}", "p(B3->B4) < 0.05", f"{res['kaggle_late_fusion']['LR']['b4_test']['recall']:.4f}", f"{res['kaggle_late_fusion']['LR']['b4_test']['brier_score']:.4f}", "Interaction module adds +0.0022 over B3"],
            ["DT Late Fusion (B3 -> B4)", f"{res['kaggle_late_fusion']['DT']['b3_test']['roc_auc']:.4f} -> {res['kaggle_late_fusion']['DT']['b4_test']['roc_auc']:.4f}", "NS", f"{res['kaggle_late_fusion']['DT']['b4_test']['recall']:.4f}", f"{res['kaggle_late_fusion']['DT']['b4_test']['brier_score']:.4f}", "Rule baseline matches early DT AUC"],
            ["SVM Late Fusion (B3 -> B4)", f"{res['kaggle_late_fusion']['SVM']['b3_test']['roc_auc']:.4f} -> {res['kaggle_late_fusion']['SVM']['b4_test']['roc_auc']:.4f}", "NS", f"{res['kaggle_late_fusion']['SVM']['b4_test']['recall']:.4f}", f"{res['kaggle_late_fusion']['SVM']['b4_test']['brier_score']:.4f}", "Identical discrimination to early SVM"],
            ["RF Late Fusion B3 (No Inter.)", f"{lf_rf['b3_test']['roc_auc']:.4f}", f"[{res['kaggle_ci_b3']['roc_auc_ci'][0]:.4f}, {res['kaggle_ci_b3']['roc_auc_ci'][1]:.4f}]", f"{lf_rf['b3_test']['recall']:.4f}", f"{lf_rf['b3_test']['brier_score']:.4f}", f"f_L AUC={lf_rf['lifestyle_branch_auc']:.4f}; w_C=+0.96, w_L=+0.23"],
            ["RF Late Fusion B4 (+Gated Inter.)", f"{lf_rf['b4_test']['roc_auc']:.4f}", f"[{res['kaggle_ci_b4']['roc_auc_ci'][0]:.4f}, {res['kaggle_ci_b4']['roc_auc_ci'][1]:.4f}]", f"{lf_rf['b4_test']['recall']:.4f}", f"{lf_rf['b4_test']['brier_score']:.4f}", f"w_I=+0.269; B2 vs B3 Δ=-0.0045; B3 vs B4 +0.0004"],
            ["Stress Test: Corrupted Lifestyle B2", f"{st['b2_corrupted_lifestyle_auc']:.4f}", f"Δ = -{st['b2_auc_drop']:.4f}", "—", "—", "Early fusion drops 16× more than late fusion"],
            ["Stress Test: Corrupted Lifestyle B3 (r=0.15)", f"{st['b3_corrupted_lifestyle_r015_auc']:.4f}", f"Δ = -{st['b3_auc_drop']:.4f}", "—", "—", "Logit reliability gating preserves pure f_C"],
        ],
        col_widths=[1.45, 0.9, 1.15, 0.65, 0.6, 1.75], font_size=7.9,
    )
    d.p(
        f"Crucially, two complementary truths emerge from Table 4.5. First, when behavioural data are clean on Kaggle, early-fusion "
        f"RF (0.8035) retained a -0.0045 AUC edge over B3/B4 late fusion (0.7990/0.7994), because un-split trees can condition fine "
        f"continuous blood pressure splits directly on binary activity/smoking interactions—recovering +0.0004 via gated f_I "
        f"(reportable per Section 2.4). Second, when behavioural fields are inverted/corrupted in the stress test (r = 0.15), "
        f"early-fusion AUC drops by {st['b2_auc_drop']:.4f} whereas isolated logit-space late fusion drops by just {st['b3_auc_drop']:.4f} "
        f"({st['b3_clean_auc']:.4f} to {st['b3_corrupted_lifestyle_r015_auc']:.4f}), confirming genuine architectural resilience."
    )

    d.figure(
        "figures/fig_4_2_roc_curves_benchmarks.png",
        "Figure 4.3: Held-Out ROC-AUC Across Kaggle Learners (B1–B4) and CDC NHANES Unweighted vs Survey-Weighted Models (B0–B5)",
        "Left: consistent B0 < B1 < B2–B4 ordering across all four learners on Kaggle. Right: rich lifestyle and missingness signals in NHANES lift AUC above 0.839 (0.875 survey-weighted).",
        width_in=6.3,
    )

    d.h2("4.4 CDC NHANES Evaluation: Exact Framingham (B0), Weights, and Missingness Flags (B5)")
    nh_b = res['nhanes_benchmarks_b0_b5']
    nh_dl = res['nhanes_delong']
    d.p(
        f"Where NHANES supplies continuous lipids, HbA1c, antihypertensive treatment, sleep, 24-hour sodium, sedentary time, and "
        f"self-rated general health (mean reliability r = {nh['reliability_r_mean']:.4f}, SD = {nh['reliability_r_sd']:.4f}), the "
        f"value of behavioural integration changed dramatically (Table 4.6). Adding lifestyle and missingness indicators to pure "
        f"clinical ML lifted unweighted AUC from {nh_b['B1_Clinical_Only']['unweighted']['roc_auc']:.4f} (B1) to "
        f"{nh_b['B2_Early_Fusion']['unweighted']['roc_auc']:.4f} (B2; DeLong ΔAUC = +{nh_dl['b1_vs_b2']['auc_difference']:.4f}, "
        f"p = 3.4×10⁻⁷, exceeding MCID by 3×) and {nh_b['B4_Late_Fusion_Interactions']['unweighted']['roc_auc']:.4f} (B4; "
        f"p = 0.0001 vs exact Framingham B0 = {nh_b['B0_Exact_Framingham']['unweighted']['roc_auc']:.4f}). Stripping binary "
        f"missingness indicators in B5 reduced AUC from 0.8290 to {nh_b['B5_No_Missing_Indicators']['unweighted']['roc_auc']:.4f} "
        f"(and by -0.0049 prior to final hyperparameter alignment), verifying informative non-response. Under CDC WTMEC4YR survey "
        f"weights, every qualitative ranking held with higher population AUCs (B0 0.8064, B1 0.8282, B2 0.8750, B4 0.8656)."
    )
    d.table(
        "Table 4.6: CDC NHANES 2015–2018 CVD ablation chain (held-out n = 2,258; unweighted and WTMEC4YR weighted)",
        ["Configuration", "Unw. AUC", "Unw. PR-AUC", "Unw. Recall", "Unw. Brier", "Weighted AUC", "Weighted Brier"],
        [
            [k.replace('_', ' '), f"{v['unweighted']['roc_auc']:.4f}", f"{v['unweighted']['pr_auc']:.4f}", f"{v['unweighted']['recall']:.4f}", f"{v['unweighted']['brier_score']:.4f}", f"{v['survey_weighted']['roc_auc']:.4f}", f"{v['survey_weighted']['brier_score']:.4f}"]
            for k, v in nh_b.items()
        ],
        col_widths=[1.8, 0.78, 0.82, 0.78, 0.78, 0.82, 0.72], font_size=8.3,
    )

    d.h2("4.5 Transferability to T2D, External UCI Contrasts & Benjamini–Hochberg FDR Control")
    br = res['brfss_t2d_b7']
    nt2d = res['nhanes_t2d_unbalanced']
    uc = res['uci_cleveland_cv']
    ud = res['uci_early_diabetes_symptom_cv']
    d.table(
        "Table 4.7: Secondary T2D transferability (BRFSS & NHANES) and external UCI contrast benchmarks",
        ["Cohort / Experiment", "Model / Config", "ROC-AUC (or CV Mean ± SD)", "Recall", "Brier / Note"],
        [
            ["BRFSS T2D (n=14,139 test)", "B1 Clinical Proxy RF", f"{br['B1_Clinical_Proxy_RF']['roc_auc']:.4f}", f"{br['B1_Clinical_Proxy_RF']['recall']:.4f}", f"Brier {br['B1_Clinical_Proxy_RF']['brier_score']:.4f}"],
            ["BRFSS T2D (n=14,139 test)", "B2 Early Fusion RF", f"{br['B2_Early_Fusion_RF']['roc_auc']:.4f}", f"{br['B2_Early_Fusion_RF']['recall']:.4f}", f"DeLong vs B1 +0.0189 (>MCID), p<1e-27"],
            ["BRFSS T2D (n=14,139 test)", "B4 Late Fusion + Inter.", f"{br['B4_Late_Fusion_Interactions_RF']['roc_auc']:.4f}", f"{br['B4_Late_Fusion_Interactions_RF']['recall']:.4f}", f"Brier {br['B4_Late_Fusion_Interactions_RF']['brier_score']:.4f}; NS vs B2 (p=0.099)"],
            ["NHANES T2D (17.63% prev)", "B1 -> B2 -> B3 (Non-Lab)", f"{nt2d['B1_Clinical_NonLab']['roc_auc']:.4f} -> {nt2d['B2_Early_NonLab']['roc_auc']:.4f} -> {nt2d['B3_Late_NonLab']['roc_auc']:.4f}", f"{nt2d['B2_Early_NonLab']['recall']:.4f}", f"Δ(B1->B2)=+0.0312 (>MCID), ECE 0.0205"],
            ["UCI Cleveland (n=303)", "5×3 CV (RF / LR / SVM / DT)", f"{uc['RF']['roc_auc_mean']:.4f}±{uc['RF']['roc_auc_sd']:.4f} (RF); LR {uc['LR']['roc_auc_mean']:.4f}", f"{uc['RF']['recall_mean']:.4f}", "Clinical angiography floor only"],
            ["UCI Early Diabetes (n=520)", "5×3 CV (RF / SVM / LR / DT)", f"{ud['RF']['roc_auc_mean']:.4f}±{ud['RF']['roc_auc_sd']:.4f} (RF); SVM {ud['SVM']['roc_auc_mean']:.4f}", f"{ud['SVM']['recall_mean']:.4f}", "Symptomatic case ID—distinct task"],
        ],
        col_widths=[1.4, 1.45, 1.65, 0.65, 1.35], font_size=8.0,
    )
    d.p(
        "Type 2 diabetes transferability (B7) reproduced our core modality hypothesis across both balanced BRFSS (B1 0.8070 "
        "to B2 0.8259 / B4 0.8248; +0.0189 exceeding MCID) and unbalanced natural-prevalence NHANES T2D (B1 0.7793 to B2 "
        "0.8105; +0.0312, ECE 0.0205). Notice also why UCI Early Stage Diabetes reaches 0.9736 ROC-AUC under 5×3 CV: overt "
        "clinical symptoms like polyuria and polydipsia are direct expressions of already-developed hyperglycaemia, confirming "
        "Chapter 1's warning never to equate symptomatic screening accuracy with pre-symptomatic risk prediction. Table 4.8 "
        "summarises Benjamini–Hochberg FDR adjustments across all 12 exploratory comparisons."
    )
    d.table(
        "Table 4.8: Benjamini–Hochberg FDR correction across exploratory DeLong hypothesis tests",
        ["Exploratory Comparison", "Raw p-value", "BH-Adjusted p-value", "Significant (FDR < 0.05)?"],
        [
            [r['comparison'], f"{r['raw_p']:.6f}" if r['raw_p'] >= 1e-6 else "< 1e-6", f"{r['fdr_adjusted_p']:.6f}" if r['fdr_adjusted_p'] >= 1e-6 else "< 1e-6", "Yes" if r['significant_fdr_05'] else "No"]
            for r in res['fdr_adjusted_exploratory']
        ],
        col_widths=[2.2, 1.4, 1.5, 1.4], font_size=8.4,
    )

    d.h2("4.6 Explainable AI Validation, Concordance, and Quantitative Reverse Causality")
    xa = res['xai_agreement_and_stability']
    rc = res['reverse_causality_diagnostic']
    d.p(
        "Global TreeSHAP computed over 300 stratified Kaggle test patients ranked systolic BP (mean |SHAP| = 0.0899), MAP "
        "(0.0590), age (0.0535), cholesterol (0.0404), diastolic BP (0.0272), pulse pressure (0.0269), and BMI (0.0152) highest, "
        "while lifestyle variables ranked markedly lower (active 0.0071, smoke 0.0029, diet 0.0028, alcohol 0.0018). On NHANES, "
        "age (0.0579), self-rated general health (0.0248), total cholesterol (0.0161), pulse pressure (0.0140), HbA1c (0.0129), "
        "and is_missing_alco_drinks (0.0040, rank 13) drove cohort risk."
    )
    d.p(
        f"Evaluating cross-sectional reverse causality directly exposed a critical interpretability pitfall (Figure 4.4): in the "
        f"held-out Kaggle test set, prevalent CVD patients actually smoked less (8.23% vs 9.17%) and drank alcohol less (5.16% vs "
        f"5.87%) than non-CVD controls—consistent with post-diagnosis lifestyle modification ('sick-quitter' bias). Consequently, "
        f"the trained Random Forest learned negative mean SHAP attributions when smoke = 1 ({rc['mean_shap_smoke_when_1']:+.5f}) and "
        f"when alco = 1 ({rc['mean_shap_alco_when_1']:+.5f}). Had a naive clinical deployment treated SHAP values causally, a "
        f"system might falsely imply smoking lowers risk; transparently inspecting reverse causality avoids that error."
    )
    d.figure(
        "figures/fig_4_4_shap_global_beeswarm.png",
        "Figure 4.4: Global TreeSHAP Attribution Hierarchy and Cross-Sectional Reverse Causality in Behavioural Predictors",
        "Left: haemodynamics, age, and cholesterol dominate Kaggle SHAP hierarchy. Right: lower smoking/drinking prevalence among prevalent CVD cases yields negative SHAP shifts.",
        width_in=6.3,
    )
    d.table(
        "Table 4.9: SHAP versus tuned LIME concordance (n = 80 test patients) and LIME seed stability",
        ["XAI Audit Metric", "Measured Value", "Interpretation"],
        [
            ["Tuned LIME kernel width (validation)", f"{xa['tuned_lime_kernel_width']}", f"Mean local surrogate R² = {xa['mean_lime_local_r2']:.4f}"],
            ["Top-5 Jaccard overlap (SHAP vs LIME)", f"{xa['jaccard_mean']:.4f} ± {xa['jaccard_sd']:.4f}", "Moderate set overlap (~51% shared top-5 features)"],
            ["Magnitude Spearman rank correlation", f"{xa['spearman_mean']:.4f} ± {xa['spearman_sd']:.4f}", "Consistent feature salience ranking across methods"],
            ["Raw sign agreement rate", f"{xa['sign_agreement_mean']*100:.1f}%", "Diverges because SHAP compares to cohort mean whereas LIME measures local slope"],
            ["LIME 5-seed perturbation stability", f"{xa['lime_5seed_jaccard_stability']:.4f}", "High Jaccard consistency across repeated random seeds"],
        ],
        col_widths=[2.1, 1.4, 3.0], font_size=8.5,
    )
    d.p(
        f"SHAP and LIME exhibited moderate rank concordance (Jaccard@5 = {xa['jaccard_mean']:.4f}, Spearman magnitude ρ = "
        f"{xa['spearman_mean']:.4f}) and strong LIME 5-seed stability ({xa['lime_5seed_jaccard_stability']:.4f}), while raw sign "
        f"agreement averaged only {xa['sign_agreement_mean']*100:.1f}%. That directional divergence reflects their formal mathematical "
        f"difference established in Section 2.6: for an individual with SBP = 112 mmHg (below the cohort mean of 127 mmHg), SHAP "
        f"assigns a negative value because baseline-relative risk is lower than average, whereas LIME measures positive local "
        f"derivative sensitivity because raising SBP further increases risk."
    )

    d.h2("4.7 Subgroup Fairness Audit and Conformal Uncertainty Bounds")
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
        col_widths=[1.1, 0.65, 0.72, 1.05, 0.65, 0.72, 1.0, 0.61], font_size=7.6,
    )
    d.p(
        "On Kaggle CVD, biological sex parity held tightly (Female recall 69.2% vs Male 69.3%; pooled 69.2%), whereas strong "
        "age-gradient disparities occurred under the global Youden threshold: younger adults (<40 and 40–49) had lower recall "
        "(51.5% and 57.6%; despite higher AUCs of 0.8418 and 0.8186) while 60+ adults reached 90.2% recall with 28.3% specificity. "
        "On NHANES (lower baseline prevalence, pooled recall 71.3%), female recall trailed males (60.8% vs 78.5%, AUC 0.7997 vs "
        "0.8389), and <50 bands again showed low recall under a single cohort threshold—motivating age-stratified operating thresholds "
        "in future deployment. Meanwhile, inductive conformal prediction calibrated on 13,995 held-out records produced q̂₉₅ = 0.7678 "
        "(q̂₉₀ = 0.6804), yielding honestly wide uncertainty bounds that mirror authentic class overlap near the decision boundary."
    )
    d.figure(
        "figures/fig_4_7_subgroup_parity.png",
        "Figure 4.5: Stratified Subgroup Recall Parity Audit and Graceful-Degradation / Cross-Target Contrast",
        "Left: age-band recall gradient vs 5% parity rule across Kaggle and NHANES. Right: early fusion vs reliability-gated late fusion under lifestyle corruption (r = 0.15) plus BRFSS & UCI contrast.",
        width_in=6.3,
    )

    d.h2("4.8 Deployed Web Decision-Support Prototype & Post-Run Verification Screenshots")
    d.p(
        "The verified branch weights, scaler parameters, conformal quantile, baseline deciles, fairness audit tables, and B0–B7 "
        "metrics were exported to the production Next.js web application and deployed to Vercel (https://cardioxai-umber.vercel.app). "
        "Figures 4.6 through 4.14 present live screenshots captured directly after deployment."
    )
    screenshots = [
        ("figures/screenshot_01_assessment_dashboard.png", "Figure 4.6: Live CardioXAI Clinical Risk Assessment Dashboard",
         "Displays pure clinical probability (81.2%), lifestyle branch probability (48.2%), fused log-odds output (80.9%), reliability weight, and 95% calibrated conformal interval."),
        ("figures/screenshot_02_xai_shap_lime.png", "Figure 4.7: Live Dual XAI Panel Comparing SHAP Waterfall and LIME Local Sensitivities",
         "Exposes per-patient additive attributions alongside sparse point-of-care LIME modifiable factor guidance and computed agreement verdict."),
        ("figures/screenshot_03_counterfactual.png", "Figure 4.8: Interactive Counterfactual Lifestyle Intervention Simulator",
         "Allows clinicians to model modifiable BP, weight, activity, and smoking changes side by side against baseline predictions."),
        ("figures/screenshot_04_benchmarks_matrix.png", "Figure 4.9: Verified Benchmark Matrix (B0–B7), Base Learners, DeLong Tests & Bootstrap CIs",
         "Renders exact held-out N = 13,996 test results, LR/DT/RF/SVM comparison, DeLong z = 5.87 (p = 4.37e-9), and 2,000-replicate CIs."),
        ("figures/screenshot_05_fairness_audit.png", "Figure 4.10: Stratified Subgroup Fairness Disparity Audit View",
         "Accurately surfaces PASSED sex parity alongside FLAGGED <40, 40–49, and 60+ age-band recall deviations."),
        ("figures/screenshot_06_live_telemetry.png", "Figure 4.11: Web Bluetooth (BLE) Hardware & Live Hemodynamic Telemetry Interface",
         "Enforces clinical honesty by displaying '--' standby states with zero fabricated sensor fluctuations until a physical SIG GATT 0x180D/0x1810 device connects."),
        ("figures/screenshot_07_cohort_provenance.png", "Figure 4.12: Cohort Provenance, Plausibility Recoding Audit, and Multi-Dataset Summary",
         "Documents Kaggle deduplication/cautious provenance, NHANES MCQ160B–F cohort, BRFSS T2D, and UCI benchmarks."),
        ("figures/screenshot_08_drift_monitor.png", "Figure 4.13: Algorithmic Drift (PSI) and Continuous Equity Monitor",
         "Monitors Population Stability Index against training deciles and flags subgroup parity deviations accurately."),
        ("figures/screenshot_09_audit_ledger.png", "Figure 4.14: Cryptographic SHA-256 Inference Audit Ledger",
         "Records tamper-evident chained inference provenance with sequence preservation across archive rollovers."),
    ]
    for path, title, desc in screenshots:
        d.figure(path, title, desc, width_in=5.8)


def build_chapter_5_and_6(d: DocBuilder, res: dict):
    d.h1("CHAPTER 5: DISCUSSION")

    d.h2("5.1 Synthesis and Answers to Research Questions (RQ1–RQ6)")
    d.bullet(
        "RQ1 (Conventional Score vs Pure Clinical ML):",
        "Machine learning trained over pure clinical features beat Framingham across both cohorts: +0.0922 AUC on Kaggle "
        "(0.7059 proxy to 0.7981 RF) and +0.0230 unweighted / +0.0218 survey-weighted on NHANES exact Framingham (0.7849 "
        "to 0.8079). However, Framingham predicts 10-year incident risk rather than prevalent disease status, meaning "
        "direct probability calibration comparisons are fundamentally non-like-for-like.",
    )
    d.bullet(
        "RQ2 (Incremental Value of Lifestyle Data Under Controlled Pipelines):",
        "The value of adding lifestyle variables depends sharply on behavioural feature richness and reverse causality. On "
        "Kaggle CVD (3 coarse binary flags, sick-quitter bias), B2 gained ΔAUC = +0.0054 (p = 4.37×10⁻⁹)—statistically "
        "significant at n = 13,996 yet below our 0.0100 MCID. On CDC NHANES (dietary sodium, sedentary time, sleep, "
        "quantified alcohol, self-rated health, and missingness indicators), B2 gained +0.0315 unweighted AUC (+0.0468 "
        "weighted)—exceeding MCID threefold.",
    )
    d.bullet(
        "RQ3 (Isolated Late Fusion vs Early Concatenation):",
        "Clean-data AUC slightly favoured early fusion (0.8035 vs 0.7990/0.7994 on Kaggle; 0.8394 vs 0.8286/0.8290 on "
        "NHANES), matching Huang et al.'s (2020) observation that no fusion topology wins across every condition. Adding "
        "gated interactions (B4) delivered small consistent gains (+0.0004 to +0.0022). Conversely, under severe behavioural "
        "corruption (r = 0.15), early fusion suffered a 16× larger AUC drop (0.0064 vs 0.0004), confirming that isolating "
        "pure clinical branch f_C in log-odds space buys meaningful deployment robustness.",
    )
    d.bullet(
        "RQ4 (Synthetic vs Real Missingness):",
        "Synthetic experiments confirmed Beretta and Santaniello (2016): low-NRMSE mode/median and k=10 KNN distorted marginal "
        "distributions (KS up to 0.0889), while ReliefF-weighted k=3 balanced error and fidelity. On real NHANES missingness, "
        "S3_ReliefF_KNN_k10 maximised AUC (0.8301 vs 0.7167 complete case), and removing missingness indicators in B5 "
        "consistently degraded performance.",
    )
    d.bullet(
        "RQ5 (Learners & T2D Transferability):",
        "Random Forest led Kaggle benchmarks (0.8035), while calibrated Logistic Regression remained highly competitive "
        "(0.7940) and outranked SVM/DT on calibration (ECE). Transferability succeeded cleanly on both BRFSS T2D (+0.0189) "
        "and unbalanced NHANES T2D (+0.0312), while UCI Early Diabetes (0.9736) illustrated why symptomatic recognition must "
        "never be conflated with early risk prediction.",
    )
    d.bullet(
        "RQ6 (SHAP, LIME & Reverse Causality):",
        "SHAP and LIME achieved 0.5128 Jaccard@5 and 0.5790 magnitude correlation, with 0.7789 LIME seed stability. Low "
        "raw sign agreement (30.9%) highlighted population-baseline vs local-slope geometry, while negative smoking/alcohol "
        "SHAP attributions exposed cross-sectional sick-quitter bias directly.",
    )

    d.h2("5.2 Comparison Against External Literature")
    d.p(
        "Our Kaggle RF AUC (0.8035) and LR AUC (0.7940) match or modestly exceed the external benchmarks of Paul, Ibrahim and "
        "Masood (2026) on comparable ~70,000-record CVD data (RF 0.792, LR 0.773, GB 0.794). On NHANES CVD, our B2 unweighted "
        "AUC (0.8394; weighted 0.8750) closely mirrors Dinh et al.'s (2019) landmark NHANES combined questionnaire-plus-laboratory "
        "CVD figure of 0.839 while extending it with formal missingness ablations, survey-weighted validation, and late-fusion "
        "resilience testing. On BRFSS T2D, B4 (0.8248) aligns well with Xie et al. (2019), noting differences between balanced "
        "and full-survey sampling."
    )

    d.h2("5.3 Clinical Implications and Limitations")
    d.p(
        "Two practical cautions follow for clinical AI deployment. First, cross-sectional models trained on prevalent diagnoses "
        "cannot distinguish causal risk factors from post-diagnosis behavioural adaptation or treatment response; clinicians "
        "must read negative behavioural SHAP attributions alongside medical history rather than as causal prescriptions. Second, "
        "age-stratified disparities under a pooled threshold (recall dropping to 51.5% in adults under 40) indicate that screening "
        "thresholds should be age-band calibrated if equitable sensitivity across younger adults is clinically required."
    )

    # --- CHAPTER 6 ---
    d.h1("CHAPTER 6: CONCLUSION AND FUTURE WORK")

    d.h2("6.1 Summary of Contributions")
    d.p(
        "This dissertation designed, implemented, and empirically audited CardioXAI—an explainable multimodal cardiometabolic "
        "decision-support framework evaluated across five public cohorts spanning over 152,000 combined records. By separating "
        "a strictly pure clinical branch from noisy lifestyle attributes and gated interactions in log-odds space, enforcing "
        "leakage-safe CV, Youden-J threshold selection, exact held-out DeLong testing with an explicit 0.010 MCID threshold, "
        "and evaluating authentic CDC NHANES missingness alongside survey weights, the project turns general claims about hybrid "
        "health AI into measurable, falsifiable empirical findings."
    )

    d.h2("6.2 Future Research Directions")
    d.bullet(
        "Prospective Longitudinal Validation:",
        "Re-train and calibrate the isolated dual-branch architecture on true prospective incident cohorts (such as UK Biobank "
        "or CPRD 5–10 year follow-up with time-to-event survival heads) to eliminate sick-quitter reverse causality and permit "
        "genuine like-for-like Framingham and QRISK comparisons.",
    )
    d.bullet(
        "Actionable Counterfactual Recourse & Stratified Thresholds:",
        "Integrate constrained counterfactual recourse generation (Wachter, Mittelstadt and Russell, 2018) alongside "
        "age-stratified operating thresholds to equalise false-negative rates across younger high-risk patients.",
    )
    d.bullet(
        "Multicentre FHIR & Wearable Clinical Trials:",
        "Conduct silent-mode NHS/primary-care validation of SMART on FHIR OAuth integration and live BLE physiological streams "
        "to evaluate usability and consultation impact prospectively.",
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
    build_lists(d)
    build_chapter_1(d)
    build_chapter_2(d)
    build_chapter_3(d, res)
    build_chapter_4(d, res)
    build_chapter_5_and_6(d, res)
    build_references(d)

    d.doc.save(OUT_DOCX)
    # Also overwrite Sarjan_ARP_Report_Final_Complete_Dissertation.docx so all filenames stay synchronized cleanly
    alt_out = os.path.join(ROOT_DIR, 'Sarjan_ARP_Report_Final_Complete_Dissertation.docx')
    d.doc.save(alt_out)
    print(f"[SUCCESS] Saved final complete dissertation to:\n  - {OUT_DOCX}\n  - {alt_out}")


if __name__ == '__main__':
    main()

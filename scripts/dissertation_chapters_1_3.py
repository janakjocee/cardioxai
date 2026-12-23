#!/usr/bin/env python3
"""
Front Matter and Chapters 1–4 aligned strictly to the LDS7007M L02 Assessment Brief:
  - Title Page (with Module Code, Component, Deadline, and Exact Word Count)
  - Declaration, Acknowledgements, Acronyms, Standalone 1-Paragraph Citation-Free Abstract (<=300w)
  - Contents Page, List of Tables, List of Figures (separate dot-leader lists)
  - Chapter 1: Introduction & Contextual Framework
  - Chapter 2: Literature Review
  - Chapter 3: Project Specification & Requirements
  - Chapter 4: Methodology and Ethical Framework (incl. Professional, Legal & Ethical Issues)
"""

from docx.shared import Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH
from dissertation_builder_core import DocBuilder, NAVY, BODY_TEXT, MUTED, FONT_BODY


def build_front_matter(d: DocBuilder, res: dict, prev_indices=None, word_counts=None):
    if word_counts and len(word_counts) == 3:
        wc_body_incl, wc_body_excl, wc_total = word_counts
    elif word_counts and len(word_counts) == 2:
        wc_body_incl, wc_body_excl = word_counts
        wc_total = 0
    else:
        wc_body_incl = wc_body_excl = wc_total = 0

    # =========================================================================
    # TITLE PAGE (Page I — Header/Footer suppressed)
    # =========================================================================
    sp0 = d.doc.add_paragraph()
    sp0.paragraph_format.space_before = Pt(24)

    uni = d.doc.add_paragraph()
    uni.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r_est = uni.add_run("EST. 1841\n")
    r_est.font.name = FONT_BODY
    r_est.font.size = Pt(11.5)
    r_est.font.bold = True
    r_est.font.color.rgb = MUTED
    r_uni = uni.add_run("YORK ST JOHN UNIVERSITY\n")
    r_uni.font.name = FONT_BODY
    r_uni.font.size = Pt(18)
    r_uni.font.bold = True
    r_uni.font.color.rgb = NAVY
    r_mod = uni.add_run("LDS7007M L02: Applied Research Project  |  Component 2: Lab Report (70%)")
    r_mod.font.name = FONT_BODY
    r_mod.font.size = Pt(11.5)
    r_mod.font.bold = True
    r_mod.font.color.rgb = MUTED

    tp = d.doc.add_paragraph()
    tp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    tp.paragraph_format.space_before = Pt(30)
    tp.paragraph_format.space_after = Pt(28)
    tp.paragraph_format.line_spacing = 1.35
    r_t = tp.add_run(
        "Early-Stage Cardiovascular Disease Prediction Using a Late-Fusion "
        "Integration of Clinical and Lifestyle Data with Explainable Machine Learning"
    )
    r_t.font.name = FONT_BODY
    r_t.font.size = Pt(19.5)
    r_t.font.bold = True
    r_t.font.color.rgb = NAVY

    sub = d.doc.add_paragraph()
    sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    sub.paragraph_format.space_before = Pt(20)
    sub.paragraph_format.line_spacing = 1.4
    r_a = sub.add_run("Sarjan Bahadur Thapa\n")
    r_a.font.name = FONT_BODY
    r_a.font.size = Pt(14)
    r_a.font.bold = True
    r_a.font.color.rgb = BODY_TEXT
    r_id = sub.add_run("Student ID: 260043443\n\n")
    r_id.font.name = FONT_BODY
    r_id.font.size = Pt(12)
    r_id.font.color.rgb = MUTED
    wc_line = (
        f"Assessed Body Word Count (Introduction to Recommendations, before References):\n"
        f"{wc_body_excl:,} words (prose excluding tables)  |  {wc_body_incl:,} words (including tables)  [Limit: 10,000 words]\n"
        f"Whole Document Word Count (including Front Matter, References & Appendices): {wc_total:,} words\n\n"
        if wc_body_incl else ""
    )
    r_deg = sub.add_run(
        "Submitted in accordance with the requirements for the degree of\n"
        "Master of Science in Data Science (Level 7)\n"
        "York St John University  |  Department of Data Science\n"
        "Module Leaders: Amjad Alam & Lakmali Karunarathne\n\n"
        f"{wc_line}"
        "Submission Deadline: 5th of January 2027"
    )
    r_deg.font.name = FONT_BODY
    r_deg.font.size = Pt(11.5)
    r_deg.font.color.rgb = BODY_TEXT

    # =========================================================================
    # DECLARATION (Page II)
    # =========================================================================
    d.h1("Declaration", break_before=True, in_toc=True)
    d.p(
        "The candidate confirms that the work submitted is his own and that appropriate credit "
        "has been given where reference has been made to the work of others."
    )
    d.p(
        "This copy has been supplied on the understanding that it is copyright material. Any reuse "
        "must comply with the Copyright, Designs and Patents Act 1988 and any licence under which "
        "this copy is released."
    )
    d.p("© 2027 York St John University and Sarjan Bahadur Thapa", space_after=8)
    d.p(
        "The right of Sarjan Bahadur Thapa to be identified as Author of this work has been asserted "
        "by him in accordance with the Copyright, Designs and Patents Act 1988."
    )
    d.table(
        "Academic Integrity Confirmation",
        ["Declaration Statement", "Status"],
        [
            ["I have read and understood the Academic Misconduct statement.", "Confirmed ☒"],
            ["I have read and understood the Generative Artificial Intelligence use statement.", "Confirmed ☒"],
            ["I am satisfied that I have met the Learning Outcomes of this assignment.", "Met ☒"],
        ],
        col_widths=[4.85, 1.42],
        font_size=10.0,
        in_list=False,
    )

    # =========================================================================
    # ACKNOWLEDGEMENTS (Page III)
    # =========================================================================
    d.h1("Acknowledgements", break_before=True, in_toc=True)
    d.p(
        "I am grateful to the Department of Data Science at York St John University for providing "
        "academic teaching resources and methodological grounding throughout this research project. "
        "My family and friends also deserve sincere thanks for their patience and encouragement "
        "during extended periods of implementation, analysis, and revision. Finally, this study "
        "relied upon the public-health surveys maintained by the Centers for Disease Control and "
        "Prevention alongside the open-source Python and web software libraries used across experiments."
    )

    # =========================================================================
    # ACRONYMS (Page IV)
    # =========================================================================
    d.h1("Acronyms", break_before=True, in_toc=True)
    abbrevs = [
        ["ACC/AHA", "American College of Cardiology / American Heart Association"],
        ["AI / XAI", "Artificial Intelligence / Explainable Artificial Intelligence"],
        ["BH FDR", "Benjamini–Hochberg False Discovery Rate"],
        ["BLE / GATT", "Bluetooth Low Energy / Generic Attribute Profile"],
        ["BMI", "Body Mass Index (kg/m²)"],
        ["BRFSS", "Behavioral Risk Factor Surveillance System"],
        ["CVD / T2D", "Cardiovascular Disease / Type 2 Diabetes"],
        ["DBP / SBP", "Diastolic Blood Pressure / Systolic Blood Pressure (mmHg)"],
        ["DSR", "Design Science Research"],
        ["DT / LR / RF / SVM", "Decision Tree / Logistic Regression / Random Forest / Support Vector Machine"],
        ["DTAC", "NHS Digital Technology Assessment Criteria"],
        ["ECE", "Expected Calibration Error"],
        ["EHR / FHIR", "Electronic Health Record / Fast Healthcare Interoperability Resources (R4)"],
        ["GDPR", "General Data Protection Regulation (UK GDPR)"],
        ["HbA1c / HDL", "Glycated Haemoglobin (%) / High-Density Lipoprotein Cholesterol"],
        ["KNN / KS", "K-Nearest Neighbours / Kolmogorov–Smirnov distance"],
        ["LIME", "Local Interpretable Model-agnostic Explanations"],
        ["LOINC / SNOMED", "Logical Observation Identifiers Names and Codes / Clinical Terms"],
        ["MAP / PP / RPP", "Mean Arterial Pressure / Pulse Pressure / Rate Pressure Product"],
        ["MCAR / MAR / MNAR", "Missing Completely At Random / Missing At Random / Missing Not At Random"],
        ["MCID", "Minimal Clinically Important Difference (ΔROC-AUC ≥ 0.0100)"],
        ["MCQ / WTMEC4YR", "NHANES Medical Conditions Questionnaire / 4-Year Exam Weight"],
        ["NCD / NHS", "Non-Communicable Disease / National Health Service"],
        ["NHANES", "National Health and Nutrition Examination Survey"],
        ["NRMSE", "Normalised Root Mean Squared Error"],
        ["OOF / PSI", "Out-of-Fold / Population Stability Index"],
        ["PR-AUC / ROC-AUC", "Precision–Recall / Receiver Operating Characteristic Area Under the Curve"],
        ["SHAP", "SHapley Additive exPlanations"],
        ["UCI / WHO", "University of California, Irvine / World Health Organization"],
    ]
    d.table(
        "Standard Acronyms and Abbreviations",
        ["Acronym", "Full Form"],
        abbrevs,
        col_widths=[1.80, 4.47],
        font_size=9.0,
        in_list=False,
    )

    # =========================================================================
    # ABSTRACT (Page V — ONE paragraph, <= 300 words, ZERO citations, plain prose)
    # =========================================================================
    d.h1("Abstract", break_before=True, in_toc=True)
    d.p(
        "Cardiovascular disease and type 2 diabetes often progress silently for years before clinical "
        "presentation, yet pooling noisy questionnaire answers directly alongside clinical assays can "
        "distort predictions. This project designs and evaluates CardioXAI, a branch-isolated explainable "
        "machine learning system separating physiological measurements from self-reported lifestyle factors "
        "in unscaled log-odds space via a per-record reliability weight across five public cohorts. Four "
        "supervised classifiers are compared under matched cross-validation folds, DeLong hypothesis tests, "
        "false-discovery controls, and a pre-specified minimal clinically important improvement rule. On the "
        "Kaggle cardiovascular cohort, crude binary lifestyle flags yielded a statistically detectable but "
        "clinically trivial discrimination gain, consistent with lower reported smoking and drinking among "
        "diagnosed individuals. On richer CDC survey data, continuous behavioural items produced meaningful "
        "gains over clinical baselines, though standard early concatenation outperformed late fusion on clean "
        "data and isolated gating only cushioned synthetic corruption when an external low-reliability weight "
        "was supplied. Retaining incomplete records through imputation prevented severe sample-loss bias "
        "compared with complete-case deletion, although individual imputers differed little and showed high "
        "reconstruction error. Explainability and equity audits revealed below-chance directional agreement "
        "between SHAP and LIME, wide uninformative binary conformal bounds, and severe false-negative "
        "misses among younger adults under a single operating threshold. A deployed web interface showcases "
        "these models strictly as an exploratory, non-causal research prototype pending prospective "
        "longitudinal validation."
    )

    # =========================================================================
    # CONTENTS PAGE, LIST OF TABLES, LIST OF FIGURES
    # =========================================================================
    toc_list, fig_list, tab_list = prev_indices or ([], [], [])

    d.h1("Table of Contents", break_before=True, in_toc=False)
    for lvl, title, bm_name, pg in toc_list:
        d.add_dot_leader_index_line(title, bm_name, pg, level=lvl)

    d.h1("List of Tables", break_before=True, in_toc=False)
    for title, bm_name, pg in tab_list:
        d.add_dot_leader_index_line(title, bm_name, pg, level=2)

    d.h1("List of Figures", break_before=True, in_toc=False)
    for title, bm_name, pg in fig_list:
        d.add_dot_leader_index_line(title, bm_name, pg, level=2)


def build_chapter_1(d: DocBuilder):
    d.start_main_body_section()
    d.h1("CHAPTER 1: INTRODUCTION AND CONTEXTUAL FRAMEWORK", break_before=False)

    d.h2("1.1 Background and Motivation")
    d.p(
        "Most chronic cardiometabolic damage unfolds quietly long before a patient reaches an A&E "
        "trolley. Identifying elevated risk during that silent window gives clinicians room for "
        "dietary, blood-pressure, and lipid management instead of late crisis intervention. The global "
        "toll remains heavy. According to the World Health Organization (2025), non-communicable "
        "diseases (NCDs) caused at least 43 million deaths in 2021—around 75% of all non-pandemic "
        "mortality—including 18 million premature deaths before age 70. Cardiovascular disease (CVD) "
        "alone claimed 19 million or more lives, diabetes accounted for over 2 million, and raised "
        "blood pressure contributed to a quarter of all NCD fatalities. Because blood pressure "
        "responds directly to sodium intake, exercise, alcohol, and tobacco, much of that burden "
        "remains preventable."
    )
    d.p(
        "In the United Kingdom, delayed detection weighs heavily on NHS budgets and households alike. "
        "Shih et al. (2025) put the country's 2021/22 CVD cost at £29.02 billion, split between "
        "£16.62 billion in direct care (£6.73 billion inpatient admissions) and £12.40 billion in "
        "informal care plus lost work time. Diabetes shows a comparable drain: Hex et al. (2024) "
        "estimate roughly £14 billion in annual UK costs, with over £10 billion spent directly by "
        "the NHS and nearly £6 billion tied to preventable complications. Diabetes UK (2025) further "
        "estimates that 1.3 million adults live with undiagnosed type 2 diabetes (T2D) alongside 6.9 "
        "million at elevated glycaemic risk, with around 60% of the £10.7 billion NHS diabetes "
        "expenditure driven by avoidable vascular complications—contributing to roughly 1,010 strokes, "
        "700 heart attacks, and 3,340 heart failure episodes each week (Table 1.1)."
    )

    d.table(
        "Table 1.1: Quantified global and United Kingdom epidemiological and economic burden",
        ["Dimension", "Quantified Scale", "Source"],
        [
            ["Global NCD & CVD mortality", "≥43M NCD deaths (2021); ≥19M CVD; 18M premature (<70 yrs)", "WHO (2025)"],
            ["Raised blood pressure share", "25% of all global NCD mortality", "WHO (2025)"],
            ["UK CVD economic burden", "£29.02 bn total (2021/22); £16.62 bn direct care", "Shih et al. (2025)"],
            ["UK diabetes economic burden", "≈£14 bn total; >£10 bn NHS spend; ≈£6 bn complications", "Hex et al. (2024)"],
            ["Undiagnosed T2D & vascular sequelae", "1.3M undiagnosed; 6.9M high risk; ≈60% of £10.7 bn on complications", "Diabetes UK (2025)"],
        ],
        col_widths=[1.85, 3.12, 1.30],
        font_size=8.8,
    )

    d.h2("1.2 Problem Statement, Scope, and Novelties")
    d.p(
        "Four practical weaknesses hold back current cardiovascular risk tools. Routine care still "
        "reacts mostly after overt symptoms appear, even though established scoring rules leave "
        "clear discrimination headroom. On 378,256 UK primary-care records, the ACC/AHA equation "
        "reached ROC-AUC 0.728 (Weng et al., 2017); on 423,604 UK Biobank adults, Framingham "
        "stopped at 0.724 (Alaa et al., 2019). Most hybrid machine learning papers also merge noisy "
        "questionnaire items directly alongside laboratory assays without isolating errors or "
        "comparing learners on identical splits. Worse still, raw post-hoc feature charts can hide "
        "cross-sectional reverse causality when doctors treat explanations as medical proof "
        "(Ghassemi, Oakden-Rayner and Beam, 2021)."
    )
    d.p(
        "Table 1.2 sets clear boundaries for the project. CVD is the main modelling target across "
        "two complementary sources: Kaggle CVD (n = 69,976 deduplicated records) and CDC NHANES "
        "2015–2018 (n = 11,287 adults). Type 2 diabetes on CDC BRFSS (n = 70,692) and NHANES tests "
        "whether the same pipeline transfers to another metabolic condition. Oncology is left out "
        "because solid-tumour screening depends on radiology and pathology rather than routine labs. "
        "Two smaller datasets—UCI Cleveland (n = 303) and UCI Early Diabetes (n = 520; Islam et al., "
        "2020)—serve solely as bounded external benchmarks."
    )
    d.table(
        "Table 1.2: Study scope — in-scope modelling targets versus explicit exclusions",
        ["Aspect", "In Scope", "Out of Scope"],
        [
            ["Conditions", "CVD (primary); T2D (transferability test)", "Cancer, differential multi-class diagnosis"],
            ["Task", "Cross-sectional binary risk & conformal intervals", "Prospective longitudinal survival forecasting"],
            ["Modalities", "Tabular clinical labs + behavioural questionnaires", "Medical imaging, free text, full genome sequencing"],
            ["Prototype", "Assistive web decision-support demonstration", "Autonomous clinical diagnosis / medical device"],
        ],
        col_widths=[1.25, 2.55, 2.47],
        font_size=8.8,
    )
    d.p(
        "Prior studies such as Dinh et al. (2019) and Xie et al. (2019) combined clinical and survey "
        "variables effectively, so the contribution here is not fusion alone. Instead, this thesis "
        "tests four falsifiable engineering claims. Clinical measurements sit in an isolated branch "
        "f_C that never touches lifestyle inputs, merging later in unscaled log-odds space via "
        "[logit(p_C), r · logit(p_L)]. Five pre-declared clinical-lifestyle interactions live inside "
        "a separate gated module f_I so missing habits cannot skew clinical weights. Imputation "
        "regimes S0–S3 are weighed jointly on pointwise NRMSE error, Kolmogorov–Smirnov (KS) "
        "distributional drift, and authentic NHANES non-response. Finally, all four base learners "
        "compete on identical folds under Youden-J cut-offs, Sun–Xu DeLong tests, Benjamini–Hochberg "
        "FDR control, and a researcher-specified minimal clinically important difference (MCID) "
        "benchmark of ΔROC-AUC ≥ 0.0100. Because no universal clinical guideline mandates a fixed AUC "
        "step for tabular lifestyle screening additions, the 0.0100 boundary was pre-specified as an "
        "operational heuristic reflecting the increment typically needed before added questionnaire burden "
        "meaningfully alters population risk stratification."
    )

    d.h2("1.3 Research Questions, Objectives, and Limitations")
    d.p(
        "Six concrete research questions (RQ1–RQ6) keep statistical significance separate from "
        "clinical usefulness throughout the experiments:"
    )
    d.bullet("RQ1:", "How does Framingham (B0) compare against pure clinical ML (B1) on cross-sectional data?")
    d.bullet("RQ2:", "Does adding behavioural covariates (B2 vs B1) yield a statistically significant ROC-AUC gain exceeding the 0.0100 MCID threshold?")
    d.bullet("RQ3:", "How does isolated logit-space late fusion (B3/B4) compare with early fusion (B2) in clean discrimination and lifestyle-corruption resilience?")
    d.bullet("RQ4:", "How do S0–S3 imputation strategies compare across synthetic MCAR/MAR distortion and genuine CDC NHANES missingness?")
    d.bullet("RQ5:", "How do LR, DT, RF, and SVM compare, and do integration findings transfer to T2D (B7)?")
    d.bullet("RQ6:", "How closely do SHAP and tuned LIME agree per patient, and how does cross-sectional reverse causality appear?")
    d.p(
        "Nine deliverables anchor these research questions: B0 clinical baselines, weighted five-cohort "
        "ingestion (WTMEC4YR), fold-safe S0–S3 imputation, gated f_I testing, matched learner tuning "
        "with stress-test runs, FDR-controlled DeLong checks, T2D transfer runs, SHAP–LIME and "
        "cross-sectional association audits, and a deployed web demonstrator (incorporating auxiliary "
        "HL7 FHIR R4, Web BLE, SHA-256 audit, and Preview genomics utilities beyond RQ1–RQ6). Several "
        "structural limits constrain interpretation. Every dataset is cross-sectional without diagnosis "
        "dates, preventing longitudinal survival parity with Framingham and introducing potential "
        "post-diagnosis lifestyle confounding. Kaggle omits clinical provenance metadata (Ulianova, "
        "2019), self-reports carry recall error, and both SMART on FHIR and polygenic screens operate "
        "strictly as preview demonstrators."
    )


def build_chapter_2(d: DocBuilder):
    d.h1("CHAPTER 2: LITERATURE REVIEW")

    d.h2("2.1 Review Strategy and Baseline Discrimination Ceilings")
    d.p(
        "The literature review focused on peer-reviewed studies linking routine physiological checks "
        "with behavioural questionnaires, alongside technical papers on multimodal fusion, clinical "
        "imputation, conformal bounds, and post-hoc explanation. Searches across PubMed, IEEE Xplore, "
        "ScienceDirect, and Google Scholar were framed around standard supervised learning foundations—"
        "penalised linear models, tree ensembles, support vector machines, and nested validation "
        "(Bishop, 2006; Kuhn and Johnson, 2013; James et al., 2021; Géron, 2022)."
    )
    d.p(
        "Classical risk scores remain widespread in general practice because doctors can audit every "
        "term on paper. Framingham (Wilson et al., 1998; D'Agostino et al., 2008) and the ACC/AHA "
        "equations weight age, systolic blood pressure, lipids, diabetes, and smoking inside additive "
        "log-linear models. Simplicity comes at a price, however, because linear weights miss curve "
        "thresholds in blood pressure and leave out dietary sodium, sedentary habits, and alcohol "
        "intake. Large external checks show this ceiling clearly. Across 378,256 UK CPRD primary-care "
        "records followed for ten years, Weng et al. (2017) recorded ACC/AHA ROC-AUC at 0.728 versus "
        "0.764 for neural networks—and noticed that even a missing BMI field carried risk signal "
        "because clinicians weigh patients selectively. Across 423,604 UK Biobank participants, Alaa "
        "et al. (2019) likewise saw Framingham stall at 0.724 against 0.774 for AutoML across 473 "
        "variables, aided largely by walking pace and self-rated general health."
    )

    d.h2("2.2 Critical Synthesis of Hybrid Clinical-Behavioural Learners")
    d.p(
        "Seven empirical benchmark papers anchored our choice of models and datasets (Table 2.1). "
        "Instead of chasing deep tabular architectures that rarely shine on 10–25 structured inputs, "
        "a closer look at prior results reveals why careful baselines matter. Regularised linear "
        "models frequently rival trees on structured health data. In Weng et al. (2017), Logistic "
        "Regression (0.760) actually beat Random Forest (0.745). In Xie et al. (2019), across "
        "138,146 CDC BRFSS adults, Logistic Regression (0.7932) sat within 0.0017 AUC of neural "
        "networks (0.7949) while clearly beating Random Forest (0.7608), RBF SVM (0.7788), Linear "
        "SVM (0.7807), and Decision Trees (0.7182). Any serious comparison must therefore treat "
        "penalised LR as a demanding contender rather than an easy foil."
    )
    d.p(
        "Modality value also shifts dramatically between diseases. On NHANES 1999–2014, Dinh et al. "
        "(2019) showed that adding blood assays to questionnaire variables pushed type 2 diabetes "
        "ROC-AUC from 0.862 up to 0.957—unsurprisingly, since fasting glucose and HbA1c define the "
        "condition—while CVD moved only slightly from 0.831 to 0.839 because medical history items "
        "already reflected prior treatment. Meanwhile, small clinical datasets often look deceptively "
        "easy. Mohan, Thirumalai and Srivastava (2019) reported 88.7% accuracy on the 303-patient "
        "UCI Cleveland angiography cohort, and Islam et al. (2020) obtained very high 10-fold accuracy "
        "on 520 UCI Early Diabetes cases packed with overt symptoms like polyuria and polydipsia. "
        "Closest to our primary dataset, Paul, Ibrahim and Masood (2026) tested roughly 70,000 Kaggle "
        "CVD rows with Gradient Boosting (0.794), RF (0.792), and LR (0.773), yet omitted duplicate "
        "removal checks, plausibility bounds, branch isolation, MCID rules, and LIME stability runs."
    )
    d.table(
        "Table 2.1: Prior studies applying baseline classifiers to hybrid clinical-behavioural cohorts",
        ["Study", "Cohort & Target", "Modalities", "Reported AUC / Acc", "Methodological Relevance"],
        [
            ["Weng et al. (2017)", "378,256 UK CPRD; 10-yr CVD", "EHR + smoke, BMI", "ACC/AHA 0.728; RF 0.745; LR 0.760; NN 0.764", "LR beats RF; absent BMI informative"],
            ["Alaa et al. (2019)", "423,604 UK Biobank; 5-yr CVD", "473 clinical + lifestyle", "Framingham 0.724; AutoML 0.774", "Activity & self-health add signal"],
            ["Dinh et al. (2019)", "NHANES 99–14; CVD & T2D", "Survey vs + labs", "CVD: 0.831->0.839; T2D: 0.862->0.957", "Disease-dependent modality weights"],
            ["Xie et al. (2019)", "138,146 BRFSS; T2D", "Survey + BMI", "NN 0.7949; LR 0.7932; SVM 0.7807/0.7788; RF 0.7608; DT 0.7182", "Justifies LR, SVM kernels & weak DT"],
            ["Mohan et al. (2019)", "UCI Cleveland (303); CVD†", "Angiography + ECG", "HRFLM 88.7% acc", "Clinical-only reference"],
            ["Islam et al. (2020)", "UCI Early Diabetes (520)", "14 symptoms", "RF top (10-fold CV)", "Symptomatic optimism on small N"],
            ["Paul et al. (2026)", "≈70,000 Cardio + UCI", "Clinical + binary flags", "GB 0.794; RF 0.792; LR 0.773", "Direct Kaggle comparator; SHAP-only"],
        ],
        col_widths=[1.05, 1.25, 1.05, 1.47, 1.45],
        font_size=8.1,
    )
    d.p(
        "Put together, Table 2.1 points to four complementary model families: regularised Logistic "
        "Regression as a tough linear yardstick (Weng et al., 2017; Xie et al., 2019), linear and "
        "RBF Support Vector Machines for margin flexibility, Random Forest for non-linear clinical "
        "splits alongside Paul, Ibrahim and Masood (2026), and a shallow Decision Tree as a plain "
        "rule check. Looking across CPRD (Weng et al., 2017) and UK Biobank (Alaa et al., 2019) "
        "also clarifies why tree gains vary between datasets. When records drop BMI selectively "
        "or include functional markers like walking pace and self-rated health, predictive performance "
        "moves strongly; unless tuning budgets, cross-validation splits, and cut-offs match across "
        "all models, benchmark gains cannot be trusted."
    )

    d.h2("2.3 Multimodal Fusion, Imputation Fidelity, and Dual XAI Critique")
    d.p(
        "Beyond base classifiers, three methodological threads shaped CardioXAI (Table 2.2). In "
        "clinical data fusion, reviews by Huang et al. (2020) and Stahlschmidt, Ulfenborg and "
        "Synnergren (2022) compare early feature concatenation against intermediate representations "
        "and late stacking, showing that no single design wins in every setting. Concatenating "
        "questionnaire answers straight beside blood tests lets noisy or missing lifestyle flags "
        "alter clinical split thresholds. Following Wolpert's (1992) stacked generalisation logic "
        "avoids that interference by fitting separate base branches out-of-fold. Keeping clinical "
        "inputs isolated inside f_C and self-reports inside f_L lets reliability gating dial down "
        "noisy lifestyle signals without touching clinical weights, while B3 versus B4 tests whether "
        "explicit clinical-lifestyle interactions help inside a separate gated branch f_I."
    )
    d.p(
        "Missing data in national surveys rarely vanishes at random. Non-response often tracks age, "
        "socioeconomic status (MAR), or underlying illness and access to care (MNAR). Jerez et al. "
        "(2010) showed in breast cancer records that K-Nearest Neighbours (KNN) imputation beats "
        "crude mode or mean filling by drawing on multivariate patient similarity. Yet Beretta and "
        "Santaniello (2016) flagged an awkward side effect: averaging across larger neighbourhoods "
        "(such as k = 10) lowers pointwise NRMSE error, but pulls imputed values toward the sample "
        "centre and distorts marginal distributions (measured by Kolmogorov–Smirnov [KS] distance). "
        "Smaller k = 1 keeps distribution shape intact, while ReliefF weighting near k = 3 trades "
        "bias against spread—motivating our S0–S3 tests across both synthetic masks and real NHANES "
        "non-response, with binary is_missing_* flags kept in place (Weng et al., 2017)."
    )
    d.p(
        "Relying on a single explanation plot carries equal risk when observational biases hide "
        "underneath (Ghassemi, Oakden-Rayner and Beam, 2021). Exact TreeSHAP (Lundberg and Lee, "
        "2017; Lundberg et al., 2020) compares a patient's predictions against a global cohort "
        "background, whereas LIME (Ribeiro, Singh and Guestrin, 2016) fits a sparse local regression "
        "across nearby perturbed samples. Just as wide k shrinks imputed variance, poorly chosen "
        "LIME kernel widths destabilise local slopes across seeds (El Shawi et al., 2021; Molnar, "
        "2022). Checking SHAP against tuned LIME overlap, pairing explanations with actionable "
        "counterfactual changes (Wachter, Mittelstadt and Russell, 2018), and auditing for "
        "post-diagnosis lifestyle reversal close all five research gaps listed in Table 2.3."
    )
    d.table(
        "Table 2.2: Literature justification for fusion design, imputation experiments, and dual XAI",
        ["Domain", "Key Evidence", "Design Commitment in CardioXAI"],
        [
            ["Modality Fusion", "Huang et al. (2020) & Stahlschmidt et al. (2022): no fusion topology wins universally; Wolpert (1992) stacking isolates errors", "Compare early concatenation (B2) vs isolated logit late fusion (B3) + gated f_I (B4)"],
            ["Imputation Fidelity", "Jerez et al. (2010): KNN beats mode/mean; Beretta & Santaniello (2016): large k lowers error yet distorts distributions; ReliefF k≈3 balances", "Tune S0–S3 across k in {1,3,5,10}; measure KS + NRMSE synthetically & real NHANES AUC; keep missing flags (B5)"],
            ["Dual XAI & Governance", "SHAP (Lundberg & Lee, 2017; 2020) vs LIME (Ribeiro et al., 2016); counterfactuals (Wachter et al., 2018); audits (El Shawi et al., 2021; Molnar, 2022)", "Audit SHAP vs tuned LIME concordance, reverse causality & UK GDPR / Data Protection Act 2018 equity"],
        ],
        col_widths=[1.20, 2.65, 2.42],
        font_size=8.3,
    )
    d.table(
        "Table 2.3: Research gap identification matrix",
        ["Dimension", "Prevailing Practice", "Gap", "CardioXAI Response"],
        [
            ["Fusion", "Early concatenation", "Mixes noisy self-reports with labs", "Isolated logit fusion weighted by r"],
            ["Interactions", "Implicit tree splits", "Opaque or breaks clinical isolation", "Gated module f_I tested in B4"],
            ["Missingness", "Fixed imputation; flags dropped", "Ignores MNAR signal & KS shift", "S0–S3 (KS+NRMSE) & B5 flag ablation"],
            ["Evaluation", "Cross-paper comparisons", "Confounds cohort/split differences", "Identical splits, DeLong + MCID ≥ 0.01"],
            ["Explainability", "Single SHAP chart", "Misses divergence & sick-quitter bias", "SHAP+LIME concordance + RC audit"],
        ],
        col_widths=[1.10, 1.55, 1.80, 1.82],
        font_size=8.2,
    )


def build_chapter_3(d: DocBuilder):
    d.h1("CHAPTER 3: PROJECT SPECIFICATION AND REQUIREMENTS")

    d.h2("3.1 Functional and Non-Functional Requirements")
    d.p(
        "Turning the literature gaps into working software meant locking down functional (FR) and "
        "non-functional (NFR) criteria before training began (Table 3.1). Rather than stopping at an "
        "offline Python script, CardioXAI links a reproducible experimental backend in Python 3.11 "
        "with a Next.js 14 and TypeScript interface running on Vercel. Every rule in Table 3.1 ties "
        "directly to either a held-out test check or a live API behaviour."
    )
    d.table(
        "Table 3.1: Functional and non-functional system specification for CardioXAI",
        ["Req. ID", "Category", "Specification & Verification Criterion"],
        [
            ["FR-01", "Modality Isolation", "Clinical branch f_C must exclude all Group L lifestyle & interaction features; unscaled logit gating r in [0.1, 1.0]."],
            ["FR-02", "Missingness & Imputation", "Preserve binary is_missing_* flags for implausible/missing fields; support S0–S3 inside training folds only."],
            ["FR-03", "Dual XAI & Sensitivity Explorer", "Serve global/patient TreeSHAP, tuned sparse top-5 LIME weights, and interactive non-causal feature sensitivity explorer."],
            ["FR-04", "Conformal Uncertainty", "Compute distribution-free 90% and 95% split-conformal probability intervals from held-out calibration scores."],
            ["FR-05", "Interoperability & IoMT", "Expose HL7 FHIR R4 / LOINC RiskAssessment mapping and Web Bluetooth SIG GATT (0x180D / 0x1810) pairing with honest '--' standby."],
            ["NFR-01", "Performance & Calibration", "Meet MCID (ΔROC-AUC ≥ 0.0100) on rich cohorts; keep 10-bin ECE < 0.02; inference latency < 50 ms on Vercel."],
            ["NFR-02", "Governance & Integrity", "UK GDPR compliance on de-identified records; mandatory sex/age 5% parity audit; immutable SHA-256 audit ledger; clear Demo/Preview badges."],
        ],
        col_widths=[0.80, 1.50, 3.97],
        font_size=8.4,
    )

    d.h2("3.2 Technical Stack Justification and Operational Constraints")
    d.p(
        "Practical clinical constraints governed the software stack. Tree ensembles and regularised "
        "linear models in scikit-learn 1.9.1 (paired with pandas 3.1.0, scipy 1.18.1, shap 0.54.1, "
        "and lime) replaced tabular neural networks because 10–25 structured variables gain little "
        "from deep layers while losing deterministic nested 5×3 cross-validation and exact TreeSHAP "
        "attributions (Lundberg et al., 2020). Saving fitted branch coefficients, benchmark summaries, "
        "and conformal quantiles into a versioned contract file (ml_export.json, v3.0) also separates "
        "slow statistical validation from stateless Vercel API routes, keeping scoring latency below "
        "50 ms and preventing number drift between reported tables and live charts."
    )
    d.p(
        "The web prototype translates the trained artefact cleanly using standard browser and healthcare "
        "APIs, while enforcing strict standby states ('--' instead of fabricated sensor traces when "
        "disconnected) and non-causal research warnings alongside subgroup parity monitoring."
    )


def build_chapter_4(d: DocBuilder, res: dict):
    nh = res['nhanes_profile']
    d.h1("CHAPTER 4: METHODOLOGY AND ETHICAL FRAMEWORK")

    d.h2("4.1 Research Design, Cohorts, and Leakage-Safe Preprocessing")
    d.p(
        "Work followed a quantitative Design Science Research (DSR) workflow (Figure 4.2), pairing "
        "controlled B0–B7 ablations and S0–S3 imputation trials with working system builds across "
        "five public cohorts (Table 4.1). Kaggle CVD (Ulianova, 2019; 70,000 raw records shrinking "
        "to 69,976 after deduplication) provides sample power for confirmatory tests and synthetic "
        "masking, split 60% train (n = 41,985), 20% split-conformal calibration (n = 13,995), and "
        "20% test (n = 13,996). CDC NHANES 2015–2018 (Centers for Disease Control and Prevention / "
        "NCHS, 2024; n = 11,287) brings blood assays, continuous lifestyle recalls, natural item "
        "missingness, and WTMEC4YR weights. CDC BRFSS T2D (Centers for Disease Control and Prevention, "
        "2015; Teboul, 2021; n = 70,692) plus NHANES T2D test transferability (B7), while UCI "
        "Cleveland (Detrano et al., 1989; n = 303) and UCI Early Diabetes (Islam et al., 2020; "
        "n = 520) act as small 5×3 CV external contrasts."
    )
    d.table(
        "Table 4.1: Five cohorts, outcome definitions, and provenance caveats",
        ["Dataset", "Role", "Sample Size", "Outcome & Provenance Note"],
        [
            ["Kaggle CVD (Ulianova, 2019)", "Primary CVD & synthetic base", "69,976 dedup (13,996 test)", "Prevalent status; clinical origin undocumented—interpreted cautiously"],
            ["CDC NHANES 2015–2018 (CDC/NCHS, 2024)", "Real missingness & exact B0", f"{nh['total_adults_mec']:,} adults ({nh['cvd_cases']:,} CVD)", "MCQ160B–F self-reported dx; unweighted + WTMEC4YR weighted"],
            ["CDC BRFSS T2D (CDC, 2015; Teboul, 2021)", "Secondary T2D transfer (B7)", "70,692 (50% pos)", "Balanced real CDC subsample; corroborated against NHANES T2D (17.6%)"],
            ["UCI Cleveland (Detrano et al., 1989)", "Small clinical reference", "303 records (14 attrs)", "External 5×3 CV clinical floor"],
            ["UCI Early Diabetes (Islam et al., 2020)", "Symptomatic contrast", "520 records (14 symptoms)", "Overt symptomatic ID—distinct from asymptomatic risk forecasting"],
        ],
        col_widths=[1.65, 1.35, 1.35, 1.92],
        font_size=8.2,
    )
    d.p(
        "Preprocessing leakage was blocked by construction. Imputers, Z-score scalers (used only "
        "for LR and SVM), interaction-centring means, ReliefF weights, and sigmoid calibrators all "
        "fit inside training folds before transforming validation or test rows. Predictors split into "
        "Group C (clinical measurements plus Mean Arterial Pressure, Pulse Pressure, and Rate "
        "Pressure Product), Group D (age and sex), and Group L (behavioural variables plus binary "
        "is_missing_* flags). Any record breaching physiological bounds—SBP [60, 250], DBP [30, 160], "
        "DBP < SBP, height [120, 220] cm, weight [30, 200] kg, BMI [12, 70]—was recoded to NaN with "
        "its missingness flag preserved. Guided by Beretta and Santaniello (2016), S0 (complete "
        "case), S1 (mode/median), S2 (KNN across k in {1,3,5,10}), and S3 (ReliefF-KNN) were tested "
        "under 15% and 30% synthetic MCAR/MAR masking (NRMSE and KS distance) as well as real NHANES missingness."
    )

    d.h2("4.2 Branch-Isolated Late Fusion, Benchmark Matrix & Statistical Testing")
    d.p(
        "Clinical isolation keeps questionnaire noise out of medical risk weights (Figure 4.1). Pure "
        "clinical branch f_C sees only Group C + D variables; lifestyle branch f_L sees Group L + D "
        "and missingness flags; and five mean-centred interaction terms (SBP×Smoking, BMI×Inactivity, "
        "Sodium×SBP, Alcohol×Glucose/HbA1c, and GeneralHealth×Age) run separately inside module f_I. "
        "Out-of-fold calibrated branch probabilities feed an unscaled log-odds meta-classifier:"
    )
    d.p(
        "logit(P_fused) = β₀ + w_C · logit(p_C) + r · [w_L · logit(p_L) + w_I · logit(p_I)],    "
        "with reliability r = clip(1 - missing_L_fraction − contradiction_penalties, 0.10, 1.00)."
    )
    d.p(
        "Earlier trials Z-scored r inside the meta-layer, which blew up weights whenever completeness "
        "hardly varied across records. Keeping unscaled log-odds products avoids division by near-zero "
        "variance, letting incomplete questionnaires (r -> 0.10) fade smoothly toward neutral zero "
        "without altering f_C. Critically, however, r is derived primarily from item missingness and "
        "two extreme contradiction rules: corrupted but plausible self-reported answers that contain "
        "no missing fields still yield r = 1.00 in normal clinical practice. In the synthetic corruption "
        "stress test, binary habits (smoke, alco, active) were inverted (1 − x) and diet quality "
        "randomised across [1, 5] while explicitly passing r = 0.15 into late fusion—a stress test "
        "that evaluates gating isolation given an upstream quality signal rather than blind error detection."
    )
    d.figure(
        "figures/fig_3_1_late_fusion_architecture.png",
        "Figure 4.1: Isolated Dual-Branch Late-Fusion Architecture with Logit-Space Reliability Gating",
        "Clinical branch f_C excludes lifestyle and interaction inputs; f_L and f_I scale directly by reliability r in log-odds space.",
        width_in=5.95,
    )
    d.table(
        "Table 4.2: Pre-registered benchmark configurations (B0–B7) and statistical design",
        ["ID", "Configuration", "Comparison & Statistical Protocol"],
        [
            ["B0", "Framingham 2008 (exact NHANES; proxy Kaggle)", "Contextual clinical baseline (non-like-for-like vs prevalent dx)"],
            ["B1 / B2", "Pure clinical (C+D) vs Early fusion (C+D+L+flags)", "Confirmatory test: Kaggle RF B1 vs B2 (Sun–Xu, 2014 DeLong + McNemar)"],
            ["B3 / B4", "Isolated logit fusion vs + gated f_I", "Tests clean AUC & r = 0.15 corruption resilience vs B2"],
            ["B5 / B6", "No missingness flags / S0–S3 sensitivity (NHANES)", "Tests informative non-response & real imputation sensitivity"],
            ["B7", "Pipeline transferred to BRFSS & NHANES T2D", "Cross-disease validation; all 12 exploratory tests BH FDR controlled"],
        ],
        col_widths=[0.75, 2.55, 2.97],
        font_size=8.3,
    )
    d.p(
        "All four base models—Logistic Regression (L1/L2 C grid), Decision Tree (depth and minimum "
        "leaf tuning), Random Forest (tree count, max depth, split rule), and SVM (Linear vs RBF "
        "kernel and gamma)—received identical 60-iteration 5-fold inner tuning budgets across 5×3 CV "
        "and held-out tests. Cut-offs froze out-of-fold by maximising Youden's J = Sensitivity + "
        "Specificity - 1 (necessary when 11.75% NHANES prevalence starves a 0.50 rule of recall), "
        "with fixed 0.50 numbers kept in Appendix A (Table A.1). NHANES results report both unweighted metrics "
        "and WTMEC4YR exam-weighted estimates. Multiplicity stays controlled: one primary Kaggle RF "
        "test (B1 vs B2) sits alongside 12 exploratory comparisons corrected via Benjamini–Hochberg "
        "FDR using Sun and Xu's (2014) fast DeLong estimator and McNemar χ² tests, requiring p < 0.05 "
        "and MCID ΔROC-AUC ≥ 0.0100 (chosen pragmatically as a minimum actionable discrimination increment). "
        "Split-conformal residuals s_i = |y_i - p̂_i| across n = 13,995 "
        "calibration records set 90% and 95% bounds q̂₉₀ and q̂₉₅ (Figure 4.2)—recognising that scalar "
        "residuals on binary {0, 1} labels can yield wide intervals—while TreeSHAP (n = 300) "
        "and tuned LIME (kernel_width = 1.5, n = 80) were checked for Jaccard@5 overlap, Spearman ρ, "
        "sign agreement, 5-seed stability, DT rule overlap, and reverse causality."
    )
    d.figure(
        "figures/fig_3_2_dsr_experimental_pipeline.png",
        "Figure 4.2: Design Science Research (DSR) Controlled Experimental and Verification Pipeline",
        "End-to-end execution linking five cohorts, S0–S3 imputation, B0–B7 ablation, FDR governance, and XAI/equity audits.",
        width_in=5.95,
    )

    d.h2("4.3 Professional, Legal, and Ethical Issues")
    d.p(
        "Health measurements qualify as Special Category Data under UK GDPR and the Data Protection "
        "Act 2018 (c. 12), triggering strict Articles 5 and 9 duties. Under York St John University "
        "secondary-data ethical approval, this work uses only de-identified, publicly licensed cohorts "
        "(Kaggle CVD, CDC NHANES, CDC BRFSS, UCI Cleveland, and UCI Early Diabetes) with no primary "
        "recruitment, tissue handling, or re-identification attempts."
    )
    d.p(
        "Privacy alone does not make clinical software safe. Because skipped lab tests—such as "
        "66.49% missing blood-pressure medication or 10.58% missing cholesterol in NHANES—can track "
        "care access and deprivation, NHS DTAC parity checks stratified recall across sex and four "
        "age groups (<40, 40–49, 50–59, 60+), flagging any n ≥ 200 stratum falling >5% below pooled "
        "sensitivity. Distribution-free conformal bands (Vovk, Gammerman and Shafer, 2005) surface "
        "case ambiguity directly to the clinician, and the deployed app enforces immutable SHA-256 "
        "audit logs plus clear Demo / Research Preview labels—making explicit that it is assistive "
        "research software rather than an accredited UKCA/MHRA medical device. Table 4.3 maps the "
        "18-week schedule from core milestones to exploratory checks."
    )
    d.table(
        "Table 4.3: 18-week DSR execution plan separating core deliverables from exploratory extensions",
        ["Phase", "Tier", "Completed Activities & Deliverables", "Weeks"],
        [
            ["Phase 1–2", "Core", "Ethics sign-off, 5-cohort ingestion, missingness audit, S0–S3 imputer", "1–5"],
            ["Phase 3–4", "Core", "Branch isolation, f_I module, Kaggle B0–B4 & NHANES B0–B6 DeLong/MCID", "6–11"],
            ["Phase 5–6", "Core + Ext.", "BRFSS/NHANES T2D (B7), SHAP/LIME + reverse causality, fairness, UCI (Ext.)", "12–15"],
            ["Phase 7–8", "Core", "Vercel deployment, 14-tab UI, BLE/FHIR/conformal checks, final report", "16–18"],
        ],
        col_widths=[0.85, 0.90, 3.82, 0.70],
        font_size=8.4,
    )

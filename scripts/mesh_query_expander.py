#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
mesh_query_expander.py - Advanced Multi-Domain MeSH Thesaurus & Precision Boolean Query Expansion Engine
Proposal-Nevisi Engine v14.0 (Comprehensive Multi-Domain Medical Core)

Provides:
1. Multi-Domain MeSH Thesaurus Mapping (123 Standard Descriptors across 8 Categories):
   - Oncology & Hematology
   - Cardiovascular Medicine
   - Nephrology & Urology
   - Infectious Diseases & Antimicrobial Resistance
   - Neurology & Psychiatry
   - Endocrinology & Metabolic Disorders
   - Gastroenterology & Hepatology
   - Immunology & Rheumatology
   - Health Systems, Economics & Public Health
   - Diagnostic Medicine, Biomarkers & Imaging
   - Cellular & Molecular Mechanisms
2. Two-Tier Cascaded Search Strategy:
   - Tier 1: Precision MeSH Boolean Query with explicit field tags [MeSH Terms] OR [Title/Abstract].
   - Tier 2: Free-Text Smart Expansion Fallback.
3. Zero-Leakage Dynamic Tokenizer:
   - Clean extraction of Latin binomials, chemical entities, and English tokens.
   - Absolutely zero fall-through to cancer, apoptosis, or synergism on non-cancer topics.
"""

import os
import sys
import re
from typing import Dict, List, Any, Optional, Tuple

_CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
if _CURRENT_DIR not in sys.path:
    sys.path.insert(0, _CURRENT_DIR)

from core_policies import UnmappedTopicKeywordsError

MESH_THESAURUS: Dict[str, Dict[str, Any]] = {
    # =========================================================================
    # 1. ONCOLOGY & HEMATOLOGY
    # =========================================================================
    "colorectal_cancer": {
        "mesh": "Colorectal Neoplasms",
        "synonyms": ["colorectal cancer", "colon cancer", "rectal cancer", "colorectal carcinoma"],
        "category": "disease"
    },
    "breast_cancer": {
        "mesh": "Breast Neoplasms",
        "synonyms": ["breast cancer", "breast carcinoma", "mammary neoplasms"],
        "category": "disease"
    },
    "gastric_cancer": {
        "mesh": "Stomach Neoplasms",
        "synonyms": ["gastric cancer", "stomach cancer", "gastric carcinoma"],
        "category": "disease"
    },
    "pulmonary_neoplasms": {
        "mesh": "Lung Neoplasms",
        "synonyms": ["pulmonary neoplasms", "non-small cell pulmonary carcinoma", "NSCLC"],
        "category": "disease"
    },
    "prostate_cancer": {
        "mesh": "Prostatic Neoplasms",
        "synonyms": ["prostate cancer", "prostatic cancer", "prostate carcinoma"],
        "category": "disease"
    },
    "leukemia": {
        "mesh": "Leukemia",
        "synonyms": ["leukaemia", "acute myeloid leukemia", "AML"],
        "category": "disease"
    },
    "hepatocellular": {
        "mesh": "Carcinoma, Hepatocellular",
        "synonyms": ["liver cancer", "hepatoma", "HCC"],
        "category": "disease"
    },
    "glioblastoma": {
        "mesh": "Glioblastoma",
        "synonyms": ["GBM", "glioblastoma multiforme", "astrocytoma"],
        "category": "disease"
    },
    "ovarian_cancer": {
        "mesh": "Ovarian Neoplasms",
        "synonyms": ["ovarian cancer", "ovary cancer", "ovarian carcinoma"],
        "category": "disease"
    },
    "melanoma": {
        "mesh": "Melanoma",
        "synonyms": ["malignant melanoma", "cutaneous melanoma"],
        "category": "disease"
    },
    "pancreatic_cancer": {
        "mesh": "Pancreatic Neoplasms",
        "synonyms": ["pancreatic cancer", "pancreatic carcinoma", "PDAC"],
        "category": "disease"
    },
    "lymphoma": {
        "mesh": "Lymphoma",
        "synonyms": ["malignant lymphoma", "Hodgkin lymphoma", "non-Hodgkin lymphoma"],
        "category": "disease"
    },
    "multiple_myeloma": {
        "mesh": "Multiple Myeloma",
        "synonyms": ["plasma cell myeloma", "Kahler disease"],
        "category": "disease"
    },
    "bladder_cancer": {
        "mesh": "Urinary Bladder Neoplasms",
        "synonyms": ["bladder cancer", "urothelial carcinoma"],
        "category": "disease"
    },
    "renal_cancer": {
        "mesh": "Carcinoma, Renal Cell",
        "synonyms": ["renal cell cancer", "kidney cancer", "RCC"],
        "category": "disease"
    },
    "thyroid_cancer": {
        "mesh": "Thyroid Neoplasms",
        "synonyms": ["thyroid cancer", "papillary thyroid carcinoma"],
        "category": "disease"
    },
    "esophageal_cancer": {
        "mesh": "Esophageal Neoplasms",
        "synonyms": ["esophagus cancer", "esophageal carcinoma"],
        "category": "disease"
    },

    # =========================================================================
    # 2. CARDIOVASCULAR MEDICINE
    # =========================================================================
    "hypertension": {
        "mesh": "Hypertension",
        "synonyms": ["high blood pressure", "arterial hypertension", "essential hypertension"],
        "category": "disease"
    },
    "myocardial_infarction": {
        "mesh": "Myocardial Infarction",
        "synonyms": ["heart attack", "acute coronary syndrome", "coronary thrombosis"],
        "category": "disease"
    },
    "heart_failure": {
        "mesh": "Heart Failure",
        "synonyms": ["cardiac failure", "congestive heart failure", "HFpEF", "HFrEF"],
        "category": "disease"
    },
    "atherosclerosis": {
        "mesh": "Atherosclerosis",
        "synonyms": ["arteriosclerosis", "atheroma", "vascular plaque"],
        "category": "disease"
    },
    "arrhythmias": {
        "mesh": "Arrhythmias, Cardiac",
        "synonyms": ["cardiac arrhythmia", "atrial fibrillation", "ventricular arrhythmia"],
        "category": "disease"
    },
    "stroke": {
        "mesh": "Stroke",
        "synonyms": ["cerebrovascular accident", "ischemic stroke", "cerebral infarction", "CVA"],
        "category": "disease"
    },
    "coronary_artery_disease": {
        "mesh": "Coronary Artery Disease",
        "synonyms": ["coronary heart disease", "ischemic heart disease", "angina pectoris"],
        "category": "disease"
    },
    "cardiomyopathy": {
        "mesh": "Cardiomyopathies",
        "synonyms": ["dilated cardiomyopathy", "hypertrophic cardiomyopathy"],
        "category": "disease"
    },
    "thrombosis": {
        "mesh": "Thrombosis",
        "synonyms": ["blood clot", "deep vein thrombosis", "DVT", "embolism"],
        "category": "disease"
    },

    # =========================================================================
    # 3. NEPHROLOGY & UROLOGY
    # =========================================================================
    "chronic_kidney_disease": {
        "mesh": "Renal Insufficiency, Chronic",
        "synonyms": ["chronic kidney disease", "CKD", "chronic renal failure", "end-stage renal disease"],
        "category": "disease"
    },
    "acute_kidney_injury": {
        "mesh": "Acute Kidney Injury",
        "synonyms": ["acute renal failure", "AKI", "renal ischemia-reperfusion"],
        "category": "disease"
    },
    "glomerulonephritis": {
        "mesh": "Glomerulonephritis",
        "synonyms": ["glomerular disease", "nephrotic syndrome", "nephritic syndrome"],
        "category": "disease"
    },
    "diabetic_nephropathy": {
        "mesh": "Diabetic Nephropathies",
        "synonyms": ["diabetic kidney disease", "DKD", "diabetic glomerulosclerosis"],
        "category": "disease"
    },
    "dialysis": {
        "mesh": "Renal Dialysis",
        "synonyms": ["hemodialysis", "peritoneal dialysis", "renal replacement therapy"],
        "category": "therapy"
    },
    "urinary_tract_infection": {
        "mesh": "Urinary Tract Infections",
        "synonyms": ["UTI", "cystitis", "pyelonephritis"],
        "category": "disease"
    },

    # =========================================================================
    # 4. INFECTIOUS DISEASES & ANTIMICROBIAL RESISTANCE
    # =========================================================================
    "sepsis": {
        "mesh": "Sepsis",
        "synonyms": ["septic shock", "severe sepsis", "bacteremia", "systemic inflammatory response"],
        "category": "disease"
    },
    "bacterial_infections": {
        "mesh": "Bacterial Infections",
        "synonyms": ["bacterial disease", "Gram-negative infection", "Gram-positive infection"],
        "category": "disease"
    },
    "antimicrobial_resistance": {
        "mesh": "Drug Resistance, Microbial",
        "synonyms": ["antibiotic resistance", "multidrug resistant bacteria", "MDR pathogens"],
        "category": "pharmacology"
    },
    "tuberculosis": {
        "mesh": "Tuberculosis",
        "synonyms": ["TB", "Mycobacterium tuberculosis", "pulmonary tuberculosis"],
        "category": "disease"
    },
    "pneumonia": {
        "mesh": "Pneumonia",
        "synonyms": ["pulmonary infection", "community-acquired pneumonia", "nosocomial pneumonia"],
        "category": "disease"
    },
    "covid19": {
        "mesh": "COVID-19",
        "synonyms": ["SARS-CoV-2 infection", "coronavirus disease 2019"],
        "category": "disease"
    },
    "acinetobacter": {
        "mesh": "Acinetobacter baumannii",
        "synonyms": ["Acinetobacter infection", "carbapenem-resistant Acinetobacter"],
        "category": "organism"
    },
    "staphylococcus": {
        "mesh": "Staphylococcus aureus",
        "synonyms": ["MRSA", "methicillin-resistant Staphylococcus aureus", "staphylococcal infection"],
        "category": "organism"
    },
    "pseudomonas": {
        "mesh": "Pseudomonas aeruginosa",
        "synonyms": ["Pseudomonas infection", "multidrug-resistant Pseudomonas"],
        "category": "organism"
    },
    "viral_hepatitis": {
        "mesh": "Hepatitis, Viral, Human",
        "synonyms": ["hepatitis B", "hepatitis C", "HBV", "HCV"],
        "category": "disease"
    },

    # =========================================================================
    # 5. NEUROLOGY & PSYCHIATRY
    # =========================================================================
    "alzheimer": {
        "mesh": "Alzheimer Disease",
        "synonyms": ["Alzheimer's", "dementia, Alzheimer type", "senile dementia"],
        "category": "disease"
    },
    "parkinson": {
        "mesh": "Parkinson Disease",
        "synonyms": ["Parkinson's", "parkinsonism", "paralysis agitans"],
        "category": "disease"
    },
    "multiple_sclerosis": {
        "mesh": "Multiple Sclerosis",
        "synonyms": ["MS", "demyelinating autoimmune disease", "disseminated sclerosis"],
        "category": "disease"
    },
    "epilepsy": {
        "mesh": "Epilepsy",
        "synonyms": ["seizure disorder", "convulsions", "status epilepticus"],
        "category": "disease"
    },
    "depression": {
        "mesh": "Depressive Disorder",
        "synonyms": ["major depressive disorder", "MDD", "unipolar depression"],
        "category": "disease"
    },
    "anxiety": {
        "mesh": "Anxiety Disorders",
        "synonyms": ["generalized anxiety disorder", "panic disorder", "phobia"],
        "category": "disease"
    },
    "ptsd": {
        "mesh": "Stress Disorders, Post-Traumatic",
        "synonyms": ["PTSD", "posttraumatic stress disorder"],
        "category": "disease"
    },
    "schizophrenia": {
        "mesh": "Schizophrenia",
        "synonyms": ["schizoaffective disorder", "psychotic disorders"],
        "category": "disease"
    },
    "neuropathy": {
        "mesh": "Peripheral Nervous System Diseases",
        "synonyms": ["peripheral neuropathy", "diabetic neuropathy", "polyneuropathy", "nerve damage"],
        "category": "disease"
    },
    "migraine": {
        "mesh": "Migraine Disorders",
        "synonyms": ["migraine", "migraine headache", "migraine without aura"],
        "category": "disease"
    },

    # =========================================================================
    # 6. ENDOCRINOLOGY & METABOLISM
    # =========================================================================
    "diabetes": {
        "mesh": "Diabetes Mellitus, Type 2",
        "synonyms": ["type 2 diabetes", "diabetic", "T2DM", "non-insulin dependent diabetes"],
        "category": "disease"
    },
    "diabetes_type1": {
        "mesh": "Diabetes Mellitus, Type 1",
        "synonyms": ["type 1 diabetes", "T1DM", "insulin-dependent diabetes"],
        "category": "disease"
    },
    "gestational_diabetes": {
        "mesh": "Diabetes, Gestational",
        "synonyms": ["gestational diabetes", "GDM", "pregnancy-induced diabetes"],
        "category": "disease"
    },
    "metabolic_syndrome": {
        "mesh": "Metabolic Syndrome",
        "synonyms": ["syndrome X", "insulin resistance syndrome"],
        "category": "disease"
    },
    "obesity": {
        "mesh": "Obesity",
        "synonyms": ["adiposity", "morbid obesity", "body mass index"],
        "category": "disease"
    },
    "thyroid_disease": {
        "mesh": "Thyroid Diseases",
        "synonyms": ["hypothyroidism", "hyperthyroidism", "Hashimoto thyroiditis"],
        "category": "disease"
    },
    "dyslipidemia": {
        "mesh": "Dyslipidemias",
        "synonyms": ["hyperlipidemia", "hypercholesterolemia", "high triglycerides"],
        "category": "disease"
    },
    "osteoporosis": {
        "mesh": "Osteoporosis",
        "synonyms": ["bone loss", "osteopenia", "bone mineral density"],
        "category": "disease"
    },

    # =========================================================================
    # 7. GASTROENTEROLOGY & HEPATOLOGY
    # =========================================================================
    "fatty_liver": {
        "mesh": "Fatty Liver",
        "synonyms": ["NAFLD", "NASH", "steatohepatitis", "metabolic dysfunction-associated steatotic liver disease"],
        "category": "disease"
    },
    "liver_cirrhosis": {
        "mesh": "Liver Cirrhosis",
        "synonyms": ["hepatic cirrhosis", "end-stage liver disease", "hepatic fibrosis"],
        "category": "disease"
    },
    "inflammatory_bowel_disease": {
        "mesh": "Inflammatory Bowel Diseases",
        "synonyms": ["IBD", "ulcerative colitis", "Crohn disease"],
        "category": "disease"
    },
    "peptic_ulcer": {
        "mesh": "Peptic Ulcer",
        "synonyms": ["gastric ulcer", "duodenal ulcer", "Helicobacter pylori ulcer"],
        "category": "disease"
    },
    "gerd": {
        "mesh": "Gastroesophageal Reflux",
        "synonyms": ["GERD", "acid reflux", "reflux esophagitis"],
        "category": "disease"
    },
    "pancreatitis": {
        "mesh": "Pancreatitis",
        "synonyms": ["pancreatitis", "acute pancreatitis", "chronic pancreatitis"],
        "category": "disease"
    },
    "ibs": {
        "mesh": "Irritable Bowel Syndrome",
        "synonyms": ["IBS", "spastic colon", "functional bowel disorder"],
        "category": "disease"
    },

    # =========================================================================
    # 8. IMMUNOLOGY & RHEUMATOLOGY
    # =========================================================================
    "rheumatoid_arthritis": {
        "mesh": "Arthritis, Rheumatoid",
        "synonyms": ["rheumatoid arthritis", "RA", "rheumatoid disease"],
        "category": "disease"
    },
    "lupus": {
        "mesh": "Lupus Erythematosus, Systemic",
        "synonyms": ["SLE", "systemic lupus", "lupus nephritis"],
        "category": "disease"
    },
    "autoimmune_diseases": {
        "mesh": "Autoimmune Diseases",
        "synonyms": ["autoimmunity", "autoantibody production"],
        "category": "disease"
    },
    "cytokines": {
        "mesh": "Cytokines",
        "synonyms": ["pro-inflammatory cytokines", "interleukins", "TNF-alpha", "IL-6"],
        "category": "mechanism"
    },
    "macrophages": {
        "mesh": "Macrophages",
        "synonyms": ["macrophage polarization", "M1 macrophage", "M2 macrophage"],
        "category": "mechanism"
    },

    # =========================================================================
    # 9. HEALTH SYSTEMS, ECONOMICS & PUBLIC HEALTH
    # =========================================================================
    "health_expenditures": {
        "mesh": "Health Expenditures",
        "synonyms": ["catastrophic health expenditure", "CHE", "out-of-pocket costs", "OOP", "financial protection"],
        "category": "health_economics"
    },
    "health_insurance": {
        "mesh": "Universal Health Insurance",
        "synonyms": ["health insurance coverage", "social health insurance", "universal health coverage"],
        "category": "health_economics"
    },
    "health_services_accessibility": {
        "mesh": "Health Services Accessibility",
        "synonyms": ["access to healthcare", "healthcare disparities", "equity in health"],
        "category": "health_economics"
    },
    "quality_of_life": {
        "mesh": "Quality of Life",
        "synonyms": ["health-related quality of life", "HRQoL", "QALY", "DALY"],
        "category": "health_economics"
    },
    "socioeconomic_factors": {
        "mesh": "Socioeconomic Factors",
        "synonyms": ["social determinants of health", "household income", "poverty"],
        "category": "health_economics"
    },

    # =========================================================================
    # 10. DIAGNOSTIC MEDICINE, BIOMARKERS & IMAGING
    # =========================================================================
    "diagnostic_accuracy": {
        "mesh": "Sensitivity and Specificity",
        "synonyms": ["diagnostic sensitivity", "diagnostic specificity", "accuracy of diagnostic tests"],
        "category": "diagnostic"
    },
    "biomarkers": {
        "mesh": "Biomarkers, Pharmacological",
        "synonyms": ["biological markers", "serum biomarkers", "diagnostic biomarkers"],
        "category": "diagnostic"
    },
    "roc_curve": {
        "mesh": "ROC Curve",
        "synonyms": ["receiver operating characteristic", "AUC-ROC", "area under curve"],
        "category": "diagnostic"
    },
    "predictive_values": {
        "mesh": "Predictive Value of Tests",
        "synonyms": ["positive predictive value", "PPV", "negative predictive value", "NPV"],
        "category": "diagnostic"
    },
    "mri": {
        "mesh": "Magnetic Resonance Imaging",
        "synonyms": ["MRI", "nuclear magnetic resonance imaging", "diffusion-weighted MRI"],
        "category": "diagnostic"
    },

    # =========================================================================
    # 11. CELLULAR & MOLECULAR PHENOMENA & PHARMACOLOGY
    # =========================================================================
    "apoptosis": {
        "mesh": "Apoptosis",
        "synonyms": ["programmed cell death", "caspase-dependent death"],
        "category": "mechanism"
    },
    "autophagy": {
        "mesh": "Autophagy",
        "synonyms": ["macroautophagy", "autophagic cell death"],
        "category": "mechanism"
    },
    "ferroptosis": {
        "mesh": "Ferroptosis",
        "synonyms": ["iron-dependent cell death", "lipid peroxidation cell death"],
        "category": "mechanism"
    },
    "synergism": {
        "mesh": "Drug Synergism",
        "synonyms": ["synergy", "synergistic effect", "combination index", "Chou-Talalay"],
        "category": "pharmacology"
    },
    "chemoresistance": {
        "mesh": "Drug Resistance, Neoplasm",
        "synonyms": ["chemoresistance", "tumor multidrug resistance", "cancer drug resistance"],
        "category": "pharmacology"
    },
    "insulin_resistance": {
        "mesh": "Insulin Resistance",
        "synonyms": ["insulin resistance", "HOMA-IR", "impaired insulin sensitivity"],
        "category": "disease"
    },
    "diabetes_mellitus": {
        "mesh": "Diabetes Mellitus",
        "synonyms": ["diabetes mellitus", "hyperglycemia", "diabetic"],
        "category": "disease"
    },
    "iron_deficiency_anemia": {
        "mesh": "Anemia, Iron-Deficiency",
        "synonyms": ["iron deficiency anemia", "iron-deficiency anemia", "hypochromic microcytic anemia"],
        "category": "disease"
    },
    "oxidative_stress": {
        "mesh": "Oxidative Stress",
        "synonyms": ["reactive oxygen species", "ROS generation", "lipid peroxidation"],
        "category": "mechanism"
    },
    "inflammation": {
        "mesh": "Inflammation",
        "synonyms": ["inflammatory response", "pro-inflammatory cytokines"],
        "category": "mechanism"
    },
    "nanoparticles": {
        "mesh": "Nanoparticles",
        "synonyms": ["nanocarriers", "nanomedicine", "nanoformulation"],
        "category": "delivery"
    },
    "liposomes": {
        "mesh": "Liposomes",
        "synonyms": ["liposomal delivery", "lipid nanoparticles"],
        "category": "delivery"
    },
    "cell_cycle": {
        "mesh": "Cell Cycle",
        "synonyms": ["cell cycle arrest", "G0/G1 arrest", "G2/M arrest"],
        "category": "mechanism"
    },
    "metastasis": {
        "mesh": "Neoplasm Invasiveness",
        "synonyms": ["cell migration", "cell invasion", "metastasis"],
        "category": "mechanism"
    },
    "angiogenesis": {
        "mesh": "Neovascularization, Pathologic",
        "synonyms": ["angiogenesis", "VEGF signaling"],
        "category": "mechanism"
    },

    # =========================================================================
    # 12. PULMONOLOGY & RESPIRATORY MEDICINE
    # =========================================================================
    "asthma": {
        "mesh": "Asthma",
        "synonyms": ["bronchial asthma", "airway hyperresponsiveness"],
        "category": "disease"
    },
    "copd": {
        "mesh": "Pulmonary Disease, Chronic Obstructive",
        "synonyms": ["COPD", "chronic bronchitis", "pulmonary emphysema"],
        "category": "disease"
    },
    "pulmonary_fibrosis": {
        "mesh": "Pulmonary Fibrosis",
        "synonyms": ["idiopathic pulmonary fibrosis", "IPF", "lung fibrosis"],
        "category": "disease"
    },
    "ards": {
        "mesh": "Respiratory Distress Syndrome",
        "synonyms": ["ARDS", "acute respiratory distress syndrome"],
        "category": "disease"
    },

    # =========================================================================
    # 13. OPHTHALMOLOGY & SENSORY MEDICINE
    # =========================================================================
    "glaucoma": {
        "mesh": "Glaucoma",
        "synonyms": ["ocular hypertension", "open-angle glaucoma"],
        "category": "disease"
    },
    "macular_degeneration": {
        "mesh": "Macular Degeneration",
        "synonyms": ["AMD", "age-related macular degeneration"],
        "category": "disease"
    },
    "diabetic_retinopathy": {
        "mesh": "Diabetic Retinopathy",
        "synonyms": ["proliferative diabetic retinopathy", "macular edema"],
        "category": "disease"
    },

    # =========================================================================
    # 14. DERMATOLOGY
    # =========================================================================
    "psoriasis": {
        "mesh": "Psoriasis",
        "synonyms": ["plaque psoriasis", "psoriatic disease"],
        "category": "disease"
    },
    "atopic_dermatitis": {
        "mesh": "Dermatitis, Atopic",
        "synonyms": ["eczema", "atopic eczema"],
        "category": "disease"
    },
    "vitiligo": {
        "mesh": "Vitiligo",
        "synonyms": ["leukoderma", "depigmentation"],
        "category": "disease"
    },

    # =========================================================================
    # 15. OBSTETRICS, GYNECOLOGY & REPRODUCTIVE HEALTH
    # =========================================================================
    "preeclampsia": {
        "mesh": "Pre-Eclampsia",
        "synonyms": ["pregnancy-induced hypertension", "toxemia of pregnancy"],
        "category": "disease"
    },
    "pcos": {
        "mesh": "Polycystic Ovary Syndrome",
        "synonyms": ["PCOS", "Stein-Leventhal syndrome"],
        "category": "disease"
    },
    "endometriosis": {
        "mesh": "Endometriosis",
        "synonyms": ["endometrioma", "pelvic endometriosis"],
        "category": "disease"
    },
    "infertility": {
        "mesh": "Infertility",
        "synonyms": ["subfertility", "reproductive sterility"],
        "category": "disease"
    },

    # =========================================================================
    # 16. ORTHOPEDICS & RHEUMATOLOGY EXTENDED
    # =========================================================================
    "osteoarthritis": {
        "mesh": "Osteoarthritis",
        "synonyms": ["degenerative joint disease", "knee osteoarthritis"],
        "category": "disease"
    },
    "ankylosing_spondylitis": {
        "mesh": "Spondylitis, Ankylosing",
        "synonyms": ["axial spondyloarthritis", "Bechterew disease"],
        "category": "disease"
    },

    # =========================================================================
    # 17. TOXICOLOGY, SAFETY & REPLICATION
    # =========================================================================
    "toxicity": {
        "mesh": "Toxicity Tests",
        "synonyms": ["toxicology", "acute toxicity", "cytotoxicity assay"],
        "category": "pharmacology"
    },
    "adverse_effects": {
        "mesh": "Drug-Related Side Effects and Adverse Reactions",
        "synonyms": ["adverse drug events", "drug toxicity", "side effects"],
        "category": "pharmacology"
    },
    "pharmacokinetics": {
        "mesh": "Pharmacokinetics",
        "synonyms": ["bioavailability", "drug metabolism", "clearance", "half-life"],
        "category": "pharmacology"
    },

    # =========================================================================
    # 18. HEALTH ECONOMICS & POLICY EXTENDED
    # =========================================================================
    "cost_benefit": {
        "mesh": "Cost-Benefit Analysis",
        "synonyms": ["cost-effectiveness analysis", "ICER", "economic evaluation"],
        "category": "health_economics"
    },
    # Removed duplicate "out_of_pocket" entry (already covered by "health_expenditures")

    # =========================================================================
    # 19. ADVANCED DIAGNOSTICS & IMAGING
    # =========================================================================
    "pet_scan": {
        "mesh": "Positron-Emission Tomography",
        "synonyms": ["PET scan", "18F-FDG PET", "PET-CT"],
        "category": "diagnostic"
    },
    "computed_tomography": {
        "mesh": "Tomography, X-Ray Computed",
        "synonyms": ["CT scan", "computed tomography", "spiral CT"],
        "category": "diagnostic"
    },
    "ultrasound": {
        "mesh": "Ultrasonography",
        "synonyms": ["ultrasound imaging", "sonography", "echocardiography"],
        "category": "diagnostic"
    },
    "qpcr": {
        "mesh": "Real-Time Polymerase Chain Reaction",
        "synonyms": ["quantitative PCR", "qPCR", "RT-qPCR"],
        "category": "diagnostic"
    },
    "flow_cytometry": {
        "mesh": "Flow Cytometry",
        "synonyms": ["FACS", "fluorescence-activated cell sorting"],
        "category": "diagnostic"
    },
    "biopsy": {
        "mesh": "Biopsy",
        "synonyms": ["histopathological biopsy", "tissue needle biopsy"],
        "category": "diagnostic"
    }
}

PERSIAN_TO_CONCEPT_MAP: List[Tuple[str, str]] = [
    # Oncology
    (r'سرطان\s+کولون|سرطان\s+روده|کولورکتال', "colorectal_cancer"),
    (r'سرطان\s+پستان|سرطان\s+سینه', "breast_cancer"),
    (r'سرطان\s+معده', "gastric_cancer"),
    (r'سرطان\s+ریه', "pulmonary_neoplasms"),
    (r'سرطان\s+پروستات', "prostate_cancer"),
    (r'لوسمی|سرطان\s+خون', "leukemia"),
    (r'سرطان\s+کبد|هپاتوسلولار', "hepatocellular"),
    (r'گلیوبلاستوما|تومور\s+مغزی', "glioblastoma"),
    (r'سرطان\s+تخمدان', "ovarian_cancer"),
    (r'ملانوما|سرطان\s+پوست', "melanoma"),
    (r'سرطان\s+پانکراس|سرطان\s+لوزوالمعده', "pancreatic_cancer"),
    (r'التهاب\s+پانکراس|پانکراتیت', "pancreatitis"),
    (r'مقاومت\s*به\s*انسولین', "insulin_resistance"),
    (r'کم[\s\u200c]*خونی\s*فقر\s*آهن', "iron_deficiency_anemia"),
    (r'میگرن', "migraine"),
    (r'لنفوم', "lymphoma"),
    (r'مولتیپل\s+میلوما', "multiple_myeloma"),
    (r'سرطان\s+مثانه', "bladder_cancer"),
    (r'سرطان\s+کلیه', "renal_cancer"),
    (r'سرطان\s+تیروئید', "thyroid_cancer"),
    (r'سرطان\s+مری', "esophageal_cancer"),

    # Cardiovascular
    (r'فشار\s*خون|پرفشاری\s*خون', "hypertension"),
    (r'سکته\s*قلبی|انفارکتوس\s*میوکارد', "myocardial_infarction"),
    (r'نارسایی\s*قلبی', "heart_failure"),
    (r'تصلب\s*شرایین|آترواسکلروز', "atherosclerosis"),
    (r'آریتمی|فیبریلاسیون\s*دهلیزی', "arrhythmias"),
    (r'سکته\s*مغزی|ایسکمی\s*مغزی', "stroke"),
    (r'بیماری\s*عروق\s*کرونر|تنگی\s*عروق\s*قلب', "coronary_artery_disease"),
    (r'کاردیومیوپاتی', "cardiomyopathy"),
    (r'ترومبوز|لخته\s*خون|آمبولی', "thrombosis"),

    # Nephrology & Urology
    (r'نارسایی\s*مزمن\s*کلیه|بیماری\s*مزمن\s*کلیه|\bckd\b', "chronic_kidney_disease"),
    (r'آسیب\s*حاد\s*کلیه|نارسایی\s*حاد\s*کلیه|\baki\b', "acute_kidney_injury"),
    (r'گلومرولونفریت|سندرم\s*نفروتیک', "glomerulonephritis"),
    (r'نفروپاتی\s*دیابتی', "diabetic_nephropathy"),
    (r'دیالیز|همودیالیز', "dialysis"),
    (r'عفونت\s*ادراری', "urinary_tract_infection"),

    # Infectious Diseases
    (r'سپسیس|شوک\s*سپتیک|عفونت\s*خون', "sepsis"),
    (r'عفونت\s*باکتریایی|باکتری', "bacterial_infections"),
    (r'مقاومت\s*میکروبی|مقاومت\s*آنتی‌بیوتیکی', "antimicrobial_resistance"),
    (r'(?:^|\s)سل(?:\s|[.,;:]|$)|بیماری\s*سل|توبرکولوز', "tuberculosis"),
    (r'پنومونی|ذات‌الریه', "pneumonia"),
    (r'کووید|کرونا|covid', "covid19"),
    (r'اسینتوباکتر|اسینتوباکتر\s*بومانی', "acinetobacter"),
    (r'استافیلوکوک|استافیلوکوک\s*اورئوس', "staphylococcus"),
    (r'سودوموناس|پسودوموناس', "pseudomonas"),
    (r'هپاتیت\s*ویروسی|هپاتیت', "viral_hepatitis"),

    # Neurology & Psychiatry
    (r'آلزایمر', "alzheimer"),
    (r'پارکینسون', "parkinson"),
    (r'ام‌اس|مولتیپل\s*اسکلروزیس', "multiple_sclerosis"),
    (r'صرع|تشنج', "epilepsy"),
    (r'افسردگی', "depression"),
    (r'اضطراب|اختلال\s*اضطرابی', "anxiety"),
    (r'استرس\s*پس\s*از\s*سانحه|ptsd', "ptsd"),
    (r'اسکیزوفرنی', "schizophrenia"),
    (r'نوروپاتی', "neuropathy"),

    # Endocrinology & Metabolism
    (r'دیابت\s*بارداری', "gestational_diabetes"),
    (r'دیابت\s*نوع\s*[۱1]', "diabetes_type1"),
    (r'دیابت\s*نوع\s*[۲2]', "diabetes"),
    (r'دیابت', "diabetes_mellitus"),
    (r'سندرم\s*متابولیک', "metabolic_syndrome"),
    (r'چاقی|اضافه\s*وزن', "obesity"),
    (r'تیروئید|کم‌کاری\s*تیروئید|پرکاری\s*تیروئید', "thyroid_disease"),
    (r'چربی\s*خون|دیس‌لیپیدمی|کلسترول', "dyslipidemia"),
    (r'پوکی\s*استخوان|استئوپروز', "osteoporosis"),

    # Gastroenterology & Hepatology
    (r'کبد\s*چرب', "fatty_liver"),
    (r'سیروز\s*کبدی|سیروز', "liver_cirrhosis"),
    (r'بیماری\s*التهابی\s*روده|کولیت|کرون|\bibd\b', "inflammatory_bowel_disease"),
    (r'زخم\s*معده|زخم\s*پپتیک', "peptic_ulcer"),
    (r'رفلاکس|ریفلاکس|سوزش\s*سر\s*دل', "gerd"),
    (r'روده\s*تحریک‌پذیر|\bibs\b', "ibs"),

    # Immunology & Rheumatology
    (r'آرتریت\s*روماتوئید|روماتیسم', "rheumatoid_arthritis"),
    (r'لوپوس|\bsle\b', "lupus"),
    (r'بیماری\s*خودایمنی|خودایمنی', "autoimmune_diseases"),
    (r'سایتوکاین|سیتوکین', "cytokines"),
    (r'ماکروفاژ', "macrophages"),

    # Health Systems & Public Health
    (r'هزینه‌های\s*کمرشکن|هزینه\s*کمرشکن|\bche\b', "health_expenditures"),
    (r'پرداخت\s*از\s*جیب|\boop\b', "health_expenditures"),
    (r'بیمه\s*سلامت|بیمه\s*درمانی|پوشش\s*همگانی', "health_insurance"),
    (r'دسترسی\s*به\s*خدمات|دسترسی\s*به\s*سلامت|عدالت\s*در\s*سلامت', "health_services_accessibility"),
    (r'کیفیت\s*زندگی|qaly|daly', "quality_of_life"),
    (r'عوامل\s*اجتماعی\s*سلامت|وضعیت\s*اقتصادی', "socioeconomic_factors"),

    # Diagnostics, Biomarkers & Imaging
    (r'دقت\s*تشخیصی|حساسیت\s*و\s*ویژگی|روایی\s*تشخیصی', "diagnostic_accuracy"),
    (r'بیومارکر|نشانگر\s*زیستی', "biomarkers"),
    (r'منحنی\s*راک|منحنی\s*roc|\bauc\b', "roc_curve"),
    (r'ارزش\s*اخباری|\bppv\b|\bnpv\b', "predictive_values"),
    (r'ام‌آر‌آی|\bmri\b|تصویربرداری\s*تشدید\s*مغناطیسی', "mri"),

    # Cellular Mechanisms & Pharmacology
    (r'آپوپتوز|مرگ\s*برنامه‌ریزی\s*شده', "apoptosis"),
    (r'اتوفاژی', "autophagy"),
    (r'پروپتوز|فروپتوز', "ferroptosis"),
    (r'چرخه\s*سلولی|توقف\s*چرخه', "cell_cycle"),
    (r'مهاجرت\s*سلولی|تهاجم\s*سلولی|متاستاز', "metastasis"),
    (r'رگ‌زایی|آنژیوژنز', "angiogenesis"),
    (r'هم‌افزایی|سینرژی|سینرژیسم', "synergism"),
    (r'مقاومت\s*دارویی|مقاومت\s*به\s*شیمی‌درمانی', "chemoresistance"),
    (r'استرس\s*اکسیداتیو|اکسیدان', "oxidative_stress"),
    (r'التهاب|ضد\s*التهاب', "inflammation"),
    (r'نانوذرات|نانوذره', "nanoparticles"),
    (r'لیپوزوم', "liposomes"),

    # Pulmonology
    (r'آسم|تنگی\s*نفس', "asthma"),
    (r'بیماری\s*انسدادی\s*مزمن\s*ریه|copd', "copd"),
    (r'فیبروز\s*ریه|فیبروز\s*ریوی', "pulmonary_fibrosis"),
    (r'دیسترس\s*تنفسی|ards', "ards"),

    # Ophthalmology
    (r'گلوکوم|آب\s*سیاه', "glaucoma"),
    (r'دژنراسیون\s*ماکولا|تخریب\s*ماکولا', "macular_degeneration"),
    (r'رتینوپاتی\s*دیابتی', "diabetic_retinopathy"),

    # Dermatology
    (r'پسوریازیس', "psoriasis"),
    (r'درماتیت\s*آتوپیک|اگزما', "atopic_dermatitis"),
    (r'پیسی|برص|ویتیلیگو', "vitiligo"),

    # OB/GYN
    (r'پره‌اکلامپسی|مسمومیت\s*بارداری', "preeclampsia"),
    (r'تخمدان\s*پلی‌کیستیک|pcos', "pcos"),
    (r'اندومتریوز', "endometriosis"),
    (r'ناباروری|عقیمی', "infertility"),

    # Orthopedics
    (r'آرتروز|استئوآرتریت', "osteoarthritis"),
    (r'اسپوندیلیت\s*آنکیلوزان', "ankylosing_spondylitis"),

    # Toxicology & Safety
    (r'سمیت|آزمون\s*سمیت', "toxicity"),
    (r'عوارض\s*جانبی|اثرات\s*نامطلوب', "adverse_effects"),
    (r'فارماکوکینتیک|نیمه‌عمر', "pharmacokinetics"),

    # Health Economics Extended
    (r'هزینه-اثربخشی|تحلیل\s*هزینه-فایده|icer', "cost_benefit"),

    # Diagnostics Extended
    (r'پت\s*اسکن|\bpet\b', "pet_scan"),
    (r'سی‌تی\s*اسکن|\bct\b', "computed_tomography"),
    (r'سونوگرافی|اکوکاردیوگرافی', "ultrasound"),
    (r'پلی‌مراز\s*زنجیره‌ای|qpcr|real-time\s*pcr', "qpcr"),
    (r'فلوسایتومتری|facs', "flow_cytometry"),
    (r'بیوپسی|نمونه‌برداری\s*بافتی', "biopsy"),
]


class MeSHQueryExpander:
    """Intelligent Multi-Domain MeSH thesaurus and two-tier search query planner."""

    last_query_warnings: List[str] = []

    @classmethod
    def map_concept_to_mesh(cls, concept_or_term: str) -> Optional[Dict[str, Any]]:
        """Maps any concept key, English term, or raw string to a standardized MeSH descriptor record."""
        term_clean = concept_or_term.strip().lower()
        if term_clean in MESH_THESAURUS:
            return MESH_THESAURUS[term_clean]

        for k, v in MESH_THESAURUS.items():
            if term_clean == v["mesh"].lower():
                return v
            if any(term_clean == syn.lower() for syn in v["synonyms"]):
                return v
        return None

    @classmethod
    def extract_mesh_entities(cls, text: str) -> List[Dict[str, Any]]:
        """Extracts all recognized biomedical MeSH entities from mixed Persian/English text."""
        matched = []
        seen_meshes = set()

        # 1. Match Persian regex patterns (longest matched span first, then original map order)
        persian_candidates: List[Tuple[int, int, int, str]] = []
        for idx_p, (pat, concept_key) in enumerate(PERSIAN_TO_CONCEPT_MAP):
            for m in re.finditer(pat, text, re.IGNORECASE):
                persian_candidates.append((m.start(), m.end(), idx_p, concept_key))
        persian_candidates.sort(key=lambda item: (-(item[1] - item[0]), item[2]))

        persian_occupied: List[Tuple[int, int]] = []
        for s_idx, e_idx, _, concept_key in persian_candidates:
            if any(not (e_idx <= os_i or s_idx >= oe_i) for os_i, oe_i in persian_occupied):
                continue
            persian_occupied.append((s_idx, e_idx))
            record = MESH_THESAURUS.get(concept_key)
            if record and record["mesh"] not in seen_meshes:
                seen_meshes.add(record["mesh"])
                matched.append(record)

        # 2. Match English phrases and words against Thesaurus (longest-phrase-first)
        text_lower = text.lower()
        phrase_candidates: List[Tuple[str, Dict[str, Any]]] = []
        for k, rec in MESH_THESAURUS.items():
            phrase_candidates.append((k.replace("_", " "), rec))
            phrase_candidates.append((rec["mesh"].lower(), rec))
            for syn in rec.get("synonyms", []):
                phrase_candidates.append((syn.lower(), rec))
        phrase_candidates.sort(key=lambda item: len(item[0]), reverse=True)

        occupied_spans: List[Tuple[int, int]] = []
        for phrase, rec in phrase_candidates:
            if len(phrase) < 3 or " " not in phrase:
                continue
            for m in re.finditer(r'\b' + re.escape(phrase) + r'\b', text_lower):
                s_idx, e_idx = m.span()
                if any(not (e_idx <= os_i or s_idx >= oe_i) for os_i, oe_i in occupied_spans):
                    continue
                occupied_spans.append((s_idx, e_idx))
                if rec["mesh"] not in seen_meshes:
                    seen_meshes.add(rec["mesh"])
                    matched.append(rec)

        for m in re.finditer(r'\b[A-Za-z][A-Za-z0-9_\-\+]{2,}\b', text):
            s_idx, e_idx = m.span()
            if any(not (e_idx <= os_i or s_idx >= oe_i) for os_i, oe_i in occupied_spans):
                continue
            rec = cls.map_concept_to_mesh(m.group(0))
            if rec and rec["mesh"] not in seen_meshes:
                seen_meshes.add(rec["mesh"])
                matched.append(rec)

        return matched

    _METHODOLOGY_STOPWORDS = frozenset({
        "and", "the", "for", "with", "from", "against", "effect", "effects",
        "study", "studies", "evaluation", "evaluate", "evaluating", "review",
        "scoping", "systematic", "usability", "protocol", "method", "methods",
        "methodology", "assessment", "assessing", "survey", "analysis",
        "comparison", "compare", "comparing", "role", "impact", "based",
        "using", "use", "determining", "determination", "investigation",
        "cross", "sectional", "case", "control", "random", "randomized",
        "patients", "patient", "human", "humans", "clinical", "treatment", "therapy", "versus", "novel",
        " بررسي".strip(), "بررسی", "ارزیابی", "مرور", "دامنه‌ای", "دامنه", "حیطه‌ای",
        "کاربردپذیری", "مقایسه", "تعیین", "مطالعه", "سنجش", "تاثیر", "اثر",
        "روش", "طرح", "پژوهش",
    })

    @staticmethod
    def _entity_terms(ent: Dict[str, Any]) -> List[str]:
        terms = [f'"{ent["mesh"]}"[MeSH Terms]']
        for s in ent.get("synonyms", [])[:3]:
            terms.append(f'"{s}"[Title/Abstract]')
        return terms

    @classmethod
    def _is_valid_query_token(cls, tok: str) -> bool:
        clean = (tok or "").strip()
        if len(clean) <= 1 or re.search(r'[\u0600-\u06FF]', clean):
            return False
        return clean.lower() not in cls._METHODOLOGY_STOPWORDS

    @classmethod
    def build_tier1_precision_mesh_query(
        cls,
        text_or_topic: str,
        custom_agents: Optional[List[str]] = None
    ) -> str:
        """
        Builds Tier 1 Precision MeSH Boolean Query capped at <= 3 semantic AND blocks:
        Block 1 (Disease / Condition / Population) AND
        Block 2 (Intervention / Exposure / Health-System / Primary Agent) AND
        Block 3 (Outcome / Mechanism / Diagnostic / Delivery / Secondary Agent).
        Guarantees 0% false cancer fallback for non-cancer topics.
        """
        cls.last_query_warnings = []
        b1_cats = {"disease", "organism"}
        b2_cats = {"pharmacology", "therapy", "health_economics"}
        b3_cats = {"mechanism", "diagnostic", "delivery"}

        b1_terms: List[str] = []
        b2_groups: List[List[str]] = []
        b3_terms: List[str] = []
        seen_meshes = set()
        seen_raw = set()

        entities = cls.extract_mesh_entities(text_or_topic)
        for ent in entities:
            seen_meshes.add(ent["mesh"])
            for s in ent.get("synonyms", []):
                seen_raw.add(s.lower())
            seen_raw.add(ent["mesh"].lower())
            cat = ent.get("category", "mechanism")
            terms = cls._entity_terms(ent)
            if cat in b1_cats:
                b1_terms.extend(terms)
            elif cat in b2_cats:
                b2_groups.append(terms)
            else:
                b3_terms.extend(terms)

        raw_agents = list(custom_agents or [])
        candidate_tokens: List[str] = []
        for ag in raw_agents:
            if not ag:
                continue
            ag_clean = str(ag).strip()
            if ag_clean.lower() in cls._METHODOLOGY_STOPWORDS:
                continue
            mapped = cls.map_concept_to_mesh(ag_clean)
            if mapped:
                if mapped["mesh"] not in seen_meshes:
                    seen_meshes.add(mapped["mesh"])
                    seen_raw.add(mapped["mesh"].lower())
                    terms = cls._entity_terms(mapped)
                    cat = mapped.get("category", "pharmacology")
                    if cat in b1_cats:
                        b1_terms.extend(terms)
                    elif cat in b2_cats:
                        b2_groups.append(terms)
                    else:
                        b3_terms.extend(terms)
            elif cls._is_valid_query_token(ag_clean):
                candidate_tokens.append(ag_clean)

        if not raw_agents:
            en_tokens = re.findall(r'[A-Za-z][A-Za-z0-9_\-\+]{2,}', text_or_topic)
            for tok in en_tokens:
                if cls._is_valid_query_token(tok) and tok.lower() not in seen_raw:
                    candidate_tokens.append(tok)

        MAX_CANDIDATE_TOKENS = 10
        # Prioritize multi-word / longer specific biomedical phrases before single tokens
        prioritized_tokens = sorted(
            dict.fromkeys(candidate_tokens),
            key=lambda t: (-len(t.split()), -len(t)),
        )
        selected_tokens = prioritized_tokens[:MAX_CANDIDATE_TOKENS]
        dropped_tokens = prioritized_tokens[MAX_CANDIDATE_TOKENS:]
        if dropped_tokens:
            cls.last_query_warnings.append(
                f"DROPPED_QUERY_TERMS: Candidate tokens exceeded MAX_CANDIDATE_TOKENS={MAX_CANDIDATE_TOKENS}; dropped {dropped_tokens}"
            )

        for tok in selected_tokens:
            tok_l = tok.lower()
            if tok_l in seen_raw:
                continue
            seen_raw.add(tok_l)
            agent_terms = [f'"{tok}"[Title/Abstract]']
            if len(b2_groups) < 2:
                b2_groups.append(agent_terms)
            elif not b3_terms:
                b3_terms.extend(agent_terms)
            else:
                b2_groups[-1].extend(agent_terms)

        blocks = []
        if b1_terms:
            blocks.append("(" + " OR ".join(dict.fromkeys(b1_terms)) + ")")
        if len(b2_groups) >= 2 and (not b1_terms or not b3_terms):
            # Keep distinct interventions in separate AND-joined blocks within the <=3 block cap
            for grp in b2_groups[:2]:
                deduped_g = list(dict.fromkeys(grp))
                if deduped_g:
                    blocks.append("(" + " OR ".join(deduped_g) + ")")
            if b3_terms:
                blocks.append("(" + " OR ".join(dict.fromkeys(b3_terms)) + ")")
        else:
            b2_flat = [t for grp in b2_groups for t in grp]
            for bucket in (b2_flat, b3_terms):
                deduped = list(dict.fromkeys(bucket))
                if deduped:
                    blocks.append("(" + " OR ".join(deduped) + ")")

        if not blocks:
            raise UnmappedTopicKeywordsError(
                f"No valid MeSH descriptors or English biomedical tokens could be mapped from topic: '{text_or_topic}'"
            )

        if len(blocks) > 3:
            cls.last_query_warnings.append(
                f"DROPPED_QUERY_TERMS: Concept blocks capped at 3; omitted {blocks[3:]}"
            )

        return " AND ".join(blocks[:3])

    _PERSIAN_STOPWORDS = {
        "بررسی", "تاثیر", "تأثیر", "اثر", "اثرات", "مطالعه", "مقایسه", "ارزیابی",
        "در", "روی", "بر", "از", "با", "به", "برای", "بین", "یا", "و", "که", "این",
        "بیماران", "بیمار", "بیماری", "مبتلا", "زنان", "مردان", "کودکان", "سالمندان",
        "میزان", "سطح", "نقش", "ارتباط", "عوامل", "خطر", "درمان", "تشخیص", "پایش",
        "کارآزمایی", "بالینی", "مقطعی", "کوهورت", "مرور", "دامنه‌ای", "طراحی",
    }

    @classmethod
    def build_query_bundle(
        cls,
        text_or_topic: str,
        custom_agents: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """Stateless query builder returning queries, warnings, and unmapped_persian_tokens."""
        warnings: List[str] = []
        saved_warnings = list(cls.last_query_warnings)
        try:
            try:
                tier1 = cls.build_tier1_precision_mesh_query(
                    text_or_topic, custom_agents=custom_agents
                )
                warnings.extend(cls.last_query_warnings)
            except UnmappedTopicKeywordsError:
                tier1 = ""
                warnings.append("UNMAPPED_TOPIC_KEYWORDS_TIER1")
            try:
                tier2 = cls.build_tier2_fallback_query(text_or_topic, custom_agents=custom_agents)
                warnings.extend(cls.last_query_warnings)
            except UnmappedTopicKeywordsError:
                tier2 = ""
                warnings.append("UNMAPPED_TOPIC_KEYWORDS_TIER2")
        finally:
            cls.last_query_warnings = saved_warnings

        # Detect unmapped Persian concept tokens when no English custom_agents were supplied
        stripped_text = str(text_or_topic or "")
        for pat, _ in PERSIAN_TO_CONCEPT_MAP:
            stripped_text = re.sub(pat, " ", stripped_text, flags=re.IGNORECASE)
        persian_tokens = re.findall(r"[\u0600-\u06FF\u200c]{3,}", stripped_text)
        unmapped = [
            tok for tok in persian_tokens
            if tok.strip("\u200c") not in cls._PERSIAN_STOPWORDS
        ]
        if unmapped and not custom_agents:
            warnings.append("UNMAPPED_PERSIAN_CONCEPTS_REQUIRE_ENGLISH_KEYWORDS")

        dedup_warnings = list(dict.fromkeys(warnings))
        return {
            "tier1_query": tier1,
            "tier2_query": tier2,
            "warnings": dedup_warnings,
            "unmapped_persian_tokens": list(dict.fromkeys(unmapped)),
        }

    @classmethod
    def build_tier2_fallback_query(
        cls,
        text_or_topic: str,
        custom_agents: Optional[List[str]] = None
    ) -> str:
        """
        Builds Tier 2 Broad Fallback Query capped at <= 3 clauses in B1 -> B2 -> B3 priority order.
        Guarantees 0% cancer fallback.
        """
        cls.last_query_warnings = []
        b1_cats = {"disease", "organism"}
        b2_cats = {"pharmacology", "therapy", "health_economics"}
        b3_cats = {"mechanism", "diagnostic", "delivery"}

        b1_kws: List[str] = []
        b2_kws: List[str] = []
        b3_kws: List[str] = []
        seen_meshes = set()

        entities = cls.extract_mesh_entities(text_or_topic)
        cat_order = {
            "disease": 0, "organism": 1,
            "pharmacology": 2, "therapy": 3, "health_economics": 4,
            "mechanism": 5, "diagnostic": 6, "delivery": 7,
        }
        sorted_entities = sorted(entities, key=lambda e: cat_order.get(e.get("category", "mechanism"), 8))

        for ent in sorted_entities:
            seen_meshes.add(ent["mesh"])
            primary = ent["synonyms"][0] if ("," in ent["mesh"] and ent.get("synonyms")) else ent["mesh"]
            cat = ent.get("category", "mechanism")
            if cat in b1_cats:
                b1_kws.append(primary)
            elif cat in b2_cats:
                b2_kws.append(primary)
            else:
                b3_kws.append(primary)

        if custom_agents:
            for ag in custom_agents:
                if not ag:
                    continue
                ag_clean = str(ag).strip()
                if ag_clean.lower() in cls._METHODOLOGY_STOPWORDS:
                    continue
                mapped = cls.map_concept_to_mesh(ag_clean)
                if mapped:
                    if mapped["mesh"] not in seen_meshes:
                        seen_meshes.add(mapped["mesh"])
                        primary = mapped["synonyms"][0] if ("," in mapped["mesh"] and mapped.get("synonyms")) else mapped["mesh"]
                        cat = mapped.get("category", "pharmacology")
                        if cat in b1_cats:
                            b1_kws.append(primary)
                        elif cat in b2_cats:
                            b2_kws.append(primary)
                        else:
                            b3_kws.append(primary)
                elif cls._is_valid_query_token(ag_clean):
                    if not b2_kws:
                        b2_kws.append(ag_clean)
                    else:
                        b3_kws.append(ag_clean)
        else:
            en_tokens = re.findall(r'[A-Za-z][A-Za-z0-9_\-\+]{2,}', text_or_topic)
            for tok in en_tokens:
                if cls._is_valid_query_token(tok):
                    if not b2_kws:
                        b2_kws.append(tok)
                    else:
                        b3_kws.append(tok)

        # Pick in B1 -> B2 -> B3 priority order, capped at <= 3 total clauses
        ordered_kws: List[str] = []
        for bucket in (b1_kws, b2_kws, b3_kws):
            for kw in bucket:
                if kw not in ordered_kws:
                    ordered_kws.append(kw)
                    break  # One representative clause per block first
        if len(ordered_kws) < 3:
            for bucket in (b1_kws, b2_kws, b3_kws):
                for kw in bucket:
                    if kw not in ordered_kws:
                        ordered_kws.append(kw)
                        if len(ordered_kws) >= 3:
                            break
                if len(ordered_kws) >= 3:
                    break

        dedup_ordered = list(dict.fromkeys(ordered_kws))
        if len(dedup_ordered) > 3:
            cls.last_query_warnings.append(f"DROPPED_QUERY_TERMS: {', '.join(dedup_ordered[3:])}")
        unique_kws = dedup_ordered[:3]
        if len(unique_kws) >= 2:
            return " AND ".join(f'"{k}"' for k in unique_kws)
        elif unique_kws:
            return f'"{unique_kws[0]}" AND ("evaluation" OR "clinical" OR "outcomes")'
        raise UnmappedTopicKeywordsError(
            f"No valid fallback keywords could be mapped from topic: '{text_or_topic}'"
        )

    @classmethod
    def build_foundational_complementary_query(
        cls,
        text_or_topic: str,
        custom_agents: Optional[List[str]] = None,
    ) -> str:
        """
        Builds a 2-block complementary basic-science/mechanistic AND query
        omitting clinical-only qualifiers so foundational papers are not dropped
        by 3-block clinical AND intersections.
        """
        entities = cls.extract_mesh_entities(text_or_topic)
        b_core: List[str] = []
        b_mech: List[str] = []

        if custom_agents:
            for ag in custom_agents:
                ag_clean = str(ag).strip()
                if ag_clean and cls._is_valid_query_token(ag_clean):
                    b_core.append(f'"{ag_clean}"[Title/Abstract]')

        for ent in entities:
            cat = ent.get("category", "mechanism")
            terms = cls._entity_terms(ent)
            if cat in ("pharmacology", "therapy", "delivery"):
                b_core.extend(terms)
            elif cat in ("mechanism", "organism", "diagnostic"):
                b_mech.extend(terms)

        if not b_core and not b_mech:
            return cls.build_tier2_fallback_query(text_or_topic, custom_agents=custom_agents)

        core_dedup = list(dict.fromkeys(b_core))
        mech_dedup = list(dict.fromkeys(b_mech))
        if core_dedup and mech_dedup:
            return f'({" OR ".join(core_dedup)}) AND ({" OR ".join(mech_dedup)})'
        only = core_dedup or mech_dedup
        return "(" + " OR ".join(only) + ")"

    @classmethod
    def _split_top_level_and_blocks(cls, query: str) -> List[str]:
        """Splits a Boolean query on top-level AND operators (parentheses depth 0)."""
        blocks: List[str] = []
        depth = 0
        i = 0
        last = 0
        q_len = len(query)
        while i < q_len:
            ch = query[i]
            if ch == "(":
                depth += 1
            elif ch == ")" and depth > 0:
                depth -= 1
            elif depth == 0 and query[i:i + 5].upper() == " AND ":
                blocks.append(query[last:i].strip())
                i += 5
                last = i
                continue
            i += 1
        tail = query[last:].strip()
        if tail:
            blocks.append(tail)
        return blocks

    @classmethod
    def audit_boolean_set_inclusion(
        cls,
        primary_query: str,
        foundational_papers: List[Dict[str, Any]],
    ) -> Dict[str, Any]:
        """
        Boolean Set-Logic Inclusion Test:
        Verifies whether cited foundational/basic-science papers satisfy every
        top-level AND block of `primary_query`. Flags papers that would be dropped
        by 3-block clinical intersections and recommends dual-path + snowballing.
        """
        blocks = cls._split_top_level_and_blocks(primary_query or "")
        block_terms_list: List[List[str]] = []
        for blk in blocks:
            cleaned = re.sub(r'\[[^\]]+\]', '', blk)
            cleaned = re.sub(r'\bNOT\s+(?:\([^)]*\)|"[^"]*"|\S+)', '', cleaned, flags=re.IGNORECASE)
            cleaned = re.sub(r'\b(?:AND|OR)\b', '|', cleaned, flags=re.IGNORECASE)
            terms = [t.strip(' "\'()') for t in cleaned.split('|') if t.strip(' "\'()')]
            block_terms_list.append(terms)

        excluded_papers: List[Dict[str, Any]] = []
        included_count = 0

        for paper in foundational_papers or []:
            pid = str(paper.get("pmid") or paper.get("doi") or paper.get("id") or paper.get("title", "Unknown"))
            searchable = " ".join([
                str(paper.get("title", "")),
                str(paper.get("abstract", "")),
                " ".join(str(m) for m in paper.get("mesh_terms", [])),
                " ".join(str(k) for k in paper.get("keywords", [])),
            ]).lower()

            missing_blocks: List[int] = []
            for idx, terms in enumerate(block_terms_list):
                if terms and not any(
                    (
                        re.search(rf'(?<![a-z0-9]){re.escape(t.lower())}(?![a-z0-9])', searchable)
                        if t.isascii()
                        else t.lower() in searchable
                    )
                    for t in terms
                ):
                    missing_blocks.append(idx + 1)

            if missing_blocks:
                excluded_papers.append({
                    "paper_id": pid,
                    "title": str(paper.get("title", ""))[:100],
                    "missing_and_blocks": missing_blocks,
                })
            else:
                included_count += 1

        requires_dual_path = len(excluded_papers) > 0
        return {
            "and_blocks_count": len(blocks),
            "total_checked": len(foundational_papers or []),
            "included_count": included_count,
            "excluded_count": len(excluded_papers),
            "excluded_papers": excluded_papers,
            "requires_complementary_dual_path": requires_dual_path,
            "recommendation": (
                "Pair 3-block clinical AND query with 2-block build_foundational_complementary_query + citation snowballing."
                if requires_dual_path
                else "All checked foundational papers satisfy the primary Boolean query."
            ),
        }

    @classmethod
    def to_europe_pmc_query(cls, pubmed_query: str) -> str:
        """Converts PubMed-tagged Boolean query into Europe PMC syntax."""
        q = str(pubmed_query or "").strip()
        if not q:
            return ""
        q = re.sub(r'"([^"]+)"\s*\[MeSH\s*Terms\]', r'MESH:"\1"', q, flags=re.IGNORECASE)
        q = re.sub(r'"([^"]+)"\s*\[Title/Abstract\]', r'(TITLE:"\1" OR ABSTRACT:"\1")', q, flags=re.IGNORECASE)
        q = re.sub(r'\[(?:MeSH\s*Terms|MeSH|Title/Abstract|tiab|Publication\s*Type|pt|tw|All\s*Fields)\]', '', q, flags=re.IGNORECASE)
        return re.sub(r'\s{2,}', ' ', q).strip()

    @classmethod
    def to_scopus_wos_portable_query(cls, pubmed_query: str, target_db: str = "scopus") -> str:
        """
        Strips PubMed-specific field tags ([MeSH Terms], [tiab], [pt], etc.) and
        wraps parenthesized Boolean clauses with Scopus TITLE-ABS-KEY(...) or
        Web of Science TS=(...) field tags.
        """
        portable = re.sub(
            r'\[(?:MeSH\s*Terms|MeSH|Title/Abstract|tiab|Publication\s*Type|pt|tw|All\s*Fields)\]',
            '',
            pubmed_query or "",
            flags=re.IGNORECASE,
        )
        portable = re.sub(r'\s{2,}', ' ', portable).strip()
        if not portable:
            return ""
        db = (target_db or "scopus").strip().lower()
        if db in ("wos", "web_of_science", "webofscience"):
            return f"TS=({portable})"
        return f"TITLE-ABS-KEY({portable})"

    @classmethod
    def validate_cross_database_portability(cls, query: str) -> Dict[str, Any]:
        """
        Validates Boolean syntax portability across PubMed, Scopus, and Web of Science:
        1. Balanced parentheses.
        2. Explicit Boolean operator between adjacent parenthesized blocks.
        3. Every AND block contains >= 1 non-MeSH free-text keyword for non-MeSH databases.
        """
        q = (query or "").strip()
        issues: List[str] = []

        depth = 0
        for ch in q:
            if ch == "(":
                depth += 1
            elif ch == ")":
                depth -= 1
                if depth < 0:
                    issues.append("UNBALANCED_CLOSING_PARENTHESIS")
                    break
        if depth > 0:
            issues.append("UNBALANCED_OPEN_PARENTHESIS")

        if re.search(r'\)\s+\(', q):
            issues.append("MISSING_EXPLICIT_BOOLEAN_OPERATOR_BETWEEN_BLOCKS")

        quoted_phrases = [seg for idx, seg in enumerate(q.split('"')) if idx % 2 == 1]
        if any("(" in phr or ")" in phr for phr in quoted_phrases):
            issues.append("PARENTHESES_INSIDE_QUOTED_PHRASE")

        blocks = cls._split_top_level_and_blocks(q)
        if len(blocks) > 3:
            issues.append(f"EXCESS_AND_BLOCKS_OVER_CONSTRAINED_{len(blocks)}_GT_3")
        proprietary_code_re = re.compile(r'^[A-Za-z]{2,6}[-_]?\d{2,5}[A-Za-z0-9\-]*$')
        for idx, blk in enumerate(blocks, 1):
            parts = re.split(r'\bOR\b', blk, flags=re.IGNORECASE)
            has_free_text = any(
                not re.search(r'\[MeSH(?:\s*Terms)?\]', p, re.IGNORECASE)
                and bool(re.search(r'[A-Za-z0-9\u0600-\u06FF]{2,}', re.sub(r'\[[^\]]+\]', '', p)))
                for p in parts
            )
            if not has_free_text:
                issues.append(f"MESH_ONLY_BLOCK_{idx}_NOT_PORTABLE_TO_SCOPUS_WOS")

            raw_tokens = [
                re.sub(r'\[[^\]]+\]', '', p).strip(' "\'()*')
                for p in parts
            ]
            non_empty_tokens = [t for t in raw_tokens if t]
            if non_empty_tokens and all(proprietary_code_re.match(t) for t in non_empty_tokens):
                issues.append(f"PROPRIETARY_CODE_BIAS_RISK_BLOCK_{idx}")

        return {
            "is_portable": len(issues) == 0,
            "issues": issues,
            "and_blocks_count": len(blocks),
            "scopus_wos_portable_query": cls.to_scopus_wos_portable_query(q),
        }

    @classmethod
    def audit_sec11_to_sec13_query_coverage(
        cls,
        sec11_text: str,
        sec13_query: str,
    ) -> Dict[str, Any]:
        """
        Section 11 <-> Section 13 Parity Gate:
        Extracts English domain/variable tokens from Section 11 variable table rows
        (excluding generic methodology stopwords) and verifies coverage in Section 13's
        search query so newly added variable axes are reflected in search blocks.
        """
        query_low = (sec13_query or "").lower()
        _unit_and_stat_stopwords = {
            "mg", "ml", "ug", "um", "mm", "nm", "dl", "mmol", "sd", "iqr", "sem",
            "spss", "stata", "prism", "ecrf", "his", "bmi", "age", "sex",
        }
        row_tokens: List[str] = []
        for line in (sec11_text or "").splitlines():
            ln = line.strip()
            if not ln.startswith("|") or set(ln.replace("|", "").replace("-", "").replace(":", "").strip()) == set():
                continue
            if "نام متغیر" in ln and "نقش متغیر" in ln:
                continue
            for tok in re.findall(r'\b[A-Za-z][A-Za-z0-9_\-\*]{2,}\b', ln):
                tl = tok.lower()
                if tl in _unit_and_stat_stopwords:
                    continue
                if cls._is_valid_query_token(tok) and tl not in row_tokens:
                    row_tokens.append(tl)

        uncovered = [t for t in row_tokens if t.rstrip("*") not in query_low]
        return {
            "is_covered": len(uncovered) == 0,
            "sec11_domain_tokens": row_tokens,
            "uncovered_tokens": uncovered,
        }

    @classmethod
    def audit_dual_path_block_symmetry(
        cls,
        path1_query: str,
        path2_query: str,
    ) -> Dict[str, Any]:
        """
        Symmetrical Platform/Exposure Block Inheritance Audit:
        Verifies that Block 1 (core platform/intervention/exposure) of the complementary
        Path 2 query inherits all free-text/platform terms declared in Block 1 of Path 1
        unless explicitly narrowed.
        """
        def _extract_block1_terms(q: str) -> List[str]:
            blocks = cls._split_top_level_and_blocks(q or "")
            if not blocks:
                return []
            blk1 = re.sub(r'\[[^\]]+\]', '', blocks[0])
            blk1 = re.sub(r'\b(?:AND|OR|NOT)\b', '|', blk1, flags=re.IGNORECASE)
            terms = []
            for raw in blk1.split('|'):
                tok = raw.strip(' "\'()*').lower()
                if tok and len(tok) >= 2 and tok not in terms:
                    terms.append(tok)
            return terms

        p1_terms = _extract_block1_terms(path1_query)
        p2_terms = _extract_block1_terms(path2_query)
        p2_joined = " ".join(p2_terms)
        missing = [t for t in p1_terms if t not in p2_terms and t.rstrip("*") not in p2_joined]
        return {
            "is_symmetrical": len(missing) == 0,
            "path1_block1_terms": p1_terms,
            "path2_block1_terms": p2_terms,
            "missing_block1_terms": missing,
            "missing_from_path2_block1": missing,
        }


def main(argv: Optional[List[str]] = None) -> int:
    import argparse
    import json
    parser = argparse.ArgumentParser(description="Zero-Token MeSH Query Expander CLI")
    parser.add_argument("--topic", required=True, help="Research topic")
    parser.add_argument("--keywords", nargs="*", default=[], help="Optional keywords list")
    parser.add_argument("--json", action="store_true", help="Emit JSON output")
    args = parser.parse_args(argv)

    t1 = MeSHQueryExpander.build_tier1_precision_mesh_query(args.topic, args.keywords or None)
    t2 = MeSHQueryExpander.build_tier2_fallback_query(args.topic, args.keywords or None)
    found = MeSHQueryExpander.build_foundational_complementary_query(args.topic, args.keywords or None)
    epmc = MeSHQueryExpander.to_europe_pmc_query(t1)
    scopus = MeSHQueryExpander.to_scopus_wos_portable_query(t1, target_db="scopus")
    wos = MeSHQueryExpander.to_scopus_wos_portable_query(t1, target_db="wos")
    payload = {
        "tier1_mesh_query": t1,
        "tier2_fallback_query": t2,
        "foundational_complementary_query": found,
        "europe_pmc_query": epmc,
        "scopus_portable_query": scopus,
        "wos_portable_query": wos,
        "last_query_warnings": list(getattr(MeSHQueryExpander, "last_query_warnings", []) or []),
    }
    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        for k, v in payload.items():
            print(f"{k}: {v}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

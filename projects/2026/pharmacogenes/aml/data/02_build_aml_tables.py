#!/usr/bin/env python3
"""
Steps 2 & 3: Filter BEATAML1.0-COHORT clinical data, produce Table 1 (clinical_aml.csv)
and selection_audit.csv, batch-download STAR - Counts expression files ONLY for selected
patients with strict MD5 verification, and assemble full raw counts matrix
(counts_aml.parquet) + gene annotation table (genes_aml.csv).

Strictly writes all outputs inside "aml/".
Reads reference panel list (read-only) from "../panel_sources.csv".
"""

from __future__ import annotations

import hashlib
import io
import json
import re
import sys
import tarfile
import time
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import requests

# Ensure UTF-8 stdout on Windows terminals
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

SCRIPT_DIR = Path(__file__).resolve().parent
AML_DIR = SCRIPT_DIR.parent
WORKSPACE_DIR = AML_DIR.parent

RAW_DIR = SCRIPT_DIR / "raw"
STAR_DIR = RAW_DIR / "star_counts"
PROC_DIR = SCRIPT_DIR / "processed"
STAR_DIR.mkdir(parents=True, exist_ok=True)
PROC_DIR.mkdir(parents=True, exist_ok=True)

PANEL_SOURCES_PATH = WORKSPACE_DIR / "panel_sources.csv"
GDC_DATA_URL = "https://api.gdc.cancer.gov/data"

SESSION = requests.Session()
SESSION.headers.update({"User-Agent": "AML-Anthracycline-Pipeline/1.0"})

# These patterns identify induction-type regimens in an unordered treatment history.
# The registry cannot establish the exact line on which each agent was administered.
INDUCTION_PATTERNS = [
    ("7+3", r"7\+3"),
    ("3+7", r"3\+7"),
    ("5+2", r"5\+2"),
    ("CPX-351", r"cpx-351"),
    ("Vyxeos", r"vyxeos"),
    ("Idarubicin and Cytarabine", r"idarubicin and cytarabine"),
    ("ADE", r"ade \("),
    ("Cytarabine, Daunorubicin, and Etoposide", r"cytarabine, daunorubicin, and etoposide"),
    ("SWOG S1203 (7+3 +/- Vorinostat)", r"swog s1203"),
    ("SWOG S0919 / S0919 Trial", r"(?:swog )?s0919"),
    ("E7070, Idarubicin, Cytarabine", r"e7070,\s*idarubicin"),
    ("Cladribine, Cytarabine, Idarubicin", r"cladribine,\s*cytarabine,\s*idarubicin"),
    ("COG-AAML", r"cog-aaml"),
]
REGIMEN_PATTERN = "|".join(f"(?:{p})" for _, p in INDUCTION_PATTERNS)

SPECIMEN_PRIORITY = {
    "Bone Marrow Aspirate": 0,
    "Peripheral Blood": 1,
    "Leukapheresis": 2,
}

VALID_ELN_CLASSES = {"Favorable", "Intermediate", "Adverse"}
STAR_SUMMARY_ROWS = {"N_unmapped", "N_multimapping", "N_noFeature", "N_ambiguous"}


def md5_file(path: Path) -> str:
    h = hashlib.md5()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def match_regimens_and_drugs(regimen_str: Any) -> tuple[str, str]:
    """Return semicolon-joined matched regimens and specific drug names."""
    if pd.isna(regimen_str):
        return "", ""
    parts = [p.strip() for p in str(regimen_str).split("|") if p.strip()]
    matched_regs = [p for p in parts if re.search(REGIMEN_PATTERN, p, flags=re.IGNORECASE)]

    drugs: list[str] = []
    joined = " | ".join(matched_regs).lower()
    if "idarubicin" in joined or "ida/ara" in joined:
        drugs.append("Idarubicin")
    if "daunorubicin" in joined or "cpx-351" in joined or "vyxeos" in joined:
        drugs.append("Daunorubicin")
    if "mitoxantrone" in joined:
        drugs.append("Mitoxantrone")
    if "doxorubicin" in joined:
        drugs.append("Doxorubicin")
    if "epirubicin" in joined:
        drugs.append("Epirubicin")
    if not drugs and "swog s1203" in joined:
        drugs.append("Idarubicin/Daunorubicin (7+3 SWOG S1203)")

    return " | ".join(matched_regs), "; ".join(drugs)


def parse_numeric_with_inequality(series: pd.Series) -> pd.Series:
    """Parse clinical numeric strings such as '>90' or '>95' cleanly to float (preserving NaN)."""
    cleaned = series.apply(
        lambda x: re.sub(r"^[><~=\s]+", "", str(x).strip()) if pd.notna(x) else np.nan
    )
    return pd.to_numeric(cleaned, errors="coerce")


def build_clinical_table() -> tuple[pd.DataFrame, pd.DataFrame]:
    """Step 2: Filter cohort, generate selection_audit.csv and clinical_aml.csv."""
    print("=" * 90)
    print("STEP 2: CLINICAL FILTERING & SELECTION AUDIT (BEATAML1.0-COHORT)")
    print("=" * 90)

    files_hits = json.loads((RAW_DIR / "files.json").read_text(encoding="utf-8"))
    gdc_clin = pd.read_csv(RAW_DIR / "clinical.tsv", sep="\t", low_memory=False)
    gdc_clin["cases.submitter_id"] = gdc_clin["cases.submitter_id"].astype(str).str.strip()
    sup = pd.read_excel(RAW_DIR / "supplement_beataml_wv1to4_clinical.xlsx", sheet_name="summary")

    # Build file-level table from GDC files.json
    file_rows = []
    for f in files_hits:
        fname = f.get("file_name", "")
        # Enforce strict STAR - Counts augmented file type (no FPKM-UQ, miRNA, methylation)
        if not fname.endswith(".rna_seq.augmented_star_gene_counts.tsv"):
            raise RuntimeError(f"Unexpected non-STAR-Counts file in files.json: {fname}")
        for c in f.get("cases", []):
            for s in c.get("samples", []) or [{}]:
                file_rows.append(
                    {
                        "file_id": f.get("file_id"),
                        "file_name": fname,
                        "file_size": f.get("file_size"),
                        "md5sum": f.get("md5sum"),
                        "access": f.get("access"),
                        "case_id": c.get("case_id"),
                        "patient_id": str(c.get("submitter_id")).strip(),
                        "sample_id": s.get("sample_id"),
                        "sample_submitter_id": str(s.get("submitter_id")).strip(),
                        "sample_type": s.get("sample_type"),
                        "tissue_type": s.get("tissue_type"),
                        "gdc_tumor_descriptor": s.get("tumor_descriptor"),
                    }
                )
    df = pd.DataFrame(file_rows)
    df["_rna_tok"] = df["sample_submitter_id"].apply(lambda x: re.sub(r"^(sm-|aq-)", "", x))

    sup = sup.copy()
    sup["_rna_key"] = sup["dbgap_rnaseq_sample"].apply(lambda x: str(x).strip() if pd.notna(x) else None)
    sup["_subj_key"] = sup["dbgap_subject_id"].apply(
        lambda x: str(int(x)) if pd.notna(x) and isinstance(x, (int, float)) else (str(x).strip() if pd.notna(x) else None)
    )

    df = df.merge(sup, left_on="_rna_tok", right_on="_rna_key", how="left")
    df = df.merge(
        gdc_clin[
            [
                "cases.submitter_id",
                "diagnoses.primary_diagnosis",
                "diagnoses.morphology",
                "diagnoses.eln_risk_classification",
                "demographic.vital_status",
            ]
        ],
        left_on="patient_id",
        right_on="cases.submitter_id",
        how="left",
    )

    audit: list[dict[str, Any]] = []

    def log_step(step_num: int, name: str, cur_df: pd.DataFrame, prev_files: int, prev_pats: int, notes: str) -> tuple[int, int]:
        n_f = len(cur_df)
        n_p = cur_df["patient_id"].nunique()
        audit.append(
            {
                "step": step_num,
                "filter_name": name,
                "files_remaining": n_f,
                "files_removed": prev_files - n_f,
                "patients_remaining": n_p,
                "patients_removed": prev_pats - n_p,
                "notes": notes,
            }
        )
        print(
            f"  [Step 2.{step_num}] {name:52s} | files: {n_f:3d} (-{prev_files - n_f:3d}) | "
            f"patients: {n_p:3d} (-{prev_pats - n_p:3d})"
        )
        return n_f, n_p

    nf, npat = len(df), df["patient_id"].nunique()
    nf, npat = log_step(
        0,
        "Initial GDC STAR - Counts registry (files.json)",
        df,
        nf,
        npat,
        "All open-access augmented_star_gene_counts.tsv files in BEATAML1.0-COHORT",
    )

    # 1. Tumor samples only (exclude Normal / Control Analyte)
    df = df[df["tissue_type"] == "Tumor"].copy()
    # Assert 100% 1-to-1 patient ID agreement between GDC and Beat AML supplement
    assert df["_subj_key"].notna().all(), "Some Tumor STAR-Counts files did not match Beat AML supplement!"
    assert (df["patient_id"] == df["_subj_key"]).all(), "Patient ID mismatch between GDC and supplement!"
    nf, npat = log_step(
        1,
        "Tumor samples only (exclude Normal / Control)",
        df,
        nf,
        npat,
        "tissue_type == 'Tumor'; 100% 1-to-1 match with supplement dbgap_rnaseq_sample & dbgap_subject_id",
    )

    # 2. Initial diagnosis samples
    df = df[df["specimenGroups"].fillna("").str.strip() == "Initial Acute Leukemia Diagnosis"].copy()
    nf, npat = log_step(
        2,
        "Initial acute leukemia diagnosis",
        df,
        nf,
        npat,
        "specimenGroups == 'Initial Acute Leukemia Diagnosis'",
    )

    # 3. Deterministic deduplication: 1 sample per patient
    df["_spec_prio"] = df["specimenType"].map(SPECIMEN_PRIORITY).fillna(99).astype(int)
    df["_time_rel"] = pd.to_numeric(df["timeOfSampleCollectionRelativeToInclusion"], errors="coerce").fillna(999999.0)
    dups_before = df[df.duplicated("patient_id", keep=False)].sort_values(
        ["patient_id", "_time_rel", "_spec_prio", "sample_submitter_id", "file_id"]
    )
    if not dups_before.empty:
        print("    Deterministic deduplication of duplicate patients:")
        for pid, grp in dups_before.groupby("patient_id"):
            chosen = grp.iloc[0]
            dropped = grp.iloc[1:]
            print(
                f"      patient {pid}: KEEP {chosen['sample_submitter_id']} ({chosen['specimenType']}, "
                f"day={chosen['_time_rel']}) | DROP {list(dropped['sample_submitter_id'])}"
            )
    df = (
        df.sort_values(["patient_id", "_time_rel", "_spec_prio", "sample_submitter_id", "file_id"])
        .drop_duplicates(subset=["patient_id"], keep="first")
        .copy()
    )
    nf, npat = log_step(
        3,
        "Deduplicate to 1 sample per patient (deterministic)",
        df,
        nf,
        npat,
        "Rule: min(timeOfSampleCollectionRelativeToInclusion) -> BM > PB > Leukapheresis -> sample_submitter_id -> file_id",
    )

    # 4. Exclude non-AML ambiguous lineage
    df = df[
        df["dxAtSpecimenAcquisition"].fillna("").str.strip()
        == "ACUTE MYELOID LEUKAEMIA (AML) AND RELATED PRECURSOR NEOPLASMS"
    ].copy()
    nf, npat = log_step(
        4,
        "Confirmed AML diagnosis (exclude Ambiguous Lineage)",
        df,
        nf,
        npat,
        "dxAtSpecimenAcquisition == 'ACUTE MYELOID LEUKAEMIA (AML) AND RELATED PRECURSOR NEOPLASMS'",
    )

    # 5. Exclude APL / FAB M3
    is_apl = (
        df["specificDxAtAcquisition"].fillna("").str.contains("promyelocytic", case=False)
        | df["consensusAMLFusions"].fillna("").str.contains("PML-RARA", case=False)
        | (df["fabBlastMorphology"].fillna("").str.strip().str.upper() == "M3")
        | df["diagnoses.morphology"].fillna("").str.contains("9866", case=False)
        | df["diagnoses.primary_diagnosis"].fillna("").str.contains("promyelocytic", case=False)
    )
    df = df[~is_apl].copy()
    nf, npat = log_step(
        5,
        "Exclude APL / FAB M3 (PML-RARA / 9866/3)",
        df,
        nf,
        npat,
        "Excluded acute promyelocytic leukemia because of its distinct treatment protocols.",
    )

    # 6. Exclude pediatric (<18) and missing age
    age_num = pd.to_numeric(df["ageAtDiagnosis"], errors="coerce")
    df = df[age_num >= 18].copy()
    nf, npat = log_step(
        6,
        "Adult patients only (ageAtDiagnosis >= 18)",
        df,
        nf,
        npat,
        "Excluded pediatric (<18 years) and missing-age cases",
    )

    # 7. Anthracycline induction pattern in the treatment history
    matched_info = df["cumulativeTreatmentRegimens"].apply(match_regimens_and_drugs)
    df["matched_regimens"] = [x[0] for x in matched_info]
    df["anthracycline_drugs"] = [x[1] for x in matched_info]
    df = df[df["matched_regimens"] != ""].copy()
    nf, npat = log_step(
        7,
        "Anthracycline induction pattern in the treatment history",
        df,
        nf,
        npat,
        "Regimens: 7+3/3+7/5+2 (Idarubicin/Daunorubicin), CPX-351/Vyxeos, ADE, Idarubicin+Cytarabine, SWOG S1203, S0919, COG-AAML; excludes salvage-only anthracycline/mitoxantrone",
    )

    # 8. Valid OS (Alive/Dead and overallSurvival > 0)
    os_time = pd.to_numeric(df["overallSurvival"], errors="coerce")
    valid_os = df["vitalStatus"].isin(["Alive", "Dead"]) & (os_time > 0)
    df = df[valid_os].copy()
    nf, npat = log_step(
        8,
        "Valid OS (vitalStatus in Alive/Dead & time > 0)",
        df,
        nf,
        npat,
        "Endpoint: overallSurvival in days from AML diagnosis; event: 1=Dead, 0=Alive",
    )

    # Sort deterministically by patient_id (Step 4 requirement)
    df = df.sort_values("patient_id").reset_index(drop=True)

    # Build clean Table 1 (NO imputation and NO log2 transform at Step 2!)
    eln_clean = df["ELN2017"].apply(lambda x: x if x in VALID_ELN_CLASSES else np.nan)
    sex_binary = df["consensus_sex"].map({"Male": 1, "Female": 0})
    assert sex_binary.notna().all(), "Unexpected values in consensus_sex!"

    clinical_aml = pd.DataFrame(
        {
            "patient_id": df["patient_id"].astype(str),
            "time": pd.to_numeric(df["overallSurvival"], errors="raise").astype(float),
            "event": (df["vitalStatus"] == "Dead").astype(int),
            "age": pd.to_numeric(df["ageAtDiagnosis"], errors="raise").astype(float),
            "sex": sex_binary.astype(int),
            "eln_risk": eln_clean,
            "bm_blasts": parse_numeric_with_inequality(df["%.Blasts.in.BM"]),
            "wbc": parse_numeric_with_inequality(df["wbcCount"]),
            # Traceability & clinical metadata columns (excluded from Cox model predictors)
            "sex_label": df["consensus_sex"].astype(str),
            "eln_risk_raw": df["ELN2017"].astype(str),
            "vital_status_raw": df["vitalStatus"].astype(str),
            "cause_of_death": df["causeOfDeath"].fillna("NA").astype(str),
            "time_unit": "days",
            "time_origin": "AML_diagnosis",
            "specimen_type": df["specimenType"].astype(str),
            "gdc_sample_type": df["sample_type"].astype(str),
            "gdc_tumor_descriptor": df["gdc_tumor_descriptor"].astype(str),
            "is_denovo": df["isDenovo"].astype(str),
            "is_transformed": df["isTransformed"].astype(str),
            "specific_diagnosis": df["specificDxAtAcquisition"].astype(str),
            "anthracycline_drugs": df["anthracycline_drugs"].astype(str),
            "matched_regimens": df["matched_regimens"].astype(str),
            "cumulative_treatment_regimens": df["cumulativeTreatmentRegimens"].astype(str),
            "sample_submitter_id": df["sample_submitter_id"].astype(str),
            "case_id": df["case_id"].astype(str),
            "file_id": df["file_id"].astype(str),
            "file_name": df["file_name"].astype(str),
            "md5sum": df["md5sum"].astype(str),
        }
    )

    assert len(clinical_aml) == clinical_aml["patient_id"].nunique(), "Duplicate patient_id in clinical_aml!"
    assert (clinical_aml["time"] > 0).all(), "Non-positive OS time in clinical_aml!"
    assert set(clinical_aml["event"].unique()) <= {0, 1}, "Invalid event encoding!"
    assert set(clinical_aml["eln_risk"].dropna().unique()) == VALID_ELN_CLASSES, "Unexpected eln_risk classes!"

    audit_df = pd.DataFrame(audit)
    clinical_path = PROC_DIR / "clinical_aml.csv"
    audit_path = PROC_DIR / "selection_audit.csv"
    clinical_aml.to_csv(clinical_path, index=False)
    audit_df.to_csv(audit_path, index=False)

    print(f"\nSaved Table 1: {clinical_path} | shape={clinical_aml.shape}")
    print(f"Saved audit  : {audit_path} | shape={audit_df.shape}")
    print(
        f"Events summary: n={len(clinical_aml)}, deaths={int(clinical_aml['event'].sum())} "
        f"({100.0 * clinical_aml['event'].mean():.1f}%), alive={int((clinical_aml['event'] == 0).sum())}"
    )
    print(
        f"OS (days): min={clinical_aml['time'].min():.0f}, median={clinical_aml['time'].median():.1f}, "
        f"max={clinical_aml['time'].max():.0f}"
    )
    print("\nMissing values in baseline clinical predictors (NO imputation at Step 2):")
    for col in ["age", "sex", "eln_risk", "bm_blasts", "wbc"]:
        n_miss = int(clinical_aml[col].isna().sum())
        print(f"  {col:12s}: missing={n_miss:2d} / {len(clinical_aml)} ({100.0 * n_miss / len(clinical_aml):.1f}%)")
    print(f"eln_risk distribution (including NaN): {clinical_aml['eln_risk'].fillna('NA').value_counts().to_dict()}")
    print(
        f"wbc raw summary: median={clinical_aml['wbc'].median():.2f}, p95={clinical_aml['wbc'].quantile(0.95):.2f}, "
        f"max={clinical_aml['wbc'].max():.2f}, skew={clinical_aml['wbc'].skew():.2f}"
    )

    return clinical_aml, audit_df


def download_star_counts(clinical_aml: pd.DataFrame, batch_size: int = 45) -> dict[str, Path]:
    """Step 3a: Batch-download STAR - Counts files from GDC /data ONLY for selected patients + MD5 verify."""
    print("\n" + "=" * 90)
    print("STEP 3a: BATCH DOWNLOAD STAR - COUNTS FILES FROM GDC WITH MD5 VERIFICATION")
    print("=" * 90)

    expected_by_fname: dict[str, tuple[str, str]] = {}
    file_path_by_pid: dict[str, Path] = {}
    to_download: list[tuple[str, str, str, str]] = []  # (patient_id, file_id, file_name, md5sum)

    already_ok = 0
    for _, row in clinical_aml.iterrows():
        pid = row["patient_id"]
        fid = row["file_id"]
        fname = row["file_name"]
        expected_md5 = row["md5sum"]
        assert Path(fname).name == fname and fname.endswith(".rna_seq.augmented_star_gene_counts.tsv"), f"Invalid file type: {fname}"
        dest = STAR_DIR / fname
        expected_by_fname[fname] = (fid, expected_md5)
        file_path_by_pid[pid] = dest

        if dest.exists() and md5_file(dest) == expected_md5:
            already_ok += 1
        else:
            to_download.append((pid, fid, fname, expected_md5))

    print(
        f"Total selected files: {len(clinical_aml)} | already cached & MD5-valid: {already_ok} | "
        f"to download: {len(to_download)}"
    )

    # Batch download via POST /data (returns tar.gz archive of requested file_ids)
    for start in range(0, len(to_download), batch_size):
        batch = to_download[start : start + batch_size]
        batch_ids = [x[1] for x in batch]
        batch_idx = start // batch_size + 1
        total_batches = (len(to_download) + batch_size - 1) // batch_size
        print(f"  Downloading batch {batch_idx}/{total_batches} ({len(batch_ids)} files)...")

        success = False
        for attempt in range(1, 4):
            try:
                resp = SESSION.post(GDC_DATA_URL, json={"ids": batch_ids}, timeout=300)
                resp.raise_for_status()
                content = resp.content
                if len(batch_ids) == 1 and not (content[:2] == b"\x1f\x8b" or b"ustar" in content[:512]):
                    # Single-file raw response
                    _, _, fname, _ = batch[0]
                    (STAR_DIR / fname).write_bytes(content)
                else:
                    # Tar or tar.gz archive
                    with tarfile.open(fileobj=io.BytesIO(content), mode="r:*") as tf:
                        extracted = 0
                        for member in tf.getmembers():
                            if not member.isfile():
                                continue
                            base_name = Path(member.name).name
                            if base_name in expected_by_fname:
                                fobj = tf.extractfile(member)
                                if fobj is not None:
                                    (STAR_DIR / base_name).write_bytes(fobj.read())
                                    extracted += 1
                        print(f"    -> Extracted {extracted}/{len(batch_ids)} STAR-Counts TSV files")
                success = True
                break
            except Exception as exc:
                print(f"    [Retry {attempt}/3] Batch {batch_idx} error: {exc}")
                time.sleep(3 * attempt)

        if not success:
            raise RuntimeError(f"Failed to download batch {batch_idx} after 3 attempts!")

    # Strict MD5 verification for ALL selected files
    print("Verifying MD5 checksums for all selected STAR - Counts files...")
    md5_verified = 0
    for _, row in clinical_aml.iterrows():
        fname = row["file_name"]
        expected_md5 = row["md5sum"]
        dest = STAR_DIR / fname
        if not dest.exists():
            # Fallback individual download if somehow omitted from tar
            print(f"  [Fallback GET] Missing {fname}, fetching individually...")
            r = SESSION.get(f"{GDC_DATA_URL}/{row['file_id']}", timeout=180)
            r.raise_for_status()
            dest.write_bytes(r.content)
        actual_md5 = md5_file(dest)
        if actual_md5 != expected_md5:
            raise RuntimeError(
                f"MD5 MISMATCH for {fname} (patient {row['patient_id']}): "
                f"expected={expected_md5}, actual={actual_md5}"
            )
        md5_verified += 1

    print(f"[VERIFIED] MD5 checksums matched for {md5_verified}/{len(clinical_aml)} (100.0%) files!")
    return file_path_by_pid


def assemble_counts_matrix(clinical_aml: pd.DataFrame, file_path_by_pid: dict[str, Path]) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Step 3b: Assemble full raw unstranded counts matrix, check Ensembl IDs vs panel_sources.csv,
    align 1-to-1 with clinical_aml.csv, and save counts_aml.parquet & genes_aml.csv.
    """
    print("\n" + "=" * 90)
    print("STEP 3b: ASSEMBLE FULL RAW COUNTS MATRIX & CHECK ENSEMBL ID MAPPING")
    print("=" * 90)

    patient_ids = clinical_aml["patient_id"].tolist()
    ref_genes: pd.DataFrame | None = None
    count_arrays: dict[str, np.ndarray] = {}

    for i, pid in enumerate(patient_ids):
        fpath = file_path_by_pid[pid]
        df_i = pd.read_csv(
            fpath,
            sep="\t",
            comment="#",
            usecols=["gene_id", "gene_name", "gene_type", "unstranded"],
            low_memory=False,
        )
        # Drop STAR summary rows (N_unmapped, N_multimapping, N_noFeature, N_ambiguous)
        df_i = df_i[~df_i["gene_id"].isin(STAR_SUMMARY_ROWS)].reset_index(drop=True)
        assert not df_i["gene_id"].str.startswith("N_").any(), f"Remaining N_* row in {fpath.name}"

        if ref_genes is None:
            ref_genes = df_i[["gene_id", "gene_name", "gene_type"]].copy()
        else:
            if not df_i["gene_id"].equals(ref_genes["gene_id"]):
                # Reindex to match ref_genes order if needed
                df_i = df_i.set_index("gene_id").loc[ref_genes["gene_id"]].reset_index()

        vals = df_i["unstranded"].to_numpy()
        assert np.issubdtype(vals.dtype, np.integer), f"Non-integer counts in {fpath.name}: {vals.dtype}"
        assert (vals >= 0).all(), f"Negative counts in {fpath.name}"
        count_arrays[pid] = vals.astype(np.int64)

        if (i + 1) % 50 == 0 or (i + 1) == len(patient_ids):
            print(f"  Parsed {i + 1}/{len(patient_ids)} STAR - Counts files...")

    assert ref_genes is not None
    counts_df = pd.DataFrame(count_arrays, index=ref_genes["gene_id"].values)
    counts_df.index.name = "gene_id"

    # Check & deduplicate duplicate gene_ids (by max sum of counts if any)
    n_dup_gid = int(counts_df.index.duplicated().sum())
    print(f"Raw assembled matrix shape: {counts_df.shape} | duplicate versioned gene_ids: {n_dup_gid}")
    if n_dup_gid > 0:
        row_sums = counts_df.sum(axis=1)
        keep_mask = (
            pd.DataFrame({"gene_id": counts_df.index, "sum": row_sums.values})
            .sort_values(["gene_id", "sum"], ascending=[True, False])
            .drop_duplicates("gene_id", keep="first")
            .index
        )
        counts_df = counts_df.iloc[keep_mask]
        ref_genes = ref_genes.iloc[keep_mask].reset_index(drop=True)
        print(f"After deduplicating versioned gene_ids by max sum: {counts_df.shape}")

    # Build gene annotation table
    genes_df = ref_genes.copy()
    genes_df["ensembl_id"] = genes_df["gene_id"].str.replace(r"\.\d+$", "", regex=True)
    genes_df["total_counts"] = counts_df.sum(axis=1).values
    genes_df["n_patients_ge10"] = (counts_df >= 10).sum(axis=1).values

    # Check unversioned Ensembl ID duplicates (typically PAR_Y genes in GENCODE v36)
    n_dup_ens = int(genes_df["ensembl_id"].duplicated().sum())
    print(f"Unversioned ensembl_id duplicates (e.g. PAR_Y): {n_dup_ens}")

    # Verify exact 1-to-1 patient_id alignment between Table 1 and Table 2
    assert list(clinical_aml["patient_id"]) == list(counts_df.columns), (
        "CRITICAL: clinical_aml patient_id order does not match counts_aml columns!"
    )
    print(
        f"[ASSERT PASSED] list(clinical_aml['patient_id']) == list(counts_aml.columns) "
        f"({len(counts_df.columns)} patients in identical sorted order)"
    )

    # Check correspondence with reference panel_sources.csv (DOX, GSH, OXPHOS; excluding RTX)
    ps = pd.read_csv(PANEL_SOURCES_PATH)
    ps_aml = ps[ps["panel"].isin(["DOX", "GSH", "OXPHOS"])].copy()
    matrix_gids = set(genes_df["gene_id"])
    matrix_ens = set(genes_df["ensembl_id"])

    print("\nChecking Ensembl ID (GRCh38) correspondence with panel_sources.csv (excluding RTX):")
    for panel_name in ["DOX", "GSH", "OXPHOS"]:
        sub = ps_aml[ps_aml["panel"] == panel_name]
        mapped_sub = sub[sub["status"] == "mapped"]
        exact_gid_hits = mapped_sub["gene_id"].isin(matrix_gids).sum()
        unver_ens_hits = mapped_sub["ensembl_id"].isin(matrix_ens).sum()
        unmapped_rows = sub[sub["status"] != "mapped"]
        print(
            f"  Panel {panel_name:6s}: total_rows={len(sub):3d} | status=='mapped'={len(mapped_sub):3d} | "
            f"exact gene_id match={exact_gid_hits:3d}/{len(mapped_sub):3d} | "
            f"unversioned ensembl_id match={unver_ens_hits:3d}/{len(mapped_sub):3d} | "
            f"unmapped_in_ref={len(unmapped_rows)}"
        )
        if exact_gid_hits < len(mapped_sub):
            missing_gids = mapped_sub[~mapped_sub["gene_id"].isin(matrix_gids)][
                ["symbol", "ensembl_id", "gene_id"]
            ].to_dict("records")
            print(f"    Missing exact gene_id in AML matrix: {missing_gids}")

    # Check if any mapped panel gene hits a duplicated unversioned ensembl_id
    mapped_all = ps_aml[ps_aml["status"] == "mapped"]
    dup_ens_set = set(genes_df.loc[genes_df["ensembl_id"].duplicated(keep=False), "ensembl_id"])
    panel_in_dup_ens = mapped_all[mapped_all["ensembl_id"].isin(dup_ens_set)]
    print(f"Mapped panel genes overlapping unversioned ensembl_id duplicates (PAR_Y): {len(panel_in_dup_ens)}")

    # Save full matrix (all ~60,660 genes intact!) in compressed Parquet + gene annotation CSV
    counts_path = PROC_DIR / "counts_aml.parquet"
    genes_path = PROC_DIR / "genes_aml.csv"
    counts_df.to_parquet(counts_path, compression="snappy")
    genes_df.to_csv(genes_path, index=False)

    # Read back parquet to verify integrity and exact alignment
    counts_check = pd.read_parquet(counts_path)
    assert counts_check.shape == counts_df.shape, "Parquet round-trip shape mismatch!"
    assert list(clinical_aml["patient_id"]) == list(counts_check.columns), "Parquet column order mismatch!"
    assert list(genes_df["gene_id"]) == list(counts_check.index), "Parquet gene_id index mismatch!"
    assert (counts_check.dtypes == np.int64).all(), "Parquet dtypes are not all int64!"
    assert int(counts_check.values.min()) >= 0, "Negative values in parquet!"

    print(
        f"\nSaved Table 2 (full raw counts): {counts_path} | shape={counts_check.shape} | "
        f"size={counts_path.stat().st_size:,} bytes | dtype=int64"
    )
    print(
        f"Saved gene annotations         : {genes_path} | shape={genes_df.shape} | "
        f"size={genes_path.stat().st_size:,} bytes"
    )
    print(
        f"Total raw counts range across matrix: min={int(counts_check.values.min())}, "
        f"max={int(counts_check.values.max()):,}, library size median={int(counts_check.sum(axis=0).median()):,}"
    )

    return counts_df, genes_df


def main() -> None:
    clinical_aml, _ = build_clinical_table()
    file_path_by_pid = download_star_counts(clinical_aml, batch_size=45)
    assemble_counts_matrix(clinical_aml, file_path_by_pid)
    print("\n=== Steps 2 & 3 finished successfully with all assertions passed! ===")


if __name__ == "__main__":
    main()

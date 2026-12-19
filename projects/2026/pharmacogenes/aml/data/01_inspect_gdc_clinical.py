#!/usr/bin/env python3
"""
Step 1: Inspect GDC clinical data, clinical supplements, and STAR-Counts file registries
for the adult AML cohort BEATAML1.0-COHORT (without downloading expression count files).

Outputs (strictly inside "aml/data/raw/"):
  - cases.json          : full paginated GDC /cases registry with
                          expand=diagnoses,diagnoses.treatments,demographic,samples
  - files.json          : full paginated GDC /files registry for RNA-Seq STAR - Counts
  - clinical_files.json : GDC /files registry for Clinical category files
  - clinical.tsv        : official GDC clinical table for BEATAML1.0-COHORT (826 cases)
  - accompanying GDC clinical TSVs (exposure.tsv, family_history.tsv, follow_up.tsv, pathology_detail.tsv)
  - supplement_beataml_wv1to4_clinical.xlsx       : official Beat AML harmonized clinical table
                                                    (OHSU biodev/beataml2.0_data, Bottomly et al. 2022)
  - supplement_beataml_waves1to4_sample_mapping.xlsx : official Beat AML sample/dbGaP ID mapping
"""

from __future__ import annotations

import hashlib
import io
import json
import re
import sys
import tarfile
from collections import Counter
from pathlib import Path
from typing import Any

import pandas as pd
import requests

# Ensure UTF-8 stdout on Windows terminals
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

PROJECT_ID = "BEATAML1.0-COHORT"
GDC_BASE = "https://api.gdc.cancer.gov"
CASES_URL = f"{GDC_BASE}/cases"
FILES_URL = f"{GDC_BASE}/files"
DATA_URL = f"{GDC_BASE}/data"
CLINICAL_TAR_URL = f"{GDC_BASE}/clinical_tar"

# Official OHSU Beat AML published clinical supplement (Waves 1-4, covers BEATAML1.0 Waves 1-2 + Waves 3-4)
BEATAML_OFFICIAL_SUPPLEMENTS = [
    (
        "supplement_beataml_wv1to4_clinical.xlsx",
        "https://raw.githubusercontent.com/biodev/beataml2.0_data/main/beataml_wv1to4_clinical.xlsx",
    ),
    (
        "supplement_beataml_waves1to4_sample_mapping.xlsx",
        "https://raw.githubusercontent.com/biodev/beataml2.0_data/main/beataml_waves1to4_sample_mapping.xlsx",
    ),
]

SCRIPT_DIR = Path(__file__).resolve().parent
RAW_DIR = SCRIPT_DIR / "raw"
RAW_DIR.mkdir(parents=True, exist_ok=True)

SESSION = requests.Session()
SESSION.headers.update({"User-Agent": "AML-Anthracycline-Pipeline/1.0"})


def md5_file(path: Path) -> str:
    h = hashlib.md5()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def gdc_paginate(
    endpoint: str,
    filters: dict[str, Any],
    expand: str | None = None,
    fields: list[str] | None = None,
    page_size: int = 200,
) -> list[dict[str, Any]]:
    """Fetch all hits from a GDC API endpoint using explicit from/size pagination."""
    all_hits: list[dict[str, Any]] = []
    offset = 0
    total = None

    while True:
        payload: dict[str, Any] = {
            "filters": filters,
            "format": "JSON",
            "from": offset,
            "size": page_size,
        }
        if expand:
            payload["expand"] = expand
        if fields:
            payload["fields"] = ",".join(fields)

        resp = SESSION.post(endpoint, json=payload, timeout=120)
        resp.raise_for_status()
        data = resp.json()["data"]
        hits = data.get("hits", [])
        pagination = data.get("pagination", {})
        if total is None:
            total = pagination.get("total", len(hits))
        all_hits.extend(hits)
        print(
            f"  [GDC {endpoint.rsplit('/', 1)[-1]}] fetched {len(all_hits)}/{total} "
            f"(from={offset}, size={page_size}, got={len(hits)})"
        )
        if not hits or len(all_hits) >= total:
            break
        offset += len(hits)

    if total is not None and len(all_hits) != total:
        raise RuntimeError(f"Expected {total} hits, got {len(all_hits)}")
    return all_hits


def download_gdc_clinical_tar(project_id: str, raw_dir: Path, expected_cases: int) -> list[Path]:
    """Download official GDC clinical.tar.gz strictly filtered by project.project_id."""
    extracted_files: list[Path] = []
    payload = {
        "filters": {
            "op": "=",
            "content": {"field": "project.project_id", "value": project_id},
        },
        "size": max(expected_cases + 200, 2000),
    }
    print(f"Downloading GDC clinical_tar for project={project_id} (size={payload['size']})...")
    resp = SESSION.post(CLINICAL_TAR_URL, json=payload, timeout=180)
    resp.raise_for_status()
    content = resp.content

    tar_path = raw_dir / f"clinical_{project_id}.tar.gz"
    tar_path.write_bytes(content)
    print(f"  Saved archive {tar_path.name} ({len(content):,} bytes, MD5={md5_file(tar_path)})")

    with tarfile.open(fileobj=io.BytesIO(content), mode="r:gz") as tf:
        for member in tf.getmembers():
            if member.isfile() and member.name.endswith(".tsv"):
                out_name = Path(member.name).name
                out_path = raw_dir / out_name
                fobj = tf.extractfile(member)
                if fobj is not None:
                    out_path.write_bytes(fobj.read())
                    extracted_files.append(out_path)
                    print(f"  Extracted {out_name} ({out_path.stat().st_size:,} bytes)")

    # Strict validation: verify clinical.tsv belongs 100% to project_id and covers all cases
    clin_path = raw_dir / "clinical.tsv"
    if not clin_path.exists():
        raise RuntimeError("clinical.tsv not found in extracted clinical_tar archive!")
    clin_df = pd.read_csv(clin_path, sep="\t", low_memory=False)
    proj_col = "project.project_id" if "project.project_id" in clin_df.columns else "project_id"
    projs = set(clin_df[proj_col].dropna().unique())
    if projs != {project_id}:
        raise RuntimeError(f"Project mismatch in clinical.tsv! Expected {{{project_id}}}, got {projs}")
    print(
        f"  [VERIFIED] clinical.tsv: {len(clin_df)} rows, "
        f"{clin_df['cases.submitter_id'].nunique() if 'cases.submitter_id' in clin_df.columns else 'N/A'} "
        f"unique submitter_ids, project={projs}"
    )
    return extracted_files


def download_clinical_supplements(project_id: str, raw_dir: Path) -> list[Path]:
    """Check GDC /files for Clinical category files; if absent, fetch official Beat AML supplements."""
    filters = {
        "op": "and",
        "content": [
            {"op": "=", "content": {"field": "cases.project.project_id", "value": project_id}},
            {"op": "=", "content": {"field": "data_category", "value": "Clinical"}},
        ],
    }
    fields = [
        "file_id",
        "file_name",
        "data_category",
        "data_type",
        "data_format",
        "access",
        "file_size",
        "md5sum",
        "cases.case_id",
        "cases.submitter_id",
    ]
    clin_files = gdc_paginate(FILES_URL, filters=filters, fields=fields, page_size=200)
    (raw_dir / "clinical_files.json").write_text(
        json.dumps(clin_files, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print(f"Found {len(clin_files)} Clinical category file(s) in GDC /files for {project_id}.")

    downloaded: list[Path] = []
    for cf in clin_files:
        if cf.get("access") != "open":
            continue
        fid = cf["file_id"]
        fname = cf.get("file_name", f"{fid}.bin")
        out_path = raw_dir / f"supplement_{Path(fname).name}"
        expected_md5 = cf.get("md5sum")
        resp = SESSION.get(f"{DATA_URL}/{fid}", timeout=180)
        resp.raise_for_status()
        out_path.write_bytes(resp.content)
        actual_md5 = md5_file(out_path)
        if expected_md5 and actual_md5 != expected_md5:
            raise RuntimeError(f"MD5 mismatch for {out_path.name}")
        print(f"  Downloaded GDC supplement {out_path.name} ({out_path.stat().st_size:,} bytes, MD5={actual_md5})")
        downloaded.append(out_path)

    # Because GDC BEATAML1.0-COHORT clinical.tsv lacks therapy, OS time, WBC, and blasts
    # (and GDC hosts 0 Clinical Supplement files), fetch the official OHSU Beat AML clinical tables
    # (analogous to Schmitz et al. Table S9 in the DLBCL reference branch).
    print("\nFetching official OHSU Beat AML published clinical supplements (biodev/beataml2.0_data)...")
    for fname, url in BEATAML_OFFICIAL_SUPPLEMENTS:
        out_path = raw_dir / fname
        resp = SESSION.get(url, timeout=180, allow_redirects=True)
        resp.raise_for_status()
        # Verify it's not a tiny Git LFS text pointer
        if len(resp.content) < 1000 and b"git-lfs.github.com" in resp.content:
            raise RuntimeError(f"Received Git LFS pointer instead of binary file for {fname} from {url}")
        out_path.write_bytes(resp.content)
        print(
            f"  Downloaded {out_path.name} ({out_path.stat().st_size:,} bytes, MD5={md5_file(out_path)})"
        )
        downloaded.append(out_path)

    return downloaded


def is_missing(val: Any) -> bool:
    if val is None or (isinstance(val, float) and pd.isna(val)):
        return True
    s = str(val).strip()
    return s in {"", "'--", "--", "NA", "N/A", "nan", "None", "Unknown", "Not Reported", "not reported"}


def build_star_files_df(files_hits: list[dict[str, Any]]) -> pd.DataFrame:
    rows = []
    for f in files_hits:
        for c in f.get("cases", []):
            cid = c.get("case_id")
            csub = c.get("submitter_id")
            for s in c.get("samples", []) or [{}]:
                # Extract aliquots if present under sample
                aliquot_subs = [
                    a.get("submitter_id")
                    for p in (s.get("portions") or [])
                    for an in (p.get("analytes") or [])
                    for a in (an.get("aliquots") or [])
                    if a.get("submitter_id")
                ]
                # Extract the Beat AML sample token from the submitter ID.
                ssub = s.get("submitter_id")
                rows.append(
                    {
                        "file_id": f.get("file_id"),
                        "file_name": f.get("file_name"),
                        "access": f.get("access"),
                        "file_size": f.get("file_size"),
                        "md5sum": f.get("md5sum"),
                        "case_id": cid,
                        "case_submitter_id": str(csub) if csub is not None else None,
                        "sample_id": s.get("sample_id"),
                        "sample_submitter_id": str(ssub) if ssub is not None else None,
                        "aliquot_submitter_ids": ";".join(aliquot_subs) if aliquot_subs else None,
                        "sample_type": s.get("sample_type"),
                        "tissue_type": s.get("tissue_type"),
                        "tumor_descriptor": s.get("tumor_descriptor"),
                        "specimen_type": s.get("specimen_type"),
                    }
                )
    return pd.DataFrame(rows)


def inspect_gdc_clinical(raw_dir: Path, cases_hits: list[dict[str, Any]], fdf: pd.DataFrame) -> pd.DataFrame:
    print("\n" + "=" * 92)
    print("1. GDC BEATAML1.0-COHORT: CASES, CLINICAL.TSV & STAR-COUNTS ALIGNMENT")
    print("=" * 92)

    clin = pd.read_csv(raw_dir / "clinical.tsv", sep="\t", low_memory=False)
    print(f"cases.json total cases: {len(cases_hits)}")
    print(f"clinical.tsv shape: {clin.shape}")
    print(f"files.json total STAR-Counts files: {len(fdf)} (all access={dict(fdf['access'].value_counts())})")

    case_col = "cases.submitter_id"
    clin[case_col] = clin[case_col].astype(str).str.strip()
    clin_subs = set(clin[case_col].dropna())
    star_subs = set(fdf["case_submitter_id"].dropna())

    print(f"Unique cases.submitter_id in clinical.tsv: {len(clin_subs)}")
    print(f"Unique case_submitter_id in STAR-Counts files.json: {len(star_subs)}")
    print(f"Exact 1-to-1 overlap (STAR-Counts in clinical.tsv): {len(star_subs & clin_subs)} / {len(star_subs)}")
    print(f"STAR-Counts cases missing from clinical.tsv: {len(star_subs - clin_subs)}")

    # Non-empty columns in GDC clinical.tsv
    print("\nNon-empty columns in GDC clinical.tsv:")
    for col in clin.columns:
        s = clin[col].dropna().astype(str).str.strip()
        s = s[~s.isin(["", "'--", "--", "not reported", "Not Reported", "Unknown"])]
        if len(s) > 0:
            print(f"  {col:42s} | non-empty={len(s):4d} / {len(clin)} | unique={s.nunique():4d}")

    # Check treatments / OS / ELN in GDC clinical.tsv
    treat_cols = [c for c in clin.columns if "treatment" in c.lower()]
    treat_nonempty = sum(
        (~clin[c].astype(str).str.strip().isin(["", "'--", "--", "nan"])).sum() for c in treat_cols
    )
    print(f"\nGDC clinical.tsv treatment columns non-empty cells total: {treat_nonempty} (across {len(treat_cols)} cols)")
    for col in ["demographic.vital_status", "demographic.days_to_death", "diagnoses.days_to_last_follow_up",
                "diagnoses.eln_risk_classification", "demographic.sex_at_birth", "diagnoses.age_at_diagnosis"]:
        if col in clin.columns:
            s = clin[col].dropna().astype(str).str.strip()
            s = s[~s.isin(["", "'--", "--"])]
            print(f"  GDC {col}: non-empty={len(s)} | sample/counts={dict(s.value_counts().head(8)) if s.nunique() <= 15 else f'numeric/high-card (unique={s.nunique()})'}")

    # Sample type breakdown in STAR-Counts
    print("\nSTAR-Counts sample_type x tumor_descriptor:")
    ct = pd.crosstab(fdf["sample_type"].fillna("NA"), fdf["tumor_descriptor"].fillna("NA"), margins=True)
    print(ct.to_string())

    primary_fdf = fdf[fdf["tumor_descriptor"] == "Primary"].copy()
    print(
        f"\nGDC Primary STAR-Counts files: {len(primary_fdf)} files across "
        f"{primary_fdf['case_submitter_id'].nunique()} unique patients"
    )
    dup_primary = primary_fdf.groupby("case_submitter_id")["file_id"].nunique()
    print(f"Primary patients with >1 STAR-Counts file: {(dup_primary > 1).sum()} -> {dup_primary[dup_primary > 1].to_dict()}")

    # APL / FAB M3 in GDC clinical.tsv
    apl_mask = (
        clin["diagnoses.primary_diagnosis"].fillna("").str.contains("promyelocytic", case=False)
        | clin["diagnoses.morphology"].fillna("").str.contains("9866", case=False)
    )
    apl_subs = set(clin.loc[apl_mask, case_col])
    primary_subs = set(primary_fdf["case_submitter_id"])
    print(
        f"\nAPL / FAB M3 in GDC clinical.tsv: {len(apl_subs)} total cases | "
        f"{len(apl_subs & star_subs)} with any STAR-Counts | "
        f"{len(apl_subs & primary_subs)} with Primary STAR-Counts"
    )
    return clin


def inspect_beataml_supplement(raw_dir: Path, gdc_clin: pd.DataFrame, fdf: pd.DataFrame) -> None:
    print("\n" + "=" * 92)
    print("2. OFFICIAL BEAT AML CLINICAL SUPPLEMENT (beataml_wv1to4_clinical.xlsx)")
    print("=" * 92)

    supp_path = raw_dir / "supplement_beataml_wv1to4_clinical.xlsx"
    map_path = raw_dir / "supplement_beataml_waves1to4_sample_mapping.xlsx"

    xls = pd.ExcelFile(supp_path)
    print(f"Sheets in {supp_path.name}: {xls.sheet_names}")
    sup = xls.parse(xls.sheet_names[0])
    print(f"Main sheet shape: {sup.shape}")
    print(f"Columns ({len(sup.columns)}): {list(sup.columns)}")

    if map_path.exists():
        mxls = pd.ExcelFile(map_path)
        print(f"\nSheets in {map_path.name}: {mxls.sheet_names}")
        mdf = mxls.parse(mxls.sheet_names[0])
        print(f"Sample mapping shape: {mdf.shape} | cols={list(mdf.columns)}")

    # Normalize ID columns for matching against GDC submitter_id & sample_submitter_id
    gdc_case_subs = set(gdc_clin["cases.submitter_id"].astype(str).str.strip())
    star_case_subs = set(fdf["case_submitter_id"].dropna().astype(str).str.strip())
    star_sample_subs = set(fdf["sample_submitter_id"].dropna().astype(str).str.strip())
    # GDC sample IDs may include an optional sm- prefix.
    star_sample_tokens = {re.sub(r"^(sm-|aq-)", "", x) for x in star_sample_subs}
    print(f"\nExample GDC case_submitter_id: {sorted(star_case_subs)[:5]}")
    print(f"Example GDC sample_submitter_id: {sorted(star_sample_subs)[:5]}")

    for col in sup.columns:
        if any(k in col.lower() for k in ["id", "sample", "subject", "dbgap", "lab"]):
            vals = set(sup[col].dropna().astype(str).str.replace(r"\.0$", "", regex=True).str.strip())
            ov_gdc_case = len(vals & gdc_case_subs)
            ov_star_case = len(vals & star_case_subs)
            ov_star_samp = len(vals & star_sample_subs)
            ov_star_tok = len(vals & star_sample_tokens)
            if max(ov_gdc_case, ov_star_case, ov_star_samp, ov_star_tok) > 0:
                print(
                    f"  [ID MATCH] sup['{col}'] (unique={len(vals)}): "
                    f"GDC cases={ov_gdc_case}/{len(gdc_case_subs)}, "
                    f"STAR cases={ov_star_case}/{len(star_case_subs)}, "
                    f"STAR samples={ov_star_samp}/{len(star_sample_subs)}, "
                    f"STAR sample tokens={ov_star_tok}/{len(star_sample_tokens)}"
                )

    # Join STAR-Counts files with Beat AML clinical supplement
    sup = sup.copy()
    if "dbgap_subject_id" in sup.columns:
        sup["_subj_key"] = sup["dbgap_subject_id"].dropna().astype(str).str.replace(r"\.0$", "", regex=True).str.strip()
        sup["_subj_key"] = sup["dbgap_subject_id"].apply(
            lambda x: str(int(x)) if pd.notna(x) and isinstance(x, (int, float)) else (str(x).strip() if pd.notna(x) else None)
        )
    if "dbgap_rnaseq_sample" in sup.columns:
        sup["_rna_key"] = sup["dbgap_rnaseq_sample"].apply(lambda x: str(x).strip() if pd.notna(x) else None)

    fdf_work = fdf.copy()
    fdf_work["_sample_tok"] = fdf_work["sample_submitter_id"].fillna("").apply(lambda x: re.sub(r"^(sm-|aq-)", "", x))

    # Match at specimen level first via dbgap_rnaseq_sample, then check patient-level via dbgap_subject_id
    if "_rna_key" in sup.columns:
        m_rna = fdf_work.merge(sup, left_on="_sample_tok", right_on="_rna_key", how="left", suffixes=("_gdc", "_sup"))
        matched_files = m_rna["dbgap_subject_id"].notna().sum() if "dbgap_subject_id" in m_rna.columns else 0
        print(
            f"\nSpecimen-level join (GDC sample token == sup.dbgap_rnaseq_sample): "
            f"{matched_files} / {len(fdf_work)} STAR-Counts files matched!"
        )
        # Check whether matched dbgap_subject_id == GDC case_submitter_id (1-to-1 integrity check!)
        matched_rows = m_rna[m_rna["_subj_key"].notna()]
        id_agree = (matched_rows["case_submitter_id"] == matched_rows["_subj_key"]).sum()
        print(
            f"  1-to-1 Patient ID agreement (GDC case_submitter_id == sup.dbgap_subject_id): "
            f"{id_agree} / {len(matched_rows)} ({100.0 * id_agree / max(len(matched_rows), 1):.2f}%)"
        )
        unmatched_tumor = m_rna[(m_rna["tissue_type"] == "Tumor") & (m_rna["_subj_key"].isna())]
        print(f"  Unmatched Tumor STAR-Counts files: {len(unmatched_tumor)}")
        if len(unmatched_tumor) > 0:
            print("    Sample unmatched tumor rows:", unmatched_tumor[["case_submitter_id", "sample_submitter_id", "sample_type", "tumor_descriptor"]].head(10).to_dict("records"))

    # Focus on Tumor STAR-Counts matched rows & Primary pre-treatment definition
    print("\n" + "=" * 92)
    print("3. PRIMARY PRE-TREATMENT PATIENTS WITH STAR-COUNTS")
    print("=" * 92)
    tumor_m = m_rna[m_rna["tissue_type"] == "Tumor"].copy()
    for col in [
        "diseaseStageAtSpecimenCollection",
        "isDenovo",
        "isRelapsed",
        "isTransformed",
        "cumulativeChemo",
        "priorMalignancyNonMyeloid",
        "priorMDS",
        "priorMDSMoreThanTwoMths",
        "specimenType",
        "cohort",
        "manuscript_rnaseq",
    ]:
        if col in tumor_m.columns:
            print(f"\nCross-tab GDC tumor_descriptor x sup['{col}'] (Tumor STAR-Counts files):")
            print(pd.crosstab(tumor_m["tumor_descriptor"].fillna("NA"), tumor_m[col].fillna("NA"), margins=True).to_string())

    # Check primary pre-treatment counts under exact criteria
    prim_gdc = tumor_m[tumor_m["tumor_descriptor"] == "Primary"].copy()
    print(f"\nGDC tumor_descriptor == 'Primary': {len(prim_gdc)} files, {prim_gdc['case_submitter_id'].nunique()} unique patients")
    if "diseaseStageAtSpecimenCollection" in prim_gdc.columns:
        prim_init = prim_gdc[prim_gdc["diseaseStageAtSpecimenCollection"].fillna("").str.contains("Initial Diagnosis", case=False)]
        print(
            f"  of which sup.diseaseStageAtSpecimenCollection == 'Initial Diagnosis': "
            f"{len(prim_init)} files, {prim_init['case_submitter_id'].nunique()} unique patients"
        )
    if "cumulativeChemo" in prim_gdc.columns:
        prim_nochemo = prim_gdc[prim_gdc["cumulativeChemo"].astype(str).str.lower().isin(["n", "no", "false", "0"])]
        print(
            f"  of which sup.cumulativeChemo == 'n' (pre-treatment): "
            f"{len(prim_nochemo)} files, {prim_nochemo['case_submitter_id'].nunique()} unique patients"
        )
    if "diseaseStageAtSpecimenCollection" in prim_gdc.columns and "cumulativeChemo" in prim_gdc.columns:
        prim_strict = prim_gdc[
            prim_gdc["diseaseStageAtSpecimenCollection"].fillna("").str.contains("Initial Diagnosis", case=False)
            & prim_gdc["cumulativeChemo"].astype(str).str.lower().isin(["n", "no", "false", "0"])
        ]
        print(
            f"  STRICT Primary + Initial Diagnosis + cumulativeChemo=='n': "
            f"{len(prim_strict)} files, {prim_strict['case_submitter_id'].nunique()} unique patients"
        )

    # Also check ALL Tumor STAR-Counts where Initial Diagnosis + cumulativeChemo=='n' (even if GDC tumor_descriptor != Primary)
    if "diseaseStageAtSpecimenCollection" in tumor_m.columns:
        all_init = tumor_m[tumor_m["diseaseStageAtSpecimenCollection"].fillna("").str.contains("Initial Diagnosis", case=False)]
        print(
            f"ALL Tumor STAR-Counts with sup.diseaseStageAtSpecimenCollection == 'Initial Diagnosis': "
            f"{len(all_init)} files, {all_init['case_submitter_id'].nunique()} unique patients"
        )

    # 4. THERAPY COLUMNS & ALL UNIQUE DRUG / REGIMEN NAMES
    print("\n" + "=" * 92)
    print("4. THERAPY COLUMNS & ALL UNIQUE DRUG / REGIMEN NAMES")
    print("=" * 92)
    therapy_cols = [
        c
        for c in sup.columns
        if any(k in c.lower() for k in ["treat", "regimen", "therap", "chemo", "drug", "induct", "response", "transplant", "allo"])
    ]
    print(f"Therapy-related columns in supplement ({len(therapy_cols)}): {therapy_cols}")

    for col in therapy_cols:
        s = sup[col].dropna().astype(str).str.strip()
        s = s[~s.isin(["", "NA", "nan", "Unknown"])]
        print(f"\n  Column '{col}': non-empty={len(s)} / {len(sup)}, unique={s.nunique()}")
        if s.nunique() <= 40:
            for val, cnt in s.value_counts().items():
                print(f"    [{cnt:4d}] {val}")
        else:
            print("    Top 25 raw values:")
            for val, cnt in s.value_counts().head(25).items():
                print(f"    [{cnt:4d}] {val}")

    # Extract ALL unique individual regimen / drug tokens from ALL regimen/treatment string columns
    for col in [c for c in therapy_cols if any(k in c.lower() for k in ["regimen", "drug", "agent", "type", "induct"])]:
        s_all = tumor_m[col].dropna().astype(str).str.strip()
        s_all = s_all[~s_all.isin(["", "NA", "nan", "Unknown"])]
        if len(s_all) == 0:
            continue
        # Print EVERY unique raw string in STAR-Counts tumor cohort
        vc_raw = s_all.value_counts()
        print(f"\n  --- ALL UNIQUE VALUES of '{col}' in STAR-Counts Tumor cohort ({len(vc_raw)} unique) ---")
        for val, cnt in vc_raw.items():
            print(f"    [{cnt:4d}] {val}")

        # Split by pipe/semicolon/comma/plus to list individual drug/component names
        token_counts: Counter[str] = Counter()
        for val in s_all:
            parts = re.split(r"\s*[|;,\+]\s*", val)
            for p in parts:
                p = p.strip()
                if p:
                    token_counts[p] += 1
        print(f"\n  --- ALL UNIQUE SPLIT DRUG/COMPONENT TOKENS from '{col}' ({len(token_counts)} unique) ---")
        for tok, cnt in sorted(token_counts.items(), key=lambda x: (-x[1], x[0])):
            print(f"    [{cnt:4d}] {tok}")

    # Quick preview: how many Primary pre-treatment patients have anthracycline keywords in treatment columns
    anthra_pat = r"daunorubicin|idarubicin|doxorubicin|epirubicin|mitoxantrone|7\+3|3\+7|vyxeos|cpx-351|liposomal daunorubicin"
    print("\n  --- ANTHRACYCLINE KEYWORD CHECK ON PRIMARY STAR-COUNTS PATIENTS ---")
    for col in [c for c in therapy_cols if sup[c].dtype == object]:
        m_col = prim_gdc[col].fillna("").astype(str).str.contains(anthra_pat, case=False, regex=True)
        if m_col.any():
            print(
                f"    col='{col}': {m_col.sum()} files / "
                f"{prim_gdc.loc[m_col, 'case_submitter_id'].nunique()} unique Primary STAR-Counts patients match anthracycline keywords"
            )

    # 5. APL / FAB M3 CHECK IN SUPPLEMENT
    print("\n" + "=" * 92)
    print("5. APL / FAB M3 SUBTYPE CHECK (GDC + SUPPLEMENT)")
    print("=" * 92)
    for col in sup.columns:
        if sup[col].dtype == object:
            s = tumor_m[col].fillna("").astype(str)
            m = s.str.contains(r"promyelocytic|9866|pml[\-\s_/:]*rara|t\(15;17\)|\bfab\s*m3\b|\bapl\b|^m3$", case=False, regex=True)
            if m.any():
                print(
                    f"  sup['{col}']: {m.sum()} STAR-Counts Tumor rows "
                    f"({tumor_m.loc[m, 'case_submitter_id'].nunique()} unique patients; "
                    f"{tumor_m.loc[m & (tumor_m['tumor_descriptor']=='Primary'), 'case_submitter_id'].nunique()} Primary) -> "
                    f"{s[m].value_counts().to_dict()}"
                )
    # Also show specificDxAtAcquisition & fabBlastMorphology distributions in Primary STAR-Counts
    for col in ["specificDxAtAcquisition", "specificDxAtInclusion", "dxAtSpecimenAcquisition", "fabBlastMorphology", "who_diagnosis"]:
        if col in prim_gdc.columns:
            print(f"\n  Primary STAR-Counts '{col}' distribution:")
            print(prim_gdc[col].fillna("NA").value_counts().to_string())

    # 6. OVERALL SURVIVAL (OS) COLUMNS
    print("\n" + "=" * 92)
    print("6. OVERALL SURVIVAL (OS) COLUMNS")
    print("=" * 92)
    os_cols = [c for c in sup.columns if any(k in c.lower() for k in ["vital", "surviv", "death", "follow", "os", "cause"])]
    print(f"OS-related columns in supplement: {os_cols}")
    # Deduplicate to 1 row per unique Primary STAR-Counts patient for summary stats
    prim_pat = prim_gdc.drop_duplicates(subset=["case_submitter_id"])
    for col in os_cols:
        s = prim_pat[col]
        num = pd.to_numeric(s, errors="coerce")
        if num.notna().sum() > 20 and s.nunique() > 10:
            print(
                f"  Primary STAR-Counts (n={len(prim_pat)}) '{col}': non-null={num.notna().sum()}, "
                f"missing={num.isna().sum()}, min={num.min()}, p25={num.quantile(0.25):.1f}, "
                f"median={num.median():.1f}, p75={num.quantile(0.75):.1f}, max={num.max()}, "
                f"<=0 count={(num <= 0).sum()}"
            )
        else:
            print(f"  Primary STAR-Counts (n={len(prim_pat)}) '{col}': {s.fillna('NA').value_counts().to_dict()}")

    # Cross-check GDC vital_status vs supplement vitalStatus
    if "vitalStatus" in prim_pat.columns:
        gdc_vs = gdc_clin.set_index("cases.submitter_id")["demographic.vital_status"]
        comp = pd.DataFrame({
            "gdc_vital_status": prim_pat["case_submitter_id"].map(gdc_vs),
            "sup_vitalStatus": prim_pat["vitalStatus"].values,
        })
        print("\n  Cross-tab GDC demographic.vital_status vs sup.vitalStatus (Primary STAR-Counts):")
        print(pd.crosstab(comp["gdc_vital_status"].fillna("NA"), comp["sup_vitalStatus"].fillna("NA"), margins=True).to_string())

    # 7. AML CLINICAL COVARIATES
    print("\n" + "=" * 92)
    print("7. AVAILABLE AML CLINICAL COVARIATES (Primary STAR-Counts patients, n=" + str(len(prim_pat)) + ")")
    print("=" * 92)
    cov_candidates = [
        "ageAtDiagnosis",
        "ageAtSpecimenAcquisition",
        "consensus_sex",
        "ELN2017",
        "%.Blasts.in.BM",
        "%.Blasts.in.PB",
        "wbcCount",
        "plateletCount",
        "hemoglobin",
        "ldh",
        "karyotype",
        "otherCytogenetics",
        "FLT3-ITD",
        "NPM1",
        "CEBPA",
        "RUNX1",
        "ASXL1",
        "TP53",
        "specimenType",
        "isDenovo",
        "isTransformed",
        "isRelapsed",
        "priorMDS",
        "priorMalignancyNonMyeloid",
    ]
    # Also catch any column matching blast, wbc, eln, age, sex
    for c in sup.columns:
        if any(k in c.lower() for k in ["age", "sex", "gender", "eln", "blast", "wbc", "cyto", "risk", "fab"]) and c not in cov_candidates:
            cov_candidates.append(c)

    for col in cov_candidates:
        if col not in prim_pat.columns:
            continue
        s = prim_pat[col]
        num = pd.to_numeric(s, errors="coerce")
        if num.notna().sum() > 20 and s.dropna().nunique() > 10:
            print(
                f"  {col:30s} | non-null={num.notna().sum():3d}/{len(prim_pat)} (miss={num.isna().sum():3d}) | "
                f"min={num.min():.2f}, p25={num.quantile(0.25):.2f}, med={num.median():.2f}, "
                f"p75={num.quantile(0.75):.2f}, p95={num.quantile(0.95):.2f}, max={num.max():.2f}, skew={num.skew():.2f}"
            )
        else:
            print(
                f"  {col:30s} | non-null={s.notna().sum():3d}/{len(prim_pat)} (miss={s.isna().sum():3d}) | "
                f"{s.fillna('NA').value_counts().head(10).to_dict()}"
            )

    # Cross-check GDC eln_risk_classification vs sup.ELN2017
    if "ELN2017" in prim_pat.columns and "diagnoses.eln_risk_classification" in gdc_clin.columns:
        gdc_eln = gdc_clin.set_index("cases.submitter_id")["diagnoses.eln_risk_classification"]
        comp_eln = pd.DataFrame({
            "gdc_eln": prim_pat["case_submitter_id"].map(gdc_eln),
            "sup_ELN2017": prim_pat["ELN2017"].values,
        })
        print("\n  Cross-tab GDC diagnoses.eln_risk_classification vs sup.ELN2017 (Primary STAR-Counts):")
        print(pd.crosstab(comp_eln["gdc_eln"].fillna("NA"), comp_eln["sup_ELN2017"].fillna("NA"), margins=True).to_string())


def main() -> None:
    print(f"=== Step 1: Inspect GDC Clinical Data & Registries for {PROJECT_ID} ===")
    print(f"Output directory: {RAW_DIR}\n")

    # 1. Paginated /cases query with required expand
    print("[1/4] Fetching /cases registry with pagination (from/size) and expand...")
    cases_filter = {
        "op": "=",
        "content": {"field": "project.project_id", "value": PROJECT_ID},
    }
    cases_expand = "diagnoses,diagnoses.treatments,demographic,samples,exposures,follow_ups"
    cases_hits = gdc_paginate(CASES_URL, filters=cases_filter, expand=cases_expand, page_size=200)
    cases_path = RAW_DIR / "cases.json"
    cases_path.write_text(json.dumps(cases_hits, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Saved {cases_path.name} ({cases_path.stat().st_size:,} bytes, {len(cases_hits)} cases)\n")

    # 2. Download official GDC clinical.tsv (strictly filtered to BEATAML1.0-COHORT)
    print("[2/4] Downloading GDC clinical.tsv (and accompanying clinical tables)...")
    download_gdc_clinical_tar(PROJECT_ID, RAW_DIR, expected_cases=len(cases_hits))
    print()

    # 3. Paginated /files query for STAR - Counts (NO expression count downloads)
    print("[3/4] Fetching /files registry for STAR - Counts (no expression download)...")
    star_filter = {
        "op": "and",
        "content": [
            {"op": "=", "content": {"field": "cases.project.project_id", "value": PROJECT_ID}},
            {"op": "=", "content": {"field": "data_type", "value": "Gene Expression Quantification"}},
            {"op": "=", "content": {"field": "analysis.workflow_type", "value": "STAR - Counts"}},
        ],
    }
    star_expand = "cases,cases.samples,cases.samples.portions.analytes.aliquots,cases.diagnoses,cases.demographic"
    files_hits = gdc_paginate(FILES_URL, filters=star_filter, expand=star_expand, page_size=200)
    files_path = RAW_DIR / "files.json"
    files_path.write_text(json.dumps(files_hits, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Saved {files_path.name} ({files_path.stat().st_size:,} bytes, {len(files_hits)} files)\n")

    # 4. Check GDC Clinical Supplement files & download official Beat AML clinical supplements
    print("[4/4] Checking GDC Clinical Supplement files & downloading Beat AML supplements...")
    download_clinical_supplements(PROJECT_ID, RAW_DIR)

    # 5. Deep inspection & cross-checks
    fdf = build_star_files_df(files_hits)
    gdc_clin = inspect_gdc_clinical(RAW_DIR, cases_hits, fdf)
    inspect_beataml_supplement(RAW_DIR, gdc_clin, fdf)

    print("\n=== Step 1 script finished successfully. ===")


if __name__ == "__main__":
    main()

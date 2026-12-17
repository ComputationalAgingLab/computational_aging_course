"""Verify the paired test scores and export aggregate tables after both notebook runs."""

from pathlib import Path

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parent


def patient_table(path):
    frame = pd.read_csv(path, dtype={"patient_id": str})
    return frame.set_index("patient_id", verify_integrity=True)


def comparable_pairs(outcome):
    """Match Harrell C, including deaths tied in time with a censored observation."""
    time = outcome.time.to_numpy()
    death = outcome.event.to_numpy(dtype=bool)
    earlier = time[:, None] < time[None, :]
    tied_with_censoring = (time[:, None] == time[None, :]) & ~death[None, :]
    return np.where(death[:, None] & (earlier | tied_with_censoring))


def collect(disease, clinical_file, split_file):
    results = ROOT / disease.lower() / "results"
    final = results / "final"
    split = patient_table(split_file)
    clinical = patient_table(clinical_file).rename(columns={"os_years": "time", "os_event": "event"})
    risk = patient_table(final / "test_predictions.csv")
    train = clinical.loc[split.index[split.partition.eq("train")]]
    assert set(split.index[split.partition.eq("test")]) == set(risk.index)

    scores = pd.read_csv(final / "test_metrics.csv", index_col="model")
    assert set(scores.index) == set(risk.columns)
    left, right = comparable_pairs(clinical.loc[risk.index])
    difference = risk.to_numpy()[left] - risk.to_numpy()[right]
    # The archived models have no risk ties in comparable pairs.
    assert (np.abs(difference) > 1e-8).all()
    correct = pd.DataFrame(difference > 0, columns=risk.columns)
    np.testing.assert_allclose(correct.mean(), scores.loc[risk.columns, "test_c"])
    assert scores.pairs.eq(len(left)).all()
    assert scores.bootstrap_valid.eq(10_000).all()
    scores["corrected"] = correct.loc[~correct.Clinical].sum()
    scores["lost"] = (~correct.loc[correct.Clinical]).sum()
    scores["disease"] = disease
    scores["n_train"] = len(train)
    scores["train_deaths"] = int(train.event.sum())

    pcs = pd.read_csv(results / "pca_cox/summary.csv", index_col="panel")
    net = pd.read_csv(results / "coxnet/summary.csv", index_col="panel")
    panels = scores.index.str.split("_").str[-1]
    scores["genes"] = pd.array(panels.map(net.n_genes), dtype="Int64")
    scores["n_pc"] = pd.array(scores.index.map(pcs.n_pc.add_prefix("PCA_")), dtype="Int64")
    scores["active_genes"] = pd.array(scores.index.map(net.n_active.add_prefix("Coxnet_")), dtype="Int64")
    columns = [
        "disease", "model", "n_train", "train_deaths", "n_test", "deaths",
        "pairs", "concordant", "corrected", "lost", "genes", "n_pc", "active_genes",
        "cv_c", "test_c", "test_low", "test_high", "delta", "delta_low", "delta_high",
    ]
    return scores.reset_index()[columns]


def regimen_counts(aml_file):
    records = patient_table(aml_file)["matched_regimens"].str.split(" | ", regex=False).explode()
    unique = records.rename("regimen").reset_index().drop_duplicates()
    counts = unique.groupby("regimen").size().rename("patients").reset_index()
    return counts.sort_values(["patients", "regimen"], ascending=[False, True])


def main():
    dlbcl = ROOT / "dlbcl"
    aml = ROOT / "aml/data/processed"
    cohorts = [
        collect("DLBCL", dlbcl / "results/clinical.csv", dlbcl / "data/split.csv"),
        collect("AML", aml / "clinical_aml.csv", aml / "split.csv"),
    ]
    output = ROOT / "recomputed"
    output.mkdir(exist_ok=True)
    metrics = pd.concat(cohorts, ignore_index=True)
    regimens = regimen_counts(aml / "clinical_aml.csv")
    metrics.to_csv(output / "metrics.csv", index=False)
    regimens.to_csv(output / "aml_regimens.csv", index=False)
    dtypes = {field: "Int64" for field in ("genes", "n_pc", "active_genes")}
    expected = pd.read_csv(ROOT / "metrics.csv", dtype=dtypes)
    pd.testing.assert_frame_equal(metrics, expected, atol=1e-10, rtol=0)
    pd.testing.assert_frame_equal(
        regimens.reset_index(drop=True), pd.read_csv(ROOT / "aml_regimens.csv")
    )
    print("Both aggregate tables match the report.")


if __name__ == "__main__":
    main()

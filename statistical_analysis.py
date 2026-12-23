"""
Statistical analysis for the Auditory Stroop experiment (2x2 within-subjects).

Factors : noise (quiet / noise) x stim_type (verbal / non_verbal)
DVs     : accuracy (%) and mean RT (ms, correct + non-timed-out trials only)

Input   : unified_data.csv  (one row per participant, made by data_cleaner.py)
          Raw Data/*.csv    (trial-level files, used only for the mixed models)

Run     : python statistical_analysis.py
Needs   : pip install pandas numpy scipy statsmodels openpyxl
Output  : statistical_results.xlsx (one sheet per analysis) + printout
"""

from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats
from statsmodels.stats.anova import AnovaRM
from statsmodels.stats.multitest import multipletests
import statsmodels.formula.api as smf

BASE_DIR = Path(__file__).resolve().parent
UNIFIED_FILE = BASE_DIR / "unified_data.csv"
RAW_DIR = BASE_DIR / "Raw Data"          # files in Raw Data/excluded/ are not read
OUTPUT_FILE = BASE_DIR / "statistical_results.xlsx"
ALPHA = 0.05

CONDITIONS = [(n, s) for n in ("quiet", "noise") for s in ("verbal", "non_verbal")]


def title(text: str) -> None:
    print("\n" + "=" * 70 + f"\n{text}\n" + "=" * 70)


# ==============================================================================
# 1. LOAD + RESHAPE (wide -> long)
# ==============================================================================

def load_long(unified_file: Path) -> pd.DataFrame:
    """One row per participant x condition, with acc_pct and mean_rt_ms."""
    wide = pd.read_csv(unified_file)
    rows = []
    for _, r in wide.iterrows():
        for noise, stim in CONDITIONS:
            label = f"{noise}_{stim}"
            rows.append({
                "participant": r["participant"],
                "noise": noise,
                "stim_type": stim,
                "condition": label,
                "acc_pct": r[f"{label}_acc_pct"],
                "rt_ms": r[f"{label}_mean_rt_ms"],
            })
    return pd.DataFrame(rows)


def load_long_congruency(unified_file: Path) -> pd.DataFrame:
    """One row per participant x condition x congruency (for the 2x2x2 ANOVA)."""
    wide = pd.read_csv(unified_file)
    rows = []
    for _, r in wide.iterrows():
        for noise, stim in CONDITIONS:
            for cong in ("congruent", "incongruent"):
                label = f"{noise}_{stim}_{cong}"
                rows.append({
                    "participant": r["participant"],
                    "noise": noise,
                    "stim_type": stim,
                    "congruency": cong,
                    "acc_pct": r[f"{label}_acc_pct"],
                    "rt_ms": r[f"{label}_mean_rt_ms"],
                })
    return pd.DataFrame(rows)


# ==============================================================================
# 2. DESCRIPTIVES
# ==============================================================================

def descriptives(df: pd.DataFrame) -> pd.DataFrame:
    title("Descriptive statistics (mean, SD, n) per condition")
    desc = df.groupby(["noise", "stim_type"])[["acc_pct", "rt_ms"]].agg(["mean", "std", "count"])
    print(desc.round(2))
    desc.columns = [f"{dv}_{stat}" for dv, stat in desc.columns]   # flatten for Excel
    return desc.reset_index()


# ==============================================================================
# 3. ASSUMPTION CHECK — normality of the paired differences (Shapiro-Wilk)
# ==============================================================================

def wide_by_condition(df: pd.DataFrame, dv: str) -> pd.DataFrame:
    """participants x 4 conditions table for one DV."""
    return df.pivot(index="participant", columns="condition", values=dv)


def normality_checks(df: pd.DataFrame, dv: str) -> tuple[bool, pd.DataFrame]:
    """Shapiro-Wilk on every difference score. Returns (all_normal, results table)."""
    w = wide_by_condition(df, dv)
    diffs = {
        "noise - quiet (verbal)": w["noise_verbal"] - w["quiet_verbal"],
        "noise - quiet (non_verbal)": w["noise_non_verbal"] - w["quiet_non_verbal"],
        "interaction (verbal cost - non_verbal cost)":
            (w["noise_verbal"] - w["quiet_verbal"]) - (w["noise_non_verbal"] - w["quiet_non_verbal"]),
    }
    all_normal = True
    rows = []
    print(f"\nShapiro-Wilk on difference scores [{dv}]:")
    for name, d in diffs.items():
        d = d.dropna()
        stat, p = stats.shapiro(d)
        flag = "OK" if p >= ALPHA else "NOT normal"
        all_normal &= p >= ALPHA
        print(f"  {name:45s} W = {stat:.3f}, p = {p:.3f}  -> {flag}")
        rows.append({"dv": dv, "difference": name, "W": stat, "p": p, "normal": p >= ALPHA})
    return all_normal, pd.DataFrame(rows)


# ==============================================================================
# 4. PRIMARY TEST — 2x2 repeated-measures ANOVA
# ==============================================================================

def rm_anova(df: pd.DataFrame, dv: str, within: list[str]) -> pd.DataFrame:
    """Repeated-measures ANOVA + partial eta squared."""
    data = df.dropna(subset=[dv])
    # AnovaRM needs every participant in every cell -> drop incomplete participants
    n_cells = data.groupby("participant").size()
    complete = n_cells[n_cells == n_cells.max()].index
    data = data[data["participant"].isin(complete)]

    res = AnovaRM(data, depvar=dv, subject="participant", within=within).fit()
    table = res.anova_table.copy()
    f, df1, df2 = table["F Value"], table["Num DF"], table["Den DF"]
    table["partial_eta_sq"] = (f * df1) / (f * df1 + df2)
    print(f"\nRM-ANOVA on {dv}  (N = {len(complete)}, within = {' x '.join(within)})")
    print(table.round(4))
    return table.reset_index().rename(columns={"index": "effect"})


# ==============================================================================
# 5. PLANNED COMPARISONS — paired t-tests + Bonferroni / Holm
# ==============================================================================

def cohens_dz(a: pd.Series, b: pd.Series) -> float:
    d = a - b
    return d.mean() / d.std(ddof=1)


def planned_ttests(df: pd.DataFrame, dv: str) -> pd.DataFrame:
    w = wide_by_condition(df, dv).dropna()
    pairs = [("quiet_verbal", "noise_verbal"), ("quiet_non_verbal", "noise_non_verbal")]

    results = []
    for a, b in pairs:
        t, p = stats.ttest_rel(w[a], w[b])
        results.append({"comparison": f"{a} vs {b}", "mean_a": w[a].mean(), "mean_b": w[b].mean(),
                        "t": t, "df": len(w) - 1, "p_raw": p, "cohens_dz": cohens_dz(w[a], w[b])})
    res = pd.DataFrame(results)
    res["p_bonferroni"] = multipletests(res["p_raw"], method="bonferroni")[1]
    res["p_holm"] = multipletests(res["p_raw"], method="holm")[1]
    print(f"\nPaired t-tests [{dv}] (2 comparisons):")
    print(res.round(4).to_string(index=False))

    # Difference-score test: is the noise cost bigger for verbal than non-verbal?
    cost_verbal = w["noise_verbal"] - w["quiet_verbal"]
    cost_nonverbal = w["noise_non_verbal"] - w["quiet_non_verbal"]
    t, p = stats.ttest_rel(cost_verbal, cost_nonverbal)
    print(f"\nNoise cost verbal ({cost_verbal.mean():.2f}) vs non_verbal ({cost_nonverbal.mean():.2f}): "
          f"t({len(w) - 1}) = {t:.3f}, p = {p:.4f}   (t^2 = {t**2:.3f} should equal the interaction F)")
    diff_row = pd.DataFrame([{"comparison": "noise cost: verbal vs non_verbal",
                              "mean_a": cost_verbal.mean(), "mean_b": cost_nonverbal.mean(),
                              "t": t, "df": len(w) - 1, "p_raw": p,
                              "cohens_dz": cohens_dz(cost_verbal, cost_nonverbal)}])
    return pd.concat([res, diff_row], ignore_index=True)


# ==============================================================================
# 6. NON-PARAMETRIC ALTERNATIVES — Friedman + Wilcoxon (+ Bonferroni / Holm)
# ==============================================================================

def nonparametric(df: pd.DataFrame, dv: str) -> pd.DataFrame:
    w = wide_by_condition(df, dv).dropna()
    cols = ["quiet_verbal", "noise_verbal", "quiet_non_verbal", "noise_non_verbal"]
    chi2, p = stats.friedmanchisquare(*[w[c] for c in cols])
    print(f"\nFriedman test [{dv}] across 4 conditions: chi2(3) = {chi2:.3f}, p = {p:.4f}")

    pairs = [("quiet_verbal", "noise_verbal"), ("quiet_non_verbal", "noise_non_verbal")]
    rows = []
    for a, b in pairs:
        # zero_method="zsplit" keeps ties (common with accuracy at 100%)
        stat, pw = stats.wilcoxon(w[a], w[b], zero_method="zsplit")
        rows.append({"comparison": f"{a} vs {b}", "W": stat, "p_raw": pw})
    res = pd.DataFrame(rows)
    res["p_bonferroni"] = multipletests(res["p_raw"], method="bonferroni")[1]
    res["p_holm"] = multipletests(res["p_raw"], method="holm")[1]
    print("Wilcoxon signed-rank tests:")
    print(res.round(4).to_string(index=False))
    friedman_row = pd.DataFrame([{"comparison": "Friedman (4 conditions), statistic = chi2, df = 3",
                                  "W": chi2, "p_raw": p}])
    return pd.concat([friedman_row, res], ignore_index=True)


# ==============================================================================
# 7. OPTIONAL — trial-level mixed models
# ==============================================================================

def load_trials(raw_dir: Path) -> pd.DataFrame:
    files = sorted(raw_dir.glob("*.csv"))   # not recursive -> skips Raw Data/excluded/
    trials = pd.concat([pd.read_csv(f) for f in files], ignore_index=True)
    trials["participant"] = trials["participant"].astype(str)
    if trials["is_placeholder_tone"].astype(str).eq("True").any():
        print("WARNING: some trials used placeholder tones instead of real recordings!")
    return trials


def mixed_models(raw_dir: Path) -> dict[str, pd.DataFrame]:
    trials = load_trials(raw_dir)
    print(f"\nLoaded {len(trials)} trials from {trials['participant'].nunique()} participants")

    # LMM: log RT, correct + non-timed-out trials only.
    # Random intercept per participant + variance component for the audio file.
    rt = trials[(trials["accuracy"] == 1) & (trials["timed_out"] == 0)].copy()
    rt["log_rt"] = np.log(rt["rt_ms"])
    lmm = smf.mixedlm("log_rt ~ C(noise) * C(stim_type)", rt, groups=rt["participant"],
                      vc_formula={"audio_file": "0 + C(audio_file)"}).fit(reml=True)
    print("\nLinear mixed model (log RT):")
    print(lmm.summary())

    # GLMM (binomial/logit) for accuracy 0/1, random intercept per participant.
    # statsmodels fits this with a Bayesian approximation (variational Bayes).
    from statsmodels.genmod.bayes_mixed_glm import BinomialBayesMixedGLM
    glmm = BinomialBayesMixedGLM.from_formula(
        "accuracy ~ C(noise) * C(stim_type)",
        {"participant": "0 + C(participant)", "audio_file": "0 + C(audio_file)"},
        trials).fit_vb()
    print("\nBinomial mixed model (accuracy, logit):")
    print(glmm.summary())

    lmm_table = pd.DataFrame({"coef": lmm.params, "std_err": lmm.bse, "z": lmm.tvalues,
                              "p": lmm.pvalues}).reset_index(names="term")
    glmm_table = pd.DataFrame({"posterior_mean": glmm.fe_mean, "posterior_sd": glmm.fe_sd},
                              index=glmm.model.exog_names).reset_index(names="term")
    return {"LMM_logRT": lmm_table, "GLMM_accuracy": glmm_table}


# ==============================================================================
# MAIN
# ==============================================================================

def save_to_excel(sheets: dict[str, pd.DataFrame], path: Path) -> None:
    """Writes every result table to its own sheet (sheet names max 31 chars)."""
    with pd.ExcelWriter(path, engine="openpyxl") as writer:
        for name, table in sheets.items():
            table.round(4).to_excel(writer, sheet_name=name[:31], index=False)
    print(f"\nSaved {len(sheets)} result sheets to {path}")


if __name__ == "__main__":
    sheets = {}   # sheet name -> results table

    df = load_long(UNIFIED_FILE)
    print(f"Participants: {df['participant'].nunique()}")
    sheets["Descriptives"] = descriptives(df)

    normality_tables = []
    for dv in ("acc_pct", "rt_ms"):
        title(f"DEPENDENT VARIABLE: {dv}")
        normal, norm_table = normality_checks(df, dv)
        normality_tables.append(norm_table)
        sheets[f"ANOVA_{dv}"] = rm_anova(df, dv, ["noise", "stim_type"])
        sheets[f"ttests_{dv}"] = planned_ttests(df, dv)
        if not normal:
            print("\n-> Normality violated: see the alternatives below.")
        sheets[f"nonparam_{dv}"] = nonparametric(df, dv)

    title("RT on log scale (alternative when RTs are skewed)")
    df["log_rt"] = np.log(df["rt_ms"])
    _, norm_table = normality_checks(df, "log_rt")
    normality_tables.append(norm_table)
    sheets["ANOVA_log_rt"] = rm_anova(df, "log_rt", ["noise", "stim_type"])
    sheets["Normality"] = pd.concat(normality_tables, ignore_index=True)

    title("OPTIONAL: 2x2x2 RM-ANOVA with congruency")
    dfc = load_long_congruency(UNIFIED_FILE)
    sheets["ANOVA3_acc_congruency"] = rm_anova(dfc, "acc_pct", ["noise", "stim_type", "congruency"])
    sheets["ANOVA3_rt_congruency"] = rm_anova(dfc, "rt_ms", ["noise", "stim_type", "congruency"])

    title("OPTIONAL: trial-level mixed models")
    sheets.update(mixed_models(RAW_DIR))

    save_to_excel(sheets, OUTPUT_FILE)

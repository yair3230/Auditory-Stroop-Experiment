from pathlib import Path
import pandas as pd


def unify_participant_csvs(input_folder: str, output_file: str) -> pd.DataFrame:
    """
    Reads all participant CSV files in `input_folder` and saves a single CSV
    at `output_file` with one row per participant.
    """
    folder = Path(input_folder)
    output_path = Path(output_file).resolve()

    csv_files = [
        f for f in sorted(folder.glob("*.csv"))
        if f.resolve() != output_path
    ]

    if not csv_files:
        raise FileNotFoundError(f"No CSV files found in: {folder}")

    rows = []

    for file_path in csv_files:
        df = pd.read_csv(file_path)

        # Ensure numeric types
        df["accuracy"] = pd.to_numeric(df["accuracy"], errors="coerce")
        df["rt_ms"] = pd.to_numeric(df["rt_ms"], errors="coerce")
        df["timed_out"] = pd.to_numeric(df["timed_out"], errors="coerce")

        # Valid RT trials: correct response and not timed out
        df_correct = df[(df["accuracy"] == 1) & (df["timed_out"] == 0)]

        # Basic participant metadata
        row = {
            "participant": df["participant"].iloc[0],
            "block_order": df["block_order"].iloc[0],
            "source_file": file_path.name,
            "total_trials": len(df),
            "overall_acc_pct": df["accuracy"].mean() * 100,
            "overall_mean_rt_ms": df_correct["rt_ms"].mean(),
            "overall_median_rt_ms": df_correct["rt_ms"].median(),
            "overall_timeout_pct": df["timed_out"].mean() * 100,
        }

        # Metrics per 2x2 condition (noise x stim_type)
        for noise in ["quiet", "noise"]:
            for stim_type in ["verbal", "non_verbal"]:
                label = f"{noise}_{stim_type}"
                sub = df[(df["noise"] == noise) & (df["stim_type"] == stim_type)]
                sub_correct = df_correct[
                    (df_correct["noise"] == noise) & (df_correct["stim_type"] == stim_type)
                ]

                row[f"{label}_n_trials"] = len(sub)
                row[f"{label}_acc_pct"] = sub["accuracy"].mean() * 100
                row[f"{label}_mean_rt_ms"] = sub_correct["rt_ms"].mean()
                row[f"{label}_median_rt_ms"] = sub_correct["rt_ms"].median()
                row[f"{label}_timeout_count"] = sub["timed_out"].sum()

                # Optional breakdown by Stroop congruency
                for cong in ["congruent", "incongruent"]:
                    c_label = f"{label}_{cong}"
                    c_sub = sub[sub["congruency"] == cong]
                    c_sub_correct = sub_correct[sub_correct["congruency"] == cong]

                    row[f"{c_label}_acc_pct"] = c_sub["accuracy"].mean() * 100
                    row[f"{c_label}_mean_rt_ms"] = c_sub_correct["rt_ms"].mean()

        rows.append(row)

    unified_df = pd.DataFrame(rows).sort_values("participant").reset_index(drop=True)
    unified_df.to_csv(output_path, index=False, encoding="utf-8-sig")
    print(f"Saved {len(unified_df)} participant(s) to {output_path}")
    return unified_df


if __name__ == "__main__":
    # Update these paths as needed
    INPUT_FOLDER = "Raw Data/"
    OUTPUT_FILE = "unified_data.csv"
    unify_participant_csvs(INPUT_FOLDER, OUTPUT_FILE)
import csv
import os
import random
from pathlib import Path
from psychopy import core, gui, data
from psychopy.logging import DATA

import consts
from audio_utils import load_white_noise
from consts import DATA_DIR
from trials import create_block_trials
from ui import ExperimentUI
from consent_generator import consent_generator

DO_CONSENT = False

consts.DATA_DIR.mkdir(exist_ok=True)

CSV_FIELDNAMES = [
    "participant",
    "block_order",
    "block_number",
    "trial_in_block",
    "condition_id",
    "condition_name",
    "noise",
    "stim_type",
    "speaker_gender",
    "semantic_content",
    "congruency",
    "speaker_id",
    "audio_file",
    "is_placeholder_tone",
    "correct_response",
    "participant_response",
    "accuracy",
    "rt_sec",
    "rt_ms",
    "timed_out",
    "iti_sec",
]


def get_participant_config() -> dict:
    """Shows the startup dialog and returns participant and block settings."""
    files = os.listdir(DATA_DIR)
    biggest_num = 0
    for item in files:
        if not item.startswith('sub-'):
            continue
        current_num = item[4:7]
        current_num = int(current_num)
        if current_num > biggest_num:
            biggest_num = current_num
    biggest_num +=1
    pid = str(biggest_num)
    while len(pid) < 3:
        pid = '0'+ pid
    exp_info = {
        "Participant ID": pid,
        "Block Order": list(consts.LATIN_SQUARE_ORDERS.keys()),
        "Fullscreen": False,
    }
    dlg = gui.DlgFromDict(dictionary=exp_info, title="Auditory Stroop Experiment")
    if not dlg.OK:
        core.quit()

    selected_order = consts.LATIN_SQUARE_ORDERS[exp_info["Block Order"]]
    if selected_order is None:
        block_sequence = [1, 2, 3, 4]
        random.shuffle(block_sequence)
    else:
        block_sequence = list(selected_order)

    return {
        "participant": exp_info["Participant ID"].strip() or "000",
        "block_sequence": block_sequence,
        "fullscreen": exp_info["Fullscreen"],
    }


def save_results_csv(csv_path: Path, rows: list[dict]) -> None:
    """Writes trial Raw Data once to a single CSV file without extra PsychoPy metadata columns."""
    if not rows:
        return
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_FIELDNAMES)
        writer.writeheader()
        writer.writerows(rows)


def print_summary(results_summary: list[dict]) -> None:
    """Prints mean accuracy and correct RT per 2x2 condition to the console."""
    print("\n=== EXPERIMENT SUMMARY ===")
    for cid, cinfo in consts.CONDITIONS.items():
        ctrials = [r for r in results_summary if r["condition_id"] == cid]
        if ctrials:
            acc_pct = 100.0 * sum(r["accuracy"] for r in ctrials) / len(ctrials)
            valid_rts = [r["rt_ms"] for r in ctrials if r["accuracy"] == 1 and r["rt_ms"] != ""]
            mean_rt = round(sum(valid_rts) / len(valid_rts), 1) if valid_rts else None
            print(f"{cinfo['name']}: Accuracy = {acc_pct:.1f}% | Mean Correct RT = {mean_rt} ms")


def run_experiment() -> None:
    config = get_participant_config()
    timestamp = data.getDateStr(format="%Y-%m-%d_%H-%M-%S")
    csv_path = consts.DATA_DIR / f"sub-{config['participant']}_{timestamp}.csv"
    block_order_str = str(config["block_sequence"])

    white_noise_sound, _ = load_white_noise(consts.WHITE_NOISE_PLACEHOLDER)
    results_summary: list[dict] = []

    def cleanup_on_exit() -> None:
        try:
            white_noise_sound.stop()
        except Exception:
            pass
        save_results_csv(csv_path, results_summary)

    ui = ExperimentUI(
        fullscreen=config["fullscreen"],
        on_exit_cleanup=cleanup_on_exit,
        on_tick=white_noise_sound.ensure_playing,
    )
    ui.show_message_screen(consts.WELCOME_MSG, show_emoji_legend=True)

    for block_num, condition_id in enumerate(config["block_sequence"], start=1):
        cond = consts.CONDITIONS[condition_id]
        block_trials = create_block_trials(condition_id)

        noise_desc = "עם רעש לבן ברקע" if cond["noise"] == "noise" else "ללא רעש רקע (שקט)"
        block_intro = (
            f"חלק {block_num} מתוך {len(config['block_sequence'])}\n"
            f"תנאי נוכחי: {noise_desc}\n\n"
            "זכור/י:\n"
            "קול גברי -> חץ שמאלי (כלב)   |   קול נשי -> חץ ימני (חתול)\n\n"
            "לחץ/י על מקש הרווח (Space) להתחלת הבלוק."
        )
        ui.show_message_screen(block_intro, show_emoji_legend=True)

        if cond["noise"] == "noise":
            white_noise_sound.play()
            ui.responsive_wait(consts.NOISE_PRE_ROLL_SEC)

        for trial_idx, trial in enumerate(block_trials, start=1):
            ui.check_quit()

            # 1. Fixation (500 ms)
            ui.show_fixation()

            # 2 & 3. Stimulus + Animal/Arrow Prompts + Response Window (up to 2000 ms)
            response_choice, rt_sec = ui.run_response_window(trial["sound_obj"])

            if response_choice is None:
                accuracy = 0
                rt_ms = ""
                timed_out = 1
            else:
                accuracy = 1 if response_choice == trial["correct_response"] else 0
                rt_ms = round(rt_sec * 1000.0, 2)
                timed_out = 0

            # 4. Random ITI (500 - 800 ms)
            iti_duration = ui.run_iti()

            results_summary.append({
                "participant": config["participant"],
                "block_order": block_order_str,
                "block_number": block_num,
                "trial_in_block": trial_idx,
                "condition_id": trial["condition_id"],
                "condition_name": trial["condition_name"],
                "noise": trial["noise"],
                "stim_type": trial["stim_type"],
                "speaker_gender": trial["speaker_gender"],
                "semantic_content": trial["semantic_content"],
                "congruency": trial["congruency"],
                "speaker_id": trial["speaker_id"],
                "audio_file": trial["audio_file"],
                "is_placeholder_tone": trial["is_placeholder_tone"],
                "correct_response": trial["correct_response"],
                "participant_response": response_choice if response_choice else "none",
                "accuracy": accuracy,
                "rt_sec": round(rt_sec, 4) if rt_sec is not None else "",
                "rt_ms": rt_ms,
                "timed_out": timed_out,
                "iti_sec": iti_duration,
            })

        if cond["noise"] == "noise":
            print("stopping")
            white_noise_sound.stop()

    save_results_csv(csv_path, results_summary)
    print_summary(results_summary)

    ui.show_message_screen(consts.END_MSG, show_emoji_legend=False)
    ui.close()
    core.quit()


if __name__ == "__main__":
    if DO_CONSENT:
        consent_generator()
    run_experiment()
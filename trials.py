import random

import consts
from audio_utils import load_target_sound


def gender_matches_content(gender: str, content: str) -> bool:
    """Returns True when speaker gender and semantic animal content are Stroop-congruent."""
    return (gender == "male" and content == "dog") or (gender == "female" and content == "cat")


def create_block_trials(condition_id: int) -> list[dict]:
    """Creates randomized trials for a single 2x2 condition block."""
    cond = consts.CONDITIONS[condition_id]
    stim_type = cond["stim_type"]
    noise_level = cond["noise"]

    base_stimuli = []
    for gender in ("male", "female"):
        correct_response = "dog" if gender == "male" else "cat"
        for content in ("dog", "cat"):
            congruency = "congruent" if gender_matches_content(gender, content) else "incongruent"
            for speaker_idx, filepath in enumerate(
                consts.AUDIO_PLACEHOLDERS[stim_type][gender][content], start=1
            ):
                snd_obj, is_placeholder = load_target_sound(filepath, gender, content, stim_type)
                base_stimuli.append({
                    "condition_id": condition_id,
                    "condition_name": cond["name"],
                    "noise": noise_level,
                    "stim_type": stim_type,
                    "speaker_gender": gender,
                    "semantic_content": content,
                    "congruency": congruency,
                    "speaker_id": speaker_idx,
                    "audio_file": filepath.name,
                    "is_placeholder_tone": is_placeholder,
                    "correct_response": correct_response,
                    "sound_obj": snd_obj,
                })

    trials = []
    for _ in range(consts.REPEATS_PER_BLOCK):
        batch = list(base_stimuli)
        random.shuffle(batch)
        if trials and batch[0]["audio_file"] == trials[-1]["audio_file"]:
            batch.append(batch.pop(0))
        trials.extend(batch)

    return trials
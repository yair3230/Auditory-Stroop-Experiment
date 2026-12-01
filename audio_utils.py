from pathlib import Path
import numpy as np
from psychopy import prefs, sound

import consts

_SPEAKER_INITIALIZED = False
_SOUND_CACHE: dict[tuple, tuple] = {}


def _lock_first_speaker(snd) -> None:
    """
    Lets PsychoPy emit its 'No default speaker specified...' warning once on the
    first Sound object, then locks that detected speaker in prefs for subsequent sounds.
    """
    global _SPEAKER_INITIALIZED
    if _SPEAKER_INITIALIZED:
        return
    _SPEAKER_INITIALIZED = True

    speaker_info = getattr(snd, "speaker", None)
    device_name = None
    if isinstance(speaker_info, dict):
        device_name = speaker_info.get("DeviceName") or speaker_info.get("name")
    elif isinstance(speaker_info, str) and speaker_info:
        device_name = speaker_info

    if device_name and device_name != "default":
        prefs.hardware["audioDevice"] = [device_name]


def load_target_sound(filepath: Path, gender: str, content: str, stim_type: str):
    """Loads (and caches) a real .wav stimulus if present; otherwise creates a 600 ms placeholder tone."""
    cache_key = (filepath, gender, content, stim_type)
    if cache_key in _SOUND_CACHE:
        return _SOUND_CACHE[cache_key]

    if filepath.exists():
        snd = sound.Sound(value=str(filepath))
        _lock_first_speaker(snd)
        snd.setVolume(consts.TARGET_VOLUME)
        result = (snd, False)
        _SOUND_CACHE[cache_key] = result
        return result

    if not consts.USE_SYNTHETIC_FALLBACK:
        raise FileNotFoundError(
            f"Missing audio file: {filepath}. Add the .wav file or set USE_SYNTHETIC_FALLBACK = True."
        )

    base_freq = 160 if gender == "male" else 340
    if content == "cat":
        base_freq += 35
    if stim_type == "non_verbal":
        base_freq += 15

    snd = sound.Sound(
        value=base_freq,
        secs=consts.PLACEHOLDER_TONE_SEC,
        sampleRate=consts.SAMPLE_RATE,
    )
    _lock_first_speaker(snd)
    snd.setVolume(consts.TARGET_VOLUME)
    result = (snd, True)
    _SOUND_CACHE[cache_key] = result
    return result


def load_white_noise(filepath: Path):
    """Loads white_noise.wav on loop if present; otherwise generates looping white noise."""
    if filepath.exists():
        noise_snd = sound.Sound(value=str(filepath), loops=-1)
        _lock_first_speaker(noise_snd)
        noise_snd.setVolume(consts.WHITE_NOISE_VOLUME)
        return noise_snd, False

    if not consts.USE_SYNTHETIC_FALLBACK:
        raise FileNotFoundError(
            f"Missing white noise file: {filepath}. Add white_noise.wav or set USE_SYNTHETIC_FALLBACK = True."
        )

    rng = np.random.default_rng(42)
    noise_wave = rng.normal(
        loc=0.0,
        scale=0.15,
        size=consts.SAMPLE_RATE * consts.SYNTH_NOISE_SEC,
    ).astype(np.float32)
    noise_snd = sound.Sound(value=noise_wave, sampleRate=consts.SAMPLE_RATE, loops=-1)
    _lock_first_speaker(noise_snd)
    noise_snd.setVolume(consts.WHITE_NOISE_VOLUME)
    return noise_snd, True
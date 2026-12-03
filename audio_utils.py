import time
from pathlib import Path
import numpy as np
from psychopy import prefs, sound

import consts

_SPEAKER_INITIALIZED = False
_SOUND_CACHE: dict[tuple, tuple] = {}


class LoopingNoise:
    """Wraps a PsychoPy Sound so background noise loops cleanly and stops on demand."""

    def __init__(self, snd, buffer_duration_sec: float):
        self.snd = snd
        self.buffer_duration_sec = max(1.0, float(buffer_duration_sec))
        self._is_ptb = "backend_ptb" in type(snd).__module__
        self._should_play = False
        self._is_playing = False
        self._last_start_time = 0.0

    def _start_playback(self) -> None:
        self._last_start_time = time.monotonic()
        self._is_playing = True
        if self._is_ptb:
            # PsychPortAudio uses repetitions=0 for infinite hardware looping
            self.snd.play(loops=0)
        else:
            self.snd.play(loops=-1)

    def play(self) -> None:
        if self._is_playing:
            return
        self._should_play = True
        self._start_playback()

    def ensure_playing(self) -> None:
        """Fallback loop monitor for non-PTB backends that ignore loops=-1."""
        if not self._should_play or self._is_ptb:
            return
        elapsed = time.monotonic() - self._last_start_time
        if elapsed >= (self.buffer_duration_sec - 0.25):
            try:
                self.snd.stop()
            except Exception:
                pass
            self._start_playback()

    def stop(self) -> None:
        self._should_play = False
        self._is_playing = False
        try:
            self.snd.stop()
        except Exception:
            pass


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


def load_white_noise(filepath: Path) -> tuple[LoopingNoise, bool]:
    """Loads white_noise.wav (tiled for seamless looping) or generates continuous white noise."""
    if filepath.exists():
        base_snd = sound.Sound(value=str(filepath))
        _lock_first_speaker(base_snd)

        snd_arr = getattr(base_snd, "sndArr", None)
        sample_rate = getattr(base_snd, "sampleRate", consts.SAMPLE_RATE)
        buffer_sec = float(consts.MIN_NOISE_BUFFER_SEC)

        if isinstance(snd_arr, np.ndarray) and len(snd_arr) > 0:
            min_samples = int(sample_rate * consts.MIN_NOISE_BUFFER_SEC)
            if len(snd_arr) < min_samples:
                repeats = int(np.ceil(min_samples / len(snd_arr)))
                tiled_arr = (
                    np.tile(snd_arr, repeats)
                    if snd_arr.ndim == 1
                    else np.tile(snd_arr, (repeats, 1))
                )
                noise_snd = sound.Sound(value=tiled_arr, sampleRate=sample_rate)
                buffer_sec = len(tiled_arr) / float(sample_rate)
            else:
                noise_snd = base_snd
                buffer_sec = len(snd_arr) / float(sample_rate)
        else:
            noise_snd = base_snd

        noise_snd.setVolume(consts.WHITE_NOISE_VOLUME)
        return LoopingNoise(noise_snd, buffer_duration_sec=buffer_sec), False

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
    noise_snd = sound.Sound(value=noise_wave, sampleRate=consts.SAMPLE_RATE)
    _lock_first_speaker(noise_snd)
    noise_snd.setVolume(consts.WHITE_NOISE_VOLUME)
    return LoopingNoise(noise_snd, buffer_duration_sec=float(consts.SYNTH_NOISE_SEC)), True
from pathlib import Path

# ==============================================================================
# AUDIO & EXPERIMENT PARAMETERS
# ==============================================================================

# Set to True to auto-generate placeholder tones/white noise when .wav files
# are not yet present in ./Experiment Files/. Once you add your .wav files, the script
# will automatically load them instead.
# !! Set to False before running real participants, otherwise a misnamed file
# !! silently turns into a beep tone (logged as is_placeholder_tone in the CSV).
USE_SYNTHETIC_FALLBACK = True

# Number of times all 12 unique stimuli repeat inside each condition block
# (12 unique stimuli x 2 repeats = 24 trials per condition; 96 trials total)
REPEATS_PER_BLOCK = 2

# Constant volume levels (0.0 to 1.0) — keep target files RMS-normalized
TARGET_VOLUME = 0.8
WHITE_NOISE_VOLUME = 0.8    # same as TARGET_VOLUME -> SNR is set by prepare_stimuli.py --snr
SAMPLE_RATE = 44100
PLACEHOLDER_TONE_SEC = 0.600
SYNTH_NOISE_SEC = 10

# Timing parameters (in seconds, matching specification in ms)
FIXATION_DURATION = 0.500     # 500 ms
MAX_RESPONSE_WINDOW = 2.000   # 2000 ms from sound onset
ITI_MIN = 0.500               # 500 ms
ITI_MAX = 0.800               # 800 ms
NOISE_PRE_ROLL_SEC = 0.500    # 500 ms stabilization before first noise trial

# Response key mappings
DOG_KEY = "left"              # Left arrow -> Dog (Male voice)
CAT_KEY = "right"             # Right arrow -> Cat (Female voice)

# ==============================================================================
# DIRECTORY & STIMULUS FILE PLACEHOLDERS
# ==============================================================================

BASE_DIR = Path(__file__).resolve().parent
STIM_DIR = BASE_DIR / "Experiment Files"   # matches the folders in the repo
DATA_DIR = BASE_DIR / "Raw Data"

WHITE_NOISE_PLACEHOLDER = STIM_DIR / "white_noise.wav"

# AUDIO_PLACEHOLDERS[stim_type][speaker_gender][semantic_content] -> list of 3 speaker files
AUDIO_PLACEHOLDERS = {
    "verbal": {
        "male": {
            "dog": [
                STIM_DIR / "verbal" / "male_dog_1.wav",  # Male 1: "כלב"
                STIM_DIR / "verbal" / "male_dog_2.wav",  # Male 2: "כלב"
                STIM_DIR / "verbal" / "male_dog_3.wav",  # Male 3: "כלב"
            ],
            "cat": [
                STIM_DIR / "verbal" / "male_cat_1.wav",  # Male 1: "חתול"
                STIM_DIR / "verbal" / "male_cat_2.wav",  # Male 2: "חתול"
                STIM_DIR / "verbal" / "male_cat_3.wav",  # Male 3: "חתול"
            ],
        },
        "female": {
            "dog": [
                STIM_DIR / "verbal" / "female_dog_1.wav",  # Female 1: "כלב"
                STIM_DIR / "verbal" / "female_dog_2.wav",  # Female 2: "כלב"
                STIM_DIR / "verbal" / "female_dog_3.wav",  # Female 3: "כלב"
            ],
            "cat": [
                STIM_DIR / "verbal" / "female_cat_1.wav",  # Female 1: "חתול"
                STIM_DIR / "verbal" / "female_cat_2.wav",  # Female 2: "חתול"
                STIM_DIR / "verbal" / "female_cat_3.wav",  # Female 3: "חתול"
            ],
        },
    },
    "non_verbal": {
        "male": {
            "dog": [
                STIM_DIR / "non_verbal" / "male_dog_1.wav",  # Male 1: "הב הב"
                STIM_DIR / "non_verbal" / "male_dog_2.wav",  # Male 2: "הב הב"
                STIM_DIR / "non_verbal" / "male_dog_3.wav",  # Male 3: "הב הב"
            ],
            "cat": [
                STIM_DIR / "non_verbal" / "male_cat_1.wav",  # Male 1: "מיאו"
                STIM_DIR / "non_verbal" / "male_cat_2.wav",  # Male 2: "מיאו"
                STIM_DIR / "non_verbal" / "male_cat_3.wav",  # Male 3: "מיאו"
            ],
        },
        "female": {
            "dog": [
                STIM_DIR / "non_verbal" / "female_dog_1.wav",  # Female 1: "הב הב"
                STIM_DIR / "non_verbal" / "female_dog_2.wav",  # Female 2: "הב הב"
                STIM_DIR / "non_verbal" / "female_dog_3.wav",  # Female 3: "הב הב"
            ],
            "cat": [
                STIM_DIR / "non_verbal" / "female_cat_1.wav",  # Female 1: "מיאו"
                STIM_DIR / "non_verbal" / "female_cat_2.wav",  # Female 2: "מיאו"
                STIM_DIR / "non_verbal" / "female_cat_3.wav",  # Female 3: "מיאו"
            ],
        },
    },
}

# ==============================================================================
# 2x2 EXPERIMENTAL DESIGN & COUNTERBALANCING
# ==============================================================================

CONDITIONS = {
    1: {"name": "Condition_1_Quiet_Verbal",     "noise": "quiet", "stim_type": "verbal"},
    2: {"name": "Condition_2_Quiet_NonVerbal",  "noise": "quiet", "stim_type": "non_verbal"},
    3: {"name": "Condition_3_Noise_Verbal",     "noise": "noise", "stim_type": "verbal"},
    4: {"name": "Condition_4_Noise_NonVerbal",  "noise": "noise", "stim_type": "non_verbal"},
}

LATIN_SQUARE_ORDERS = {
    "Order 1 (1-2-4-3)": [1, 2, 4, 3],
    "Order 2 (2-3-1-4)": [2, 3, 1, 4],
    "Order 3 (3-4-2-1)": [3, 4, 2, 1],
    "Order 4 (4-1-3-2)": [4, 1, 3, 2],
    "Random":            None,
}

# ==============================================================================
# DISPLAY, UI & HEBREW TEXT CONSTANTS
# ==============================================================================

WINDOW_SIZE = (1280, 800)
WINDOW_COLOR = [-0.15, -0.15, -0.15]
HEBREW_FONT = "Arial"

CARD_WIDTH = 0.26
CARD_HEIGHT = 0.26
CARD_FILL_COLOR = [0.12, 0.12, 0.12]
CARD_LINE_COLOR = "white"
CARD_LINE_WIDTH = 3

DOG_CARD_POS = (-0.25, 0.03)
CAT_CARD_POS = (0.25, 0.03)
DOG_ARROW_POS = (-0.25, -0.17)
CAT_ARROW_POS = (0.25, -0.17)

EMOJI_ICON_SIZE = (0.17, 0.17)
ARROW_ICON_SIZE = (0.095, 0.095)
EMOJI_CANVAS_PX = 240

WELCOME_MSG = (
    "שלום ותודה על השתתפותך בניסוי!\n\n"
    "במהלך הניסוי תשמע/י קולות שונים.\n"
    "עליך לזהות את מגדר הדובר/ת בלבד, ולהתעלם מתוכן המילה או הצליל:\n\n"
    "• כאשר נשמע קול גברי — יש ללחוץ על החץ השמאלי במקלדת (כלב).\n"
    "• כאשר נשמע קול נשי — יש ללחוץ על החץ הימני במקלדת (חתול).\n\n"
    "יש להגיב במהירות ובדיוק המרביים.\n"
    "לחץ/י על מקש הרווח (Space) כדי להתחיל."
)

END_MSG = (
    "הניסוי הסתיים!\n\n"
    "תודה רבה על השתתפותך.\n"
    "לחץ/י על מקש הרווח (Space) לסגירת המסך."
)
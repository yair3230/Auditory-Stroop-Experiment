import random
import platform
from PIL import Image, ImageDraw, ImageFont
from psychopy import visual, core, event, constants

import consts

_RESAMPLE_LANCZOS = getattr(Image, "Resampling", Image).LANCZOS


def render_emoji_image(
    emoji_char: str,
    fallback_kind: str,
    canvas_size: int = consts.EMOJI_CANVAS_PX,
) -> Image.Image:
    """
    Renders a full-color system emoji onto a transparent RGBA PIL Image
    using a padded canvas and pixel-alpha crop so wide/arrow glyphs never clip.
    """
    sys_name = platform.system()
    if sys_name == "Windows":
        font_candidates = [("seguiemj.ttf", 150)]
    elif sys_name == "Darwin":
        font_candidates = [
            ("/System/Library/Fonts/Apple Color Emoji.ttc", 137),
            ("/System/Library/Fonts/Apple Color Emoji.ttc", 160),
        ]
    else:
        font_candidates = [
            ("/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf", 109),
            ("NotoColorEmoji.ttf", 109),
        ]

    pad_size = canvas_size * 3
    for font_path, font_size in font_candidates:
        try:
            font = ImageFont.truetype(font_path, size=font_size)
            temp_img = Image.new("RGBA", (pad_size, pad_size), (0, 0, 0, 0))
            draw = ImageDraw.Draw(temp_img)
            draw.text((canvas_size, canvas_size), emoji_char, font=font, embedded_color=True)

            alpha_bbox = temp_img.getbbox()
            if alpha_bbox is not None:
                glyph = temp_img.crop(alpha_bbox)
                max_dim = int(canvas_size * 0.85)
                if glyph.width > max_dim or glyph.height > max_dim:
                    scale = min(max_dim / glyph.width, max_dim / glyph.height)
                    new_size = (max(1, int(glyph.width * scale)), max(1, int(glyph.height * scale)))
                    glyph = glyph.resize(new_size, _RESAMPLE_LANCZOS)

                out_img = Image.new("RGBA", (canvas_size, canvas_size), (0, 0, 0, 0))
                paste_x = (canvas_size - glyph.width) // 2
                paste_y = (canvas_size - glyph.height) // 2
                out_img.paste(glyph, (paste_x, paste_y), glyph)
                return out_img
        except Exception:
            continue

    # Programmatic fallback icons if no color emoji font is installed on the OS
    img = Image.new("RGBA", (canvas_size, canvas_size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    if fallback_kind == "dog":
        draw.ellipse([25, 55, 75, 165], fill=(139, 90, 43, 255))
        draw.ellipse([165, 55, 215, 165], fill=(139, 90, 43, 255))
        draw.ellipse([48, 40, 192, 195], fill=(210, 160, 105, 255))
        draw.ellipse([85, 95, 103, 115], fill=(30, 30, 30, 255))
        draw.ellipse([137, 95, 155, 115], fill=(30, 30, 30, 255))
        draw.ellipse([106, 130, 134, 152], fill=(40, 25, 20, 255))
    elif fallback_kind == "cat":
        draw.polygon([(45, 95), (60, 25), (105, 65)], fill=(235, 165, 65, 255))
        draw.polygon([(195, 95), (180, 25), (135, 65)], fill=(235, 165, 65, 255))
        draw.ellipse([45, 50, 195, 195], fill=(245, 185, 85, 255))
        draw.ellipse([82, 100, 100, 120], fill=(30, 30, 30, 255))
        draw.ellipse([140, 100, 158, 120], fill=(30, 30, 30, 255))
        draw.polygon([(110, 132), (130, 132), (120, 146)], fill=(235, 110, 130, 255))
        draw.line([(25, 132), (75, 138)], fill=(60, 60, 60, 255), width=4)
        draw.line([(25, 150), (75, 148)], fill=(60, 60, 60, 255), width=4)
        draw.line([(165, 138), (215, 132)], fill=(60, 60, 60, 255), width=4)
        draw.line([(165, 148), (215, 150)], fill=(60, 60, 60, 255), width=4)
    elif fallback_kind == "left_arrow":
        draw.rounded_rectangle([24, 24, 216, 216], radius=36, fill=(45, 125, 210, 255))
        draw.polygon([(60, 120), (122, 68), (122, 172)], fill=(255, 255, 255, 255))
        draw.rectangle([118, 98, 182, 142], fill=(255, 255, 255, 255))
    elif fallback_kind == "right_arrow":
        draw.rounded_rectangle([24, 24, 216, 216], radius=36, fill=(45, 125, 210, 255))
        draw.polygon([(180, 120), (118, 68), (118, 172)], fill=(255, 255, 255, 255))
        draw.rectangle([58, 98, 122, 142], fill=(255, 255, 255, 255))
    return img


class ExperimentUI:
    """Manages the PsychoPy window, visual stimuli, keyboard polling, and clean exit."""

    def __init__(self, fullscreen: bool, on_exit_cleanup=None, on_tick=None):
        self.on_exit_cleanup = on_exit_cleanup
        self.on_tick = on_tick
        self.window_closed = False

        self.win = visual.Window(
            size=consts.WINDOW_SIZE,
            fullscr=fullscreen,
            units="height",
            color=consts.WINDOW_COLOR,
            allowGUI=True,
        )
        if hasattr(self.win, "winHandle") and self.win.winHandle is not None:
            self.win.winHandle.on_close = self._on_window_close

        # Hide mouse cursor since responses are collected via keyboard arrow keys
        event.Mouse(win=self.win, visible=False)

        dog_pil = render_emoji_image("🐶", fallback_kind="dog")
        cat_pil = render_emoji_image("🐱", fallback_kind="cat")
        left_arrow_pil = render_emoji_image("⬅️", fallback_kind="left_arrow")
        right_arrow_pil = render_emoji_image("➡️", fallback_kind="right_arrow")

        self.fixation = visual.TextStim(
            win=self.win,
            text="+",
            height=0.09,
            color="white",
            pos=(0, 0),
        )

        # Left visual prompt: Dog + Left Arrow (Male voice)
        self.dog_card_box = visual.Rect(
            win=self.win,
            width=consts.CARD_WIDTH,
            height=consts.CARD_HEIGHT,
            pos=consts.DOG_CARD_POS,
            fillColor=consts.CARD_FILL_COLOR,
            lineColor=consts.CARD_LINE_COLOR,
            lineWidth=consts.CARD_LINE_WIDTH,
        )
        self.dog_emoji_stim = visual.ImageStim(
            win=self.win,
            image=dog_pil,
            size=consts.EMOJI_ICON_SIZE,
            pos=consts.DOG_CARD_POS,
        )
        self.left_arrow_stim = visual.ImageStim(
            win=self.win,
            image=left_arrow_pil,
            size=consts.ARROW_ICON_SIZE,
            pos=consts.DOG_ARROW_POS,
        )

        # Right visual prompt: Cat + Right Arrow (Female voice)
        self.cat_card_box = visual.Rect(
            win=self.win,
            width=consts.CARD_WIDTH,
            height=consts.CARD_HEIGHT,
            pos=consts.CAT_CARD_POS,
            fillColor=consts.CARD_FILL_COLOR,
            lineColor=consts.CARD_LINE_COLOR,
            lineWidth=consts.CARD_LINE_WIDTH,
        )
        self.cat_emoji_stim = visual.ImageStim(
            win=self.win,
            image=cat_pil,
            size=consts.EMOJI_ICON_SIZE,
            pos=consts.CAT_CARD_POS,
        )
        self.right_arrow_stim = visual.ImageStim(
            win=self.win,
            image=right_arrow_pil,
            size=consts.ARROW_ICON_SIZE,
            pos=consts.CAT_ARROW_POS,
        )

        self.instruction_text = visual.TextStim(
            win=self.win,
            text="",
            font=consts.HEBREW_FONT,
            languageStyle="RTL",
            height=0.036,
            wrapWidth=1.15,
            color="white",
            pos=(0, 0.08),
        )

        # Instruction legend spatially aligned with the left/right arrow keys
        self.legend_items = [
            visual.ImageStim(win=self.win, image=left_arrow_pil, size=(0.065, 0.065), pos=(-0.46, -0.23)),
            visual.ImageStim(win=self.win, image=dog_pil, size=(0.075, 0.075), pos=(-0.37, -0.23)),
            visual.TextStim(
                win=self.win,
                text="=  קול גברי",
                font=consts.HEBREW_FONT,
                languageStyle="RTL",
                height=0.038,
                color="white",
                pos=(-0.21, -0.23),
            ),
            visual.TextStim(
                win=self.win,
                text="|",
                font=consts.HEBREW_FONT,
                height=0.045,
                color="white",
                pos=(0.0, -0.23),
            ),
            visual.TextStim(
                win=self.win,
                text="קול נשי  =",
                font=consts.HEBREW_FONT,
                languageStyle="RTL",
                height=0.038,
                color="white",
                pos=(0.21, -0.23),
            ),
            visual.ImageStim(win=self.win, image=cat_pil, size=(0.075, 0.075), pos=(0.37, -0.23)),
            visual.ImageStim(win=self.win, image=right_arrow_pil, size=(0.065, 0.065), pos=(0.46, -0.23)),
        ]

        self.rt_clock = core.Clock()

    def _on_window_close(self, *args):
        """Captures OS window 'X' button clicks without tearing down GL mid-loop."""
        self.window_closed = True

    def check_quit(self):
        """Handles Escape key, window 'X' button, and background tick callbacks."""
        if self.on_tick is not None:
            self.on_tick()

        if hasattr(self.win, "winHandle") and self.win.winHandle is not None:
            try:
                self.win.winHandle.dispatch_events()
            except Exception:
                pass

        if (
                self.window_closed
                or getattr(self.win, "_closed", False)
                or "escape" in event.getKeys(keyList=["escape"])
        ):
            if self.on_exit_cleanup is not None:
                self.on_exit_cleanup()
            self.close()
            core.quit()

    def responsive_wait(self, duration_sec: float):
        """Waits for duration_sec while keeping window 'X' and Escape responsive."""
        timer = core.Clock()
        while timer.getTime() < duration_sec:
            self.check_quit()
            core.wait(0.005)

    def show_message_screen(self, hebrew_msg: str, show_emoji_legend: bool = False):
        """Displays instructions and waits for Spacebar press."""
        event.clearEvents(eventType="keyboard")
        self.instruction_text.text = hebrew_msg

        while True:
            self.check_quit()
            self.instruction_text.draw()
            if show_emoji_legend:
                for item in self.legend_items:
                    item.draw()
            self.win.flip()

            if "space" in event.getKeys(keyList=["space"]):
                break
            core.wait(0.01)

    def show_fixation(self):
        """Displays the fixation cross for FIXATION_DURATION."""
        self.fixation.draw()
        self.win.flip()
        self.responsive_wait(consts.FIXATION_DURATION)

    def run_response_window(self, sound_obj) -> tuple[str | None, float | None]:
        """Displays animal + arrow prompts, plays target audio, and records Left/Right arrow RT."""
        self.dog_card_box.draw()
        self.dog_emoji_stim.draw()
        self.left_arrow_stim.draw()

        self.cat_card_box.draw()
        self.cat_emoji_stim.draw()
        self.right_arrow_stim.draw()

        self.win.flip()

        event.clearEvents(eventType="keyboard")
        sound_obj.play()
        self.rt_clock.reset()

        response_choice = None
        rt_sec = None

        while self.rt_clock.getTime() < consts.MAX_RESPONSE_WINDOW:
            self.check_quit()
            keys = event.getKeys(
                keyList=[consts.DOG_KEY, consts.CAT_KEY],
                timeStamped=self.rt_clock,
            )
            if keys:
                key_name, key_rt = keys[0]
                rt_sec = key_rt
                response_choice = "dog" if key_name == consts.DOG_KEY else "cat"
                break
            core.wait(0.001)

        try:
            sound_obj.stop()
        except Exception:
            pass
        return response_choice, rt_sec

    def run_iti(self) -> float:
        """Displays a blank inter-trial interval between ITI_MIN and ITI_MAX."""
        iti_duration = round(random.uniform(consts.ITI_MIN, consts.ITI_MAX), 4)
        self.win.flip()
        self.responsive_wait(iti_duration)
        return iti_duration

    def close(self):
        """Safely closes the PsychoPy window."""
        try:
            self.win.close()
        except Exception:
            pass
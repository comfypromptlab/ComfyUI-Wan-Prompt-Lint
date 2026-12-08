"""Wan Prompt Lint - the rules. Plain Python, no ComfyUI imports, no model.

Each rule comes from a real defect in a real production: a clip that came
back wrong, where the cause turned out to be a sentence in the prompt rather
than the seed or the model. The linter does not rewrite anything. It reads
the prompt and says what is likely to go wrong, and why.
"""
from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class Finding:
    rule: str        # short id, e.g. "escalating-atmosphere"
    level: str       # "warn" or "note"
    found: str       # the words in the prompt that triggered it
    why: str         # what tends to happen
    fix: str         # what to write instead

    def line(self) -> str:
        mark = "WARN" if self.level == "warn" else "note"
        return f'[{mark}] {self.rule}: "{self.found}"\n       {self.why}\n       Try: {self.fix}'


def _rx(pattern: str) -> re.Pattern:
    return re.compile(pattern, re.IGNORECASE)


_ATMOSPHERE = (r"steam|smoke|fog|mist|haze|dust|sparks?|embers?|ash|vapou?r|"
               r"bubbles|foam|spray|flames?|fire")
_GROWS = (r"rises?|rising|billows?|billowing|pours?|pouring|swirls?|swirling|"
          r"drifts?|drifting|fills?|filling|spreads?|spreading|curls?|curling|"
          r"wafts?|wafting|streams?|streaming|erupts?|bursts?")
_PROPS = (r"doors?|cabinets?|drawers?|gates?|windows?|shutters?|curtains?|lids?|"
          r"papers?|pages?|books?|cups?|mugs?|glass(?:es)?|plates?|bottles?|chairs?|"
          r"lamps?|signs?|flags?")
_PROP_MOVES = (r"swings?|swinging|creaks?|creaking|slams?|slamming|opens?|opening|"
               r"closes?|closing|slides?|sliding|falls?|falling|tips?|tipping|"
               r"flutters?|fluttering|rattles?|rattling|topples?|flips?|flipping|"
               r"spins?|spinning|rolls?|rolling|shakes?|shaking")
_STILL_CAM = r"static (?:shot|camera|frame)|locked[- ]off|tripod|fixed camera|camera (?:is |stays |remains )?(?:still|static|fixed|locked)"
_MOVING_CAM = (r"doll(?:y|ies)|push(?:es)?[- ]in|pull(?:s)?[- ]back|pull(?:s)?[- ]out|"
               r"zooms?|pans?|panning|tilts?|orbits?|orbiting|tracking shot|"
               r"crane|handheld|camera (?:moves|circles|follows|flies|sweeps)")

RULES: list[tuple[str, str, re.Pattern, str, str]] = [
    ("escalating-atmosphere", "warn",
     _rx(rf"\b(?:{_ATMOSPHERE})\b[^.;,]{{0,30}}\b(?:{_GROWS})\b|"
         rf"\b(?:{_GROWS})\b[^.;,]{{0,20}}\b(?:{_ATMOSPHERE})\b"),
     "Atmosphere given a motion verb keeps growing for the whole clip. A wisp of "
     "steam becomes a smoke machine by second five.",
     "describe it as already there and small ('a faint thin wisp of steam above "
     "the cup'), with no verb that makes it travel."),

    ("prop-motion", "warn",
     _rx(rf"\b(?:{_PROPS})\b[^.;,]{{0,25}}\b(?:{_PROP_MOVES})\b"),
     "Every motion you name will be performed, usually more than once. Set "
     "dressing written with a verb becomes the action of the shot.",
     "if the prop is not the subject, describe it at rest or leave it out. A door "
     "drawn half-open in the start frame will also finish its swing; that needs "
     "a new frame, not new words."),

    ("identity-lock", "warn",
     _rx(r"\b(?:same|identical)\b[^.;]{0,40}\b(?:woman|man|person|people|girl|boy|"
         r"character|face|couple|husband|wife)\b|"
         r"\bidentical to the (?:start|first|reference) (?:frame|image)\b|"
         r"\bkeep (?:her|his|their) (?:face|identity|appearance)\b"),
     "An identity lock only holds people who are IN the start frame. If the frame "
     "is empty, or shows one person and the lock names two, the model invents the "
     "missing person - often mirroring the real one.",
     "name exactly the people visible in the start frame. If there are none, "
     "delete the sentence."),

    ("grade-words", "warn",
     _rx(r"\bcolou?r grad(?:e|ed|ing)\b|\b(?:warm|cool|golden(?:[- ]hour)?|amber|teal|orange|blue)"
         r"[- ](?:and[- ](?:orange|teal|blue)[- ])?(?:grade|tones?|tint|cast|wash|look)\b|"
         r"\bteal and orange\b|\bcinematic colou?rs?\b|\bLUT\b|"
         r"\b(?:thick|rich|deep|heavy) (?:amber|golden|orange|teal) light\b"),
     "Grade language is not read as a grade. It is read as 'make everything that "
     "color', and comes back as a flat wash with no true whites.",
     "describe the light physically (where the sun is, what it rakes across, how "
     "long the shadows are) and do the grade in post, where it is reversible."),

    ("negation", "warn",
     _rx(r"\b(?:no|without|free of|absent of|lacking)\s+(?:\w+\s){0,2}\w+|"
         r"\b(?:does not|doesn't|do not|don't|is not|isn't|are not|aren't|"
         r"will not|won't|cannot|can't)\s+\w+"),
     "The model reads the noun, not the 'no'. Naming a thing in order to forbid it "
     "is the most reliable way to get it.",
     "write what IS in the shot. If you need something absent, leave it unnamed "
     "and put it in the negative prompt (when CFG is above 1)."),

    ("restraint", "note",
     _rx(r"\bstays? (?:completely |perfectly |totally )?still\b|\bmotionless\b|"
         r"\bremains? (?:completely |perfectly )?(?:still|static|in place)\b|"
         r"\bbarely (?:moves?|moving|perceptible)\b|\bnever (?:moves?|grows?|billows?)\b|"
         r"\b(?:very |extremely )(?:subtle|slight|slow|gentle)\b"),
     "Video models are poor at restraint. A subject told to hold still still "
     "drifts, and an action asked for 'very subtly' still plays at full size.",
     "for near-stillness, take the calmest stretch of a normal take and slow it "
     "in the edit; do not expect the prompt to hold it."),

    ("camera-conflict", "warn", _rx(r"$^"),      # handled in code: needs two matches
     "The prompt asks for a still camera and a moving one. The model picks one, "
     "and not always the same one twice.",
     "choose one camera instruction and delete the other."),

    ("too-many-beats", "note", _rx(r"$^"),       # handled in code: a count
     "A five-second clip holds one clear action, two at most. Extra beats are "
     "dropped, merged, or rushed into a smear.",
     "split the action across shots, one beat per clip."),
]

_BEAT = _rx(r"\bthen\b|\bafter that\b|\bnext,|\bfinally\b|\bbefore (?:she|he|they|it)\b|"
            r"\bas soon as\b|\bfollowed by\b")


def lint(positive: str, negative: str = "", cfg: float | None = None) -> list[Finding]:
    text = " ".join((positive or "").split())
    out: list[Finding] = []
    seen: set[tuple[str, str]] = set()

    def add(rule: str, level: str, found: str, why: str, fix: str) -> None:
        key = (rule, found.lower())
        if key not in seen:
            seen.add(key)
            out.append(Finding(rule, level, found.strip(), why, fix))

    for rule, level, rx, why, fix in RULES:
        if rule in ("camera-conflict", "too-many-beats"):
            continue
        for m in rx.finditer(text):
            add(rule, level, m.group(0), why, fix)

    still, moving = _rx(_STILL_CAM).search(text), _rx(rf"\b(?:{_MOVING_CAM})\b").search(text)
    if still and moving:
        r = next(x for x in RULES if x[0] == "camera-conflict")
        add(r[0], r[1], f"{still.group(0)} / {moving.group(0)}", r[3], r[4])

    beats = _BEAT.findall(text)
    if len(beats) >= 2:
        r = next(x for x in RULES if x[0] == "too-many-beats")
        add(r[0], r[1], f"{len(beats) + 1} beats: " + ", ".join(b.strip() for b in beats),
            r[3], r[4])

    if (negative or "").strip() and cfg is not None and cfg <= 1.0:
        add("inert-negative", "warn", f"negative prompt with CFG {cfg:g}",
            "At CFG 1.0 the negative prompt is not used at all. This is the normal "
            "setting with Lightning / turbo LoRAs, so nothing you wrote there has "
            "any effect on this render.",
            "fix the positive prompt instead, or raise CFG above 1 (slower, and it "
            "changes the look with distilled LoRAs).")
    return out


def report(findings: list[Finding]) -> str:
    if not findings:
        return "Wan Prompt Lint: clean - nothing flagged."
    warns = sum(1 for f in findings if f.level == "warn")
    head = (f"Wan Prompt Lint: {warns} warning(s), {len(findings) - warns} note(s). "
            "The prompt was not changed.")
    return head + "\n\n" + "\n\n".join(f.line() for f in findings)

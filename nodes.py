"""The ComfyUI node. All the thinking is in lint.py."""
from __future__ import annotations

from .lint import lint, report


class WanPromptLint:
    """Reads a video prompt before the render and warns about wording that is
    known to cause artifacts. Passes the prompt through unchanged."""

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "positive": ("STRING", {"multiline": True, "default": ""}),
            },
            "optional": {
                "negative": ("STRING", {"multiline": True, "default": ""}),
                "cfg": ("FLOAT", {"default": 1.0, "min": 0.0, "max": 30.0, "step": 0.1,
                                  "tooltip": "The CFG your sampler uses. At 1.0 the "
                                             "negative prompt has no effect."}),
                "stop_on_warning": ("BOOLEAN", {
                    "default": False,
                    "tooltip": "On: a warning stops the queue before the render "
                               "starts. Off: the report is shown and the render runs."}),
            },
        }

    RETURN_TYPES = ("STRING", "STRING", "BOOLEAN")
    RETURN_NAMES = ("positive", "report", "is_clean")
    FUNCTION = "run"
    CATEGORY = "prompt/lint"
    OUTPUT_NODE = True
    DESCRIPTION = ("Warns about prompt wording that causes artifacts in Wan video "
                   "renders. No model, no API, nothing rewritten.")

    def run(self, positive, negative="", cfg=1.0, stop_on_warning=False):
        findings = lint(positive, negative, cfg)
        text = report(findings)
        if stop_on_warning and any(f.level == "warn" for f in findings):
            raise ValueError(text)
        return {"ui": {"text": [text]}, "result": (positive, text, not findings)}


NODE_CLASS_MAPPINGS = {"WanPromptLint": WanPromptLint}
NODE_DISPLAY_NAME_MAPPINGS = {"WanPromptLint": "Wan Prompt Lint"}

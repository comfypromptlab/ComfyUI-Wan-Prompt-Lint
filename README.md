# Wan Prompt Lint

A ComfyUI node that reads your video prompt **before** the render and warns
about wording that is known to cause artifacts.

No model. No API key. Nothing is rewritten. It is a few hundred lines of
plain Python that say: *this sentence is going to cost you a render.*

![A Wan Prompt Lint report with four warnings](docs/report.png)

## Why

While making a three-minute commercial reel on Wan 2.2 image-to-video, the
same thing kept happening: a clip came back wrong, we re-rolled the seed, and
it came back wrong again. Six takes later the cause turned out to be a sentence
in the prompt.

| What came back | What the prompt said |
|---|---|
| A cabinet door swinging open by itself | "cabinet door swings and creaks" |
| Coffee steaming like a smoke machine | "steam rises from mugs" |
| A phantom woman appearing on a balcony, mirroring the man | "keep the same woman and her husband identical to the start frame" — on a start frame with no people in it |
| A motor that slowly rotated | "stays completely still" |
| A yellow wash with no real whites (image step) | "warm golden-hour grade" |
| Negative prompt ignored | CFG 1.0 with a Lightning LoRA |

Re-rolling seeds is the expensive way to fix a sentence. This node reads the
sentence first.

## What it checks

| Rule | Flags | Because |
|---|---|---|
| `escalating-atmosphere` | steam, smoke, fog, dust, sparks... with a verb like *rises*, *billows*, *drifts* | It keeps growing for the whole clip |
| `prop-motion` | doors, drawers, papers, cups... with a verb like *swings*, *slides*, *falls* | Every motion you name gets performed |
| `identity-lock` | "same woman", "identical to the start frame", "keep her face" | Only holds people who are in the start frame; otherwise the model invents them |
| `grade-words` | "color grade", "teal and orange", "warm golden tones", "amber light" | Read as "make everything that color"; grade in post instead |
| `negation` | "no steam", "without people", "does not blink" | The model reads the noun, not the "no" |
| `restraint` (note) | "stays completely still", "very subtle", "barely moves" | Video models are poor at holding still |
| `camera-conflict` | a static camera and a moving one in the same prompt | It picks one, not always the same one |
| `too-many-beats` (note) | three or more sequenced actions | A five-second clip holds one or two |
| `inert-negative` | a negative prompt while CFG is 1.0 or less | At CFG 1.0 the negative prompt is not used |

Each finding quotes the words that triggered it, says what tends to happen,
and suggests what to write instead.

## Install

```
cd ComfyUI/custom_nodes
git clone https://github.com/comfypromptlab/ComfyUI-Wan-Prompt-Lint
```

Restart ComfyUI. There is nothing to `pip install`.

## Use

Add **Wan Prompt Lint** (category `prompt/lint`).

- Put your prompt text into `positive` (type it in, or connect a string).
- Connect the `positive` output to your text encoder. The prompt passes
  through unchanged.
- Connect `report` to a **Preview Any** node to read the findings.
- Optional: connect your negative prompt and set `cfg` to your sampler's CFG
  to catch a negative prompt that will have no effect.
- Optional: turn on `stop_on_warning`. A warning then stops the queue before
  the render starts, with the report as the error message. Notes never stop it.

`is_clean` is a boolean you can route however you like.

### From the command line

```
python cli.py "Two friends talk, steam rises from mugs." --negative "blurry" --cfg 1.0
```

Exit code 1 means there was at least one warning.

## Honest limits

- It matches words. It cannot see your start frame, so `identity-lock` can
  only tell you to check who is in it.
- The rules come from one production on Wan 2.2 i2v (and Qwen Image for the
  start frames). They are tendencies, not laws. A flagged prompt can still
  render fine, and a clean prompt can still fail.
- English prompts only.
- If the moving prop or the rising steam *is* your shot, ignore the warning.
  That is what it is for: making you decide on purpose.

## Tests

```
python -m unittest tests.test_lint
```

Every test case is a prompt that was actually rendered, or its repaired
version. The clean prompts must pass with zero findings.

## License

MIT. Made by Angie at Nebula36 Technologies, who also builds
[ComfyPromptLab Studio](https://comfypromptlab.tech).

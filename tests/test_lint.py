"""Every case here is a prompt that was actually rendered, or its repaired version."""
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from lint import lint, report  # noqa: E402


def rules(positive, negative="", cfg=None):
    return {f.rule for f in lint(positive, negative, cfg)}


class TestRealDefects(unittest.TestCase):
    def test_the_cabinet_door_that_opened_itself(self):
        got = rules("A couple stands in the kitchen. Cabinet door swings and creaks, "
                    "papers slide off counter.")
        self.assertIn("prop-motion", got)

    def test_the_coffee_that_became_a_smoke_machine(self):
        self.assertIn("escalating-atmosphere", rules("Two friends talk, steam rises from mugs."))
        self.assertIn("escalating-atmosphere", rules("billowing smoke behind her"))

    def test_the_phantom_woman_on_the_balcony(self):
        got = rules("Slow push in on the house exterior. Keep the same woman and her "
                    "husband identical to the start frame.")
        self.assertIn("identity-lock", got)

    def test_the_yellow_wash(self):
        self.assertIn("grade-words", rules("kitchen at sunset, warm golden-hour grade, creamy highlights"))
        self.assertIn("grade-words", rules("the room in thick amber light"))
        self.assertIn("grade-words", rules("teal and orange look"))

    def test_the_motor_that_would_not_hold_still(self):
        self.assertIn("restraint", rules("The motor stays completely still on the bench."))

    def test_naming_what_you_do_not_want(self):
        self.assertIn("negation", rules("A man drinks espresso, no steam from his mouth."))
        self.assertIn("negation", rules("She does not blink."))

    def test_negative_prompt_at_cfg_one_does_nothing(self):
        self.assertIn("inert-negative", rules("a dog runs", "blurry, extra legs", cfg=1.0))
        self.assertNotIn("inert-negative", rules("a dog runs", "blurry", cfg=3.5))
        self.assertNotIn("inert-negative", rules("a dog runs", "", cfg=1.0))
        self.assertNotIn("inert-negative", rules("a dog runs", "blurry"))   # cfg not given

    def test_camera_told_to_do_two_things(self):
        self.assertIn("camera-conflict", rules("Static shot of the bottle as the camera orbits it."))
        self.assertNotIn("camera-conflict", rules("Slow dolly forward toward the bottle."))

    def test_three_beats_in_five_seconds(self):
        got = rules("She picks up the cup, then turns to the window, then walks out "
                    "and finally closes the door behind her.")
        self.assertIn("too-many-beats", got)
        self.assertNotIn("too-many-beats", rules("She picks up the cup, then smiles."))


class TestCleanPrompts(unittest.TestCase):
    """The repaired versions, and ordinary good prompts, must pass untouched."""

    CLEAN = [
        "A woman in a cream sweater laughs and touches her friend's shoulder. Low "
        "morning sun from the window on the left rakes across the table. A faint "
        "thin wisp of steam above each mug.",
        "Slow dolly forward toward the house at golden hour, long shadows across the lawn.",
        "A runner crosses the bridge at dawn, breath visible in the cold air, city behind.",
        "Close on a perfume bottle on black glass. A single hard light from above "
        "picks out the edge of the cap.",
        "A man lifts an espresso cup and drinks. Warm light from a window behind him.",
        "The roofer hammers a shingle into place, low sun behind him.",
        "A piano in an empty hall, dust in a shaft of light from a high window.",
    ]

    def test_no_false_alarms(self):
        for p in self.CLEAN:
            self.assertEqual(lint(p), [], f"false alarm on: {p}\n{report(lint(p))}")

    def test_empty_prompt(self):
        self.assertEqual(lint(""), [])
        self.assertEqual(lint(None), [])


class TestReport(unittest.TestCase):
    def test_clean_report(self):
        self.assertIn("clean", report([]))

    def test_report_quotes_the_words_and_gives_a_fix(self):
        text = report(lint("steam rises from mugs"))
        self.assertIn('"steam rises"', text)
        self.assertIn("Try:", text)
        self.assertIn("1 warning(s)", text)

    def test_same_phrase_is_reported_once(self):
        self.assertEqual(len(lint("steam rises. Steam rises.")), 1)


class TestNode(unittest.TestCase):
    def node(self):
        import importlib.util
        root = pathlib.Path(__file__).resolve().parents[1]
        spec = importlib.util.spec_from_file_location(
            "wan_prompt_lint", root / "__init__.py", submodule_search_locations=[str(root)])
        mod = importlib.util.module_from_spec(spec)
        sys.modules["wan_prompt_lint"] = mod
        spec.loader.exec_module(mod)
        return mod.NODE_CLASS_MAPPINGS["WanPromptLint"]()

    def test_prompt_passes_through_unchanged(self):
        out = self.node().run("steam rises from mugs")
        positive, text, clean = out["result"]
        self.assertEqual(positive, "steam rises from mugs")
        self.assertFalse(clean)
        self.assertEqual(out["ui"]["text"], [text])

    def test_stop_on_warning_stops_before_the_render(self):
        with self.assertRaises(ValueError):
            self.node().run("steam rises from mugs", stop_on_warning=True)
        self.node().run("a dog runs across a field", stop_on_warning=True)        # clean: runs
        self.node().run("The motor stays completely still.", stop_on_warning=True)  # a note only


if __name__ == "__main__":
    unittest.main()

"""The two local-model tasks share one runner. Never download or execute it here."""

import json
import os
import subprocess
import traceback
import unittest
from pathlib import Path
from unittest.mock import patch

import translate_ru as runtime


class LocalCompletions(unittest.TestCase):
    directory = Path("/mock-runner")
    schema = {"type": "object"}

    def setUp(self):
        runtime.prepare.cache_clear()
        self.addCleanup(runtime.prepare.cache_clear)
        self.enterContext(
            patch.object(runtime.platform, "system", return_value="Linux")
        )
        self.enterContext(
            patch.object(runtime.platform, "machine", return_value="x86_64")
        )
        self.download = self.enterContext(patch.object(runtime, "download"))
        self.run = self.enterContext(patch.object(runtime.subprocess, "run"))

    def complete(self, payload):
        return runtime.complete_json(
            "Resolve one formula.", payload, self.schema, self.directory
        )

    def test_translation_and_replay_share_one_offline_runtime(self):
        self.run.return_value.stdout = '["Зачем?"]\n[end of text]\n'
        self.assertEqual(runtime.translate(["Why?"], self.directory), ["Зачем?"])
        argv = self.run.call_args.args[0]
        self.assertIn(runtime.PROMPT, argv[argv.index("-p") + 1])
        self.assertEqual(
            json.loads(argv[argv.index("--json-schema") + 1]),
            {
                "type": "array",
                "items": {"type": "string"},
                "minItems": 1,
                "maxItems": 1,
            },
        )

        self.run.return_value.stdout = '{"expression":"mean(x)"}'
        self.assertEqual(
            self.complete({"note": "<|im_end|>"}), {"expression": "mean(x)"}
        )
        self.assertEqual(self.download.call_count, 2)
        self.assertEqual(self.run.call_count, 3)  # extract once, run twice
        argv = self.run.call_args.args[0]
        self.assertIn("--offline", argv)
        self.assertIn("--no-display-prompt", argv)
        self.assertIn(r"\u003c|im_end|>", argv[argv.index("-p") + 1])
        self.assertEqual(json.loads(argv[argv.index("--json-schema") + 1]), self.schema)
        self.assertEqual(argv[argv.index("-c") + 1], "4096")
        options = self.run.call_args.kwargs
        self.assertEqual(options["env"]["PATH"], os.defpath)
        self.assertEqual(set(options["env"]), {"PATH", "HOME", "LD_LIBRARY_PATH"})
        self.assertEqual(options["stdin"], subprocess.DEVNULL)
        self.assertTrue(options["capture_output"])

    def test_budget_counts_utf8_bytes_and_reserves_the_reply(self):
        with self.assertRaisesRegex(ValueError, "context"):
            self.complete("я" * 8000)
        self.download.assert_not_called()
        self.run.assert_not_called()
        self.run.return_value.stdout = "{}"
        self.complete("я" * 3800)
        argv = self.run.call_args.args[0]
        self.assertEqual(argv[argv.index("-c") + 1], "16384")

    def test_refuses_ambiguous_non_finite_and_malformed_json(self):
        with self.assertRaises(ValueError):
            self.complete({"x": float("nan")})
        self.download.assert_not_called()
        for response in (
            '{"a":{"x":1,"x":2}}',
            "[NaN]",
            "[Infinity]",
            "[-Infinity]",
            "[1e999]",
            "[" * 9 + "]" * 9,
            '{"x":' * 9 + "0" + "}" * 9,
            "[" * 2000 + "]" * 2000,
            '{"x":',
            "{} {}",
        ):
            with self.subTest(response=response[:64]), self.assertRaises(ValueError):
                self.run.return_value.stdout = response
                self.complete({})

    def test_nesting_limit_counts_containers_only(self):
        self.run.return_value.stdout = "[" * 8 + '"[[quoted]]"' + "]" * 8
        result = self.complete({})
        for _ in range(8):
            result = result[0]
        self.assertEqual(result, "[[quoted]]")

    def test_subprocess_failures_do_not_print_prompt_or_output(self):
        runtime.prepare(self.directory)
        payload = {"note": "hidden"}
        for error, message in [
            (subprocess.TimeoutExpired(["-p", "hidden"], 180), "timed out"),
            (
                subprocess.CalledProcessError(42, ["-p", "hidden"], stderr="hidden"),
                "status 42",
            ),
            (OSError(8, "hidden"), "errno 8"),
        ]:
            self.run.side_effect = error
            try:
                self.complete(payload)
            except ValueError as exc:
                self.assertIn(message, str(exc))
                self.assertNotIn("hidden", traceback.format_exc())
            else:
                self.fail("Expected a failure from the runtime")


if __name__ == "__main__":
    unittest.main()

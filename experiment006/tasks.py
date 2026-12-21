import ast
import hashlib
import json
import subprocess
import textwrap
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))
from experiment001.protocol import CLOUD, LOCAL  # noqa: E402

MODELS = CLOUD + LOCAL
BANK = json.loads((ROOT / "experiment005/cases.json").read_text())
CONTEXT = """connect_with_custom_headers_overrides_defaults|Reuse a realtime client across two connections. Inspect the model query string.
get_items_applies_large_limit_after_provider_pagination|Check that a computer_call_output with a computer_screenshot keeps its image_url on read.
resolve_computer_per_run_context|Use asyncio.gather on two resolutions for the same context with a suspending provider.
input_guardrail_tripwire_snapshot|Have one check raise an ordinary exception after another has completed. Inspect collected results.
call_model_input_filter_prefers_latest_duplicate_outputs_non_streamed|Exercise preservation of a structured function tool output during input filtering.
stream_checkpoint_during_check_cannot_bypass_it|Use a destination input check that raises asyncio.CancelledError during a streamed handoff.
agent_as_tool_tool_context_decision_survives_parent_checkpoint|Inspect invocation metadata in a custom output extractor across a JSON round trip.
input_verdict_stops_active_and_queued_tools|Check the timing of a nested agent tool under a parent input guardrail.
handoff_replays_redacted_reasoning_content|Convert file_search_call history to Chat Completions and count tool replies per call.
sqlite_session_pop_item_returns_none_after_dropping_only_corrupt_rows|Store one valid item then a literal JSON null in SQLite before popping.
official_stream_accepts_terminal_choice_with_usage_trailer|Return an SSE response to a non-streamed Chat Completions call and examine the error.
runner_replays_checkpoint_assistant_text|Replay a function call handoff with reasoning_content set to None.
simple_first_run|Use a provider response id of __fake_id__ and inspect last_response_id.
official_stream_executes_tool_after_ter|Use a custom function named web_search and explicit tool choice in streaming mode.
structured_output_list|Build AgentOutputSchema for pydantic.RootModel[list[str]] and check strict schema and validation.
websocket_model_cancellation_drops_persistent_connection|Cancel a waiting request then send a third one on the same WebSocket model.
output_text_guardrail_sends_feedback_after_source_turn_ends|Use output text shorter than the debounce threshold then end the response.
session_memory_basic_functionality|Check the model's next input when session history contains a pending asynchronous tool call followed by its result.
streamed_resume_matches_pending_input_ordering|Retry a streamed approval interruption with pending user input and inspect normalized history.
get_items_applies_large_limit_after_provider_pagination|Round trip a function_call carrying the wire key async through a Conversations session.
output_guardrail_tripwire_reports_results_streamed|Complete one output check before another triggers a tripwire. Inspect exception run data.
agent_as_tool_structured_input_sets_tool_input|Capture structured nested agent arguments in start hooks.
run_streamed_input_guardrail_timing_is_consistent|Make a tripwire fire while dynamic instructions are running. Count model calls.
runner_replays_openai_conversation_assistant_history|Replay an assistant message whose content is a plain string through Chat Completions.""".splitlines()
SYSTEM = """Write one self-contained Python pytest regression test named test_regression for the reported behavior. Output only Python, at most 500 tokens. Your code is appended at module scope to the old test module. Its imports and helper definitions are available. Use a plain def or async def (pytest asyncio auto), no self, no parametrization or decorators. Include a concrete assert on actual SDK behavior. Exercise the real SDK using existing fakes. No network, shell, file reads, subprocess, inspection, version checks, skipping, source access or monkeypatching the behavior under test. Do not just repeat the example."""


def path(c):
    return c["path"] if c["id"] != "B18" else "tests/memory/test_session.py"


def sha(text):
    return hashlib.sha256(text.encode()).hexdigest()


def task(repo, c):
    prefix, hint = CONTEXT[BANK.index(c)].split("|")
    src = subprocess.check_output(
        ["git", "-C", str(repo), "show", c["parent"] + ":" + path(c)], text=True
    )
    tree = ast.parse(src)
    funcs = [
        n
        for n in ast.walk(tree)
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
        and n.name.startswith("test_" + prefix)
    ]
    n = funcs[0]
    assert n.name not in c["expected"]
    example = textwrap.dedent("\n".join(src.splitlines()[n.lineno - 1 : n.end_lineno]))
    imports = "\n".join(
        ast.unparse(x) for x in tree.body if isinstance(x, (ast.Import, ast.ImportFrom))
    )
    helpers = "\n".join(
        src.splitlines()[x.lineno - 1].strip()[:130]
        for x in tree.body
        if isinstance(x, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef))
        and not x.name.startswith(("test_", "Test"))
    )[:1400]
    user = f"Symptom: {c['symptom']}\nFocus: {hint}\nModule imports:\n{imports[:1600]}\nAvailable helpers:\n{helpers}\nNeighboring example (possibly excerpted):\n{example[:2700]}\nWrite test_regression now."
    return [dict(role="system", content=SYSTEM), dict(role="user", content=user)]


if __name__ == "__main__":
    for c in BANK:
        print(c["id"], len(task(sys.argv[1], c)[1]["content"]))

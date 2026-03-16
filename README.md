# CrewAI Event Debug Test

A minimal 2-agent crew with a debug event listener that captures every event
emitted during execution. Use this to understand CrewAI's event lifecycle
before building an OTel/OpenInference instrumentor.

## Setup

```bash
# Create a venv (or use uv)
uv venv && source .venv/bin/activate

# Install
uv pip install -r requirements.txt

# Set your LLM API key
export ANTHROPIC_API_KEY=sk-ant-...
# or: export OPENAI_API_KEY=sk-...

# Optionally override the model (default: anthropic/claude-sonnet-4-20250514)
export CREWAI_LLM="openai/gpt-4o-mini"
```

## Run

```bash
python run_test_crew.py
```

## What You Get

1. **Live event stream** — every event prints as it fires with all attributes
2. **Event summary** — ordered sequence, unique types, counts
3. **Attribute map** — which keys each event type exposes (critical for instrumentor design)
4. **JSON dump** — `event_dump.json` with full details for offline analysis

## What to Look For

Key questions for instrumentor design:

- **Span correlation**: Do start/end event pairs share an ID, or do you need
  to infer pairing from sequential ordering?
- **Nesting**: Does the event order match the expected span hierarchy?
  (crew → task → agent → llm)
- **Error attributes**: What do failed/error events contain?
- **LLM attributes**: Does `LLMCallCompletedEvent` expose token counts,
  model name, messages — enough to populate OpenInference LLM span attributes?

## Files

- `debug_listener.py` — The `DebugEventListener` class
- `run_test_crew.py` — 2-agent crew that uses the listener
- `requirements.txt` — Just crewai

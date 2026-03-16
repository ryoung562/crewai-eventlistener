"""
Debug Event Listener for CrewAI
Captures all events emitted during crew execution and dumps their attributes.
Use this to understand the event lifecycle before building an OTel instrumentor.
"""

import json
from datetime import datetime
from crewai.events import BaseEventListener

# Import all event types we want to capture
from crewai.events import (
    # Crew events
    CrewKickoffStartedEvent,
    CrewKickoffCompletedEvent,
    CrewKickoffFailedEvent,
    # Agent events
    AgentExecutionStartedEvent,
    AgentExecutionCompletedEvent,
    AgentExecutionErrorEvent,
    # Task events
    TaskStartedEvent,
    TaskCompletedEvent,
    TaskFailedEvent,
    # Tool events
    ToolUsageStartedEvent,
    ToolUsageFinishedEvent,
    ToolUsageErrorEvent,
    # LLM events
    LLMCallStartedEvent,
    LLMCallCompletedEvent,
    LLMCallFailedEvent,
)

# All event classes we want to listen on
ALL_EVENTS = [
    CrewKickoffStartedEvent,
    CrewKickoffCompletedEvent,
    CrewKickoffFailedEvent,
    AgentExecutionStartedEvent,
    AgentExecutionCompletedEvent,
    AgentExecutionErrorEvent,
    TaskStartedEvent,
    TaskCompletedEvent,
    TaskFailedEvent,
    ToolUsageStartedEvent,
    ToolUsageFinishedEvent,
    ToolUsageErrorEvent,
    LLMCallStartedEvent,
    LLMCallCompletedEvent,
    LLMCallFailedEvent,
]


def _safe_repr(obj, max_len=200):
    """Safely get a string repr of an object, truncating if needed."""
    try:
        s = repr(obj)
    except Exception:
        s = f"<{type(obj).__name__}: repr failed>"
    if len(s) > max_len:
        s = s[: max_len - 3] + "..."
    return s


class DebugEventListener(BaseEventListener):
    """
    Captures every CrewAI event with full attribute inspection.
    After crew.kickoff(), call `.print_summary()` or inspect `.captured_events`.
    """

    def __init__(self):
        self.captured_events = []
        self._start_time = datetime.now()
        super().__init__()

    def setup_listeners(self, crewai_event_bus):
        for event_cls in ALL_EVENTS:
            # Use default arg trick to capture event_cls in closure
            @crewai_event_bus.on(event_cls)
            def handler(source, event, _cls=event_cls):
                self._capture(source, event)

    def _capture(self, source, event):
        elapsed = (datetime.now() - self._start_time).total_seconds()
        event_type = type(event).__name__
        source_type = type(source).__name__

        # Inspect all attributes on the event object
        attrs = {}
        for key in sorted(dir(event)):
            if key.startswith("_"):
                continue
            try:
                val = getattr(event, key)
                if callable(val):
                    continue
                attrs[key] = _safe_repr(val)
            except Exception as e:
                attrs[key] = f"<error: {e}>"

        record = {
            "seq": len(self.captured_events),
            "elapsed_s": round(elapsed, 3),
            "event_type": event_type,
            "source_type": source_type,
            "attributes": attrs,
        }
        self.captured_events.append(record)

        # Live print as events fire
        print(f"\n{'='*70}")
        print(f"[{record['seq']:03d}] +{elapsed:.3f}s  {event_type}")
        print(f"  source: {source_type}")
        for k, v in attrs.items():
            print(f"  {k}: {v}")

    def print_summary(self):
        print(f"\n\n{'#'*70}")
        print(f"# EVENT SUMMARY: {len(self.captured_events)} events captured")
        print(f"{'#'*70}")

        # Show event ordering
        print("\nEvent sequence:")
        for rec in self.captured_events:
            print(f"  [{rec['seq']:03d}] +{rec['elapsed_s']:.3f}s  {rec['event_type']}")

        # Show unique event types seen
        types_seen = set(r["event_type"] for r in self.captured_events)
        print(f"\nUnique event types ({len(types_seen)}):")
        for t in sorted(types_seen):
            count = sum(1 for r in self.captured_events if r["event_type"] == t)
            print(f"  {t}: {count}x")

        # Show attribute keys per event type (for instrumentor design)
        print("\nAttribute keys by event type:")
        for t in sorted(types_seen):
            examples = [r for r in self.captured_events if r["event_type"] == t]
            all_keys = set()
            for ex in examples:
                all_keys.update(ex["attributes"].keys())
            print(f"  {t}: {sorted(all_keys)}")

    def dump_json(self, path="event_dump.json"):
        with open(path, "w") as f:
            json.dump(self.captured_events, f, indent=2, default=str)
        print(f"\nFull event dump written to {path}")

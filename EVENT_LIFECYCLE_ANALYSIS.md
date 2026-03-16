# CrewAI Event Lifecycle Analysis

> Generated from a 2-agent sequential crew run (crewai 1.10.1, anthropic/claude-sonnet-4-20250514).
> 14 events captured over ~15s of wall time.

---

## Event Sequence

```
Seq  Elapsed   Event Type                      Source               emission_sequence
───  ────────  ──────────────────────────────  ───────────────────  ─────────────────
000  +0.492s   CrewKickoffStartedEvent         Crew                 1
001  +0.495s   TaskStartedEvent                Task                 2
002  +0.496s   AgentExecutionStartedEvent      Agent                3
003  +0.497s   LLMCallStartedEvent             AnthropicCompletion  5
004  +9.098s   LLMCallCompletedEvent           AnthropicCompletion  6
005  +9.102s   AgentExecutionCompletedEvent    Agent                8
006  +9.103s   TaskCompletedEvent              Task                 9
007  +9.112s   TaskStartedEvent                Task                 10
008  +9.115s   AgentExecutionStartedEvent      Agent                11
009  +9.116s   LLMCallStartedEvent             AnthropicCompletion  13
010  +14.915s  LLMCallCompletedEvent           AnthropicCompletion  14
011  +14.920s  AgentExecutionCompletedEvent    Agent                16
012  +14.920s  TaskCompletedEvent              Task                 17
013  +14.929s  CrewKickoffCompletedEvent       Crew                 18
```

> **Note:** `emission_sequence` has gaps (e.g., 3→5, 8→9) — other internal events are emitted
> between the ones we listen to. The sequence is globally monotonic across all event types.

---

## Span Hierarchy

The event nesting matches what an OTel instrumentor needs:

```
CrewKickoffStarted/Completed                          ← root span
├─ TaskStarted/Completed (task 1: research)           ← child of crew
│  └─ AgentExecutionStarted/Completed (researcher)    ← child of task
│     └─ LLMCallStarted/Completed (call 1)            ← child of agent
└─ TaskStarted/Completed (task 2: writing)            ← child of crew
   └─ AgentExecutionStarted/Completed (writer)        ← child of task
      └─ LLMCallStarted/Completed (call 2)            ← child of agent
```

With tools enabled, the hierarchy would extend:

```
AgentExecution
├─ LLMCallStarted/Completed (decides to use tool)
├─ ToolUsageStarted/Finished
├─ LLMCallStarted/Completed (processes tool result)
└─ ...
```

---

## Correlation Fields on BaseEvent

Every event inherits these fields from `BaseEvent`:

| Field | Type | Purpose | Instrumentor Use |
|---|---|---|---|
| `event_id` | `str` (UUID) | Unique identifier for this event | Key for span lookup dict |
| `parent_event_id` | `str \| None` | ID of the enclosing (parent) event | OTel parent span context |
| `started_event_id` | `str \| None` | On completed/failed events, points to the matching started event | Pair start↔end to close spans |
| `previous_event_id` | `str \| None` | ID of the immediately preceding event (linked list) | Reconstructing exact ordering |
| `emission_sequence` | `int \| None` | Global monotonic counter | Tie-breaking, debugging |
| `timestamp` | `datetime` (UTC) | When the event was emitted | Span start/end times |
| `type` | `str` | Event type string (e.g., `"crew_kickoff_started"`) | Span naming |
| `source_fingerprint` | `str \| None` | Stable ID for the emitting entity | Cross-run correlation |
| `source_type` | `str \| None` | Type of emitter (`"agent"`, `"task"`, etc.) | Span kind categorization |
| `triggered_by_event_id` | `str \| None` | Causal trigger (always `None` in this run) | Advanced lineage |
| `fingerprint_metadata` | `dict \| None` | Extra metadata on the fingerprint | — |
| `task_id` | `str \| None` | Task UUID (populated on LLM events, `None` on task/agent events) | OTel attribute |
| `task_name` | `str \| None` | Task description (populated on LLM events) | OTel attribute |
| `agent_id` | `str \| None` | Agent UUID (populated on LLM events, `None` on agent events) | OTel attribute |
| `agent_role` | `str \| None` | Agent role name (populated on LLM events) | OTel attribute |

### Correlation Chain Example (Task 1)

```
CrewKickoffStartedEvent
  event_id:        650cefe3...
  parent_event_id: None              ← root

TaskStartedEvent
  event_id:        20100f79...
  parent_event_id: 650cefe3...       ← child of crew

AgentExecutionStartedEvent
  event_id:        61b6282b...
  parent_event_id: 20100f79...       ← child of task

LLMCallStartedEvent
  event_id:        b22b809a...
  parent_event_id: 61b6282b...       ← child of agent

LLMCallCompletedEvent
  event_id:        b0a29d4e...
  started_event_id: b22b809a...      ← pairs with LLMCallStarted

AgentExecutionCompletedEvent
  event_id:        50b20a63...
  started_event_id: 61b6282b...      ← pairs with AgentExecutionStarted

TaskCompletedEvent
  event_id:        3590eda4...
  started_event_id: 20100f79...      ← pairs with TaskStarted

CrewKickoffCompletedEvent
  event_id:        6c6e0c11...
  started_event_id: 650cefe3...      ← pairs with CrewKickoffStarted
```

---

## Event Type Reference

### CrewKickoffStartedEvent

Inherits all BaseEvent fields plus:

| Field | Type | Observed Value |
|---|---|---|
| `crew_name` | `str \| None` | `"crew"` |
| `crew` | `Any \| None` | `None` (not populated on start) |
| `inputs` | `dict \| None` | `None` (no inputs passed) |

### CrewKickoffCompletedEvent

| Field | Type | Observed Value |
|---|---|---|
| `crew_name` | `str \| None` | `"crew"` |
| `crew` | `Any \| None` | `None` |
| `output` | `Any` | `TaskOutput` object (the final task's output) |
| `total_tokens` | `int` | `1288` (aggregate across all LLM calls) |

### CrewKickoffFailedEvent

| Field | Type | Notes |
|---|---|---|
| `crew_name` | `str \| None` | — |
| `crew` | `Any \| None` | — |
| `error` | `str` | Error message |

### TaskStartedEvent

| Field | Type | Observed Value |
|---|---|---|
| `task` | `Any \| None` | Full `Task` object (description, expected_output, agent ref) |
| `context` | `str \| None` | `""` for task 1; previous task's output text for task 2 |

### TaskCompletedEvent

| Field | Type | Observed Value |
|---|---|---|
| `task` | `Any \| None` | Full `Task` object |
| `output` | `TaskOutput` | Contains `.description`, `.name`, `.expected_output`, `.summary`, `.raw`, `.agent` |

### TaskFailedEvent

| Field | Type | Notes |
|---|---|---|
| `task` | `Any \| None` | — |
| `error` | `str` | Error message |

### AgentExecutionStartedEvent

| Field | Type | Observed Value |
|---|---|---|
| `agent` | `BaseAgent` | Full agent object (role, goal, backstory, llm config) |
| `task` | `Any` | Task being executed |
| `tools` | `Sequence[BaseTool] \| None` | `[]` (no tools in this run) |
| `task_prompt` | `str` | Formatted prompt sent to the agent |

### AgentExecutionCompletedEvent

| Field | Type | Observed Value |
|---|---|---|
| `agent` | `BaseAgent` | Full agent object |
| `task` | `Any` | Task that was executed |
| `output` | `str` | Raw text output from the agent |

### AgentExecutionErrorEvent

| Field | Type | Notes |
|---|---|---|
| `agent` | `BaseAgent` | — |
| `task` | `Any` | — |
| `error` | `str` | Error message |

### LLMCallStartedEvent

| Field | Type | Observed Value |
|---|---|---|
| `model` | `str \| None` | `"claude-sonnet-4-20250514"` |
| `call_id` | `str` | UUID shared with the corresponding completed event |
| `messages` | `str \| list[dict] \| None` | Full message list (`[{role, content}, ...]`) |
| `tools` | `list[dict] \| None` | `None` (no tool definitions passed) |
| `callbacks` | `list \| None` | `[TokenCalcHandler]` (internal) |
| `available_functions` | `dict \| None` | `None` |
| `from_agent` | `Any \| None` | `None` (agent info is in `agent_id`/`agent_role` instead) |
| `from_task` | `Any \| None` | `None` (task info is in `task_id`/`task_name` instead) |

### LLMCallCompletedEvent

| Field | Type | Observed Value |
|---|---|---|
| `model` | `str \| None` | `"claude-sonnet-4-20250514"` |
| `call_id` | `str` | Same UUID as the corresponding started event |
| `messages` | `str \| list[dict] \| None` | The user messages for this call |
| `response` | `Any` | String — the LLM's text output |
| `call_type` | `LLMCallType` | `LLM_CALL` (enum: `LLM_CALL`, `TOOL_CALL`) |

### LLMCallFailedEvent

| Field | Type | Notes |
|---|---|---|
| `model` | `str \| None` | — |
| `call_id` | `str` | — |
| `error` | `str` | Error message |

### ToolUsageStartedEvent

| Field | Type | Notes |
|---|---|---|
| `tool_name` | `str` | Name of the tool |
| `tool_args` | `dict \| str` | Arguments passed to the tool |
| `tool_class` | `str \| None` | Class name of the tool |
| `run_attempts` | `int` | Retry count (default 0) |
| `delegations` | `int \| None` | Delegation count |
| `agent_key` | `str \| None` | Agent identifier |
| `agent` | `Any \| None` | Agent object |
| `from_task` | `Any \| None` | Originating task |
| `from_agent` | `Any \| None` | Originating agent |

### ToolUsageFinishedEvent

All fields from `ToolUsageStartedEvent` plus:

| Field | Type | Notes |
|---|---|---|
| `started_at` | `datetime` | When tool execution began |
| `finished_at` | `datetime` | When tool execution ended |
| `from_cache` | `bool` | Whether result was cached |
| `output` | `Any` | Tool output |

### ToolUsageErrorEvent

All fields from `ToolUsageStartedEvent` plus:

| Field | Type | Notes |
|---|---|---|
| `error` | `Any` | Error details |

---

## Additional Event Types (Not Triggered in This Run)

These exist in `crewai.events` but require specific crew configurations:

| Category | Events |
|---|---|
| **Crew test/train** | `CrewTestStarted/Completed/Failed`, `CrewTrainStarted/Completed/Failed` |
| **Task evaluation** | `TaskEvaluationEvent` |
| **Tool errors** | `ToolValidateInputErrorEvent`, `ToolExecutionErrorEvent`, `ToolSelectionErrorEvent` |
| **LLM streaming** | `LLMStreamChunkEvent` |
| **LLM guardrails** | `LLMGuardrailStartedEvent`, `LLMGuardrailCompletedEvent` |
| **Knowledge** | `KnowledgeRetrievalStarted/Completed`, `KnowledgeQueryStarted/Completed/Failed`, `KnowledgeSearchQueryFailedEvent` |
| **Memory** | `MemoryQueryStarted/Completed/Failed`, `MemorySaveStarted/Completed/Failed`, `MemoryRetrievalStarted/Completed` |
| **Flow** | `FlowCreated/Started/Finished/Plot`, `MethodExecutionStarted/Finished/Failed` |

---

## Observations for OTel Instrumentor Design

### 1. Span Pairing is Straightforward

Every `*Completed` and `*Failed` event has a `started_event_id` that points back to the matching
`*Started` event. The instrumentor maintains a `dict[str, Span]` keyed by `event_id`:

```python
# On started event:
span = tracer.start_span(name, start_time=event.timestamp)
active_spans[event.event_id] = span

# On completed event:
span = active_spans.pop(event.started_event_id)
span.end(end_time=event.timestamp)
```

### 2. Parent Context via parent_event_id

`parent_event_id` consistently points to the enclosing started event:

- Task → Crew
- Agent → Task
- LLM → Agent

This maps directly to OTel's parent span context.

### 3. ID Population is Inconsistent Across Event Levels

| Event Level | `agent_id` | `agent_role` | `task_id` | `task_name` |
|---|---|---|---|---|
| Crew events | `None` | `None` | `None` | `None` |
| Task events | `None` | `None` | `None` | `None` |
| Agent events | `None` | `None` | `None` | `None` |
| LLM events | UUID | Role string | UUID | Description |

Agent and task events carry the full object references (`event.agent`, `event.task`) instead.
The instrumentor should extract IDs from these objects:

```python
agent_id = getattr(event.agent, 'id', None) or event.agent_id
task_id = getattr(event.task, 'id', None) or event.task_id
```

### 4. Token Counts Are Aggregate Only

`CrewKickoffCompletedEvent.total_tokens = 1288` is the only token metric.
Per-LLM-call token counts are **not exposed** in the event system.

**Workarounds:**
- Hook into litellm's callback system for per-call usage
- Parse the Anthropic SDK response before CrewAI stringifies it
- Use the `callbacks` field on `LLMCallStartedEvent` — the `TokenCalcHandler` tracks this internally

### 5. LLM Response is Pre-Stringified

`LLMCallCompletedEvent.response` is a `str`, not the raw API response object. This means:
- No access to `usage.input_tokens` / `usage.output_tokens`
- No access to `stop_reason`
- No access to tool call structured output

The instrumentor may need a complementary litellm callback or monkey-patch to capture these.

### 6. call_id Links LLM Start↔Complete

`LLMCallStartedEvent.call_id == LLMCallCompletedEvent.call_id` — an independent correlation
mechanism separate from `started_event_id`. Either can be used to pair LLM spans.

### 7. source_fingerprint is Stable Across Events from the Same Entity

The same task emits the same `source_fingerprint` on both its started and completed events.
Useful for cross-run deduplication or entity tracking.

### 8. emission_sequence Gaps

The sequence jumps (3→5, 6→8, etc.) indicate other internal events we're not listening to.
The instrumentor should not assume contiguous sequences.

---

## Recommended OTel Span Mapping

| CrewAI Event | OTel Span Name | Span Kind | Key Attributes |
|---|---|---|---|
| `CrewKickoff` | `crew.{crew_name}` | INTERNAL | `crew.name`, `crew.total_tokens` |
| `Task` | `task.{description[:50]}` | INTERNAL | `task.id`, `task.description`, `task.expected_output` |
| `AgentExecution` | `agent.{role}` | INTERNAL | `agent.id`, `agent.role`, `agent.goal`, `agent.tools` |
| `LLMCall` | `llm.{model}` | CLIENT | `llm.model`, `llm.messages`, `llm.response`, `llm.call_type` |
| `ToolUsage` | `tool.{tool_name}` | INTERNAL | `tool.name`, `tool.args`, `tool.output`, `tool.from_cache` |

---

## Test Configuration

```
crewai version:  1.10.1
LLM model:       anthropic/claude-sonnet-4-20250514
Process:         sequential
Agents:          2 (Senior Research Analyst, Technical Writer)
Tasks:           2 (research → write summary)
Tools:           none
Total tokens:    1,288
Wall time:       ~15s
Events captured: 14
```

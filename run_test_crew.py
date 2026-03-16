#!/usr/bin/env python3
"""
Simple 2-agent CrewAI crew with debug event listener.
Purpose: capture all events to understand the lifecycle before building an instrumentor.

Usage:
    export ANTHROPIC_API_KEY=your-key  # or OPENAI_API_KEY
    python run_test_crew.py

The crew does a trivial task (no tools, no web search) to keep it fast and cheap.
"""

import os
import sys

from crewai import Agent, Crew, Process, Task

# Import and instantiate the debug listener BEFORE crew.kickoff()
from debug_listener import DebugEventListener

debug_listener = DebugEventListener()

# --------------------------------------------------------------------------
# Configure LLM — change this to match your setup
# --------------------------------------------------------------------------
# CrewAI uses litellm under the hood, so any litellm model string works.
# Examples:
#   "anthropic/claude-sonnet-4-20250514"
#   "openai/gpt-4o-mini"
#   "openai/gpt-4o"
#   "google/gemini-2.0-flash"

LLM_MODEL = os.environ.get("CREWAI_LLM", "anthropic/claude-sonnet-4-20250514")

# --------------------------------------------------------------------------
# Define Agents (inline, no YAML)
# --------------------------------------------------------------------------
researcher = Agent(
    role="Senior Research Analyst",
    goal="Identify the top 3 benefits and top 3 risks of the given topic",
    backstory=(
        "You are a meticulous research analyst who always organizes findings "
        "into clear bullet points with supporting evidence."
    ),
    llm=LLM_MODEL,
    verbose=True,
    allow_delegation=False,
)

writer = Agent(
    role="Technical Writer",
    goal="Synthesize research into a concise executive summary",
    backstory=(
        "You are a skilled technical writer who distills complex analysis "
        "into clear, actionable summaries for busy executives."
    ),
    llm=LLM_MODEL,
    verbose=True,
    allow_delegation=False,
)

# --------------------------------------------------------------------------
# Define Tasks
# --------------------------------------------------------------------------
research_task = Task(
    description=(
        "Research the topic 'AI Observability for LLM Applications'. "
        "Identify the top 3 benefits and top 3 risks. "
        "Use only your own knowledge — no tools needed."
    ),
    expected_output=(
        "A structured list with two sections: 'Benefits' (3 items) "
        "and 'Risks' (3 items), each with a one-sentence explanation."
    ),
    agent=researcher,
)

writing_task = Task(
    description=(
        "Take the research findings and write a 150-word executive summary "
        "covering the key benefits and risks of AI Observability."
    ),
    expected_output=(
        "A concise executive summary paragraph of approximately 150 words "
        "suitable for a C-level audience."
    ),
    agent=writer,
    context=[research_task],  # writer sees researcher's output
)

# --------------------------------------------------------------------------
# Assemble and Run the Crew
# --------------------------------------------------------------------------
crew = Crew(
    agents=[researcher, writer],
    tasks=[research_task, writing_task],
    process=Process.sequential,
    verbose=True,
)

print(f"\n{'='*70}")
print(f"Running 2-agent crew with LLM: {LLM_MODEL}")
print(f"{'='*70}\n")

try:
    result = crew.kickoff()
except Exception as e:
    print(f"\n\nCrew execution failed: {e}")
    debug_listener.print_summary()
    debug_listener.dump_json()
    sys.exit(1)

# --------------------------------------------------------------------------
# Output
# --------------------------------------------------------------------------
print(f"\n\n{'='*70}")
print("CREW RESULT:")
print(f"{'='*70}")
print(result.raw)

# Print event summary and dump full details
debug_listener.print_summary()
debug_listener.dump_json()

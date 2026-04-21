# Mother Agent: Self-Specializing Debugging Agent

## Overview

This project implements a self-specializing AI agent that improves its performance on a specific family of tasks through iterative evaluation and adaptation.

Instead of training a model, the system:

- Starts from a generic base agent
- Executes multiple tasks from the same domain
- Evaluates performance objectively
- Adapts its own configuration
- Produces a specialized agent with improved results

The goal is to demonstrate that an agent can exploit patterns in a task distribution to improve its behavior.

## Domain

Python debugging (runtime errors).

The agent specializes in:

- Fixing buggy Python scripts
- Using error messages (tracebacks)
- Producing corrected code

### Task Format

```text
Input:
- Buggy Python script
- Expected behavior (tests)

Output:
- Fixed Python script

Evaluation:
- Tests pass -> success
- Tests fail -> failure
```

This provides objective, binary evaluation.

## Core Architecture

The system is composed of five main components.

### 1. Task Distribution

A dataset of debugging tasks:

```text
tasks/
  task_1/
  task_2/
  ...
```

Each task includes:

- `bug.py`
- `tests.py`

### 2. Base Agent

A minimal agent with:

- LLM reasoning
- No domain-specific optimization
- Simple prompt-based execution

Important:
The base agent must be generic and weak enough to allow measurable improvement.

### 3. Episode Execution

Each task is executed as an episode:

- Agent attempts to fix the code
- Actions are recorded (trace)
- Output is evaluated

Logs include:

- Steps taken
- Edits made
- Final result

### 4. Evaluation System

A strict evaluator:

```bash
python tests.py
```

Metrics:

- Success rate (percentage of tasks solved)
- Number of steps or actions
- Error reduction

No subjective scoring is allowed.

### 5. Adaptation Mechanism

The system improves by searching over agent configurations, not by training.

A configuration may include:

- Prompt structure
- Strategy (step order)
- Tool usage
- Heuristics
- Constraints (for example, max edits)

Example:

```python
config = {
    "strategy": "traceback-first",
    "max_edits": 3,
    "use_tests": True,
}
```

## Adaptation Loop

1. Run base agent on tasks.
2. Measure performance.
3. Generate new configurations.
4. Evaluate new versions.
5. Select best configuration.
6. Repeat.

This is: Search + Evaluation + Selection.

## What Can Change

The agent evolves in these dimensions:

### Strategy

- Before: ad-hoc reasoning
- After: structured debugging pipeline

### Tools

- Before: none
- After: run tests and inspect errors

### Heuristics

- "Start from traceback"
- "Do not edit unrelated code"
- "Limit number of edits"

### Architecture

- Single-step to multi-step pipeline

## Evaluation Protocol

| Agent       | Tasks Solved | Efficiency | Error Rate |
|-------------|--------------|------------|------------|
| Base        | Low          | Poor       | High       |
| Specialized | Higher       | Better     | Lower      |

Success means measurable improvement.

## Stopping Criteria

Adaptation stops when:

- No significant improvement
- Iteration budget reached
- Performance plateaus

## What This Project Is Not

- Not training or fine-tuning a model
- Not formal reinforcement learning
- Not arbitrary self-modifying code
- Not random prompt changes without evaluation

## Key Insight

A family of tasks contains structure.

The agent improves by discovering and exploiting that structure through empirical evaluation, not intuition.

## Project Structure

```text
project/
|
|-- tasks/
|   |-- task_1/
|   |-- task_2/
|
|-- agent/
|   |-- base.py
|   |-- configs.py
|
|-- execution/
|   |-- runner.py
|   |-- trace.py
|
|-- evaluation/
|   |-- evaluator.py
|
|-- adaptation/
|   |-- search.py
|   |-- selection.py
|
|-- experiments/
|   |-- results/
|
`-- README.md
```

## How to Run

```bash
# 0. Optional: load environment variables
$env:OPENAI_API_KEY="your_api_key"
$env:OPENAI_MODEL="gpt-4o-mini"

# 1. Run base agent on train split
python -m execution.runner --agent base --split train

# 2. Evaluate that run (replace with the printed run directory)
python -m evaluation.evaluator --run-dir experiments/results/run_YYYYMMDD_HHMMSS_base_train

# 3. Run adaptation loop (random search + holdout comparison)
python -m adaptation.search --budget 30 --seed 42

# 4. Analyze adaptation results (replace with printed search directory)
python -m experiments.analyze --run-dir experiments/results/search_YYYYMMDD_HHMMSS
```

## Expected Outcome

A successful project shows:

- Base agent solves few tasks
- Adapted agent solves significantly more tasks
- Fewer unnecessary actions
- Clear explanation of improvements

## Reality Check

If you do not have:

- A clear domain
- Objective evaluation
- Measurable improvement

Then this project is not valid yet.

## Current MVP Status

Implemented:

- 8 debugging tasks (`tasks/task_1` to `tasks/task_8`)
- Base debugging agent with OpenAI-backed fix proposals
- Sequential episode runner with trace logs and hard limits
- Evaluator with objective metrics in `summary.json`
- Adaptation loop with random search and lexicographic selection
- Holdout comparison and experiment analysis output

Remaining improvement work is mainly empirical tuning of search space and prompts.

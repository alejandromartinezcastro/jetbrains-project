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
# 0. Load environment variables for real model-backed runs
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

Notes:

- `OPENAI_API_KEY` is required for real OpenAI-backed agent runs.
- `OPENAI_MODEL` can be set in the environment or passed explicitly with `--model`.
- `python -m pytest -q` validates the repository code and test suite, but it does not by itself produce the final agent performance report.

## Execution Model

This project is a CLI experiment, not a web app or long-running API service.

To "deploy" it in practice means:

- Run it as a batch job from the command line
- Store the generated run artifacts under `experiments/results/`
- Compare `summary.json` and `search_report.json` across runs

The main output of a run is not a server endpoint. It is the evaluation artifacts written to disk.

## How to Interpret Results

After running `execution.runner`, use `evaluation.evaluator` on the printed run directory.

The most important file is:

- `experiments/results/.../summary.json`

Key fields:

- `tasks_solved`: number of tasks solved successfully
- `success_rate`: solved tasks divided by total tasks
- `mean_steps`: average number of recorded trace events per episode
- `mean_llm_calls`: average number of model calls per episode
- `mean_runtime_sec`: average runtime per episode
- `error_reduction_rate`: fraction of initially failing tasks that ended passing

Interpretation:

- Higher `tasks_solved` and `success_rate` are better.
- Lower `mean_llm_calls` and `mean_steps` usually indicate a more efficient agent.
- `error_reduction_rate` close to `1.0` means the agent is resolving most initially failing tasks.

## Verified Local Results (2026-04-24)

The following results were verified locally on April 24, 2026 in this repository using `OPENAI_MODEL=gpt-4o-mini`.

Repository test suite:

- `python -m pytest -q` -> `10/10` tests passed

Real OpenAI-backed smoke runs with conservative limits:

```bash
$env:MAX_EDITS="1"
$env:MAX_LLM_CALLS="1"
$env:MAX_TOKENS_PER_CALL="300"
$env:STEP_TIMEOUT_SEC="10"
```

Observed results:

- Train split run: `4/6` tasks solved, `success_rate = 0.6667`
- Holdout split run: `2/2` tasks solved, `success_rate = 1.0000`
- Adaptation smoke run on a 2-task sample with `--budget 1` completed successfully end-to-end

Generated artifacts from that verification:

- `experiments/results/real_train_smoke/summary.json`
- `experiments/results/real_holdout_smoke/summary.json`
- `experiments/results/search_smoke/search_report.json`

These numbers are run-dependent. They can change with a different model, API behavior, search budget, or per-episode limits.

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

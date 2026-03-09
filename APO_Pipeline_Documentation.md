# APO Testing Flow & Pipeline

This document explains the architecture and pipeline of the Automatic Prompt Optimization (APO) setup in the `APO Tests` folder.

## Architecture Overview

The system combines `agent-lightning` (which handles the optimization loop, scoring, and running parallel eval tasks) with the `openai-agents` SDK (which provides the actual agent definition and structured Pydantic outputs).

### Core Components

1. **`models.py` (Structured Output)**
   - Defines `SalesAgentOutput` and `CollectedFields`.
   - Forces the LLM to output its `reasoning` CoT *before* it generates the final `response`.
   - Used by the Agent via the `output_type` property.

2. **`agent.py` (The Agent)**
   - Exposes a `build_sales_agent(prompts: dict)` factory.
   - Using a dictionary of prompts allows the APO system to dynamically inject a *candidate* prompt during an evaluation run while keeping other agents' (if any) prompts frozen.
   - Uses the `gpt-4.1-mini` model.

3. **`prompt_store.py` (State Management)**
   - Manages the saving and loading of prompts.
   - At the beginning of optimization, it loads base prompts from `prompts.py`.
   - As APO discovers better prompts, they are saved to `optimized_prompts.json`.
   - Ensures that an interrupted optimization can resume from the best known state.

4. **`eval_tasks.py` (The Dataset)**
   - A list of labeled tasks containing an `input` (the user's message) and an `expected_outcome` (what the agent is supposed to do).
   - This dataset is the ground truth that APO uses to judge candidates.

5. **`evaluator.py` (The Judge)**
   - An LLM-as-a-judge function (`score_result`).
   - It takes the structured `SalesAgentOutput` (in JSON format) and the `expected_outcome`, and uses `gpt-4.1-mini` to determine how well the agent performed.
   - Returns a float `reward` between `0.0` and `1.0`.

6. **`agent_bridge.py` (The Connection Layer)**
   - Contains `sales_agent_bridge`, decorated with `@agl.rollout`.
   - This is the entry point for the `agent-lightning` runner.
   - For every task, it:
     1. Unpacks the task payload.
     2. Injects the candidate `target_prompt` into the agent.
     3. Runs the agent via `Runner.run`.
     4. Passes the result to `evaluator.py` to get the score.
     5. Returns the score (which `agent-lightning` automatically records as a `reward` span).

7. **`store.py` (In-Memory Store)**
   - Exposes a generic `get_shared_store()` function.
   - Creates an `InMemoryLightningStore` so both the Algorithm and Runner can share state in the same Python process without needing a separate standalone server.

## The Execution Pipeline (`algo.py` & `runner.py`)

When you run `algo.py`, the following sequence happens:

1. **Initialization:**
   - `algo.py` sets up the `InMemoryLightningStore`.
   - It starts the `LitAgentRunner` (from `runner.py`) as a background `asyncio` task using the shared in-memory store.

2. **Optimization Loop (`optimize_agent`):**
   - The APO algorithm is instantiated with parameters like `beam_width=1` and `branch_factor=2`.
   - For the target agent (`sales_agent`), it first evaluates the baseline (current) prompt against all `EVAL_TASKS`.
   - To evaluate a prompt:
     - The prompt is registered as a resource in the store.
     - A "rollout task" is enqueued for *each* item in `EVAL_TASKS`.
     - `algo.py` blocks (`await store.wait_for_rollouts`).

3. **Runner Execution (Background):**
   - The background `LitAgentRunner` polls the store, sees the pending rollout tasks, and dequeues them.
   - It executes `sales_agent_bridge` for each task.
   - The bridge runs the agent, scores the output, and returns the float reward.
   - The runner writes this reward back to the store using its built-in `OtelTracer`.

4. **Reward Aggregation & Critique:**
   - Once all rollouts finish, `algo.py` queries the store for the reward spans and calculates the average score for the baseline.
   - Then, the internal APO "Critique agent" looks at the execution traces in the store, sees what went wrong, and generates new candidate prompts (`algo.propose_candidates`).

5. **Candidate Evaluation:**
   - The new candidates are evaluated exactly like the baseline.
   - If a candidate achieves a higher average reward than the best known prompt, it becomes the new winner.

6. **Persistence & Completion:**
   - After all candidates for the agent are tested, the best prompt is returned.
   - `algo.py` immediately saves this to `optimized_prompts.json` via `save_prompt`.
   - The process repeats for any subsequent agents in `OPTIMIZATION_ORDER`.
   - Once complete, the background runner task is gracefully cancelled.

## How to Run

1. Ensure your `.env` file is set up with your `OPENAI_API_KEY`.
2. Install the requirements (`pip install -r requirements.txt`).
3. Run the optimization script: `python algo.py`

The script will handle running the in-memory store, starting the runner, orchestrating the tasks, grading the outputs, generating new prompts, and saving the winner to `optimized_prompts.json`.

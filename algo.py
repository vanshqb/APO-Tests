"""
Algorithm Process for APO Tests.

Runs the Automatic Prompt Optimization loop sequentially for all agents.
Uses the InMemoryLightningStore fully in-process to avoid Windows/Gunicorn issues.
"""

import sys
from unittest.mock import MagicMock

for mod in ['pwd', 'fcntl', 'grp']:
    sys.modules[mod] = MagicMock()

gunicorn_mock = MagicMock()
for mod in [
    'gunicorn',
    'gunicorn.app',
    'gunicorn.app.base',
    'gunicorn.arbiter',
    'gunicorn.config',
    'gunicorn.workers',
    'gunicorn.workers.base',
    'gunicorn.glogging',
    'gunicorn.util',
]:
    sys.modules[mod] = gunicorn_mock


import asyncio
import json
import os
from dotenv import load_dotenv

import agentlightning as agl
from agentlightning.store.memory import InMemoryLightningStore
from agentlightning import LitAgentRunner
from openai import AsyncOpenAI

from prompt_store import load_prompts, save_prompt, OPTIMIZATION_ORDER
from eval_tasks import EVAL_TASKS
from agent_bridge import sales_agent_bridge


def find_final_reward(spans) -> float:
    """Extract the reward value from the spans of a completed rollout."""
    for span in reversed(spans):
        if span.name == "reward":
            return span.attributes.get("value", 0.0)
    return 0.0


async def evaluate_prompt(store, agent_name: str, candidate_prompt: str) -> float:
    """
    Registers a candidate prompt as a resource, enqueues one rollout per
    eval task, waits for all to complete, and returns the average reward.
    """
    resources = await store.add_resources(
        resources={"target_prompt": candidate_prompt}
    )

    rollout_ids = []
    for task in EVAL_TASKS:
        payload = json.dumps({
            "target_agent": agent_name,
            "input": task["input"],
            "expected_outcome": task["expected_outcome"],
        })
        
        rollout = await store.enqueue_rollout(
            input=payload,
            resources_id=resources.resources_id,
        )
        rollout_ids.append(rollout.rollout_id)
        print(f"  [Algo] Queued rollout {rollout.rollout_id} for input: '{task['input'][:30]}...'")

    # Block until all eval tasks for this candidate complete
    await store.wait_for_rollouts(rollout_ids=rollout_ids)

    # Read back reward spans
    total = 0.0
    for rid in rollout_ids:
        spans = await store.query_spans(rid)
        reward = find_final_reward(spans)
        total += float(reward)

    return total / len(rollout_ids)


async def optimize_agent(
    store, algo, agent_name: str, current_prompt: str
) -> str:
    """
    Full optimization cycle for one agent.
    Tests baseline prompt + APO candidates.
    Returns the best prompt.
    """
    print(f"\n{'='*55}")
    print(f"[Algo] Optimizing: {agent_name}")
    print(f"{'='*55}")

    best_prompt = current_prompt
    best_reward = await evaluate_prompt(store, agent_name, current_prompt)
    print(f"[Algo] Baseline reward: {best_reward:.3f}")

    # n_candidates=3 keeps the context load low
    print(f"[Algo] Proposing candidates for {agent_name}...")
    candidates = await algo.propose_candidates(
        current_resources={"target_prompt": current_prompt},
        store=store,
        n_candidates=3,
    )

    for i, candidate in enumerate(candidates):
        candidate_prompt = candidate["target_prompt"]
        print(f"\n[Algo] Evaluating Candidate {i+1}...")
        
        reward = await evaluate_prompt(store, agent_name, candidate_prompt)
        print(f"[Algo] Candidate {i+1} reward: {reward:.3f}")

        if reward > best_reward:
            best_reward = reward
            best_prompt = candidate_prompt
            print(f"[Algo] -> New best found! Reward: {best_reward:.3f}")

    return best_prompt


async def main():
    load_dotenv()
    
    # 1. Start the InMemoryLightningStore directly
    store = InMemoryLightningStore()
    
    # 2. Start the runner in the background using the SAME store instance
    runner = LitAgentRunner[str](poll_interval=1.0)
    
    async def run_runner():
        try:
            with runner.run_context(agent=sales_agent_bridge, store=store):
                await runner.iter()
        except asyncio.CancelledError:
            print("[Runner] Shutdown gracefully.")

    # We create an async task for the runner so it polls in the background
    runner_task = asyncio.create_task(run_runner())
    print("[Algo] Background runner started.")
    
    # 3. Setup the APO algorithm
    # beam_width=1 and branch_factor=2 minimizes token usage
    algo = agl.APO(
        AsyncOpenAI(),
        gradient_batch_size=4,
        beam_width=1,
        branch_factor=2,
        beam_rounds=1, # Keep small for testing
    )

    all_prompts = load_prompts()

    for agent_name in OPTIMIZATION_ORDER:
        print(f"\n[Algo] Starting optimization for: {agent_name}")
        
        best = await optimize_agent(
            store, algo, agent_name, all_prompts[agent_name]
        )
        all_prompts[agent_name] = best
        
        # Save after each agent
        save_prompt(agent_name, best)
        print(f"[Algo] ✓ Completed: {agent_name}")

    print("\n[Algo] Optimization complete for all agents!")
    
    # Cancel the runner task since we're done
    runner_task.cancel()


if __name__ == "__main__":
    asyncio.run(main())

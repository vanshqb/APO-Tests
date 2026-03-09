"""
Agent Bridge for LitAgentRunner and APO.

Connects the agent-lightning framework to the OpenAI Agents SDK agent.
"""

import json
import agentlightning as agl
from agentlightning.resources import PromptTemplate
from agents import Runner

from prompt_store import load_prompts
from agent import build_sales_agent
from evaluator import score_result


# The @agl.rollout decorator automatically records the return value (float)
# as a `reward` span in the LightningStore.
@agl.rollout
async def sales_agent_bridge(
    task: str,
    target_prompt: PromptTemplate,  # Injected by LitAgentRunner from Store resources
) -> float:
    """
    Called by LitAgentRunner for each eval task.
    
    Args:
        task: JSON string containing target_agent, input, and expected_outcome
        target_prompt: The candidate prompt string APO is currently testing
    
    Returns:
        float reward (0.0 to 1.0) that APO uses to rank this candidate.
    """
    # Parse the task payload
    task_data = json.loads(task)
    agent_name = task_data["target_agent"]
    user_input = task_data["input"]
    expected = task_data["expected_outcome"]

    # Load frozen prompts for all agents (if we had more than one)
    prompts = load_prompts()

    # Override ONLY the target agent with the APO candidate
    prompts[agent_name] = str(target_prompt)

    # Build the agent with the injected candidate prompt
    agent = build_sales_agent(prompts=prompts)

    # Prepare input for the OpenAI agent runner
    agent_input = [{"role": "user", "content": user_input}]

    # Run the agent
    result = await Runner.run(
        starting_agent=agent,
        input=agent_input,
    )

    # result.final_output will be a structured `SalesAgentOutput` object
    # because we specified `output_type=SalesAgentOutput` in agent.py
    
    # Evaluate the result
    return await score_result(
        result=result.final_output, 
        expected_outcome=expected
    )

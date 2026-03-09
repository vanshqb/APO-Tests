"""
Sales Agent — built with the OpenAI Agents SDK.

Accepts a prompts dict so APO can inject candidate prompt versions.
"""

from agents import Agent, Runner

from models import SalesAgentOutput
from prompts import SALES_PROMPT


# ---------------------------------------------------------------------------
# Agent Factory
# ---------------------------------------------------------------------------

def build_sales_agent(prompts: dict | None = None) -> Agent:
    """
    Build a sales agent using the supplied prompts dict.

    Args:
        prompts: dict mapping agent names to prompt strings.
                 If None, the base SALES_PROMPT is used.

    Returns:
        Configured Agent instance with structured output.
    """
    prompt = (prompts or {}).get("sales_agent", SALES_PROMPT)

    return Agent(
        name="sales_agent",
        instructions=prompt,
        model="gpt-4.1-mini",
        output_type=SalesAgentOutput,
    )

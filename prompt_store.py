"""
Prompt Store for APO Tests.

Manages loading and saving optimized prompts.
"""
import json
import os
from prompts import SALES_PROMPT

OPTIMIZED_PATH = "optimized_prompts.json"

# Base configuration mapping agent names to their initial prompts.
AGENT_PROMPTS = {
    "sales_agent": SALES_PROMPT,
}

# The order in which agents should be optimized.
OPTIMIZATION_ORDER = [
    "sales_agent",
]


def load_prompts() -> dict:
    """
    Returns all prompts.
    If a previous optimization run saved winners, those override the base prompts.
    This means each new optimization cycle starts from the best-known state.
    """
    if os.path.exists(OPTIMIZED_PATH):
        try:
            with open(OPTIMIZED_PATH, "r", encoding="utf-8") as f:
                saved = json.load(f)
            return {**AGENT_PROMPTS, **saved}
        except Exception as e:
            print(f"Warning: Could not load optimized prompts: {e}")
            
    return AGENT_PROMPTS.copy()


def save_prompt(agent_name: str, prompt: str):
    """Persist just one agent's winning prompt — all others remain untouched."""
    data = {}
    if os.path.exists(OPTIMIZED_PATH):
        try:
            with open(OPTIMIZED_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
        except Exception:
            pass
            
    data[agent_name] = prompt
    
    with open(OPTIMIZED_PATH, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
        
    print(f"✓ Saved optimized prompt for: {agent_name}")

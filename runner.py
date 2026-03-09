"""
Runner Process for APO Tests.

Executes the eval tasks against the candidate prompts.
Uses an in-memory lightning store to avoid persistent setup.
"""

import asyncio
import os
from dotenv import load_dotenv
import agentlightning as agl
from agentlightning import LitAgentRunner, OtelTracer

from agent_bridge import sales_agent_bridge
from store import get_shared_store  # We will put the shared store here


async def main():
    load_dotenv()
    
    # We use roughly a 1 second poll interval to execute tasks quickly
    runner = LitAgentRunner[str](
        tracer=OtelTracer(),
        poll_interval=1.0, 
    )

    # Note: store is passed from our single-process shared store logic
    print("[Runner] Starting in-memory runner task processor...")
    
    # In a full distributed setup you'd create `store = agl.LightningStoreClient(url)`
    # but we will use `get_shared_store()` when spinning up both runner and algo
    
    # The runner runs in the background
    return runner


if __name__ == "__main__":
    # If run standalone, it expects a real store instance running
    async def run_standalone():
        store = agl.LightningStoreClient(os.getenv("LIGHTNING_STORE_URL", "http://localhost:4747"))
        runner = await main()
        with runner.run_context(agent=sales_agent_bridge, store=store):
            await runner.iter()

    asyncio.run(run_standalone())

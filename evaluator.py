"""
LLM-as-a-Judge Evaluator for APO.

Scores the SalesAgentOutput against the expected outcome.
"""

from openai import AsyncOpenAI
import json

from models import SalesAgentOutput


async def score_result(
    result: SalesAgentOutput, expected_outcome: str, api_key: str | None = None
) -> float:
    """
    LLM judge: compares the agent's structured output to the expected outcome.
    Returns 0.0 (total failure) to 1.0 (perfect match).

    Args:
        result: The structured SalesAgentOutput from the final agent execution.
        expected_outcome: The ground-truth description of what should happen.
        api_key: Optional OpenAI API key if not set in environment.
    """
    client = AsyncOpenAI(api_key=api_key) if api_key else AsyncOpenAI()

    # We convert the structured output to JSON so the judge can read it easily
    agent_output_json = result.model_dump_json(indent=2)
    
    prompt = f"""
You are evaluating a real-estate sales bot.

EXPECTED OUTCOME:
{expected_outcome}

AGENT'S ACTUAL OUTPUT (JSON):
{agent_output_json}

INSTRUCTIONS:
Did the agent achieve the expected outcome based on its structured output shown above?
Consider:
1. Did it set the correct `user_intent`?
2. Did it offer a site visit if appropriate (`site_visit_offered`)?
3. Did it extract contact fields if the user provided them (`collected_fields`)?
4. Is the `response` text natural, helpful, and aligned with the expected outcome?

Reply with ONLY a single float between 0.0 and 1.0 representing the score.
0.0 = Complete failure
0.5 = Partial success (e.g. good response but wrong intent classification)
1.0 = Perfect match
"""

    response = await client.chat.completions.create(
        model="gpt-4.1-mini",
        messages=[
            {"role": "user", "content": prompt}
        ],
        temperature=0.0,
    )

    try:
        content = response.choices[0].message.content.strip()
        score = float(content)
        return max(0.0, min(1.0, score))  # ensure it's clamped between 0 and 1
    except (ValueError, TypeError, IndexError) as e:
        print(f"Failed to parse float score from judge: {e}. Output was: {response.choices[0].message.content}")
        return 0.0

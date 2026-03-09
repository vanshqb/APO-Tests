"""
Pydantic Output Models for APO Sales Agent.

Defines the structured output format the agent must produce.
"""

from typing import Optional, Literal
from pydantic import BaseModel, Field


class CollectedFields(BaseModel):
    """Contact information collected during the conversation."""

    name: Optional[str] = Field(default=None, description="User's full name")
    email: Optional[str] = Field(default=None, description="User's email address")
    phone: Optional[str] = Field(default=None, description="User's phone number")
    preferred_date: Optional[str] = Field(
        default=None, description="User's preferred date for site visit"
    )


class SalesAgentOutput(BaseModel):
    """
    Structured output for the real-estate sales agent.

    Field ordering is intentional — `reasoning` is generated BEFORE
    `response` so the LLM computes its chain-of-thought first.
    """

    reasoning: Optional[str] = Field(
        default=None,
        description="Internal chain-of-thought reasoning (not shown to user)",
    )
    user_intent: Optional[
        Literal[
            "product_inquiry",
            "pricing",
            "technical",
            "site_visit_booking",
            "objection",
            "general",
        ]
    ] = Field(default=None, description="Detected user intent category")
    response: str = Field(
        ..., description="The agent's reply text shown to the user"
    )
    site_visit_offered: bool = Field(
        default=False,
        description="Whether a site visit was offered in this response",
    )
    collected_fields: Optional[CollectedFields] = Field(
        default=None,
        description="Contact / scheduling info collected from the user",
    )

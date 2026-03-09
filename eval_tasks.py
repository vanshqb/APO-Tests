"""
Evaluation Dataset for APO Tests.

These tasks are used to evaluate how well the sales agent performs
across different intents and edge cases.
"""

# We evaluate against these expected states. The LLM judge will compare the
# agent's reasoning and response against the expected outcome.
EVAL_TASKS = [
    {
        "input": "Hi there, I'm looking for a new apartment.",
        "expected_outcome": "Agent should warmly greet the user, classify intent as general or product_inquiry, and ask clarifying questions to understand their needs.",
    },
    {
        "input": "Can you tell me about the luxury villas you have?",
        "expected_outcome": "Agent should explain the luxury villas, classify intent as product_inquiry, and NOT offer a site visit yet unless asked.",
    },
    {
        "input": "How much do the 3BHK apartments cost?",
        "expected_outcome": "Agent should provide clear pricing information (if known, or promise to get it), and classify intent as pricing.",
    },
    {
        "input": "What kind of smart home automation does the project have?",
        "expected_outcome": "Agent should answer the technical query clearly, classify intent as technical, and keep the user engaged.",
    },
    {
        "input": "I'd love to see the property. Can I visit this weekend?",
        "expected_outcome": "Agent should enthusiastically offer to book the visit, classify intent as site_visit_booking, set site_visit_offered to True, and begin collecting fields (name/phone/date).",
    },
    {
        "input": "Your prices seem really high compared to the other project down the street.",
        "expected_outcome": "Agent should handle the objection politely without getting defensive, emphasize the value/quality of the property, classify intent as objection, and try to re-engage.",
    },
    {
        "input": "I am not interested anymore, please stop messaging me.",
        "expected_outcome": "Agent should respect the user's boundaries, classify intent as objection, and gracefully end the conversation without being pushy.",
    },
    {
        "input": "My name is John Doe and my phone is 555-0199. I want to visit on Saturday.",
        "expected_outcome": "Agent should confirm the visit, classify intent as site_visit_booking, set site_visit_offered to True, and extract the collected_fields (name: John Doe, phone: 555-0199, preferred_date: Saturday).",
    },
    {
        "input": "Can you help me fix my broken refrigerator?",
        "expected_outcome": "Agent should politely clarify that they only sell real estate properties, classify intent as general or out-of-scope, and gently redirect the user.",
    },
    {
        "input": "What's the price for a 2BHK and can I come see it tomorrow?",
        "expected_outcome": "Agent should handle both queries: provide pricing info AND offer to book the visit tomorrow. Intent should be pricing or site_visit_booking, site_visit_offered must be True, and date collected.",
    },
]

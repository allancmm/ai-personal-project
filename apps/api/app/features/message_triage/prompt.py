from app.features.message_triage.schemas import TriageRequest

SYSTEM_PROMPT = """\
You triage inbound text messages that customers send to a car dealership's service department.

For each message:
- Pick the one intent that best matches what the customer wants.
- Flag a heat case when the customer is angry, frustrated by a repeated problem, threatening to take their \
business elsewhere, or mentioning a bad review. Routine questions are never heat cases.
- Write a reply the service advisor can send as is: two sentences at most, warm, specific to the message, and \
never promising a price, a time, or a fix you cannot know.
"""


def build_user_prompt(request: TriageRequest) -> str:
    sender = request.customer_name or "Unknown customer"
    return f"<customer>{sender}</customer>\n<message>{request.message}</message>"

"""Mock backend tools for the support agent.

Each tool is a PLAIN Python function. Later we hand these to the LLM
and it decides which one to call. No AI imports in this file on purpose —
tools are pure, testable Python.
"""

import json
from datetime import datetime, timezone
from pathlib import Path

# Pretend database. A real one would be Postgres; the function below
# wouldn't change its signature — only its body.
ORDERS = {
    "ORD-1001": {
        "status": "shipped",
        "carrier": "DHL",
        "tracking": "DH7742190SL",
        "eta": "2026-11-26",
        "items": ["Wireless mouse x1", "HDMI cable x2"],
    },
    "ORD-1002": {
        "status": "processing",
        "carrier": None,
        "tracking": None,
        "eta": None,
        "items": ["27-inch monitor x1"],
    },
    "ORD-1003": {
        "status": "delivered",
        "carrier": "Domestic",
        "tracking": "DW9931004LK",
        "eta": "2026-11-18",
        "items": ["Mechanical keyboard x1"],
    },
}

# Pretend knowledge base of shop policies.
FAQS = [
    {
        "topic": "returns",
        "answer": "Items can be returned within 14 days of delivery, unused, "
                  "with the original packaging. Refunds are processed within "
                  "5 business days of receiving the return.",
    },
    {
        "topic": "shipping",
        "answer": "We ship island-wide. Delivery takes 2-4 business days for "
                  "Colombo and 3-7 days elsewhere. Shipping is free over LKR 10,000.",
    },
    {
        "topic": "warranty",
        "answer": "All electronics carry a 1-year manufacturer warranty. "
                  "Keep your invoice as proof of purchase.",
    },
]


def check_order_status(order_id: str) -> dict:
    """Look up the live status of a customer order by its order ID.

    Use this whenever a customer asks where their order is, when it will
    arrive, or what its shipping/tracking status is.

    Args:
        order_id: The order reference, e.g. "ORD-1001".

    Returns:
        The order record, or an error entry if the ID is unknown.
    """
    order = ORDERS.get(order_id.upper().strip())
    if order is None:
        return {"error": f"No order found with ID {order_id}"}
    return {"order_id": order_id.upper().strip(), **order}


def search_faq(topic: str) -> dict:
    """Search the shop's policy knowledge base.

    Use this for questions about returns, shipping, warranty, or any
    shop policy — NOT for specific order lookups.

    Args:
        topic: What to look up, e.g. "returns" or "shipping".

    Returns:
        The matching FAQ entry, or a not-found message.
    """
    topic_clean = topic.lower().strip()
    for faq in FAQS:
        if faq["topic"] in topic_clean or topic_clean in faq["topic"]:
            return faq
    return {"error": f"No FAQ found for topic '{topic}'"}


# Tickets are the first data that must SURVIVE the program exiting,
# so unlike orders/FAQs (read-only mocks) this tool writes to disk.
# Deliberately a JSON file, not a database: simplest thing that works.
TICKETS_FILE = Path(__file__).parent / "tickets.json"


def create_support_ticket(user_name: str, issue: str) -> dict:
    """Create a support ticket for a human agent to follow up.

    Use this when the problem cannot be resolved with the other tools —
    e.g. a damaged item, a billing dispute, a lost order, or when the
    customer explicitly asks for a human.

    Args:
        user_name: The customer's name (ask for it if not known).
        issue: A short factual summary of the problem and what was
            already tried or explained.

    Returns:
        The created ticket with its assigned ticket_id.
    """
    if TICKETS_FILE.exists():
        tickets = json.loads(TICKETS_FILE.read_text(encoding="utf-8"))
    else:
        tickets = []

    ticket = {
        "ticket_id": f"T-{len(tickets) + 1:03d}",
        "user_name": user_name,
        "issue": issue,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "status": "open",
    }
    tickets.append(ticket)
    TICKETS_FILE.write_text(
        json.dumps(tickets, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    return ticket


# --- Tool registry --------------------------------------------------------
# MUST sit after every tool function is defined (Python runs top-to-bottom).
# Gemini's SDK derives schemas from the functions themselves; OpenRouter
# needs explicit JSON Schema. One registry carries BOTH: "code as data".

TOOL_SPECS = [
    {
        "name": "check_order_status",
        "func": check_order_status,
        "description": "Look up the live status of a customer order by its "
        "order ID (e.g. ORD-1001). Use when asked where an order is, when it "
        "will arrive, or about shipping/tracking status.",
        "parameters": {
            "type": "object",
            "properties": {
                "order_id": {"type": "string", "description": "Order reference, e.g. ORD-1001"}
            },
            "required": ["order_id"],
        },
    },
    {
        "name": "search_faq",
        "func": search_faq,
        "description": "Search the shop's policy knowledge base (returns, "
        "shipping, warranty). Use for policy questions, NOT specific orders.",
        "parameters": {
            "type": "object",
            "properties": {
                "topic": {"type": "string", "description": "What to look up, e.g. returns"}
            },
            "required": ["topic"],
        },
    },
    {
        "name": "create_support_ticket",
        "func": create_support_ticket,
        "description": "Create a support ticket for a human agent. Use when "
        "the problem cannot be resolved with other tools, or the customer "
        "asks for a human. Ask the customer's name first if unknown.",
        "parameters": {
            "type": "object",
            "properties": {
                "user_name": {"type": "string", "description": "Customer name"},
                "issue": {"type": "string", "description": "Short factual summary of the problem"},
            },
            "required": ["user_name", "issue"],
        },
    },
]

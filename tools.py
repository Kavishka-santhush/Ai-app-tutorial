"""Mock backend tools for the support agent.

Each tool is a PLAIN Python function. Later we hand these to the LLM
and it decides which one to call. No AI imports in this file on purpose —
tools are pure, testable Python.
"""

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

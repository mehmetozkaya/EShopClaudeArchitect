"""Coding exercise: run the support loop.

Complete the function run_support_loop at the end of this file.
No model is called here: the tests feed prepared responses.
"""

import json

CUSTOMER = {
    "buyerId": "buyer-1001",
    "name": "Anna Keller",
    "email": "anna.keller@example.com",
}
ORDER = {
    "id": 5001,
    "buyerId": "buyer-1001",
    "status": "Shipped",
    "total": 108.90,
}


def run_tool(name, tool_input):
    """Given: run one tool of the support agent, return a string."""
    if name == "get_customer":
        if tool_input.get("email") != CUSTOMER["email"]:
            return json.dumps({"found": False})
        return json.dumps({"found": True, "customer": CUSTOMER})
    if name == "lookup_order":
        if tool_input.get("order_id") != ORDER["id"]:
            return json.dumps({"found": False})
        return json.dumps({"found": True, "order": ORDER})
    raise ValueError("Unknown tool: " + name)


def run_support_loop(create_message, user_message):
    """Run the loop until the model stops asking for tools.

    create_message(messages) stands in for the Claude API. It returns
    a response: a dictionary with "stop_reason" and "content".
    Read a dictionary with square brackets: response["stop_reason"].
    Return the full history: the list of messages.
    """
    messages = [{"role": "user", "content": user_message}]
    while True:
        response = create_message(messages)
        messages.append(
            {"role": "assistant", "content": response["content"]}
        )
        if response["stop_reason"] != "tool_use":
            return messages
        results = []
        for block in response["content"]:
            if block["type"] == "tool_use":
                results.append(
                    {
                        "type": "tool_result",
                        "tool_use_id": block["id"],
                        "content": run_tool(block["name"], block["input"]),
                    }
                )
        messages.append({"role": "user", "content": results})

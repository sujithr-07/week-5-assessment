from __future__ import annotations

GET_ORDER_STATUS = {
    "type": "function",
    "function": {
        "name": "get_order_status",
        "description": (
            "Look up the fulfilment status of a shop order. Use whenever the "
            "customer asks where an order is or when it will arrive. Order ids "
            "look like 'A1001' (letter A followed by 4 digits)."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "order_id": {
                    "type": "string",
                    "description": "Order identifier, e.g. 'A1001'.",
                    "pattern": "^[A-Za-z][0-9]{4}$",
                }
            },
            "required": ["order_id"],
            "additionalProperties": False,
        },
    },
}

GET_CUSTOMER = {
    "type": "function",
    "function": {
        "name": "get_customer",
        "description": (
            "Fetch a customer profile (name, email, loyalty tier). Use when you "
            "need the customer's tier before applying a discount or greeting them."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "customer_id": {
                    "type": "string",
                    "description": "Customer identifier, e.g. 'C1'.",
                }
            },
            "required": ["customer_id"],
            "additionalProperties": False,
        },
    },
}

CALCULATE_DISCOUNT = {
    "type": "function",
    "function": {
        "name": "calculate_discount",
        "description": (
            "Compute the discount and final total for a basket. Use only after "
            "the customer tier and subtotal are known."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "subtotal": {
                    "type": "number",
                    "description": "Basket subtotal in USD, must be greater than 0.",
                    "exclusiveMinimum": 0,
                },
                "tier": {
                    "type": "string",
                    "enum": ["basic", "silver", "gold"],
                    "description": "Customer loyalty tier.",
                },
            },
            "required": ["subtotal", "tier"],
            "additionalProperties": False,
        },
    },
}

TOOL_SCHEMAS = [GET_ORDER_STATUS, GET_CUSTOMER, CALCULATE_DISCOUNT]
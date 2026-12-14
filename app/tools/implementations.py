from __future__ import annotations

ORDERS: dict[str, dict] = {
    "A1001": {"order_id": "A1001", "status": "shipped", "eta": "2026-01-05",
              "total": 129.99, "customer_id": "C1"},
    "A1002": {"order_id": "A1002", "status": "processing", "eta": "2026-01-09",
              "total": 42.50, "customer_id": "C2"},
    "A1003": {"order_id": "A1003", "status": "delivered", "eta": "2025-12-20",
              "total": 310.00, "customer_id": "C1"},
}

CUSTOMERS: dict[str, dict] = {
    "C1": {"customer_id": "C1", "name": "Ada Lovelace", "email": "ada@example.com",
           "tier": "gold"},
    "C2": {"customer_id": "C2", "name": "Alan Turing", "email": "alan@example.com",
           "tier": "silver"},
}

DISCOUNT_TABLE = {"basic": 0.0, "silver": 0.05, "gold": 0.12}


def get_order_status(order_id: str) -> dict:
    order = ORDERS.get(str(order_id).strip().upper())
    if order is None:
        return {"error": f"Order {order_id} not found"}
    return dict(order)


def get_customer(customer_id: str) -> dict:
    customer = CUSTOMERS.get(str(customer_id).strip().upper())
    if customer is None:
        return {"error": f"Customer {customer_id} not found"}
    return dict(customer)


def calculate_discount(subtotal: float, tier: str) -> dict:
    try:
        subtotal = float(subtotal)
    except (TypeError, ValueError):
        return {"error": "invalid argument: subtotal must be a number"}
    if subtotal <= 0:
        return {"error": "invalid argument: subtotal must be greater than 0"}
    rate = DISCOUNT_TABLE.get(str(tier).lower())
    if rate is None:
        return {"error": f"invalid argument: unknown tier '{tier}'"}
    discount = round(subtotal * rate, 2)
    return {
        "tier": tier,
        "subtotal": round(subtotal, 2),
        "discount_pct": round(rate * 100, 1),
        "discount_usd": discount,
        "total": round(subtotal - discount, 2),
    }
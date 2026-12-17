"""AWS Lambda entry point for the HTTP API (payload format v2).

The event state lives in one DynamoDB item; the plan is stored as JSON so
DynamoDB's Decimal type never leaks into the solver.
"""
from __future__ import annotations

import json
import os
from decimal import Decimal

from . import seed
from .solver import Weights, solve

EVENT_ID = os.environ.get("EVENT_ID", "demo")
DEFAULT_WEIGHTS = {"warmth": 1, "family": 6, "stability": 5}
_table = None


def _store():
    global _table
    if _table is None:
        import boto3

        _table = boto3.resource("dynamodb").Table(os.environ["EVENT_TABLE"])
    return _table


def _plain(value):
    """DynamoDB returns Decimal; convert back to int/float for JSON."""
    if isinstance(value, Decimal):
        return int(value) if value == value.to_integral_value() else float(value)
    if isinstance(value, dict):
        return {k: _plain(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_plain(v) for v in value]
    return value


def _load() -> dict:
    item = _store().get_item(Key={"id": EVENT_ID}).get("Item")
    if not item:
        guests, tables, rules = seed.demo_wedding()
        state = {
            "id": EVENT_ID,
            "guests": [g.__dict__ for g in guests],
            "tables": [t.__dict__ for t in tables],
            "rules": [r.__dict__ for r in rules],
            "plan_json": None,
            "late": 0,
            "pins": {},
            "weights": dict(DEFAULT_WEIGHTS),
        }
        _save(state)
        return state
    state = _plain(item)
    state.setdefault("pins", {})
    state.setdefault("weights", dict(DEFAULT_WEIGHTS))
    return state


def _save(state: dict) -> None:
    _store().put_item(Item=state)


def _solve(state: dict, keep_seats: bool) -> None:
    from .models import Guest, Rule, Table

    guests = [Guest(**g) for g in state["guests"]]
    tables = [Table(**t) for t in state["tables"]]
    rules = [Rule(**r) for r in state["rules"]]
    prev = None
    if keep_seats and state.get("plan_json"):
        prev = json.loads(state["plan_json"])["assignment"]
    w = state["weights"]
    weights = Weights(
        warmth=float(w.get("warmth", 1)),
        family=float(w.get("family", 6)),
        churn=float(w.get("stability", 5)) * 5 if prev else 0.0,
    )
    plan = solve(guests, tables, rules, prev=prev, weights=weights, pins=state["pins"])
    state["plan_json"] = json.dumps(
        {
            "assignment": plan.assignment,
            "score": plan.score,
            "hard_violations": plan.hard_violations,
            "moved": plan.moved,
        }
    )


def handler(event, context):
    route = event.get("routeKey", "GET /event")
    body = json.loads(event.get("body") or "{}")
    state = _load()

    if route == "POST /solve":
        for key in ("warmth", "family", "stability"):
            if key in body:
                state["weights"][key] = body[key]
        _solve(state, keep_seats=False)
    elif route == "POST /rsvp":
        name = (body.get("name") or "").strip() or "Mystery Guest"
        state["guests"].append(seed.late_guest(name, state.get("late", 0)).__dict__)
        state["late"] = state.get("late", 0) + 1
        _solve(state, keep_seats=True)
    elif route == "POST /pin":
        guest, table = body.get("guest"), body.get("table")
        if guest and table:
            state["pins"][guest] = table
            _solve(state, keep_seats=True)
    elif route == "POST /unpin":
        state["pins"].pop(body.get("guest"), None)
        _solve(state, keep_seats=True)
    elif route == "POST /clear-pins":
        state["pins"] = {}
        if state.get("plan_json"):
            _solve(state, keep_seats=True)
    elif route == "POST /reset":
        _store().delete_item(Key={"id": EVENT_ID})
        state = _load()
    elif route != "GET /event":
        return {"statusCode": 404, "body": json.dumps({"error": "not found"})}

    _save(state)
    return {
        "statusCode": 200,
        "headers": {"Content-Type": "application/json"},
        "body": json.dumps(
            {
                "guests": state["guests"],
                "tables": state["tables"],
                "rules": state["rules"],
                "pins": state["pins"],
                "weights": state["weights"],
                "plan": json.loads(state["plan_json"]) if state.get("plan_json") else None,
            }
        ),
    }

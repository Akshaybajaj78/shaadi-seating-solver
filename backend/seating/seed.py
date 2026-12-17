"""A demo wedding: ~126 guests, 14 tables, two feuding uncles."""
import random
from dataclasses import replace

from .models import Guest, Rule, Table

FAMILY_NAMES = [
    "Sharma", "Malhotra", "Chawla", "Grover", "Bajaj", "Iyer", "Nair",
    "Khan", "Kapoor", "Mehra", "Singh", "Gupta", "Chopra", "Reddy",
    "Banerjee", "Patel", "Rao", "Joshi", "Desai", "Kulkarni",
    "Sethi", "Arora", "Bhatia", "Verma", "Yadav", "Pillai",
    "Roy", "Das", "Agarwal", "Mishra",
]

GIVEN_NAMES = [
    "Aarav", "Aditi", "Ananya", "Arjun", "Diya", "Ishaan", "Kabir", "Kavya",
    "Meera", "Nikhil", "Pooja", "Rahul", "Riya", "Rohan", "Sanya", "Tara",
    "Ved", "Zoya", "Aman", "Neha", "Dev", "Sneha", "Varun", "Priya",
]


def demo_wedding() -> tuple[list[Guest], list[Table], list[Rule]]:
    """Build the winter wedding used by the UI and the tests."""
    rng = random.Random(11)

    guests: list[Guest] = []
    name_index = 0
    for family in FAMILY_NAMES:
        for _ in range(rng.choice([2, 3, 4, 4, 5, 6])):
            given = GIVEN_NAMES[name_index % len(GIVEN_NAMES)]
            name_index += 1
            guests.append(
                Guest(
                    id=f"g{len(guests):03d}",
                    name=f"{given} {family}",
                    family=family,
                    age=rng.choice([8, 16, 22, 26, 31, 38, 45, 52, 61, 68, 74]),
                )
            )

    for i, guest in enumerate(guests):
        updates = {}
        if guest.age >= 65:
            updates["needs_warm"] = True
        if i % 41 == 7:
            updates["wheelchair"] = True
        if updates:
            guests[i] = replace(guest, **updates)

    # The two uncles who must not share a table.
    guests[12] = replace(guests[12], name="Chacha Ramesh")
    guests[57] = replace(guests[57], name="Chacha Suresh")
    # A couple who must stay together.
    guests[0] = replace(guests[0], name="Aarav Sharma")
    guests[1] = replace(guests[1], name="Aditi Sharma")

    tables: list[Table] = []
    for i in range(14):
        if i < 4:  # near the heater
            warmth, draught = 5, 1
        elif i < 10:  # middle of the lawn
            warmth, draught = 3, 2
        else:  # next to the entrance
            warmth, draught = 1, 5
        tables.append(
            Table(
                id=f"t{i + 1:02d}",
                name=f"Table {i + 1}",
                capacity=10,
                warmth=warmth,
                draught=draught,
                wheelchair_slots=2 if i < 3 else 0,
                near_stage=i in (5, 6),
            )
        )

    rules = [
        Rule(kind="apart", a=guests[12].id, b=guests[57].id, weight=80),
        Rule(kind="together", a=guests[0].id, b=guests[1].id, weight=60),
    ]
    return guests, tables, rules


def late_guest(name: str, n: int = 0) -> Guest:
    """A guest who RSVPs after the seating plan is already out."""
    return Guest(id=f"late{n}", name=name, family="Late Arrivals", age=45)

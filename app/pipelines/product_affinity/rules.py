from __future__ import annotations


BEVERAGE_KEYWORDS = {
    "latte",
    "espresso",
    "americano",
    "macchiato",
    "mocha",
    "cappuccino",
    "frappuccino",
    "cold brew",
    "brew",
    "coffee",
    "tea",
    "chai",
    "matcha",
    "shaken espresso",
    "refresher",
    "kahve",
    "kola",
    "su",
    "çay",
}

FOOD_KEYWORDS = {
    "croissant",
    "muffin",
    "sandwich",
    "cake pop",
    "cake",
    "brownie",
    "bread",
    "cookie",
    "cheesecake",
    "bagel",
    "wrap",
    "pastry",
    "scone",
    "donut",
    "toast",
    "biscuit",
    "egg bites",
    "kek",
    "dondurma",
    "sandviç",
    "tost",
    "ekmek",
    "künefe",
    "kruvasan",
}


def normalize_product_name(name: str) -> str:
    return name.strip().lower()


def infer_product_group(product_name: str) -> str:
    """
    Returns one of:
    - beverage
    - food
    - unknown
    """
    normalized = normalize_product_name(product_name)

    for keyword in BEVERAGE_KEYWORDS:
        if keyword in normalized:
            return "beverage"

    for keyword in FOOD_KEYWORDS:
        if keyword in normalized:
            return "food"

    return "unknown"


def is_beverage_to_food_rule(
    primary_product_name: str,
    secondary_product_name: str,
) -> bool:
    return (
        infer_product_group(primary_product_name) == "beverage"
        and infer_product_group(secondary_product_name) == "food"
    )
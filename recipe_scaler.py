#!/usr/bin/env python3
"""recipe-scaler — scale recipe servings and convert units from the terminal.

Recipes are small JSON files:

    {
      "title": "Shakshuka",
      "servings": 4,
      "ingredients": [
        {"name": "eggs", "quantity": 8, "unit": "count"},
        {"name": "crushed tomatoes", "quantity": 800, "unit": "g"},
        {"name": "olive oil", "quantity": 2, "unit": "tbsp"}
      ]
    }

Examples:
    python3 recipe_scaler.py scale sample_recipes/shakshuka.json --servings 6
    python3 recipe_scaler.py scale sample_recipes/pancakes.json --servings 2 --system imperial
    python3 recipe_scaler.py shopping sample_recipes/shakshuka.json sample_recipes/pancakes.json --servings 6

Standard library only. Quantities are scaled exactly, then rounded to
kitchen-friendly fractions for display (1/4, 1/3, 1/2, 2/3, 3/4).
"""
from __future__ import annotations

import argparse
import json
import sys
from fractions import Fraction
from pathlib import Path

# Conversion factors into each family's base unit (g, ml, count).
TO_BASE = {
    "g": ("mass", 1.0), "kg": ("mass", 1000.0),
    "oz": ("mass", 28.349523125), "lb": ("mass", 453.59237),
    "ml": ("volume", 1.0), "l": ("volume", 1000.0),
    "tsp": ("volume", 4.92892159375), "tbsp": ("volume", 14.78676478125),
    "cup": ("volume", 236.5882365), "floz": ("volume", 29.5735295625),
    "count": ("count", 1.0), "piece": ("count", 1.0), "": ("count", 1.0),
}
METRIC_UNITS = {"mass": [("kg", 1000.0), ("g", 1.0)],
                "volume": [("l", 1000.0), ("ml", 1.0)],
                "count": [("count", 1.0)]}
IMPERIAL_UNITS = {"mass": [("lb", 453.59237), ("oz", 28.349523125)],
                  "volume": [("cup", 236.5882365), ("tbsp", 14.78676478125),
                             ("tsp", 4.92892159375)],
                  "count": [("count", 1.0)]}
KITCHEN_FRACTIONS = [Fraction(0), Fraction(1, 4), Fraction(1, 3),
                     Fraction(1, 2), Fraction(2, 3), Fraction(3, 4), Fraction(1)]


def load_recipe(path: str | Path) -> dict:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(data.get("servings"), (int, float)) or data["servings"] <= 0:
        raise ValueError(f"{path}: 'servings' must be a positive number")
    if not isinstance(data.get("ingredients"), list) or not data["ingredients"]:
        raise ValueError(f"{path}: 'ingredients' must be a non-empty list")
    for item in data["ingredients"]:
        unit = str(item.get("unit", "count")).lower()
        if unit not in TO_BASE:
            raise ValueError(f"{path}: unknown unit {unit!r} for {item.get('name')!r} "
                             f"(known: {', '.join(sorted(u for u in TO_BASE if u))})")
        if not isinstance(item.get("quantity"), (int, float)) or item["quantity"] < 0:
            raise ValueError(f"{path}: quantity for {item.get('name')!r} must be >= 0")
    data.setdefault("title", Path(path).stem.replace("-", " ").title())
    return data


def scale_recipe(recipe: dict, target_servings: float) -> dict:
    """Return a copy of the recipe scaled to target_servings (exact floats)."""
    if target_servings <= 0:
        raise ValueError("target servings must be positive")
    factor = target_servings / recipe["servings"]
    return {
        "title": recipe["title"],
        "servings": target_servings,
        "ingredients": [
            {"name": i["name"], "quantity": i["quantity"] * factor,
             "unit": str(i.get("unit", "count")).lower()}
            for i in recipe["ingredients"]
        ],
    }


def convert(quantity: float, unit: str, system: str) -> tuple[float, str]:
    """Convert a quantity into the nicest unit of the requested system."""
    family, factor = TO_BASE[unit.lower()]
    base = quantity * factor
    units = METRIC_UNITS[family] if system == "metric" else IMPERIAL_UNITS[family]
    for name, size in units:
        # A quarter cup is still a cup measure in a kitchen, not 4 tbsp.
        threshold = size * 0.25 if name == "cup" else size
        if base >= threshold or name == units[-1][0]:
            return base / size, name
    raise AssertionError("unreachable")


def format_quantity(value: float) -> str:
    """Kitchen-friendly formatting: 1.5 -> '1 1/2', 0.333 -> '1/3', 250 -> '250'."""
    if value >= 20:
        return f"{value:,.0f}"
    if value >= 10:
        return f"{value:.1f}".rstrip("0").rstrip(".")
    whole = int(value)
    frac = min(KITCHEN_FRACTIONS, key=lambda f: abs(float(f) - (value - whole)))
    if frac == 1:
        whole, frac = whole + 1, Fraction(0)
    if whole and frac:
        return f"{whole} {frac.numerator}/{frac.denominator}"
    if frac:
        return f"{frac.numerator}/{frac.denominator}"
    return str(whole)


def display_ingredients(recipe: dict, system: str) -> list[dict]:
    rows = []
    for item in recipe["ingredients"]:
        qty, unit = convert(item["quantity"], item["unit"], system)
        shown = f"{qty:,.0f}" if unit in ("g", "ml") and qty >= 5 else format_quantity(qty)
        rows.append({"name": item["name"], "quantity": round(qty, 4),
                     "unit": unit, "display": f"{shown} {unit}".strip()})
    return rows


def shopping_list(recipes: list[dict], system: str) -> list[dict]:
    """Merge scaled recipes into one list, summing in base units (g/ml/count)."""
    totals: dict[tuple[str, str], float] = {}
    for recipe in recipes:
        for item in recipe["ingredients"]:
            family, factor = TO_BASE[item["unit"]]
            key = (item["name"].strip().lower(), family)
            totals[key] = totals.get(key, 0.0) + item["quantity"] * factor
    base_unit = {"mass": "g", "volume": "ml", "count": "count"}
    merged = {"title": "Shopping list", "servings": 1, "ingredients": [
        {"name": name, "quantity": amount, "unit": base_unit[family]}
        for (name, family), amount in sorted(totals.items())]}
    return display_ingredients(merged, system)


def _print_recipe(recipe: dict, system: str) -> None:
    servings = recipe["servings"]
    servings = int(servings) if float(servings).is_integer() else servings
    print(f"{recipe['title']} — serves {servings} ({system})")
    for row in display_ingredients(recipe, system):
        print(f"  {row['display']:>12}  {row['name']}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="recipe-scaler",
        description="Scale recipe servings, convert metric/imperial units, "
                    "and merge recipes into a shopping list.")
    sub = parser.add_subparsers(dest="command", required=True)

    p_scale = sub.add_parser("scale", help="scale one recipe to a serving count")
    p_scale.add_argument("recipe", help="path to a recipe JSON file")
    p_scale.add_argument("--servings", type=float, required=True,
                         help="target number of servings")
    p_scale.add_argument("--system", choices=["metric", "imperial"], default="metric")
    p_scale.add_argument("--json", action="store_true", help="emit JSON instead of text")

    p_shop = sub.add_parser("shopping", help="merge recipes into one shopping list")
    p_shop.add_argument("recipes", nargs="+", help="recipe JSON files")
    p_shop.add_argument("--servings", type=float, default=None,
                        help="scale every recipe to this many servings first")
    p_shop.add_argument("--system", choices=["metric", "imperial"], default="metric")
    p_shop.add_argument("--json", action="store_true", help="emit JSON instead of text")

    args = parser.parse_args(argv)
    try:
        if args.command == "scale":
            scaled = scale_recipe(load_recipe(args.recipe), args.servings)
            if args.json:
                print(json.dumps({**scaled,
                                  "ingredients": display_ingredients(scaled, args.system)},
                                 indent=2))
            else:
                _print_recipe(scaled, args.system)
        else:
            recipes = [load_recipe(p) for p in args.recipes]
            if args.servings:
                recipes = [scale_recipe(r, args.servings) for r in recipes]
            rows = shopping_list(recipes, args.system)
            if args.json:
                print(json.dumps(rows, indent=2))
            else:
                print(f"Shopping list ({args.system})")
                for row in rows:
                    print(f"  {row['display']:>12}  {row['name']}")
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

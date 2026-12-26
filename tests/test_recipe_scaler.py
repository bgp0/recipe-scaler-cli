import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import recipe_scaler as rs

SHAKSHUKA = {
    "title": "Shakshuka", "servings": 4,
    "ingredients": [
        {"name": "eggs", "quantity": 8, "unit": "count"},
        {"name": "crushed tomatoes", "quantity": 800, "unit": "g"},
        {"name": "olive oil", "quantity": 2, "unit": "tbsp"},
    ],
}


class TestScaling(unittest.TestCase):
    def test_scale_up(self):
        scaled = rs.scale_recipe(SHAKSHUKA, 6)
        self.assertEqual(scaled["servings"], 6)
        self.assertEqual(scaled["ingredients"][0]["quantity"], 12)
        self.assertEqual(scaled["ingredients"][1]["quantity"], 1200)

    def test_scale_down_keeps_fractions(self):
        scaled = rs.scale_recipe(SHAKSHUKA, 3)
        self.assertEqual(scaled["ingredients"][2]["quantity"], 1.5)

    def test_scale_rejects_non_positive(self):
        with self.assertRaises(ValueError):
            rs.scale_recipe(SHAKSHUKA, 0)

    def test_original_is_not_mutated(self):
        rs.scale_recipe(SHAKSHUKA, 8)
        self.assertEqual(SHAKSHUKA["ingredients"][0]["quantity"], 8)


class TestConversion(unittest.TestCase):
    def test_grams_to_kilograms(self):
        qty, unit = rs.convert(1200, "g", "metric")
        self.assertEqual((qty, unit), (1.2, "kg"))

    def test_grams_to_pounds(self):
        qty, unit = rs.convert(800, "g", "imperial")
        self.assertEqual(unit, "lb")
        self.assertAlmostEqual(qty, 1.7637, places=3)

    def test_tablespoons_to_ml(self):
        qty, unit = rs.convert(2, "tbsp", "metric")
        self.assertEqual(unit, "ml")
        self.assertAlmostEqual(qty, 29.57, places=2)

    def test_ml_to_cups(self):
        qty, unit = rs.convert(473.176, "ml", "imperial")
        self.assertEqual(unit, "cup")
        self.assertAlmostEqual(qty, 2.0, places=3)

    def test_count_stays_count(self):
        self.assertEqual(rs.convert(12, "count", "imperial"), (12.0, "count"))


class TestFormatting(unittest.TestCase):
    def test_kitchen_fractions(self):
        self.assertEqual(rs.format_quantity(1.5), "1 1/2")
        self.assertEqual(rs.format_quantity(0.333), "1/3")
        self.assertEqual(rs.format_quantity(0.75), "3/4")
        self.assertEqual(rs.format_quantity(2.0), "2")
        self.assertEqual(rs.format_quantity(250), "250")
        self.assertEqual(rs.format_quantity(1.2), "1 1/4")


class TestShoppingList(unittest.TestCase):
    def test_merges_same_ingredient_across_units(self):
        a = {"title": "A", "servings": 1, "ingredients": [
            {"name": "butter", "quantity": 50, "unit": "g"},
            {"name": "eggs", "quantity": 2, "unit": "count"}]}
        b = {"title": "B", "servings": 1, "ingredients": [
            {"name": "Butter", "quantity": 1, "unit": "oz"},
            {"name": "eggs", "quantity": 8, "unit": "count"}]}
        rows = {r["name"]: r for r in rs.shopping_list([a, b], "metric")}
        self.assertAlmostEqual(rows["butter"]["quantity"], 78.3495, places=3)
        self.assertEqual(rows["eggs"]["quantity"], 10)


class TestLoading(unittest.TestCase):
    def test_rejects_unknown_unit(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "bad.json"
            path.write_text(json.dumps({"title": "X", "servings": 2, "ingredients": [
                {"name": "flour", "quantity": 1, "unit": "bucket"}]}))
            with self.assertRaises(ValueError):
                rs.load_recipe(path)

    def test_sample_recipes_load(self):
        root = Path(__file__).resolve().parent.parent / "sample_recipes"
        for name in ("shakshuka.json", "pancakes.json"):
            recipe = rs.load_recipe(root / name)
            self.assertGreater(len(recipe["ingredients"]), 3)


if __name__ == "__main__":
    unittest.main()

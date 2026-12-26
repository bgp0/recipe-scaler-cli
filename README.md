# recipe-scaler-cli

A dependency-free Python CLI that scales recipe servings, converts between metric and imperial units, and merges several recipes into one shopping list.

## Overview

Recipes rarely match the number of people at your table, and they rarely use your unit system either. `recipe-scaler` reads small JSON recipe files, scales every ingredient exactly to the servings you ask for, converts the result into kitchen-friendly units (grams/kilograms or ounces/pounds, millilitres or cups/tablespoons/teaspoons), and formats quantities the way cooks actually read them — `1 1/2`, `2/3`, `3/4` instead of `1.5000001`.

It uses only the Python standard library (Python 3.10+) — no installation, no dependencies.

## Features

- **Scale any recipe** up or down to a target serving count, including fractions (serves 4 → 6, 4 → 3, 4 → 2.5…).
- **Metric ⇄ imperial conversion** for mass (`g`, `kg`, `oz`, `lb`) and volume (`ml`, `l`, `tsp`, `tbsp`, `cup`, `floz`), choosing the nicest unit automatically — 1,200 g becomes `1 1/4 kg`, 150 ml becomes `2/3 cup`, not `10.1 tbsp`.
- **Kitchen-fraction formatting** — quantities snap to 1/4, 1/3, 1/2, 2/3, 3/4; grams and millilitres round to whole numbers.
- **Shopping-list merging** — combine several recipes (optionally scaled first) into one list; the same ingredient in different units (50 g butter + 1 oz butter) is summed correctly in base units.
- **`--json` output** for scripting, with both the numeric quantity and the display string.
- **Validation with clear errors** — unknown units, missing servings or malformed files fail with a readable message and exit code 1, never a traceback.
- **Two sample recipes included** (shakshuka and buttermilk pancakes) so it works out of the box.

## Recipe format

```json
{
  "title": "Shakshuka",
  "servings": 4,
  "ingredients": [
    {"name": "eggs", "quantity": 8, "unit": "count"},
    {"name": "crushed tomatoes", "quantity": 800, "unit": "g"},
    {"name": "olive oil", "quantity": 2, "unit": "tbsp"}
  ]
}
```

Known units: `g`, `kg`, `oz`, `lb`, `ml`, `l`, `tsp`, `tbsp`, `cup`, `floz`, `count`/`piece`.

## Usage

Scale the sample shakshuka from 4 servings to 6 (metric):

```bash
python3 recipe_scaler.py scale sample_recipes/shakshuka.json --servings 6
```

```
Shakshuka — serves 6 (metric)
      12 count  eggs
      1 1/4 kg  crushed tomatoes
   1 1/2 count  onion
       3 count  bell pepper
         44 ml  olive oil
   4 1/2 count  garlic cloves
          7 ml  ground cumin
          7 ml  paprika
         150 g  feta cheese
          7 ml  salt
```

Halve the pancakes and switch to imperial:

```bash
python3 recipe_scaler.py scale sample_recipes/pancakes.json --servings 2 --system imperial
```

```
Buttermilk Pancakes — serves 2 (imperial)
      4 1/3 oz  flour
       2/3 cup  buttermilk
       1 count  eggs
        1 tbsp  sugar
         1 tsp  baking powder
          1 oz  butter
       1/4 tsp  salt
```

Merge both recipes into one shopping list for 6 people:

```bash
python3 recipe_scaler.py shopping sample_recipes/shakshuka.json \
    sample_recipes/pancakes.json --servings 6
```

```
Shopping list (metric)
         15 ml  baking powder
       3 count  bell pepper
          75 g  butter
        450 ml  buttermilk
      1 1/4 kg  crushed tomatoes
      15 count  eggs
         150 g  feta cheese
         375 g  flour
   4 1/2 count  garlic cloves
          7 ml  ground cumin
         44 ml  olive oil
   1 1/2 count  onion
          7 ml  paprika
         11 ml  salt
         44 ml  sugar
```

Add `--json` to any command for machine-readable output. Run
`python3 recipe_scaler.py --help` (or `scale --help` / `shopping --help`) for all options.

## How it works

1. **Load & validate** the JSON recipe (positive servings, known units, non-negative quantities).
2. **Scale exactly** — every quantity is multiplied by `target / original` servings as a float; rounding happens only at display time, so scaling 4 → 6 → 4 returns the original amounts.
3. **Convert via base units** — each unit has a factor into its family base (`g`, `ml`, `count`). Conversion goes quantity → base → best display unit, which is also how the shopping list merges `g` with `oz` correctly.
4. **Format for the kitchen** — the fractional part snaps to the nearest of 0, 1/4, 1/3, 1/2, 2/3, 3/4, 1; a quarter-cup threshold keeps small volumes in cups instead of absurd tablespoon counts.

## Project structure

```
recipe-scaler-cli/
├── recipe_scaler.py          # CLI + scaling/conversion/formatting logic
├── sample_recipes/
│   ├── shakshuka.json
│   └── pancakes.json
├── tests/
│   └── test_recipe_scaler.py # 13 unit tests
└── LICENSE
```

## Tests

```bash
python3 -m unittest discover -s tests -v
```

13 tests cover scaling up/down, non-mutation of the original recipe, unit conversion in both systems, kitchen-fraction formatting, shopping-list merging across units, and input validation.

## Roadmap

- [ ] Parse free-text ingredient lines ("2 tbsp olive oil") into the JSON format
- [ ] Ingredient density table for volume ⇄ mass conversion (cups of flour → grams)
- [ ] `--round-eggs` style practical rounding for countable items
- [ ] Export a shopping list as Markdown with checkboxes

## License

MIT — see [LICENSE](LICENSE).

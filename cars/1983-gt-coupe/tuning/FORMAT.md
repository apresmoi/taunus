# Taunus engine tuning data

Write for anyone with an Argentine Taunus from 1974 to 1984, with the 2.0 or 2.3 engine. Name the version or optional equipment when it matters. Put observations about the owner's own car in `mine/notes.json` beside these folders.

`program.json` defines the ordered workshop program. `tools.json` is the tool and shopping list. Run `python3 cars/1983-gt-coupe/tuning/check.py` from any working directory before using either file.

## Program

The root has `version` (currently 1), `title`, an `intro` array of short paragraphs, a `stages` array and a `mixture` object. Render stages and steps in file order. Every stage has `id`, `title` and `steps`.

Each step has these fields.

| Field | Type and use |
| --- | --- |
| `id`, `title`, `why` | Stable kebab-case id, title and short reason for doing the check at this point. Step ids are unique across stages. |
| `engineState` | One engine state from the list below. |
| `tools` | Tool ids from `tools.json`. Listed tools cover the full procedure. Text identifies optional instruments and approximate methods. |
| `withVacuumGaugeOnly` | True if ordinary hand tools, the existing dash instruments and the vacuum gauge are enough for the basic procedure. Additional instruments may fill optional readings. The engine still has to be safe to run. |
| `optional` | True when this is a follow-up, comparison or workshop check the owner can skip if symptoms give no reason for it. |
| `requires` | Earlier step ids to review before carrying out the procedure. Pending tool checks stay visible. A safety stop blocks dependent cranking, running or driving until cleared. A pending diagnostic reading is a prompt to resolve it before final calibration. |
| `instructions`, `care` | Ordered instructions and a short caution, which may be empty. |
| `readings`, `outcomes`, `sources` | Fields to fill, owner-facing interpretations and source references. |

Engine states are `off`, `off-cold`, `off-cool`, `off-warm`, `off-and-cranking`, `warm-cranking`, `cold-start-idle`, `cold-to-warm`, `cold-to-warm-and-hot-restart`, `off-cold-and-idle`, `off-cold-and-warm-idle`, `off-cold-and-road-warm`, `cranking-and-warm-2000`, `warm-idle`, `warm-2000`, `warm-idle-and-2000`, `warm-varied-rpm`, and `road-warm`. A compound state means the instructions cover separate phases.

### Readings and outcomes

Each reading has `id`, `name`, `type` (`number` or `choice`), `unit`, `scope` and `limits`. Choice fields also have `options`, each with a stable `id` and a display `label`. The unit is an empty string for a choice and a display unit for a number. Scope is `single`, `cylinder` for four slots in physical engine order, or `barrel` for two slots. Leave unneeded slots blank, for example the second slot when the fitted body has one idle needle. A reading id is unique within the step.

Every limit has `label` and one `source`. Optional numeric keys are `min`, `max` or `target`, expressed in the reading’s unit. Endpoints are inclusive for display. A label without numeric keys can express a pattern, a comparison, a maker-specific setting or an unverified limit. Keep the label and source visible beside the field. A reference band for an earlier engine is diagnostic context. A value outside it does not automatically select an outcome.

For a two-sided reading range such as 16–18 inHg, keep the full label and add both `min` and `max` in the original unit. The road-test lambda limits follow the order of the mixture table and copy each row’s bounds. Match only the selected window. Tip-in and overrun have no fixed range. A rating, part marking or test condition alone is not a limit.

Each outcome has `id`, `when`, `means`, `next`, `parts`, `problems` and `stop`. The last three fields are arrays of part and problem ids from `cars/1983-gt-coupe/guide/*.json`, and a boolean. The user selects the outcome after comparing observations and conditions. More than one can apply. A true `stop` means end the current cranking, running or load test when that condition occurs. Follow the action in `next` before repeating it.

Use the stage and step ids as stable screen identifiers. Save observations independently of these source files. An attempt can hold partial readings, an outcome or pending status, and free notes such as test temperature, gear, test time and configuration. Keep repeat attempts, including separate records for each road window and a vacuum needle pattern at each test condition. Missing readings stay blank.

### Sources

A source is `manual N` for the workshop scan filename, `owner's manual N` for the owner's manual page, `catalogue N` for the catalogue scan, an HTTPS address, or `general`. For example `manual 9` links to image `docs/manual/pages/p009.jpg`, whose printed page says 8. Label SP figures and state when they apply. Show the older manual figures with the conditions and model that limit their use. A product page shows the seller's price and availability at the time checked.

### Mixture

The `mixture` object has `title`, `notes` (objects with `text` and `sources`), `table` and `jetSizing`. Each table row has `id`, `speed`, `load`, `circuit`, `limits` in lambda and `check`. The ids also identify the choices in the road test window reading. `jetSizing` contains `title`, `instructions` and `source`.

## Tools

The root has `version`, `checkedOn` (ISO date), `currency` (`ARS`), `notes` and ordered `tools`. Each tool has `id`, `name`, `es`, `priority`, `spec`, `avoid`, `value`, `offers` and `unlocks`. The last field lists the step ids whose full procedure uses it.

Priority is one of `use-existing`, `buy-first`, `borrow-or-buy`, `borrow-or-shop`, `buy-after-baseline` or `later`. Order follows first use in the program. Priority tells the owner what to buy and when.

Each offer has `shop`, `name`, `url`, `priceArs`, `transferArs`, `stock` and `note`. Prices are whole pesos rounded to the nearest peso. A null means no verified price or transfer price. Stock labels are `in-stock`, `out-of-stock`, `listed` (order or listing present, exact availability unconfirmed) and `reference` (maker data or comparison). Empty offers are valid for existing gear or workshop services without a checked quote.

The optional road logger proposal is in [LOGGER.md](LOGGER.md).

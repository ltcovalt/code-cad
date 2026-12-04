# SliderCAD Model Library

This folder is a [SliderCAD](https://github.com/slidercad/slidercad) model library of parametric
`build123d` models.

## Layout

No folder name carries meaning — SliderCAD finds a model wherever it sits, and a model's ID comes
from its path. These are conventions, not rules:

- `models/<model_name>/<model_name>.py` (or `<model_name>/<model_name>.py` at the root), with
  optional `presets.json` and `README.md` beside it.
- `utils/params.py` and `utils/runner.py`: parameter helpers, standalone cross-library registration
  (`register_libraries`), and the `__main__` runner.
- `library.json`: declares `"id": "code_cad"` and `"requires"` for cross-library imports.

## Rules

- Declare parameters with the helpers in `utils/params.py`. Do not modify that file.
- Import components from another library via its namespace (e.g.
  `from slidercad_models.components.pull_tab import ...`), never bare `components/` or `utils/`
  across libraries.
- A reusable part declares `__role__ = "component"` at module level.
- A support module that would otherwise look like a model declares `__role__ = "helper"`.
- Put geometry into a builder with `insert(...)`. `add(...)` is deprecated in `build123d` 0.13.
- Never commit or keep generated `.stl`, `.step` or `.3mf` files in this tree.

## Authoring guidance

Use the `slidercad-modeling` skill if it is installed. Otherwise, before writing code, read
`SKILL.md` and `references/model_contract.md` at
<https://github.com/slidercad/slidercad/tree/main/.agents/skills/slidercad-modeling>.

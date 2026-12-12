# SliderCAD Model Library

This folder is a [SliderCAD](https://github.com/slidercad/slidercad) model library of parametric
`build123d` models.

## Layout

No folder name carries meaning — SliderCAD finds a model wherever it sits, and a model's ID comes
from its path. These are conventions, not rules:

- `models/<model_name>/<model_name>.py` or domain folders like `tslot/<model_name>/<model_name>.py`,
  with optional `presets.json` and `README.md` beside it.
- `slidercad` Python package (bundled in SliderCAD and on PyPI): parameter helpers (`param`,
  `param_list`, `group`, `base_preset`), library registration (`register_libraries`), and the
  `__main__` runner (`run_model`, `show_reference`). Legacy models may still import `utils/params.py`
  and `utils/runner.py`.
- `library.json`: declares `"id": "code_cad"` and `"requires"` for cross-library imports.

## Rules

- Declare parameters with `from slidercad import base_preset, group, param, param_list, register_libraries, run_model` for new models (do not modify `utils/params.py`).
- Import components/specs from another library via its namespace (e.g.
  `from slidercad_models.components.pull_tab import ...`), never bare `components/` or `utils/`
  across libraries.
- Declare module roles explicitly at module level when not a standalone model:
  - `__role__ = "component"` for a reusable printable sub-part embedded via `insert(...)`.
  - `__role__ = "spec"` for a shared parameter specification / physical standard: values only, so its fields take
    no default (`param(unit="mm")`), every preset in its `presets.json` sets every field, it imports no `build123d`
    and defines no `create_<stem>`. Parents link it with `group(Spec, preset="<key>")`, which is required; a
    component such as `tslot/tslot_extrusion` draws the object.
  - `__role__ = "helper"` for a support module that would otherwise look like a model.
- Use `group(..., show=(...), hide=(...))` to scope component/spec fields in parent models. When a child needs a value the parent already has (a shared `profile` spec), bind it with `group(..., bind={"profile": "profile"})` rather than hiding it and passing the value in code.
- Build params in `__main__` with `params_for(<Model>Params)`, not `<Model>Params()`, so presets and bindings apply as they do in SliderCAD.
- Keep `create_<stem>(params)` strictly to printable geometry; return mating reference shapes from an optional `preview_<stem>(params)` sibling in the exact same coordinate frame.
- **Optimize for 3D printing & align to build plate (`Z = 0`)**: Orient every printable model and standalone component in its optimal FDM printing orientation by default (maximizing bed adhesion, layer-line strength, and support-free printability), with the build-plate face sitting flush on the XY reference grid at `Z = 0` (`part.bounding_box().min.Z == 0`, extending into `+Z` — never letting the grid pass through the center of the part). Apply the exact same print transform to `preview_<stem>(params)` so context geometry stays aligned.
- Put geometry into a builder with `insert(...)`. `add(...)` is deprecated in `build123d` 0.13.
- Never commit or keep generated `.stl`, `.step` or `.3mf` files in this tree.
- **No AI attribution**: add no AI attribution to commits: no `Assisted-by:` or `Co-authored-by:` trailer naming an AI tool.
- **Commit to `main` and push**: this is a draft workspace. Never create branches or pull requests here. Commit straight to `main` and push it without asking. Work here may use SliderCAD features that are not released yet.

## Authoring guidance

Use the `slidercad-modeling` skill if it is installed. Otherwise, before writing code, read
`SKILL.md` and `references/model_contract.md` at
<https://github.com/slidercad/slidercad/tree/main/skills/slidercad-modeling>.

# SliderCAD Model Library

This folder is a [SliderCAD](https://github.com/slidercad/slidercad) model library of parametric
`build123d` models.

## Layout

No folder name carries meaning — SliderCAD finds a model wherever it sits, and a model's ID comes
from its path. These are conventions, not rules:

- `models/<model_name>/<model_name>.py` or domain folders like `tslot/<model_name>/<model_name>.py`,
  with optional `presets.json` and `README.md` beside it.
- `slidercad` Python package (bundled in SliderCAD and on PyPI): parameter helpers (`param`,
  `param_list`, `group`), export layouts (`export_layout`), library registration (`register_libraries`), and the
  `__main__` runner (`main`, `run_model`, `show_reference`).
- `library.json`: declares `"id": "code_cad"` and `"requires"` for cross-library imports.

## Rules

- Import parameter helpers from `slidercad` (`from slidercad import group, param, param_list, register_libraries`), and import `main` inside `__main__`.
- Use the same function names in every model: `create(params: <Name>Params)` builds the part and the optional `reference(params: <Name>Params)` shows what it mates with. Annotate the first parameter of `create` with the `@dataclass` defined in the same file, since that is how SliderCAD finds the model's parameters.
- Import components/specs from another library via its namespace (e.g.
  `from slidercad_models.components.pull_tab import ...`), never bare `components/`
  across libraries.
- Import a component's builder under a name of its own: `from slidercad_models.components.pull_tab import PullTabParams, create as create_pull_tab`. A bare `import create` is shadowed by the model's own `create`.
- Declare module roles explicitly at module level when not a standalone model:
  - `__role__ = "component"` for a reusable printable sub-part embedded via `insert(...)`.
  - `__role__ = "spec"` for a shared parameter specification / physical standard: values only, so its fields take
    no default (`param(unit="mm")`), every preset in its `presets.json` sets every field, it imports no `build123d`
    and defines no `create`. It defines exactly one `@dataclass` whose name ends in `Params`. Parents link it with
    `group(Spec, preset="<key>")`, which is required; a component such as `tslot/tslot_extrusion` draws the object.
  - `__role__ = "helper"` for a support module that would otherwise look like a model.
- Use `group(..., show=(...), hide=(...))` to scope component/spec fields in parent models. When a child needs a value the parent already has (a shared `profile` spec), bind it with `group(..., bind={"profile": "profile"})` rather than hiding it and passing the value in code.
- To run a saved preset in `__main__`, build params with `load_preset(<Model>Params, "<key>")` from `slidercad`.
- Every non-spec model or component should give its `"base"` preset a clear, descriptive `label` and `description` in `presets.json` (the same as any other preset) rather than leaving it as bare `"Base"`.
- Keep `create(params)` strictly to printable geometry; return mating reference shapes from an optional `reference(params)` sibling in the exact same coordinate frame.
- Return separate pieces as a `dict[str, Part]` keyed by part name (`{"Base": base, "Lid": lid}`): each is arranged and exported on its own. Return a `Part` or `Compound` for one rigid unit that must stay together, such as a print-in-place chain.
- When a part is not printed the way it is installed, have `create` return the parts assembled where they go and add an `@export_layout("3D print")` function that takes `(parts)` or `(parts, params)` and turns each one for the bed. SliderCAD then sets them on `Z = 0` in a row, unless `arrange=False`. Never add an orientation or part-selection parameter for this: if it changes the finished object it is a parameter, and if it only prepares it for a machine it is an export layout.
- **Optimize for 3D printing & align to build plate (`Z = 0`)**: Orient every printable model and standalone component in its optimal FDM printing orientation, in `create` or, when the model has one, in its `3D print` export layout (maximizing bed adhesion, layer-line strength, and support-free printability), with the build-plate face sitting flush on the XY reference grid at `Z = 0` (`part.bounding_box().min.Z == 0`, extending into `+Z` — never letting the grid pass through the center of the part). Apply any transform in `create(params)` to `reference(params)` too, so context geometry stays aligned; reference geometry is not shown in export layouts.
- Put geometry into a builder with `insert(...)`. `add(...)` is deprecated in `build123d` 0.13.
- Never commit or keep generated `.stl`, `.step` or `.3mf` files in this tree.
- **No AI attribution**: add no AI attribution to commits: no `Assisted-by:` or `Co-authored-by:` trailer naming an AI tool.
- **Commit to `main` and push**: this is a draft workspace. Never create branches or pull requests here. Commit straight to `main` and push it without asking. Work here may use SliderCAD features that are not released yet.

## Authoring guidance

Use the `slidercad-modeling` skill if it is installed. Otherwise, before writing code, read
`SKILL.md` and `references/model_contract.md` at
<https://github.com/slidercad/slidercad/tree/main/skills/slidercad-modeling>.

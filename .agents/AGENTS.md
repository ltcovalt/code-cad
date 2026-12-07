# Workspace Instructions: code-cad (build123d CAD Modeling)

> **Scope:** Applies to the `code-cad` repository.

> **Pre-Release Policy (Active Until Further Notice):**
> This project is pre-release. Always favor the cleanest, most ideal code and project structure—even when that introduces breaking changes or requires refactoring existing models, schemas, or conventions. Aggressively remove dead, redundant, or unnecessary code, and do **not** add backwards-compatibility shims, fallbacks, migration layers, or deprecated aliases.

When building CAD models in this repository:

1. **Follow `build123d` Skill Standards**: Always follow the syntax and patterns defined in the `build123d` skill ([SKILL.md](file:///home/luke/repos/code-cad/.agents/skills/build123d/SKILL.md)).
2. **API Reference Documents**: Rely on the extracted API reference documents in [.agents/skills/build123d/references/](file:///home/luke/repos/code-cad/.agents/skills/build123d/references/) for accurate parameters and method signatures.
3. **Model Script Architecture (No CLI, Generator-Ready)**:
   - **No CLI Interfaces**: Do NOT add CLI argument parsers (`argparse`, `click`, `sys.argv`). The user interacts with scripts directly by tweaking parameters/variables in the code.
   - **Parametric `@dataclass` as Single Source of Truth**:
     - Define all geometric and feature parameters at the top of the file in a dedicated dataclass named `<Model>Params` (e.g. `RackBracketParams`, `ContainerLidParams`).
     - Provide clear type annotations, default values, and structured UI metadata (`desc`, `unit`, and `label` when needed) via `from slidercad import default_preset, group, param, param_list, register_libraries, run_model`.
     - **Explicit Nested `@dataclass` Grouping, Roles & Field Scoping**:
       - Group related parameters into explicit nested `@dataclass`es composed on the root `<Model>Params` dataclass using `group(<SubParams>, ...)` from `slidercad` (e.g., `core: CoreParams = group(CoreParams)`, `snap_bead: SnapBeadParams = group(SnapBeadParams, when={"core.rim_style": "beaded"})`).
       - Declare module-level roles when appropriate: `__role__ = "component"` for embeddable printable sub-parts, `__role__ = "spec"` for shared physical standards/parameter specs (defaults to compact preset picker in parents), and `__role__ = "helper"` for support modules.
       - Use `show=(...)` or `hide=(...)` on `group(...)` to scope child fields (for example `hide=("profile",)` when a parent supplies `profile=params.profile` explicitly to a component). Never hide a field unless the parent supplies its value or defaults are intentionally fixed.
       - For any optional/toggleable feature section, include an `enabled: bool` field inside that section's dataclass or declare a nullable group (`SubParams | None = group(SubParams, enabled=False)`). SliderCAD renders each nested dataclass as a collapsible section card with a header toggle.
       - Use `Literal[...]` for constrained string choices so SliderCAD renders dropdowns.
       - **Structured UI Metadata (`slidercad`)**:
         - Use `param(default, *, label=None, desc=None, item_label=None, unit=None, min=None, max=None, step=None, when=None)` and `param_list(factory, ...)` from `slidercad` (which output standard `dataclasses.Field.metadata`).
         - Always format `param(...)` and `param_list(...)` calls across multiple lines with the bare default/factory on its own line, `label`/`desc`/`item_label` below, and `unit`/`min`/`max`/`step`/`when` grouped underneath for consistent visual scanning.
         - Do **not** rely on `#` comments for UI descriptions—SliderCAD reads strictly from `Field.metadata` (plus runtime nested class `"""docstrings"""`), leaving `#` comments purely for developer notes.
         - Specify `unit` (`"mm"`, `"in"`, `"°"`, `"U"`, etc.) instead of repeating units inside `desc`, and specify `label` only when the humanized field name needs improvement (e.g. `diameter_in` → `label="Diameter Override", unit="in"`).
         - Use `step=0.1` for `unit="mm"` parameters by default (allowing finer steps like `0.05` for tight fit/snap clearances), unless there is a specific mechanical reason to restrict granularity.
         - Use `when={"<field_or_path>": <value_or_list>}` for mode-dependent/conditional parameters (bare keys resolve from the current group; dotted paths like `"core.shape"` resolve from root params; also supported on `group(...)`).
         - Use `Optional[T] = param(None, ...)` (or PEP 604 `T | None`) for auto-computed parameters (rendered as `Auto` in SliderCAD).
         - Call `register_libraries(__file__)` from `slidercad` before intra-library or cross-library imports so standalone execution (`python <model>/<model>.py`) works cleanly.
       - Avoid string-prefix `*_enabled` grouping heuristics and redundant alias properties.
     - **Presets Standard (`presets.json` & `@default_preset`)**:
       - Do **not** embed preset dictionaries inside Python model scripts (only canonical dataclass defaults belong in Python).
       - When a model's canonical dataclass defaults represent a specific real-world target (rather than generic dimensions), decorate the root `<Model>Params` dataclass with `@default_preset("<Label>", desc="...")` from `slidercad` so both readers of the Python script and SliderCAD display a friendly name instead of `"Default"`.
       - Store additional model presets in `<model_dir>/presets.json` as plain JSON with **no version envelope** (matching SliderCAD `docs/MODEL_CONTRACT.md`): `{ "default": { "verification": { "status": "unverified" | "unusable" | "usable" | "verified", "note": "..." } }, "presets": { "<key>": { "label": "...", "description": "...", "verification": { "status": "...", "note": "..." }, "component_presets": { "<group>": "<key>" }, "params": { ... } } } }`. Omit `default` and `verification` when `unverified` with no note; store only sparse diffs from defaults.
       - **Keep Initial Presets Minimal**: When creating a new model, start with only a few (typically 2–4) presets that demonstrate core capabilities (e.g. compact variant, primary alternate mode, test-fit). Do **not** generate a large catalog of speculative presets upfront before the user has tested and refined the design; ask the user which additional presets would actually be useful.
   - **Optimal Print Orientation & Build-Plate Alignment (`Z = 0`)**:
     - Orient every printable model and standalone component in its **optimal FDM 3D-printing orientation** by default (maximizing bed adhesion, continuous layer-line strength along load paths, and support-free printability—for example, laying hooks and L-gussets flat on their side, standing extrusion profiles upright, or flipping flat plates when alignment tabs would otherwise protrude downward).
     - Align the model's build-plate contact face **flush with the XY reference grid at `Z = 0`** (`part.bounding_box().min.Z == 0`, geometry extending into `+Z`). Never center a printable part vertically across `Z = 0` so the reference grid slices through the middle of the model.
     - Keep `create_<model>(params)` strictly to printable geometry, and return any mating context geometry (extrusions, panels, walls) from an optional `preview_<model>(params)` sibling transformed into the **exact same print-oriented coordinate frame** (sharing placement math via a `_layout(params)` / `_print_transform(params)` helper).
   - **Decoupled Generator Function & Side-Effect-Free Imports**:
     - Implement CAD logic as a standalone generator function `create_<model>(params: <Model>Params) -> Part | Compound | Solid`.
     - It must accept the dataclass instance and return the generated geometry without side effects (no exports, file writes, or viewer calls inside the generator). This ensures it can be imported and plugged directly into SliderCAD or any external generator worker.
     - **Never import `ocp_viewer` / `ocp_vscode` or call `set_defaults()` at module top-level** (nor construct geometry at import time). Keep standalone execution strictly inside `if __name__ == "__main__":`.
   - **Standardized Export Variables**:
     Every model script must standardize on these exact top-level variable names to control standalone exports, and they **must always be set to `False` by default**:
     ```python
     EXPORT_STL: bool = False      # Save .stl to repo-root exports/ (default: False)
     EXPORT_STEP: bool = False     # Save .step to repo-root exports/ (default: False)
     ```
   - **Exports Location Standard (Gitignored Root `exports/`)**:
     Standalone script exports write to the gitignored repository-root `exports/` directory via `slidercad.run_model(...)`. Never commit generated `.stl`, `.step`, `.stp`, or `.3mf` artifacts to source control—save reusable parameter configurations in `<model_dir>/presets.json` instead.
   - **Standardized Export Filename Convention & Hook**:
     Export filenames must follow the pattern:
     `<model_name>_<primary_dimensions>_<variant_or_style>.<ext>`
     in lowercase `snake_case` (e.g. `rack_bracket_2u_hex.stl`, `shaft_end_cap_12.7mm_round.stl`, `magnetic_label_100x16mm_fasteners_embossed_base.stl`, `container_lid_150mm_round_tpu.stl`, `spacer_100x100x3mm_corner.stl`).
     Models may define `def export_filename(params: <Model>Params) -> str:` returning this lowercase `snake_case` stem (without extension), reused by both `__main__` exports and SliderCAD Save-As dialogs.
     This ensures immediate identification across slicers, file managers, and future web generator download endpoints.
   - **Strict Standalone Architecture (No Compatibility Shims or Legacy Wrappers)**:
     - Every model script lives in its canonical `<model_name>/<model_name>.py` file (under `models/` or a domain folder such as `tslot/`).
     - **Never create backwards-compatibility shims, wrapper scripts, redirect files, or deprecated alias modules** (e.g. do not create `old_name.py` alongside `new_name.py`). When refactoring, renaming, or migrating, rename cleanly and delete obsolete files.
     - **Never retain legacy parameter aliases, duplicate getters, or forwarding shims in `@dataclass` definitions** (e.g. do not keep deprecated `x`, `y`, `z` fields or `__post_init__` alias mappings). Remove dead fields directly.
     - Scripts must remain concise and zero-dependency beyond `build123d`, `slidercad`, and optional `ocp_viewer`/`ocp_vscode`.
   - **Clean `__main__` Block Without Parameter Overrides**:
     In the `if __name__ == "__main__":` block:
     - Instantiate `params = <Model>Params()` with **no hardcoded arguments** so that editing the dataclass defaults at the top of the file immediately takes effect.
     - Call the generator function: `part = create_<model>(params)`.
     - Delegate export (to repo-root `exports/`) and `ocp_viewer` / `ocp_vscode` preview to `run_model(...)` from `slidercad` (passing `preview=preview_<model>(params)` when defined):
       ```python
       if __name__ == "__main__":
           params = <Model>Params()
           part = create_<model>(params)
           run_model(
               part,
               export_filename(params),
               preview=preview_<model>(params),
               stl=EXPORT_STL,
               step=EXPORT_STEP,
           )
       ```
4. **Model Validation**: Validate models by running python scripts with `ocp_viewer` / `ocp_vscode` `show()` or checking export operations.
5. **Clean Workspace Rule**: Do NOT create temporary test or validation scripts in the root project directory. Store reusable test/utility scripts inside `.agents/scripts/` or delete temporary scratch scripts immediately after validation completes.
6. **Git & Commit Protocol**:
   - **Commit Format (Conventional Commits v1.0.0)**: Use `<type>(<scope>): <imperative lowercase subject>` (≤ 72 chars, no trailing period). Standard types: `feat`, `fix`, `refactor`, `perf`, `docs`, `chore`. Canonical scopes: `<model_name>`, `utils`, `components`, `docs`, `chore`.
   - **Per-Model Commit Isolation**: Always keep commits for each model separate (scoping model changes to their respective `models/<model_name>/` directory and related index entry, and keeping repo-level config/rule changes in separate commits) so the git history for any specific model directory remains clean and easy to inspect.
   - **No AI attribution**: add no AI attribution to commits or pull requests: no `Assisted-by:` or `Co-authored-by:` trailer naming an AI tool, and no generated-by footer in PR descriptions.
   - **Commit & Push Policy**: Local commits do not require prior approval once validation passes. Never push changes to a remote without presenting a summary and receiving explicit user approval (invoking `/ship` counts as approval).

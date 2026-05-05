# Development Notes

This file records the most useful follow-up tasks for future sessions.

## Current State

- Stable default workflow is `crop` mode.
- Batch CLI is supported with `--input-dir`, `--output-dir`, and `--suffix`.
- A simple Tkinter GUI exists.
- Recommended Windows distribution path is a bundled `runtime/` folder plus `run_scan2book_gui.bat`.

## Next Steps

### 1. Stronger skew detection based on text-line angle

Goal:

- Improve tilt detection for mildly skewed pages without reintroducing the unstable `strict-deskew` experiment.

Recommended direction:

- Use text-line angle estimation as a secondary signal.
- Validate against the current conservative deskew path instead of replacing it all at once.
- Focus on pages with obvious left/right tilt but relatively clean text rows.

Constraints:

- Avoid aggressive page-wide rotation heuristics that worsen clean pages.
- Any new approach should be verified on both good scans and rough scans.

### 2. Keep short-content pages at more consistent page sizes

Goal:

- Prevent pages with very short content from becoming visually too small compared with surrounding pages.

Recommended direction:

- Add a page-size normalization rule that decides a stable target size before final cropping/output.
- The target-size decision should happen at the document level first.
- Then apply a policy for short-content pages so they do not collapse too much.

Open questions:

- Should the target page size be based on percentile, median, or grouped page classes?
- Should title pages and obviously sparse pages be treated differently?

### 3. Better GUI defaults for output naming after conversion

Goal:

- Make the GUI prefill a more useful default output file or folder naming pattern.

Recommended direction:

- In single-file mode, auto-suggest an output filename like `original_2book.pdf`.
- In folder mode, keep `_2book` as the default suffix but make it obvious and editable.
- Consider auto-filling the output folder based on the selected input folder.

## Suggested Order

1. GUI default output naming
2. Short-content page size normalization
3. Stronger text-line-based skew detection

## Verification Expectations

Any future change in these areas should be checked against:

- clean scans already used in this project
- rougher scans such as:
  - `당신은 생각보다 많은 것을 말하고 있다_1o1_재닌 드라이버 외 지음, 황혜숙 옮김.pdf`
  - `최면 연애술_1o1_하야시 사다토시 지음 최선임 옮김.pdf`
  - `이기는 심리의 기술 트릭_1o1_안세영 지음.pdf`

## Cleanup Notes

Generated folders that are safe to remove locally when not needed:

- `runtime/`
- `out/`
- `build/`
- `dist/`
- `.pytest_cache/`
- `__pycache__/`

These are already ignored by git.

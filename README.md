# scan2book

Crop and normalize scanned PDF pages so they are easier to read on tablets and e-book readers.

`scan2book` is a local Python CLI for scanned-image PDFs. It was built for book scans where page margins, page position, and slight skew make reading uncomfortable when you turn pages.

The default behavior is **crop-first**:

- detect the main text/content area
- add a little safe breathing room around it
- crop the page directly to that area

This avoids the common failure mode where content is first cropped and then shrunk again into a shared white canvas.

## Features

- page-by-page crop for scanned PDFs
- safe padding around detected content
- optional deskew
- optional shared-size normalization mode when you want more uniform page sizes
- works fully offline on local files

## Project status

- intended for **scanned-image PDFs**, not born-digital text PDFs
- does **not** add OCR in this version
- keeps blank pages unless `--skip-blank-pages` is used

## Installation

### Requirements

- Python 3.12+

### Install dependencies and the CLI

```bash
python3 -m pip install -e .
```

If you prefer not to install the console script, you can also run it directly with:

```bash
PYTHONPATH=src python3 -m scan2book.cli input.pdf output.pdf
```

## Quick start

```bash
scan2book input.pdf output.pdf
```

That default command uses the current stable mode:

- `--page-size crop`
- no added white canvas margins
- outward crop padding around detected content

## Common usage patterns

### 1. Default crop-first cleanup

```bash
scan2book input.pdf output.pdf
```

### 2. Give the cropped page a little more breathing room

```bash
scan2book input.pdf output.pdf --dpi 300 --page-size crop
scan2book input.pdf output.pdf --crop-pad-left 32 --crop-pad-top 32 --crop-pad-right 32 --crop-pad-bottom 32
```

### 3. Use a tighter or looser crop

```bash
scan2book input.pdf output.pdf --crop-pad-left 16 --crop-pad-top 16 --crop-pad-right 16 --crop-pad-bottom 16
scan2book input.pdf output.pdf --crop-pad-left 32 --crop-pad-top 32 --crop-pad-right 32 --crop-pad-bottom 32
```

### 4. Use normalized page sizes instead of crop-first

```bash
scan2book input.pdf output.pdf --page-size tight --margin 12 --content-width-percentile 90 --content-height-percentile 92
```

`tight` mode can make page sizes more uniform, but it may introduce more whitespace or more resizing than `crop` mode.

## Important options

### Content crop and padding

- `--page-size crop|tight|keep|median|max`
- `--crop-pad-left`
- `--crop-pad-top`
- `--crop-pad-right`
- `--crop-pad-bottom`
- `--trim-left`
- `--trim-top`
- `--trim-right`
- `--trim-bottom`

In normal use, you will usually want to adjust `crop-pad-*` before touching `trim-*`.

### Deskew

- `--max-skew`

Deskew is intentionally conservative in the current stable version.

### Content detection

- `--top-exclude-pct`
- `--bottom-exclude-pct`
- `--min-component-area`
- `--min-component-width`
- `--min-component-height`
- `--left-edge-percentile`
- `--right-edge-percentile`
- `--top-edge-percentile`
- `--bottom-edge-percentile`

These are advanced tuning knobs for difficult scans.

## How the main page-size modes differ

### `crop` (default)

- crops each page independently
- preserves the crop-first reading experience
- best default for e-book readers and tablet reading

### `tight`

- uses a shared target page size based on content percentiles
- can make page sizes feel more uniform
- may leave more whitespace on some pages

### `keep`

- keeps original page size unless content + margins require more room

## Example workflow for local testing

```bash
scan2book scan/book.pdf out/book.cleaned.pdf
```

The repository intentionally ignores `scan/` and `out/` because those folders may contain copyrighted source material or generated derivatives.

## Limitations

- It works on rasterized page images, so very poor scans may still need manual tuning.
- Some page designs such as heavy illustrations, dark borders, or unusual title pages may produce weaker auto-detection.
- Mild skew correction is supported, but the current stable version prefers avoiding harmful over-correction.

## Development

Run tests:

```bash
PYTHONPATH=src pytest -q
```

Run the CLI help:

```bash
PYTHONPATH=src python3 -m scan2book.cli --help
```

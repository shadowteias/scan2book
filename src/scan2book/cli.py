from __future__ import annotations

import argparse
from pathlib import Path


DEFAULT_MARGIN_BIAS_X = 0
DEFAULT_MARGIN_BIAS_Y = 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="scan2book",
        description="Deskew scanned PDF pages and normalize their layout.",
    )
    parser.add_argument("input_pdf", help="Source scanned PDF")
    parser.add_argument("output_pdf", help="Path for cleaned PDF")
    parser.add_argument("--dpi", type=int, default=300, help="Rasterization DPI (default: 300)")
    parser.add_argument("--margin", type=int, default=0, help="Default output margin in pixels at render DPI")
    parser.add_argument("--margin-left", type=int, help="Override left margin in pixels")
    parser.add_argument("--margin-top", type=int, help="Override top margin in pixels")
    parser.add_argument("--margin-right", type=int, help="Override right margin in pixels")
    parser.add_argument("--margin-bottom", type=int, help="Override bottom margin in pixels")
    parser.add_argument("--crop-pad-left", type=int, default=24, help="Extra outward crop padding on the left edge in pixels")
    parser.add_argument("--crop-pad-top", type=int, default=24, help="Extra outward crop padding on the top edge in pixels")
    parser.add_argument("--crop-pad-right", type=int, default=24, help="Extra outward crop padding on the right edge in pixels")
    parser.add_argument("--crop-pad-bottom", type=int, default=24, help="Extra outward crop padding on the bottom edge in pixels")
    parser.add_argument("--trim-left", type=int, default=0, help="Extra inward crop on the left edge in pixels")
    parser.add_argument("--trim-top", type=int, default=0, help="Extra inward crop on the top edge in pixels")
    parser.add_argument("--trim-right", type=int, default=0, help="Extra inward crop on the right edge in pixels")
    parser.add_argument("--trim-bottom", type=int, default=0, help="Extra inward crop on the bottom edge in pixels")
    parser.add_argument(
        "--page-size",
        choices=("crop", "tight", "keep", "median", "max"),
        default="crop",
        help="Output page sizing policy (default: crop)",
    )
    parser.add_argument("--max-skew", type=float, default=10.0, help="Maximum absolute skew to correct")
    parser.add_argument("--top-exclude-pct", type=float, default=0.03, help="Ignore small components near the top band")
    parser.add_argument("--bottom-exclude-pct", type=float, default=0.10, help="Ignore small components near the bottom band")
    parser.add_argument("--min-component-area", type=int, default=64, help="Minimum component area to keep")
    parser.add_argument("--min-component-width", type=int, default=8, help="Minimum component width to keep")
    parser.add_argument("--min-component-height", type=int, default=8, help="Minimum component height to keep")
    parser.add_argument("--left-edge-percentile", type=float, default=0.0, help="Percentile for the body left edge")
    parser.add_argument("--right-edge-percentile", type=float, default=100.0, help="Percentile for the body right edge")
    parser.add_argument("--top-edge-percentile", type=float, default=0.0, help="Percentile for the body top edge")
    parser.add_argument("--bottom-edge-percentile", type=float, default=100.0, help="Percentile for the body bottom edge")
    parser.add_argument("--content-width-percentile", type=float, default=85.0, help="Shared target content width percentile for tight mode")
    parser.add_argument("--content-height-percentile", type=float, default=90.0, help="Shared target content height percentile for tight mode")
    parser.add_argument("--skip-blank-pages", action="store_true", help="Omit pages with no detectable content")
    parser.add_argument("--verbose", action="store_true", help="Print per-page processing details")
    return parser


def validate_args(parser: argparse.ArgumentParser, args: argparse.Namespace) -> None:
    input_path = Path(args.input_pdf)
    if not input_path.is_file():
        parser.error(f"Input PDF does not exist: {input_path}")
    if args.dpi <= 0:
        parser.error("--dpi must be greater than 0")
    if args.margin < 0:
        parser.error("--margin must be 0 or greater")
    for name in ("margin_left", "margin_top", "margin_right", "margin_bottom"):
        value = getattr(args, name)
        if value is not None and value < 0:
            parser.error(f"--{name.replace('_', '-')} must be 0 or greater")
    if args.max_skew < 0:
        parser.error("--max-skew must be 0 or greater")
    for name in ("crop_pad_left", "crop_pad_top", "crop_pad_right", "crop_pad_bottom", "trim_left", "trim_top", "trim_right", "trim_bottom"):
        value = getattr(args, name)
        if value < 0:
            parser.error(f"--{name.replace('_', '-')} must be 0 or greater")
    if not 0.0 <= args.top_exclude_pct < 0.5:
        parser.error("--top-exclude-pct must be in [0.0, 0.5)")
    if not 0.0 <= args.bottom_exclude_pct < 0.5:
        parser.error("--bottom-exclude-pct must be in [0.0, 0.5)")
    if args.min_component_area < 0:
        parser.error("--min-component-area must be 0 or greater")
    if args.min_component_width < 1:
        parser.error("--min-component-width must be at least 1")
    if args.min_component_height < 1:
        parser.error("--min-component-height must be at least 1")
    for name in ("left_edge_percentile", "right_edge_percentile", "top_edge_percentile", "bottom_edge_percentile"):
        value = getattr(args, name)
        if not 0.0 <= value <= 100.0:
            parser.error(f"--{name.replace('_', '-')} must be in [0.0, 100.0]")
    for name in ("content_width_percentile", "content_height_percentile"):
        value = getattr(args, name)
        if not 0.0 <= value <= 100.0:
            parser.error(f"--{name.replace('_', '-')} must be in [0.0, 100.0]")
    if args.left_edge_percentile > args.right_edge_percentile:
        parser.error("--left-edge-percentile must be less than or equal to --right-edge-percentile")
    if args.top_edge_percentile > args.bottom_edge_percentile:
        parser.error("--top-edge-percentile must be less than or equal to --bottom-edge-percentile")


def _resolve_margin(base_margin: int, override: int | None, delta: int) -> int:
    if override is not None:
        return override
    return max(0, base_margin + delta)


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    from .pipeline import PipelineOptions, clean_pdf

    validate_args(parser, args)

    options = PipelineOptions(
        dpi=args.dpi,
        crop_pad_left=args.crop_pad_left,
        crop_pad_top=args.crop_pad_top,
        crop_pad_right=args.crop_pad_right,
        crop_pad_bottom=args.crop_pad_bottom,
        margin_left=_resolve_margin(args.margin, args.margin_left, DEFAULT_MARGIN_BIAS_X),
        margin_top=_resolve_margin(args.margin, args.margin_top, DEFAULT_MARGIN_BIAS_Y),
        margin_right=_resolve_margin(args.margin, args.margin_right, -DEFAULT_MARGIN_BIAS_X),
        margin_bottom=_resolve_margin(args.margin, args.margin_bottom, -DEFAULT_MARGIN_BIAS_Y),
        page_size_mode=args.page_size,
        max_skew=args.max_skew,
        skip_blank_pages=args.skip_blank_pages,
        top_exclude_pct=args.top_exclude_pct,
        bottom_exclude_pct=args.bottom_exclude_pct,
        min_component_area=args.min_component_area,
        min_component_width=args.min_component_width,
        min_component_height=args.min_component_height,
        left_edge_percentile=args.left_edge_percentile,
        right_edge_percentile=args.right_edge_percentile,
        top_edge_percentile=args.top_edge_percentile,
        bottom_edge_percentile=args.bottom_edge_percentile,
        trim_left=args.trim_left,
        trim_top=args.trim_top,
        trim_right=args.trim_right,
        trim_bottom=args.trim_bottom,
        content_width_percentile=args.content_width_percentile,
        content_height_percentile=args.content_height_percentile,
        verbose=args.verbose,
    )
    clean_pdf(args.input_pdf, args.output_pdf, options)


if __name__ == "__main__":
    main()

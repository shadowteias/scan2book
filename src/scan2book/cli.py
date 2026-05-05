from __future__ import annotations

import argparse
from pathlib import Path

from .app import AppSettings, run_jobs, validate_settings


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="scan2book",
        description="Deskew scanned PDF pages and normalize their layout.",
    )
    parser.add_argument("input_pdf", nargs="?", help="Source scanned PDF")
    parser.add_argument("output_pdf", nargs="?", help="Path for cleaned PDF")
    parser.add_argument("--input-dir", type=Path, help="Directory containing source PDF files")
    parser.add_argument("--output-dir", type=Path, help="Directory for batch output PDF files")
    parser.add_argument("--suffix", default="_2book", help="Suffix to append to batch output filenames (default: _2book)")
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
    try:
        validate_settings(_build_settings(args))
    except ValueError as error:
        parser.error(str(error))


def _build_settings(args: argparse.Namespace) -> AppSettings:
    return AppSettings(
        input_pdf=None if args.input_pdf is None else Path(args.input_pdf),
        output_pdf=None if args.output_pdf is None else Path(args.output_pdf),
        input_dir=args.input_dir,
        output_dir=args.output_dir,
        suffix=args.suffix,
        dpi=args.dpi,
        margin=args.margin,
        margin_left=args.margin_left,
        margin_top=args.margin_top,
        margin_right=args.margin_right,
        margin_bottom=args.margin_bottom,
        crop_pad_left=args.crop_pad_left,
        crop_pad_top=args.crop_pad_top,
        crop_pad_right=args.crop_pad_right,
        crop_pad_bottom=args.crop_pad_bottom,
        trim_left=args.trim_left,
        trim_top=args.trim_top,
        trim_right=args.trim_right,
        trim_bottom=args.trim_bottom,
        page_size=args.page_size,
        max_skew=args.max_skew,
        top_exclude_pct=args.top_exclude_pct,
        bottom_exclude_pct=args.bottom_exclude_pct,
        min_component_area=args.min_component_area,
        min_component_width=args.min_component_width,
        min_component_height=args.min_component_height,
        left_edge_percentile=args.left_edge_percentile,
        right_edge_percentile=args.right_edge_percentile,
        top_edge_percentile=args.top_edge_percentile,
        bottom_edge_percentile=args.bottom_edge_percentile,
        content_width_percentile=args.content_width_percentile,
        content_height_percentile=args.content_height_percentile,
        skip_blank_pages=args.skip_blank_pages,
        verbose=args.verbose,
    )


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    validate_args(parser, args)
    run_jobs(_build_settings(args))


if __name__ == "__main__":
    main()

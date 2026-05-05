from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from .image_ops import (
    DetectionOptions,
    build_foreground_mask,
    build_skew_mask,
    crop_to_bounds,
    detect_content_bounds,
    place_on_canvas,
    resize_to_fit,
    rotate_image,
    estimate_skew_angle,
)
from .layout import PageMetrics, build_layout_plan, canvas_size_for_page
from .pdf_io import render_pages, save_pdf


@dataclass(frozen=True)
class PipelineOptions:
    dpi: int
    crop_pad_left: int
    crop_pad_top: int
    crop_pad_right: int
    crop_pad_bottom: int
    margin_left: int
    margin_top: int
    margin_right: int
    margin_bottom: int
    page_size_mode: str
    max_skew: float
    skip_blank_pages: bool
    top_exclude_pct: float
    bottom_exclude_pct: float
    min_component_area: int
    min_component_width: int
    min_component_height: int
    left_edge_percentile: float
    right_edge_percentile: float
    top_edge_percentile: float
    bottom_edge_percentile: float
    trim_left: int
    trim_top: int
    trim_right: int
    trim_bottom: int
    content_width_percentile: float
    content_height_percentile: float
    verbose: bool


@dataclass(frozen=True)
class PipelineProgress:
    stage: str
    current_page: int
    total_pages: int
    message: str


def _log(enabled: bool, message: str) -> None:
    if enabled:
        print(message)


def clean_pdf(
    input_path: str,
    output_path: str,
    options: PipelineOptions,
    progress_callback: Callable[[PipelineProgress], None] | None = None,
) -> None:
    pages, metadata = render_pages(input_path, dpi=options.dpi)
    if not pages:
        raise ValueError("Input PDF contains no pages")

    if progress_callback is not None:
        progress_callback(PipelineProgress(stage="loaded", current_page=0, total_pages=len(pages), message=f"Loaded {len(pages)} page(s)"))

    metrics: list[PageMetrics] = []
    rotated_pages: list[np.ndarray] = []
    content_bounds_list = []
    detection_options = DetectionOptions(
        top_exclude_pct=options.top_exclude_pct,
        bottom_exclude_pct=options.bottom_exclude_pct,
        min_component_area=options.min_component_area,
        min_component_width=options.min_component_width,
        min_component_height=options.min_component_height,
        left_edge_percentile=options.left_edge_percentile,
        right_edge_percentile=options.right_edge_percentile,
        top_edge_percentile=options.top_edge_percentile,
        bottom_edge_percentile=options.bottom_edge_percentile,
    )

    for index, page in enumerate(pages, start=1):
        mask = build_foreground_mask(page.image)
        skew_mask = build_skew_mask(mask)
        angle = estimate_skew_angle(skew_mask, max_skew_degrees=options.max_skew)
        rotated_image = rotate_image(page.image, -angle)
        rotated_mask = build_foreground_mask(rotated_image)
        bounds = detect_content_bounds(rotated_mask, detection_options)
        if bounds is not None:
            bounds = bounds.expand_within(
                left=options.crop_pad_left,
                top=options.crop_pad_top,
                right=options.crop_pad_right,
                bottom=options.crop_pad_bottom,
                max_width=rotated_image.shape[1],
                max_height=rotated_image.shape[0],
            ).inset(
                left=options.trim_left,
                top=options.trim_top,
                right=options.trim_right,
                bottom=options.trim_bottom,
            )

        if bounds is None and options.skip_blank_pages:
            _log(options.verbose, f"Skipping blank page {page.index + 1}")
            continue

        _log(options.verbose, f"Page {page.index + 1}: skew={angle:.2f}°, bounds={bounds}")
        if progress_callback is not None:
            progress_callback(
                PipelineProgress(
                    stage="page",
                    current_page=index,
                    total_pages=len(pages),
                    message=f"Processed page {index}/{len(pages)}",
                )
            )
        rotated_pages.append(rotated_image)
        content_bounds_list.append(bounds)
        metrics.append(
            PageMetrics(
                original_width=page.width,
                original_height=page.height,
                rotated_width=rotated_image.shape[1],
                rotated_height=rotated_image.shape[0],
                content_bounds=bounds,
            )
        )

    if not metrics:
        raise ValueError("No non-blank pages available to write")

    if options.page_size_mode == "crop":
        final_pages: list[np.ndarray] = []
        for image, bounds in zip(rotated_pages, content_bounds_list, strict=True):
            if bounds is None:
                final_pages.append(image.copy())
            else:
                final_pages.append(crop_to_bounds(image, bounds))
        if progress_callback is not None:
            progress_callback(PipelineProgress(stage="saving", current_page=len(pages), total_pages=len(pages), message="Saving output PDF"))
        save_pdf(output_path, final_pages, dpi=options.dpi, metadata=metadata)
        return

    layout = build_layout_plan(
        metrics,
        margin_left=options.margin_left,
        margin_top=options.margin_top,
        margin_right=options.margin_right,
        margin_bottom=options.margin_bottom,
        page_size_mode=options.page_size_mode,
        content_width_percentile=options.content_width_percentile,
        content_height_percentile=options.content_height_percentile,
    )
    final_pages: list[np.ndarray] = []

    for image, bounds, metric in zip(rotated_pages, content_bounds_list, metrics, strict=True):
        canvas_width, canvas_height = canvas_size_for_page(layout, metric, options.page_size_mode)
        available_width = max(1, canvas_width - layout.margin_left - layout.margin_right)
        available_height = max(1, canvas_height - layout.margin_top - layout.margin_bottom)
        if bounds is None:
            fitted_full_page = resize_to_fit(
                image,
                available_width,
                available_height,
            )
            final_pages.append(
                place_on_canvas(
                    fitted_full_page,
                    canvas_width=canvas_width,
                    canvas_height=canvas_height,
                    offset_x=layout.margin_left,
                    offset_y=layout.margin_top,
                )
            )
            continue

        cropped = crop_to_bounds(image, bounds)
        fitted = resize_to_fit(cropped, available_width, available_height)
        final_pages.append(
            place_on_canvas(
                fitted,
                canvas_width=canvas_width,
                canvas_height=canvas_height,
                offset_x=layout.margin_left,
                offset_y=layout.margin_top,
            )
        )

    if progress_callback is not None:
        progress_callback(PipelineProgress(stage="saving", current_page=len(pages), total_pages=len(pages), message="Saving output PDF"))
    save_pdf(output_path, final_pages, dpi=options.dpi, metadata=metadata)

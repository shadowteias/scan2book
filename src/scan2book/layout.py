from __future__ import annotations

from dataclasses import dataclass
from statistics import median

import numpy as np

from .image_ops import ContentBounds


@dataclass(frozen=True)
class PageMetrics:
    original_width: int
    original_height: int
    rotated_width: int
    rotated_height: int
    content_bounds: ContentBounds | None


@dataclass(frozen=True)
class LayoutPlan:
    shared_canvas_width: int
    shared_canvas_height: int
    margin_left: int
    margin_top: int
    margin_right: int
    margin_bottom: int
    max_content_width: int
    max_content_height: int


def _median_int(values: list[int], default: int) -> int:
    if not values:
        return default
    return int(round(median(values)))


def _percentile_int(values: list[int], percentile: float, default: int) -> int:
    if not values:
        return default
    return int(round(float(np.percentile(np.array(values, dtype=np.float32), percentile))))


def build_layout_plan(
    metrics: list[PageMetrics],
    margin_left: int,
    margin_top: int,
    margin_right: int,
    margin_bottom: int,
    page_size_mode: str,
    content_width_percentile: float,
    content_height_percentile: float,
) -> LayoutPlan:
    content_widths = [item.content_bounds.width for item in metrics if item.content_bounds is not None]
    content_heights = [item.content_bounds.height for item in metrics if item.content_bounds is not None]
    default_width = _median_int([item.original_width for item in metrics], 1)
    default_height = _median_int([item.original_height for item in metrics], 1)
    max_content_width = max(content_widths, default=default_width)
    max_content_height = max(content_heights, default=default_height)

    if page_size_mode == "tight":
        target_content_width = _percentile_int(content_widths, content_width_percentile, max_content_width)
        target_content_height = _percentile_int(content_heights, content_height_percentile, max_content_height)
    else:
        target_content_width = max_content_width
        target_content_height = max_content_height

    tight_width = target_content_width + margin_left + margin_right
    tight_height = target_content_height + margin_top + margin_bottom

    if page_size_mode == "tight":
        base_width = tight_width
        base_height = tight_height
    elif page_size_mode == "median":
        base_width = _median_int([item.original_width for item in metrics], max_content_width + margin_left + margin_right)
        base_height = _median_int([item.original_height for item in metrics], max_content_height + margin_top + margin_bottom)
    elif page_size_mode == "max":
        base_width = max(item.original_width for item in metrics)
        base_height = max(item.original_height for item in metrics)
    else:
        base_width = max(max_content_width + margin_left + margin_right, _median_int([item.original_width for item in metrics], 1))
        base_height = max(max_content_height + margin_top + margin_bottom, _median_int([item.original_height for item in metrics], 1))

    canvas_width = max(base_width, tight_width)
    canvas_height = max(base_height, tight_height)
    return LayoutPlan(
        shared_canvas_width=canvas_width,
        shared_canvas_height=canvas_height,
        margin_left=margin_left,
        margin_top=margin_top,
        margin_right=margin_right,
        margin_bottom=margin_bottom,
        max_content_width=target_content_width,
        max_content_height=target_content_height,
    )


def canvas_size_for_page(layout: LayoutPlan, metric: PageMetrics, page_size_mode: str) -> tuple[int, int]:
    min_width = layout.max_content_width + layout.margin_left + layout.margin_right
    min_height = layout.max_content_height + layout.margin_top + layout.margin_bottom

    if page_size_mode == "keep":
        return (
            max(metric.original_width, min_width),
            max(metric.original_height, min_height),
        )

    return layout.shared_canvas_width, layout.shared_canvas_height

from scan2book.image_ops import ContentBounds
from scan2book.layout import PageMetrics, build_layout_plan, canvas_size_for_page


def test_build_layout_plan_uses_content_max_with_margin() -> None:
    metrics = [
        PageMetrics(1000, 1400, 1000, 1400, ContentBounds(10, 20, 600, 900)),
        PageMetrics(1020, 1410, 1020, 1410, ContentBounds(15, 30, 620, 880)),
    ]

    plan = build_layout_plan(metrics, margin_left=24, margin_top=24, margin_right=24, margin_bottom=24, page_size_mode="keep", content_width_percentile=85.0, content_height_percentile=90.0)

    assert plan.max_content_width == 620
    assert plan.max_content_height == 900
    assert plan.shared_canvas_width >= 620 + 48
    assert plan.shared_canvas_height >= 900 + 48


def test_build_layout_plan_tight_mode_uses_content_box_plus_margins() -> None:
    metrics = [
        PageMetrics(1000, 1400, 1000, 1400, ContentBounds(10, 20, 600, 900)),
        PageMetrics(1020, 1410, 1020, 1410, ContentBounds(15, 30, 620, 880)),
    ]

    plan = build_layout_plan(metrics, margin_left=24, margin_top=24, margin_right=24, margin_bottom=24, page_size_mode="tight", content_width_percentile=100.0, content_height_percentile=100.0)

    assert plan.shared_canvas_width == 620 + 48
    assert plan.shared_canvas_height == 900 + 48


def test_canvas_size_for_keep_mode_preserves_original_page_size_floor() -> None:
    metric = PageMetrics(1000, 1400, 1000, 1400, ContentBounds(10, 20, 600, 900))
    plan = build_layout_plan([metric], margin_left=24, margin_top=24, margin_right=24, margin_bottom=24, page_size_mode="keep", content_width_percentile=85.0, content_height_percentile=90.0)

    canvas_width, canvas_height = canvas_size_for_page(plan, metric, "keep")

    assert canvas_width == 1000
    assert canvas_height == 1400


def test_build_layout_plan_tight_mode_uses_percentile_not_global_max() -> None:
    metrics = [
        PageMetrics(1000, 1400, 1000, 1400, ContentBounds(10, 20, 600, 900)),
        PageMetrics(1020, 1410, 1020, 1410, ContentBounds(15, 30, 620, 880)),
        PageMetrics(1040, 1420, 1040, 1420, ContentBounds(15, 30, 1200, 1200)),
    ]

    plan = build_layout_plan(metrics, margin_left=24, margin_top=24, margin_right=24, margin_bottom=24, page_size_mode="tight", content_width_percentile=50.0, content_height_percentile=50.0)

    assert plan.max_content_width == 620
    assert plan.max_content_height == 900

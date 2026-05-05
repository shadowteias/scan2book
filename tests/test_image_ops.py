import numpy as np

from scan2book.image_ops import DetectionOptions, build_foreground_mask, build_skew_mask, detect_content_bounds, estimate_skew_angle, rotate_image


DETECTION_OPTIONS = DetectionOptions(
    top_exclude_pct=0.03,
    bottom_exclude_pct=0.10,
    min_component_area=64,
    min_component_width=8,
    min_component_height=8,
    left_edge_percentile=0.0,
    right_edge_percentile=100.0,
    top_edge_percentile=0.0,
    bottom_edge_percentile=100.0,
)


def test_detect_content_bounds_finds_foreground_rectangle() -> None:
    image = np.full((300, 300), 255, dtype=np.uint8)
    image[80:220, 90:210] = 0
    mask = build_foreground_mask(image)
    bounds = detect_content_bounds(mask, DETECTION_OPTIONS)

    assert bounds is not None
    assert 110 <= bounds.width <= 130
    assert 130 <= bounds.height <= 150


def test_estimate_skew_angle_detects_simple_rotation() -> None:
    image = np.full((300, 300), 255, dtype=np.uint8)
    image[120:180, 60:240] = 0
    rotated = rotate_image(image, 7.0)
    mask = build_foreground_mask(rotated)
    angle = estimate_skew_angle(mask, max_skew_degrees=10.0)

    assert abs(angle) >= 5.0


def test_build_skew_mask_preserves_rotated_body_signal() -> None:
    image = np.full((300, 300), 255, dtype=np.uint8)
    image[120:180, 60:240] = 0
    rotated = rotate_image(image, 3.0)
    mask = build_foreground_mask(rotated)
    skew_mask = build_skew_mask(mask)
    angle = estimate_skew_angle(skew_mask, max_skew_degrees=10.0)

    assert abs(angle) >= 1.0


def test_detect_content_bounds_ignores_border_frame() -> None:
    image = np.full((300, 300), 255, dtype=np.uint8)
    image[0:8, :] = 0
    image[-8:, :] = 0
    image[:, 0:8] = 0
    image[:, -8:] = 0
    image[90:210, 100:200] = 0

    mask = build_foreground_mask(image)
    bounds = detect_content_bounds(mask, DETECTION_OPTIONS)

    assert bounds is not None
    assert bounds.x > 50
    assert bounds.y > 50
    assert bounds.width < 150
    assert bounds.height < 170


def test_detect_content_bounds_ignores_thin_noise() -> None:
    image = np.full((300, 300), 255, dtype=np.uint8)
    image[40:220, 120:200] = 0
    image[260:299, 0:3] = 0

    mask = build_foreground_mask(image)
    bounds = detect_content_bounds(mask, DETECTION_OPTIONS)

    assert bounds is not None
    assert bounds.x > 50
    assert bounds.width < 120


def test_detect_content_bounds_ignores_footer_page_number() -> None:
    image = np.full((400, 300), 255, dtype=np.uint8)
    image[90:310, 70:230] = 0
    image[360:385, 20:40] = 0

    mask = build_foreground_mask(image)
    bounds = detect_content_bounds(mask, DETECTION_OPTIONS)

    assert bounds is not None
    assert bounds.x > 40
    assert bounds.y < 120
    assert bounds.y + bounds.height < 340


def test_content_bounds_inset_reduces_box_size() -> None:
    from scan2book.image_ops import ContentBounds

    inset = ContentBounds(10, 20, 100, 200).inset(4, 5, 6, 7)

    assert inset.x == 14
    assert inset.y == 25
    assert inset.width == 90
    assert inset.height == 188


def test_content_bounds_expand_within_clamps_to_page() -> None:
    from scan2book.image_ops import ContentBounds

    expanded = ContentBounds(10, 20, 100, 200).expand_within(20, 30, 40, 50, max_width=120, max_height=260)

    assert expanded.x == 0
    assert expanded.y == 0
    assert expanded.width == 120
    assert expanded.height == 260

from __future__ import annotations

from dataclasses import dataclass

import cv2
import numpy as np


@dataclass(frozen=True)
class ContentBounds:
    x: int
    y: int
    width: int
    height: int

    @property
    def area(self) -> int:
        return self.width * self.height

    def inset(self, left: int, top: int, right: int, bottom: int) -> ContentBounds:
        new_x = self.x + max(0, left)
        new_y = self.y + max(0, top)
        new_width = max(1, self.width - max(0, left) - max(0, right))
        new_height = max(1, self.height - max(0, top) - max(0, bottom))
        return ContentBounds(x=new_x, y=new_y, width=new_width, height=new_height)

    def expand_within(
        self,
        left: int,
        top: int,
        right: int,
        bottom: int,
        max_width: int,
        max_height: int,
    ) -> ContentBounds:
        x0 = max(0, self.x - max(0, left))
        y0 = max(0, self.y - max(0, top))
        x1 = min(max_width, self.x + self.width + max(0, right))
        y1 = min(max_height, self.y + self.height + max(0, bottom))
        return ContentBounds(x=x0, y=y0, width=max(1, x1 - x0), height=max(1, y1 - y0))


@dataclass(frozen=True)
class DetectionOptions:
    top_exclude_pct: float
    bottom_exclude_pct: float
    min_component_area: int
    min_component_width: int
    min_component_height: int
    left_edge_percentile: float
    right_edge_percentile: float
    top_edge_percentile: float
    bottom_edge_percentile: float


def ensure_grayscale(image: np.ndarray) -> np.ndarray:
    if image.ndim == 2:
        return image
    if image.ndim == 3 and image.shape[2] == 1:
        return image[:, :, 0]
    if image.ndim == 3 and image.shape[2] == 3:
        return cv2.cvtColor(image, cv2.COLOR_RGB2GRAY)
    if image.ndim == 3 and image.shape[2] == 4:
        return cv2.cvtColor(image, cv2.COLOR_RGBA2GRAY)
    raise ValueError(f"Unsupported image shape: {image.shape}")


def build_foreground_mask(gray: np.ndarray) -> np.ndarray:
    blurred = cv2.GaussianBlur(gray, (5, 5), 0)
    _, otsu_mask = cv2.threshold(
        blurred,
        0,
        255,
        cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU,
    )

    adaptive_mask = cv2.adaptiveThreshold(
        blurred,
        255,
        cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
        cv2.THRESH_BINARY_INV,
        31,
        15,
    )

    mask = otsu_mask if np.count_nonzero(otsu_mask) >= np.count_nonzero(adaptive_mask) * 0.4 else adaptive_mask
    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (3, 3))
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)
    return mask


def build_body_mask(mask: np.ndarray) -> np.ndarray:
    height, width = mask.shape[:2]
    kernel_width = max(15, width // 35)
    kernel_height = max(3, height // 180)
    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (kernel_width, kernel_height))
    body_mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)
    body_mask = cv2.morphologyEx(body_mask, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_RECT, (3, 3)))
    return body_mask


def build_skew_mask(mask: np.ndarray) -> np.ndarray:
    filtered_mask = remove_border_artifacts(mask)
    body_mask = build_body_mask(filtered_mask)
    height, width = body_mask.shape[:2]
    kernel_width = max(25, width // 20)
    kernel_height = max(3, height // 220)
    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (kernel_width, kernel_height))
    return cv2.morphologyEx(body_mask, cv2.MORPH_CLOSE, kernel)


def remove_border_artifacts(mask: np.ndarray) -> np.ndarray:
    cleaned = mask.copy()
    num_labels, labels, stats, _centroids = cv2.connectedComponentsWithStats(cleaned, connectivity=8)
    height, width = cleaned.shape[:2]

    for index in range(1, num_labels):
        x, y, component_width, component_height, area = stats[index]
        touches_border = x == 0 or y == 0 or (x + component_width) >= width or (y + component_height) >= height
        spans_most_of_page = component_width >= width * 0.85 or component_height >= height * 0.85
        if touches_border and spans_most_of_page and area >= 256:
            cleaned[labels == index] = 0

    return cleaned


def estimate_skew_angle(mask: np.ndarray, max_skew_degrees: float) -> float:
    ys, xs = np.where(mask > 0)
    if xs.size < 50:
        return 0.0

    points = np.column_stack((xs, ys)).astype(np.float32)
    rect = cv2.minAreaRect(points)
    angle = float(rect[2])

    if rect[1][0] < rect[1][1]:
        angle += 90.0
    if angle > 90.0:
        angle -= 180.0
    if angle <= -90.0:
        angle += 180.0

    if abs(angle) > max_skew_degrees:
        return 0.0
    return angle


def rotate_image(image: np.ndarray, angle_degrees: float, fill_value: int = 255) -> np.ndarray:
    if abs(angle_degrees) < 0.01:
        return image.copy()

    height, width = image.shape[:2]
    center = (width / 2.0, height / 2.0)
    matrix = cv2.getRotationMatrix2D(center, angle_degrees, 1.0)

    cos = abs(matrix[0, 0])
    sin = abs(matrix[0, 1])
    new_width = int((height * sin) + (width * cos))
    new_height = int((height * cos) + (width * sin))

    matrix[0, 2] += (new_width / 2.0) - center[0]
    matrix[1, 2] += (new_height / 2.0) - center[1]

    return cv2.warpAffine(
        image,
        matrix,
        (new_width, new_height),
        flags=cv2.INTER_CUBIC,
        borderMode=cv2.BORDER_CONSTANT,
        borderValue=fill_value,
    )


def _component_bounds_from_stats(stats_row: np.ndarray) -> tuple[int, int, int, int, int]:
    x, y, width, height, area = stats_row
    return int(x), int(y), int(width), int(height), int(area)


def _collect_body_components(
    body_mask: np.ndarray,
    options: DetectionOptions,
    skip_exclusion_bands: bool,
) -> list[tuple[int, int, int, int, int]]:
    num_labels, _labels, stats, _centroids = cv2.connectedComponentsWithStats(body_mask, connectivity=8)
    components: list[tuple[int, int, int, int]] = []
    page_height, page_width = body_mask.shape[:2]
    top_limit = int(round(page_height * options.top_exclude_pct))
    bottom_limit = int(round(page_height * (1.0 - options.bottom_exclude_pct)))

    for index in range(1, num_labels):
        x, y, width, height, area = _component_bounds_from_stats(stats[index])
        if area < options.min_component_area:
            continue
        if width < options.min_component_width or height < options.min_component_height:
            continue
        center_y = y + (height / 2.0)
        in_top_band = center_y <= top_limit
        in_bottom_band = center_y >= bottom_limit
        if not skip_exclusion_bands and (in_top_band or in_bottom_band):
            continue
        components.append((x, y, width, height, area))

    if components:
        return components

    if skip_exclusion_bands:
        return []

    return _collect_body_components(body_mask, options, skip_exclusion_bands=True)


def _percentile_bounds(
    components: list[tuple[int, int, int, int, int]],
    page_width: int,
    page_height: int,
    options: DetectionOptions,
) -> ContentBounds:
    left_edges = np.array([component[0] for component in components], dtype=np.float32)
    top_edges = np.array([component[1] for component in components], dtype=np.float32)
    right_edges = np.array([component[0] + component[2] for component in components], dtype=np.float32)
    bottom_edges = np.array([component[1] + component[3] for component in components], dtype=np.float32)

    x0 = int(np.floor(np.percentile(left_edges, options.left_edge_percentile)))
    y0 = int(np.floor(np.percentile(top_edges, options.top_edge_percentile)))
    x1 = int(np.ceil(np.percentile(right_edges, options.right_edge_percentile)))
    y1 = int(np.ceil(np.percentile(bottom_edges, options.bottom_edge_percentile)))

    x0 = max(0, min(x0, page_width - 1))
    y0 = max(0, min(y0, page_height - 1))
    x1 = max(x0 + 1, min(x1, page_width))
    y1 = max(y0 + 1, min(y1, page_height))
    return ContentBounds(x=x0, y=y0, width=x1 - x0, height=y1 - y0)


def detect_content_bounds(mask: np.ndarray, options: DetectionOptions) -> ContentBounds | None:
    filtered_mask = remove_border_artifacts(mask)
    body_mask = build_body_mask(filtered_mask)
    components = _collect_body_components(body_mask, options, skip_exclusion_bands=False)

    if not components:
        return None

    page_height, page_width = body_mask.shape[:2]
    return _percentile_bounds(components, page_width, page_height, options)


def crop_to_bounds(image: np.ndarray, bounds: ContentBounds) -> np.ndarray:
    return image[bounds.y : bounds.y + bounds.height, bounds.x : bounds.x + bounds.width].copy()


def resize_to_fit(image: np.ndarray, max_width: int, max_height: int) -> np.ndarray:
    height, width = image.shape[:2]
    if width <= max_width and height <= max_height:
        return image.copy()

    scale = min(max_width / width, max_height / height)
    new_size = (max(1, int(round(width * scale))), max(1, int(round(height * scale))))
    return cv2.resize(image, new_size, interpolation=cv2.INTER_AREA)


def place_on_canvas(
    image: np.ndarray,
    canvas_width: int,
    canvas_height: int,
    offset_x: int,
    offset_y: int,
    fill_value: int = 255,
) -> np.ndarray:
    canvas = np.full((canvas_height, canvas_width), fill_value, dtype=np.uint8)
    height, width = image.shape[:2]
    x_end = min(canvas_width, offset_x + width)
    y_end = min(canvas_height, offset_y + height)
    src_x_end = max(0, x_end - offset_x)
    src_y_end = max(0, y_end - offset_y)

    if src_x_end == 0 or src_y_end == 0:
        return canvas

    canvas[offset_y:y_end, offset_x:x_end] = image[:src_y_end, :src_x_end]
    return canvas

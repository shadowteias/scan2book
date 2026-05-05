from __future__ import annotations

from dataclasses import dataclass

import fitz
import numpy as np
import cv2


@dataclass(frozen=True)
class RenderedPage:
    index: int
    width: int
    height: int
    image: np.ndarray


def render_pages(input_path: str, dpi: int) -> tuple[list[RenderedPage], dict[str, str]]:
    document = fitz.open(input_path)
    try:
        metadata = {key: value for key, value in document.metadata.items() if value}
        pages: list[RenderedPage] = []
        for index, page in enumerate(document):
            pixmap = page.get_pixmap(dpi=dpi, colorspace=fitz.csGRAY, alpha=False)
            array = np.frombuffer(pixmap.samples, dtype=np.uint8).reshape(pixmap.height, pixmap.width)
            pages.append(
                RenderedPage(
                    index=index,
                    width=pixmap.width,
                    height=pixmap.height,
                    image=array.copy(),
                )
            )
        return pages, metadata
    finally:
        document.close()


def save_pdf(output_path: str, images: list[np.ndarray], dpi: int, metadata: dict[str, str] | None = None) -> None:
    output = fitz.open()
    try:
        scale = 72.0 / dpi
        for image in images:
            height, width = image.shape[:2]
            page = output.new_page(width=width * scale, height=height * scale)
            ok, encoded = cv2.imencode(".png", image)
            if not ok:
                raise ValueError("Failed to encode page image as PNG")
            png_bytes = encoded.tobytes()
            page.insert_image(page.rect, stream=png_bytes)

        if metadata:
            clean_metadata = {key: value for key, value in metadata.items() if isinstance(value, str) and value.strip()}
            if clean_metadata:
                output.set_metadata(clean_metadata)
        output.save(output_path, deflate=True, garbage=3)
    finally:
        output.close()

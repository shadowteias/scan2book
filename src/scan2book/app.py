from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

from .pipeline import PipelineOptions, clean_pdf


DEFAULT_MARGIN_BIAS_X = 0
DEFAULT_MARGIN_BIAS_Y = 0


@dataclass(frozen=True)
class AppSettings:
    input_pdf: Path | None = None
    output_pdf: Path | None = None
    input_dir: Path | None = None
    output_dir: Path | None = None
    suffix: str = "_2book"
    dpi: int = 300
    margin: int = 0
    margin_left: int | None = None
    margin_top: int | None = None
    margin_right: int | None = None
    margin_bottom: int | None = None
    crop_pad_left: int = 24
    crop_pad_top: int = 24
    crop_pad_right: int = 24
    crop_pad_bottom: int = 24
    trim_left: int = 0
    trim_top: int = 0
    trim_right: int = 0
    trim_bottom: int = 0
    page_size: str = "crop"
    max_skew: float = 10.0
    top_exclude_pct: float = 0.03
    bottom_exclude_pct: float = 0.10
    min_component_area: int = 64
    min_component_width: int = 8
    min_component_height: int = 8
    left_edge_percentile: float = 0.0
    right_edge_percentile: float = 100.0
    top_edge_percentile: float = 0.0
    bottom_edge_percentile: float = 100.0
    content_width_percentile: float = 85.0
    content_height_percentile: float = 90.0
    skip_blank_pages: bool = False
    verbose: bool = False


@dataclass(frozen=True)
class ConversionJob:
    input_path: Path
    output_path: Path


@dataclass(frozen=True)
class ProgressEvent:
    kind: str
    message: str
    job_index: int = 0
    job_count: int = 0
    current_page: int = 0
    total_pages: int = 0
    input_path: Path | None = None
    output_path: Path | None = None


@dataclass(frozen=True)
class JobFailure:
    input_path: Path
    output_path: Path
    error: str


@dataclass(frozen=True)
class ConversionSummary:
    total_jobs: int
    completed_jobs: int
    failed_jobs: int
    failures: list[JobFailure] = field(default_factory=list)


def _resolve_margin(base_margin: int, override: int | None, delta: int) -> int:
    if override is not None:
        return override
    return max(0, base_margin + delta)


def iter_pdf_files(input_dir: Path) -> list[Path]:
    return sorted(path for path in input_dir.iterdir() if path.is_file() and path.suffix.lower() == ".pdf")


def build_output_path(output_dir: Path, input_pdf: Path, suffix: str) -> Path:
    return output_dir / f"{input_pdf.stem}{suffix}.pdf"


def validate_settings(settings: AppSettings) -> None:
    using_single_file_mode = settings.input_pdf is not None or settings.output_pdf is not None
    using_batch_mode = settings.input_dir is not None or settings.output_dir is not None

    if using_single_file_mode and using_batch_mode:
        raise ValueError("Use either single-file paths or batch directories, not both")

    if using_single_file_mode:
        if settings.input_pdf is None or settings.output_pdf is None:
            raise ValueError("Single-file mode requires both input and output PDF paths")
        if not settings.input_pdf.is_file():
            raise ValueError(f"Input PDF does not exist: {settings.input_pdf}")
    elif using_batch_mode:
        if settings.input_dir is None or settings.output_dir is None:
            raise ValueError("Batch mode requires both input and output directories")
        if not settings.input_dir.is_dir():
            raise ValueError(f"Input directory does not exist: {settings.input_dir}")
        if settings.suffix == "":
            raise ValueError("Suffix must not be empty in batch mode")
    else:
        raise ValueError("Provide either single-file input/output paths or batch directories")

    if settings.dpi <= 0:
        raise ValueError("DPI must be greater than 0")
    if settings.margin < 0:
        raise ValueError("Margin must be 0 or greater")
    for value, name in (
        (settings.margin_left, "margin-left"),
        (settings.margin_top, "margin-top"),
        (settings.margin_right, "margin-right"),
        (settings.margin_bottom, "margin-bottom"),
    ):
        if value is not None and value < 0:
            raise ValueError(f"{name} must be 0 or greater")

    if settings.max_skew < 0:
        raise ValueError("max-skew must be 0 or greater")

    for value, name in (
        (settings.crop_pad_left, "crop-pad-left"),
        (settings.crop_pad_top, "crop-pad-top"),
        (settings.crop_pad_right, "crop-pad-right"),
        (settings.crop_pad_bottom, "crop-pad-bottom"),
        (settings.trim_left, "trim-left"),
        (settings.trim_top, "trim-top"),
        (settings.trim_right, "trim-right"),
        (settings.trim_bottom, "trim-bottom"),
    ):
        if value < 0:
            raise ValueError(f"{name} must be 0 or greater")

    if not 0.0 <= settings.top_exclude_pct < 0.5:
        raise ValueError("top-exclude-pct must be in [0.0, 0.5)")
    if not 0.0 <= settings.bottom_exclude_pct < 0.5:
        raise ValueError("bottom-exclude-pct must be in [0.0, 0.5)")
    if settings.min_component_area < 0:
        raise ValueError("min-component-area must be 0 or greater")
    if settings.min_component_width < 1:
        raise ValueError("min-component-width must be at least 1")
    if settings.min_component_height < 1:
        raise ValueError("min-component-height must be at least 1")

    for value, name in (
        (settings.left_edge_percentile, "left-edge-percentile"),
        (settings.right_edge_percentile, "right-edge-percentile"),
        (settings.top_edge_percentile, "top-edge-percentile"),
        (settings.bottom_edge_percentile, "bottom-edge-percentile"),
        (settings.content_width_percentile, "content-width-percentile"),
        (settings.content_height_percentile, "content-height-percentile"),
    ):
        if not 0.0 <= value <= 100.0:
            raise ValueError(f"{name} must be in [0.0, 100.0]")

    if settings.left_edge_percentile > settings.right_edge_percentile:
        raise ValueError("left-edge-percentile must be <= right-edge-percentile")
    if settings.top_edge_percentile > settings.bottom_edge_percentile:
        raise ValueError("top-edge-percentile must be <= bottom-edge-percentile")


def build_pipeline_options(settings: AppSettings) -> PipelineOptions:
    return PipelineOptions(
        dpi=settings.dpi,
        crop_pad_left=settings.crop_pad_left,
        crop_pad_top=settings.crop_pad_top,
        crop_pad_right=settings.crop_pad_right,
        crop_pad_bottom=settings.crop_pad_bottom,
        margin_left=_resolve_margin(settings.margin, settings.margin_left, DEFAULT_MARGIN_BIAS_X),
        margin_top=_resolve_margin(settings.margin, settings.margin_top, DEFAULT_MARGIN_BIAS_Y),
        margin_right=_resolve_margin(settings.margin, settings.margin_right, -DEFAULT_MARGIN_BIAS_X),
        margin_bottom=_resolve_margin(settings.margin, settings.margin_bottom, -DEFAULT_MARGIN_BIAS_Y),
        page_size_mode=settings.page_size,
        max_skew=settings.max_skew,
        skip_blank_pages=settings.skip_blank_pages,
        top_exclude_pct=settings.top_exclude_pct,
        bottom_exclude_pct=settings.bottom_exclude_pct,
        min_component_area=settings.min_component_area,
        min_component_width=settings.min_component_width,
        min_component_height=settings.min_component_height,
        left_edge_percentile=settings.left_edge_percentile,
        right_edge_percentile=settings.right_edge_percentile,
        top_edge_percentile=settings.top_edge_percentile,
        bottom_edge_percentile=settings.bottom_edge_percentile,
        trim_left=settings.trim_left,
        trim_top=settings.trim_top,
        trim_right=settings.trim_right,
        trim_bottom=settings.trim_bottom,
        content_width_percentile=settings.content_width_percentile,
        content_height_percentile=settings.content_height_percentile,
        verbose=settings.verbose,
    )


def plan_jobs(settings: AppSettings) -> list[ConversionJob]:
    validate_settings(settings)
    if settings.input_dir is not None and settings.output_dir is not None:
        pdf_files = iter_pdf_files(settings.input_dir)
        if not pdf_files:
            raise ValueError(f"No PDF files found in input directory: {settings.input_dir}")
        return [
            ConversionJob(input_path=input_pdf, output_path=build_output_path(settings.output_dir, input_pdf, settings.suffix))
            for input_pdf in pdf_files
        ]

    assert settings.input_pdf is not None
    assert settings.output_pdf is not None
    return [ConversionJob(input_path=settings.input_pdf, output_path=settings.output_pdf)]


def run_jobs(
    settings: AppSettings,
    progress_callback: Callable[[ProgressEvent], None] | None = None,
) -> ConversionSummary:
    jobs = plan_jobs(settings)
    options = build_pipeline_options(settings)
    failures: list[JobFailure] = []
    completed = 0

    if settings.output_dir is not None:
        settings.output_dir.mkdir(parents=True, exist_ok=True)

    for index, job in enumerate(jobs, start=1):
        if progress_callback is not None:
            progress_callback(
                ProgressEvent(
                    kind="job_started",
                    message=f"Processing {job.input_path.name}",
                    job_index=index,
                    job_count=len(jobs),
                    input_path=job.input_path,
                    output_path=job.output_path,
                )
            )
        try:
            clean_pdf(
                str(job.input_path),
                str(job.output_path),
                options,
                progress_callback=(
                    None
                    if progress_callback is None
                    else lambda progress, job_index=index, job=job: progress_callback(
                        ProgressEvent(
                            kind=progress.stage,
                            message=progress.message,
                            job_index=job_index,
                            job_count=len(jobs),
                            current_page=progress.current_page,
                            total_pages=progress.total_pages,
                            input_path=job.input_path,
                            output_path=job.output_path,
                        )
                    )
                ),
            )
            completed += 1
            if progress_callback is not None:
                progress_callback(
                    ProgressEvent(
                        kind="job_finished",
                        message=f"Finished {job.output_path.name}",
                        job_index=index,
                        job_count=len(jobs),
                        input_path=job.input_path,
                        output_path=job.output_path,
                    )
                )
        except Exception as error:  # noqa: BLE001
            failures.append(JobFailure(input_path=job.input_path, output_path=job.output_path, error=str(error)))
            if progress_callback is not None:
                progress_callback(
                    ProgressEvent(
                        kind="job_failed",
                        message=f"Failed {job.input_path.name}: {error}",
                        job_index=index,
                        job_count=len(jobs),
                        input_path=job.input_path,
                        output_path=job.output_path,
                    )
                )

    if progress_callback is not None:
        progress_callback(
            ProgressEvent(
                kind="batch_finished",
                message=f"Completed {completed}/{len(jobs)} job(s)",
                job_index=len(jobs),
                job_count=len(jobs),
            )
        )

    return ConversionSummary(
        total_jobs=len(jobs),
        completed_jobs=completed,
        failed_jobs=len(failures),
        failures=failures,
    )

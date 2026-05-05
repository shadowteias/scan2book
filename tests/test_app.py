from pathlib import Path

from scan2book.app import AppSettings, build_output_path, plan_jobs, validate_settings


def test_build_output_path_appends_suffix_before_pdf_extension() -> None:
    output = build_output_path(Path("out"), Path("scan/example.pdf"), "_2book")

    assert output == Path("out/example_2book.pdf")


def test_validate_settings_accepts_batch_mode(tmp_path: Path) -> None:
    input_dir = tmp_path / "scan"
    output_dir = tmp_path / "out"
    input_dir.mkdir()

    settings = AppSettings(input_dir=input_dir, output_dir=output_dir)

    validate_settings(settings)


def test_plan_jobs_builds_batch_outputs(tmp_path: Path) -> None:
    input_dir = tmp_path / "scan"
    output_dir = tmp_path / "out"
    input_dir.mkdir()
    (input_dir / "a.pdf").write_bytes(b"%PDF-1.4\n")
    (input_dir / "b.PDF").write_bytes(b"%PDF-1.4\n")

    settings = AppSettings(input_dir=input_dir, output_dir=output_dir, suffix="_2book")
    jobs = plan_jobs(settings)

    assert len(jobs) == 2
    assert jobs[0].output_path.name == "a_2book.pdf"
    assert jobs[1].output_path.name == "b_2book.pdf"

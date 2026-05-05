import tempfile
from pathlib import Path

from scan2book.app import DEFAULT_MARGIN_BIAS_X, DEFAULT_MARGIN_BIAS_Y, _resolve_margin
from scan2book.cli import build_parser, validate_args


def test_cli_parses_defaults() -> None:
    parser = build_parser()
    args = parser.parse_args(["in.pdf", "out.pdf"])

    assert args.dpi == 300
    assert args.margin == 0
    assert args.page_size == "crop"
    assert args.crop_pad_left == 24
    assert args.crop_pad_top == 24
    assert args.crop_pad_right == 24
    assert args.crop_pad_bottom == 24
    assert args.trim_left == 0
    assert args.trim_top == 0
    assert args.trim_right == 0
    assert args.trim_bottom == 0
    assert args.content_width_percentile == 85.0
    assert args.content_height_percentile == 90.0
    assert args.suffix == "_2book"


def test_cli_parses_batch_mode_args() -> None:
    parser = build_parser()
    args = parser.parse_args(["--input-dir", "scan", "--output-dir", "out", "--suffix", "_2book"])

    assert str(args.input_dir) == "scan"
    assert str(args.output_dir) == "out"
    assert args.suffix == "_2book"


def test_resolve_margin_biases_defaults_as_expected() -> None:
    assert _resolve_margin(24, None, DEFAULT_MARGIN_BIAS_X) == 24
    assert _resolve_margin(24, None, -DEFAULT_MARGIN_BIAS_X) == 24
    assert _resolve_margin(24, None, DEFAULT_MARGIN_BIAS_Y) == 24
    assert _resolve_margin(24, None, -DEFAULT_MARGIN_BIAS_Y) == 24


def test_validate_args_rejects_negative_margin() -> None:
    parser = build_parser()
    with tempfile.TemporaryDirectory() as tmp_dir:
        input_path = Path(tmp_dir) / "in.pdf"
        input_path.write_bytes(b"%PDF-1.4\n")
        args = parser.parse_args([str(input_path), "out.pdf", "--margin", "-1"])

        try:
            validate_args(parser, args)
        except SystemExit:
            return

    raise AssertionError("Expected validate_args to reject negative margin")

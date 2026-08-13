import csv
import json

import pytest
from PIL import Image

from src import run_all


def create_image(path, size=(100, 80)):
    image = Image.new("RGB", size, "white")
    image.save(path)


def create_params(path):
    params = {
        "output_extension": "jpg",
        "quality": 90,
        "resize": {
            "width": 50,
            "height": 40,
        },
    }

    path.write_text(
        json.dumps(params),
        encoding="utf-8",
    )


def create_schema(path):
    schema = {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "type": "object",
    }

    path.write_text(
        json.dumps(schema),
        encoding="utf-8",
    )


def test_load_json(tmp_path):
    path = tmp_path / "data.json"

    path.write_text(
        '{"test": true}',
        encoding="utf-8",
    )

    result = run_all.load_json(path)

    assert result == {"test": True}


def test_load_json_missing(tmp_path):
    path = tmp_path / "missing.json"

    with pytest.raises(FileNotFoundError):
        run_all.load_json(path)


def test_load_json_invalid(tmp_path):
    path = tmp_path / "invalid.json"

    path.write_text(
        "{invalid}",
        encoding="utf-8",
    )

    with pytest.raises(ValueError):
        run_all.load_json(path)


def test_build_output_path(tmp_path):
    input_path = tmp_path / "image.png"
    output_dir = tmp_path / "output"

    result = run_all.build_output_path(
        input_path,
        output_dir,
        {
            "output_extension": "jpg",
        },
    )

    assert result == output_dir / "image.jpg"


def test_build_output_path_jpeg(tmp_path):
    input_path = tmp_path / "image.png"
    output_dir = tmp_path / "output"

    result = run_all.build_output_path(
        input_path,
        output_dir,
        {
            "output_extension": "jpeg",
        },
    )

    assert result == output_dir / "image.jpg"


def test_transform_one_image(tmp_path):
    input_path = tmp_path / "input.jpg"
    output_path = tmp_path / "output.jpg"

    create_image(input_path)

    params = {
        "quality": 90,
        "resize": {
            "width": 50,
            "height": 40,
        },
    }

    metadata = run_all.transform_one_image(
        input_path,
        output_path,
        params,
    )

    assert output_path.exists()
    assert metadata["Input_image_name"] == "input.jpg"
    assert metadata["Output_image_name"] == "output.jpg"
    assert metadata["input_image_width"] == 100
    assert metadata["input_image_height"] == 80
    assert metadata["output_image_width"] == 50
    assert metadata["output_image_height"] == 40
    assert metadata["Resize"] == "Yes"
    assert metadata["image_quality"] == 90


def test_create_report(tmp_path, monkeypatch):
    report_dir = tmp_path / "report"

    monkeypatch.setattr(
        run_all,
        "DEFAULT_REPORT",
        report_dir,
    )

    rows = [
        {
            "Input_image_name": "image1.jpg",
            "Output_image_name": "image1.jpg",
            "input_image_format": "jpg",
            "output_image_format": "jpg",
            "image_quality": 90,
            "input_image_width": 100,
            "output_image_width": 50,
            "input_image_height": 80,
            "output_image_height": 40,
            "Resize": "Yes",
            "Zoom": "No",
            "Blur": "No",
            "Text": "",
            "Rotation": "",
            "Flip": "No",
        }
    ]

    report_path = run_all.create_report(rows)

    assert report_path.exists()
    assert report_path.parent == report_dir
    assert report_path.name.startswith("report_")
    assert report_path.suffix == ".csv"

    with report_path.open(
        "r",
        encoding="utf-8-sig",
        newline="",
    ) as file:
        reader = csv.DictReader(file)
        rows_from_file = list(reader)

    assert len(rows_from_file) == 1
    assert rows_from_file[0]["Input_image_name"] == "image1.jpg"
    assert rows_from_file[0]["Resize"] == "Yes"


def test_build_parser():
    parser = run_all.build_parser()

    args = parser.parse_args([])

    assert args.input == str(run_all.DEFAULT_INPUT)
    assert args.params == str(run_all.DEFAULT_PARAMS)
    assert args.schema == str(run_all.DEFAULT_SCHEMA)
    assert args.output == str(run_all.DEFAULT_OUTPUT)


def test_main_batch_processing(tmp_path, monkeypatch):
    input_dir = tmp_path / "images"
    output_dir = tmp_path / "output"
    report_dir = tmp_path / "reports"

    input_dir.mkdir()

    image1 = input_dir / "image1.jpg"
    image2 = input_dir / "image2.png"

    create_image(image1)
    create_image(image2)

    params_path = tmp_path / "params.json"
    schema_path = tmp_path / "schema.json"

    create_params(params_path)
    create_schema(schema_path)

    monkeypatch.setattr(
        run_all,
        "DEFAULT_REPORT",
        report_dir,
    )

    monkeypatch.setattr(
        "sys.argv",
        [
            "run_all.py",
            "--input",
            str(input_dir),
            "--params",
            str(params_path),
            "--schema",
            str(schema_path),
            "--output",
            str(output_dir),
        ],
    )

    result = run_all.main()

    assert result == 0

    assert (output_dir / "image1.jpg").exists()
    assert (output_dir / "image2.jpg").exists()

    reports = list(report_dir.glob("report_*.csv"))

    assert len(reports) == 1

    with reports[0].open(
        "r",
        encoding="utf-8-sig",
        newline="",
    ) as file:
        rows = list(csv.DictReader(file))

    assert len(rows) == 2


def test_main_empty_directory(tmp_path, monkeypatch):
    input_dir = tmp_path / "images"
    input_dir.mkdir()

    params_path = tmp_path / "params.json"
    schema_path = tmp_path / "schema.json"

    create_params(params_path)
    create_schema(schema_path)

    monkeypatch.setattr(
        "sys.argv",
        [
            "run_all.py",
            "--input",
            str(input_dir),
            "--params",
            str(params_path),
            "--schema",
            str(schema_path),
        ],
    )

    result = run_all.main()

    assert result == 1


def test_main_missing_directory(tmp_path, monkeypatch):
    input_dir = tmp_path / "does_not_exist"

    params_path = tmp_path / "params.json"
    schema_path = tmp_path / "schema.json"

    create_params(params_path)
    create_schema(schema_path)

    monkeypatch.setattr(
        "sys.argv",
        [
            "run_all.py",
            "--input",
            str(input_dir),
            "--params",
            str(params_path),
            "--schema",
            str(schema_path),
        ],
    )

    result = run_all.main()

    assert result == 1
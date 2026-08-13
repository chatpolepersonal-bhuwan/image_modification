import csv
import json

import pytest
from PIL import Image

from src import main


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
        "zoom": {
            "factor": 1,
        },
        "blur": {
            "radius": 2,
        },
        "text": {
            "content": "Test",
            "position": "center",
            "font_size": 15,
            "color": "black",
        },
        "rotation": {
            "angle": 45,
        },
        "flip": {
            "direction": "horizontal",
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

    result = main.load_json(path)

    assert result == {"test": True}


def test_load_json_missing(tmp_path):
    path = tmp_path / "missing.json"

    with pytest.raises(FileNotFoundError):
        main.load_json(path)


def test_load_json_invalid(tmp_path):
    path = tmp_path / "invalid.json"

    path.write_text(
        "{invalid}",
        encoding="utf-8",
    )

    with pytest.raises(ValueError):
        main.load_json(path)


def test_load_json_non_object(tmp_path):
    path = tmp_path / "array.json"

    path.write_text(
        "[]",
        encoding="utf-8",
    )

    with pytest.raises(ValueError):
        main.load_json(path)


def test_validate_params(tmp_path):
    schema_path = tmp_path / "schema.json"

    create_schema(schema_path)

    main.validate_params(
        {
            "quality": 90,
        },
        schema_path,
    )


def test_build_output_path(tmp_path):
    input_path = tmp_path / "image.png"
    output_dir = tmp_path / "output"

    result = main.build_output_path(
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

    result = main.build_output_path(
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
        "text": {
            "content": "Hello",
            "position": "center",
        },
        "rotation": {
            "angle": 0,
        },
        "flip": {
            "direction": "horizontal",
        },
    }

    metadata = main.transform_one_image(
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
    assert metadata["Zoom"] == "No"
    assert metadata["Blur"] == "No"
    assert metadata["Text"] == "Hello"
    assert metadata["Rotation"] == 0
    assert metadata["Flip"] == "Yes"
    assert metadata["image_quality"] == 90


def test_create_report(tmp_path, monkeypatch):
    report_dir = tmp_path / "report"

    monkeypatch.setattr(
        main,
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
            "Text": "Hello",
            "Rotation": 45,
            "Flip": "Yes",
        }
    ]

    report_path = main.create_report(rows)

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
        data = list(reader)

    assert len(data) == 1
    assert data[0]["Input_image_name"] == "image1.jpg"
    assert data[0]["Text"] == "Hello"
    assert data[0]["Rotation"] == "45"


def test_build_parser_single_image():
    parser = main.build_parser()

    args = parser.parse_args(
        [
            "--input",
            "image1.jpg",
            "image2.png",
        ]
    )

    assert args.input == [
        "image1.jpg",
        "image2.png",
    ]


def test_main_multiple_images(tmp_path, monkeypatch):
    image1 = tmp_path / "image1.jpg"
    image2 = tmp_path / "image2.png"

    create_image(image1)
    create_image(image2)

    params_path = tmp_path / "params.json"
    schema_path = tmp_path / "schema.json"
    output_dir = tmp_path / "output"
    report_dir = tmp_path / "reports"

    create_params(params_path)
    create_schema(schema_path)

    monkeypatch.setattr(
        main,
        "DEFAULT_REPORT",
        report_dir,
    )

    monkeypatch.setattr(
        "sys.argv",
        [
            "main.py",
            "--input",
            str(image1),
            str(image2),
            "--params",
            str(params_path),
            "--schema",
            str(schema_path),
            "--output",
            str(output_dir),
        ],
    )

    result = main.main()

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


def test_main_missing_image(tmp_path, monkeypatch):
    params_path = tmp_path / "params.json"
    schema_path = tmp_path / "schema.json"

    create_params(params_path)
    create_schema(schema_path)

    monkeypatch.setattr(
        "sys.argv",
        [
            "main.py",
            "--input",
            str(tmp_path / "missing.jpg"),
            "--params",
            str(params_path),
            "--schema",
            str(schema_path),
        ],
    )

    result = main.main()

    assert result == 1
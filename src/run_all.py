from __future__ import annotations

import argparse
import csv
import json
import sys
from datetime import datetime
from pathlib import Path

from jsonschema import Draft202012Validator
from jsonschema.exceptions import SchemaError

try:
    from .transformation import (
        SUPPORTED_EXTENSIONS,
        load_image,
        resize_image,
        zoom_image,
        adjust_color,
        apply_blur,
        add_text,
        rotate_image,
        flip_image,
        save_image,
    )
except ImportError:
    from transformation import (
        SUPPORTED_EXTENSIONS,
        load_image,
        resize_image,
        zoom_image,
        adjust_color,
        apply_blur,
        add_text,
        rotate_image,
        flip_image,
        save_image,
    )

PROJECT_ROOT = Path(__file__).resolve().parent.parent

DEFAULT_INPUT = PROJECT_ROOT / "assets" / "images"
DEFAULT_PARAMS = PROJECT_ROOT / "assets" / "params" / "params.json"
DEFAULT_SCHEMA = PROJECT_ROOT / "assets" / "schema" / "schema.json"
DEFAULT_OUTPUT = PROJECT_ROOT / "output" / "images"
DEFAULT_REPORT = PROJECT_ROOT / "output" / "report"

REPORT_COLUMNS = [
    "Input_image_name",
    "Output_image_name",
    "input_image_format",
    "output_image_format",
    "image_quality",
    "input_image_width",
    "output_image_width",
    "input_image_height",
    "output_image_height",
    "Resize",
    "Zoom",
    "Blur",
    "Text",
    "Rotation",
    "Flip",
    "param_resize_width",
    "param_resize_height",
    "param_resize_percentage",
    "Param_zoom_factor",
    "Param_color_grayscale",
    "param_color_brightness",
    "param_color_contrast",
    "param_color_saturation",
    "param_color_invert",
    "param_blur_radius",
    "param_blur_regions",
    "param_text_content",
    "param_text_position",
    "param_text_font_size",
    "param_text_color",
    "param_text_margin",
    "param_text_stroke_width",
    "param_text_stroke_color",
    "param_rotation_angle",
    "Angle",
]


def load_json(path: Path) -> dict:
    """
        This function loads a JSON file and returns its contents as a dictionary.
        Parameters:
            path (Path): The path to the JSON file.
        Returns:
            dict: The contents of the JSON file as a dictionary.
    """
    if not path.exists():
        raise FileNotFoundError(f"JSON file not found: {path}")

    try:
        with path.open("r", encoding="utf-8") as file:
            data = json.load(file)
    except json.JSONDecodeError as exc:
        raise ValueError(
            f"Invalid JSON in '{path}': {exc.msg}"
        ) from exc

    if not isinstance(data, dict):
        raise ValueError(f"JSON root must be an object: {path}")

    return data


def validate_params(params: dict, schema_path: Path) -> None:
    """
        This function validates the transformation parameters against a JSON schema.
        Parameters:
            params (dict): The transformation parameters to validate.
            schema_path (Path): The path to the JSON schema file.
        Raises:
            ValueError: If the parameters do not conform to the schema or if the schema is invalid.
    """
    schema = load_json(schema_path)

    try:
        validator = Draft202012Validator(schema)
        errors = sorted(
            validator.iter_errors(params),
            key=lambda error: list(error.path),
        )
    except SchemaError as exc:
        raise ValueError(f"Invalid JSON schema: {exc.message}") from exc

    if errors:
        messages = []

        for error in errors:
            location = ".".join(
                str(item) for item in error.path
            ) or "<root>"

            messages.append(f"{location}: {error.message}")

        raise ValueError(
            "Transformation parameters failed schema validation:\n- "
            + "\n- ".join(messages)
        )


def build_output_path(
    input_path: Path,
    output_dir: Path,
    params: dict,
) -> Path:
    """
        This function builds the output path for the transformed image based on the input path, output directory, and transformation parameters.
        Parameters:
            input_path (Path): The path to the input image.
            output_dir (Path): The directory where the transformed image will be saved.
            params (dict): The transformation parameters.
        Returns:
            Path: The path to the transformed image.
    """
    extension = params.get(
        "output_extension",
        input_path.suffix.lstrip("."),
    )

    extension = extension.lstrip(".").lower()

    if extension == "jpeg":
        extension = "jpg"

    return output_dir / f"{input_path.stem}.{extension}"


def transform_one_image(
    input_path: Path,
    output_path: Path,
    params: dict,
) -> dict:
    """
        This function applies a series of transformations to a single image based on the provided parameters.
        Parameters:
            input_path (Path): The path to the input image.
            output_path (Path): The path where the transformed image will be saved.
            params (dict): The transformation parameters.
        Returns:
            dict: A dictionary containing metadata about the input and output images, as well as the transformations applied.
    """
    image = load_image(input_path)

    input_width, input_height = image.size

    resize_params = params.get("resize", {})
    zoom_params = params.get("zoom", {})
    color_params = params.get("color", {})
    blur_params = params.get("blur", {})
    text_params = params.get("text", {})
    rotation_params = params.get("rotation", {})

    if "resize" in params:
        image = resize_image(image, params["resize"])

    if "zoom" in params:
        image = zoom_image(image, params["zoom"])

    if "color" in params:
        image = adjust_color(image, params["color"])

    if "blur" in params:
        image = apply_blur(image, params["blur"])

    text_value = ""

    if "text" in params:
        text_value = params["text"].get("content", "")
        image = add_text(image, params["text"])

    rotation_value = ""

    if "rotation" in params:
        rotation_value = params["rotation"].get("angle", "")
        image = rotate_image(image, params["rotation"])

    if "flip" in params:
        image = flip_image(image, params["flip"])

    save_info = save_image(
        image,
        output_path,
        params.get("quality"),
    )

    output_width, output_height = image.size

    return {
        "Input_image_name": input_path.name,
        "Output_image_name": output_path.name,
        "input_image_format": input_path.suffix.lower().lstrip("."),
        "output_image_format": output_path.suffix.lower().lstrip("."),
        "image_quality": (
            save_info["quality"]
            if save_info["quality"] is not None
            else "N/A"
        ),
        "input_image_width": input_width,
        "output_image_width": output_width,
        "input_image_height": input_height,
        "output_image_height": output_height,
        "Resize": "Yes" if "resize" in params else "No",
        "Zoom": "Yes" if "zoom" in params else "No",
        "Blur": "Yes" if "blur" in params else "No",
        "Text": text_value,
        "Rotation": rotation_value,
        "Flip": "Yes" if "flip" in params else "No",
        "param_resize_width": resize_params.get("width", "N/A"),
        "param_resize_height": resize_params.get("height", "N/A"),
        "param_resize_percentage": resize_params.get("percentage", "N/A"),

        "Param_zoom_factor": zoom_params.get("factor", "N/A"),

        "Param_color_grayscale": color_params.get("grayscale", "N/A"),
        "param_color_brightness": color_params.get("brightness", "N/A"),
        "param_color_contrast": color_params.get("contrast", "N/A"),
        "param_color_saturation": color_params.get("saturation", "N/A"),
        "param_color_invert": color_params.get("invert", "N/A"),

        "param_blur_radius": blur_params.get("radius", "N/A"),
        "param_blur_regions": blur_params.get("regions", "N/A"),

        "param_text_content": text_params.get("content", "N/A"),
        "param_text_position": text_params.get("position", "N/A"),
        "param_text_font_size": text_params.get("font_size", "N/A"),
        "param_text_color": text_params.get("color", "N/A"),
        "param_text_margin": text_params.get("margin", "N/A"),
        "param_text_stroke_width": text_params.get("stroke_width", "N/A"),
        "param_text_stroke_color": text_params.get("stroke_color", "N/A"),

        "param_rotation_angle": rotation_params.get("angle", "N/A"),
        "Angle": rotation_params.get("angle", "N/A"),
    }


def create_report(rows: list[dict]) -> Path:
    """
        This function creates a CSV report from a list of dictionaries containing image transformation metadata.
        Parameters:
            rows (list[dict]): A list of dictionaries, each containing metadata for a transformed image
        Returns:
            Path: The path to the created CSV report.
    """
    DEFAULT_REPORT.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime(
        "%Y-%m-%d_%H-%M-%S-%f"
    )

    report_path = DEFAULT_REPORT / f"report_{timestamp}.csv"

    with report_path.open(
        "w",
        newline="",
        encoding="utf-8-sig",
    ) as file:
        writer = csv.DictWriter(
            file,
            fieldnames=REPORT_COLUMNS,
            extrasaction="ignore",
        )

        writer.writeheader()
        writer.writerows(rows)

    return report_path


def build_parser() -> argparse.ArgumentParser:
    """
        This function builds and returns an argument parser for the batch image processing CLI.
        Returns:
            argparse.ArgumentParser: The configured argument parser."""
    parser = argparse.ArgumentParser(
        description="Batch Image Processing CLI"
    )

    parser.add_argument(
        "--input",
        default=str(DEFAULT_INPUT),
    )

    parser.add_argument(
        "--params",
        default=str(DEFAULT_PARAMS),
    )

    parser.add_argument(
        "--schema",
        default=str(DEFAULT_SCHEMA),
    )

    parser.add_argument(
        "--output",
        default=str(DEFAULT_OUTPUT),
    )

    return parser


def main() -> int:
    args = build_parser().parse_args()

    try:
        input_dir = Path(args.input)
        params_path = Path(args.params)
        schema_path = Path(args.schema)
        output_dir = Path(args.output)

        if not input_dir.exists():
            raise FileNotFoundError(
                f"Input directory not found: {input_dir}"
            )

        if not input_dir.is_dir():
            raise ValueError(
                "--input must be a directory."
            )

        params = load_json(params_path)
        validate_params(params, schema_path)

        image_paths = sorted(
            path
            for path in input_dir.iterdir()
            if (
                path.is_file()
                and path.suffix.lower() in SUPPORTED_EXTENSIONS
            )
        )

        if not image_paths:
            raise ValueError(
                f"No supported images found in: {input_dir}"
            )

        output_dir.mkdir(parents=True, exist_ok=True)
        
        rows = []
        successful = 0
        failed = 0

        print(f"Found {len(image_paths)} image(s).\n")
        for index, input_path in enumerate(
            image_paths,
            start=1,
        ):
            try:
                output_path = build_output_path(
                    input_path,
                    output_dir,
                    params,
                )

                metadata = transform_one_image(
                    input_path,
                    output_path,
                    params,
                )

                rows.append(metadata)
                successful += 1

                print(
                    f"[{index}/{len(image_paths)}] "
                    f"OK: {input_path.name} -> "
                    f"{output_path.name}"
                )

            except Exception as exc:
                failed += 1

                print(
                    f"[{index}/{len(image_paths)}] "
                    f"FAIL: {input_path.name}: {exc}",
                    file=sys.stderr,
                )

        if rows:
            report_path = create_report(rows)
            print(f"\nReport: {report_path}")

        print(f"Successful: {successful}")
        print(f"Failed: {failed}")

        return 0 if failed == 0 else 2

    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
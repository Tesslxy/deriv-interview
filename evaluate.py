#!/usr/bin/env python3
"""Evaluate model answers against reference answers with deterministic scoring."""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any


TOKEN_PATTERN = re.compile(r"\b\w+\b")
DEFAULT_OUTPUT_PATH = Path("evaluation_output.json")


@dataclass(frozen=True)
class EvaluationResult:
    id: str
    score: float
    reason: str


def normalize_text(value: Any) -> str:
    """Normalize an answer for comparison."""
    return str(value).lower().strip()


def is_missing_answer(value: Any) -> bool:
    """Return True when an answer is absent or empty after trimming."""
    return value is None or str(value).strip() == ""


def tokenize(value: str) -> set[str]:
    """Tokenize normalized text into unique word-like tokens."""
    return set(TOKEN_PATTERN.findall(value))


def score_answer(reference_answer: Any, model_answer: Any) -> tuple[float, str]:
    """Score one model answer against one reference answer."""
    if is_missing_answer(reference_answer) or is_missing_answer(model_answer):
        return 0.0, "Missing reference answer or model answer."

    normalized_reference = normalize_text(reference_answer)
    normalized_model = normalize_text(model_answer)

    if normalized_reference == normalized_model:
        return 1.0, "Exact match after normalization."

    reference_tokens = tokenize(normalized_reference)
    model_tokens = tokenize(normalized_model)

    if not reference_tokens or not model_tokens:
        return 0.0, "No comparable tokens after normalization."

    shared_tokens = reference_tokens.intersection(model_tokens)
    score = len(shared_tokens) / len(reference_tokens)

    if score == 1.0:
        return 1.0, "All reference tokens appear in the model answer."
    if score == 0.0:
        return 0.0, "No reference tokens appear in the model answer."

    return round(score, 4), "Some reference tokens appear in the model answer."


def evaluate_item(item: dict[str, Any]) -> EvaluationResult:
    """Evaluate a single input item."""
    item_id = str(item.get("id", ""))
    score, reason = score_answer(item.get("reference_answer"), item.get("model_answer"))
    return EvaluationResult(id=item_id, score=score, reason=reason)


def evaluate_items(items: list[dict[str, Any]]) -> dict[str, Any]:
    """Evaluate all items and build the output payload."""
    results = [evaluate_item(item) for item in items]
    total_score = sum(result.score for result in results)
    item_count = len(results)

    summary = {
        "average_score": round(total_score / item_count, 4) if item_count else 0.0,
        "number_of_items": item_count,
        "number_of_exact_matches": sum(1 for result in results if result.score == 1.0),
        "number_of_failed_items": sum(1 for result in results if result.score == 0.0),
    }

    return {
        "items": [
            {"id": result.id, "score": result.score, "reason": result.reason}
            for result in results
        ],
        "summary": summary,
    }


def load_items(input_path: Path) -> list[dict[str, Any]]:
    """Read and validate evaluation items from a JSON file."""
    try:
        with input_path.open("r", encoding="utf-8") as file:
            data = json.load(file)
    except FileNotFoundError as error:
        raise ValueError(f"Input file not found: {input_path}") from error
    except json.JSONDecodeError as error:
        raise ValueError(f"Input file is not valid JSON: {error.msg}") from error

    if not isinstance(data, list):
        raise ValueError("Input JSON must be a list of evaluation items.")

    invalid_indexes = [
        index for index, item in enumerate(data) if not isinstance(item, dict)
    ]
    if invalid_indexes:
        joined_indexes = ", ".join(str(index) for index in invalid_indexes)
        raise ValueError(
            f"Each evaluation item must be an object. Invalid indexes: {joined_indexes}."
        )

    return data


def write_output(output: dict[str, Any], output_path: Path) -> None:
    """Write evaluation output to a JSON file."""
    with output_path.open("w", encoding="utf-8") as file:
        json.dump(output, file, indent=2)
        file.write("\n")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Evaluate model answers against reference answers."
    )
    parser.add_argument(
        "input_json",
        type=Path,
        help="Path to a JSON file containing a list of evaluation items.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT_PATH,
        help="Path for the generated JSON output file. Defaults to evaluation_output.json.",
    )
    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()

    try:
        items = load_items(args.input_json)
        output = evaluate_items(items)
        write_output(output, args.output)
    except ValueError as error:
        print(json.dumps({"error": str(error)}, indent=2), file=sys.stderr)
        return 1

    print(json.dumps(output, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

import base64
from collections import Counter
import csv
from difflib import SequenceMatcher
import json
from pathlib import Path
import re
import subprocess
import sys
from typing import Any

import anthropic

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from config import LANGUAGE_CONFIG, LANGUAGES  # noqa: E402
from scripts.run_token_measurement import api_key  # noqa: E402

MODELS = ["claude-haiku-4-5", "claude-sonnet-5"]
WINDOW_STARTS = [100, 900, 1800]
WINDOW_LINES = 40
PROMPT = """Transcribe the source code in the image exactly.
Preserve all indentation, code, blank lines, punctuation, and capitalization.
Return only one fenced code block with no language tag or explanation."""
STUDY_DIR = ROOT / "fidelity"
RESULTS_DIR = STUDY_DIR / "results"
JSON_PATH = RESULTS_DIR / "fidelity_results.json"
CSV_PATH = RESULTS_DIR / "fidelity_results.csv"
REPORT_PATH = RESULTS_DIR / "FIDELITY.md"


def write_json(records: list[dict[str, Any]]) -> None:
    temporary = JSON_PATH.with_suffix(".json.tmp")
    temporary.write_text(json.dumps(records, indent=2) + "\n", encoding="utf-8")
    temporary.replace(JSON_PATH)


def extract_code(text: str) -> str:
    match = re.search(r"```(?:[^\n]*)\n(.*?)```", text, re.DOTALL)
    return (match.group(1) if match else text).replace("\r\n", "\n").rstrip("\n")


def metrics(expected: str, actual: str) -> dict[str, float | bool]:
    expected = expected.replace("\r\n", "\n").rstrip("\n")
    actual = actual.replace("\r\n", "\n").rstrip("\n")
    expected_lines = expected.splitlines()
    actual_lines = actual.splitlines()

    expected_ids = Counter(re.findall(r"\b[A-Za-z_]\w*\b", expected))
    actual_ids = Counter(re.findall(r"\b[A-Za-z_]\w*\b", actual))
    recovered_ids = sum((expected_ids & actual_ids).values())

    expected_bodies = [line.lstrip(" ") for line in expected_lines]
    actual_bodies = [line.lstrip(" ") for line in actual_lines]
    matcher = SequenceMatcher(None, expected_bodies, actual_bodies, autojunk=False)
    indentation_matches = 0
    aligned_lines = 0
    for block in matcher.get_matching_blocks():
        for offset in range(block.size):
            expected_line = expected_lines[block.a + offset]
            actual_line = actual_lines[block.b + offset]
            expected_indent = len(expected_line) - len(expected_line.lstrip(" "))
            actual_indent = len(actual_line) - len(actual_line.lstrip(" "))
            indentation_matches += expected_indent == actual_indent
            aligned_lines += 1

    return {
        "exact_match": expected == actual,
        "character_similarity": SequenceMatcher(
            None, expected, actual, autojunk=False
        ).ratio(),
        "line_similarity": SequenceMatcher(
            None, expected_lines, actual_lines, autojunk=False
        ).ratio(),
        "identifier_token_recall": (
            recovered_ids / sum(expected_ids.values()) if expected_ids else 1.0
        ),
        "aligned_line_indentation_accuracy": (
            indentation_matches / aligned_lines if aligned_lines else 0.0
        ),
    }


def render_window(source: Path, output_dir: Path) -> Path:
    completed = subprocess.run(
        [
            "node",
            str(ROOT / "scripts" / "render.js"),
            str(source),
            str(output_dir),
            "--readable",
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    pages = json.loads(completed.stdout)
    if len(pages) != 1:
        raise RuntimeError(
            f"Expected one fidelity image for {source}, got {len(pages)}"
        )
    return Path(pages[0])


def prepare_windows() -> list[dict[str, Any]]:
    cases = []
    for language in LANGUAGES:
        config = LANGUAGE_CONFIG[language]
        corpus = ROOT / "corpus" / language / f"snippet_2000.{config['extension']}"
        lines = corpus.read_text(encoding="utf-8").splitlines()
        for start in WINDOW_STARTS:
            text = "\n".join(lines[start - 1 : start - 1 + WINDOW_LINES]) + "\n"
            source = (
                STUDY_DIR
                / "corpus"
                / language
                / f"window_{start}_{start + WINDOW_LINES - 1}.{config['extension']}"
            )
            source.parent.mkdir(parents=True, exist_ok=True)
            source.write_text(text, encoding="utf-8")
            image = render_window(
                source,
                STUDY_DIR
                / "renders"
                / language
                / f"window_{start}_{start + WINDOW_LINES - 1}",
            )
            cases.append(
                {
                    "language": language,
                    "start_line": start,
                    "end_line": start + WINDOW_LINES - 1,
                    "source": source,
                    "image": image,
                    "expected": text,
                }
            )
    return cases


def write_csv(records: list[dict[str, Any]]) -> None:
    fields = [
        "language",
        "start_line",
        "end_line",
        "model",
        "status",
        "input_tokens",
        "output_tokens",
        "exact_match",
        "character_similarity",
        "line_similarity",
        "identifier_token_recall",
        "aligned_line_indentation_accuracy",
        "error",
    ]
    with CSV_PATH.open("w", newline="", encoding="utf-8") as output:
        writer = csv.DictWriter(output, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(records)


def write_report(records: list[dict[str, Any]]) -> None:
    successful = [record for record in records if record["status"] == "ok"]
    lines = [
        "# Readable-image decoding fidelity",
        "",
        "Three 40-line windows per language, transcribed from readable images.",
        "",
        "| Language | Model | Exact | Character | Lines | Identifier tokens | Aligned indentation |",
        "|---|---|---:|---:|---:|---:|---:|",
    ]
    for language in LANGUAGES:
        for model in MODELS:
            group = [
                record
                for record in successful
                if record["language"] == language and record["model"] == model
            ]
            if not group:
                continue

            def mean(field: str) -> float:
                return sum(record[field] for record in group) / len(group)

            lines.append(
                f"| {language} | {model} | {sum(r['exact_match'] for r in group)}/{len(group)} "
                f"| {mean('character_similarity'):.1%} "
                f"| {mean('line_similarity'):.1%} "
                f"| {mean('identifier_token_recall'):.1%} "
                f"| {mean('aligned_line_indentation_accuracy'):.1%} |"
            )
    lines.extend(
        [
            "",
            f"Complete responses: {len(successful)}/{len(records)}. "
            "This is an OCR/decoding study, not a coding-task quality result.",
            "",
        ]
    )
    REPORT_PATH.write_text("\n".join(lines), encoding="utf-8")


def self_check() -> None:
    expected = "def f():\n    value = thing_1\n"
    assert extract_code(f"```\n{expected}```") == expected.rstrip("\n")
    result = metrics(expected, expected)
    assert result["exact_match"] and all(
        value == 1.0 for key, value in result.items() if key != "exact_match"
    )
    print("Fidelity self-check passed")


def main() -> None:
    if "--self-check" in sys.argv:
        self_check()
        return
    retry_errors = "--retry-errors" in sys.argv
    rerun_sonnet = "--rerun-sonnet" in sys.argv
    force = "--force" in sys.argv
    prepare_only = "--prepare-only" in sys.argv
    if prepare_only:
        cases = prepare_windows()
        print(f"Prepared {len(cases)} readable fidelity cases")
        return
    key = api_key()
    if not key:
        raise SystemExit("ANTHROPIC_API_KEY is missing from the environment or .env")
    if JSON_PATH.is_file() and not (retry_errors or rerun_sonnet or force):
        raise SystemExit(
            f"{JSON_PATH.relative_to(ROOT)} already exists; "
            "use --retry-errors, --rerun-sonnet, or --force."
        )

    cases = prepare_windows()
    calibration = "--calibration" in sys.argv
    if calibration:
        cases = [case for case in cases if case["start_line"] == 900]
    models = ["claude-haiku-4-5"] if calibration else MODELS
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    records: list[dict[str, Any]] = (
        json.loads(JSON_PATH.read_text(encoding="utf-8"))
        if (retry_errors or rerun_sonnet) and JSON_PATH.is_file()
        else []
    )
    retry_keys = {
        (record["language"], record["start_line"], record["model"])
        for record in records
        if record["status"] == "error"
    }
    write_json(records)
    client = anthropic.Anthropic(api_key=key)

    for case in cases:
        image_data = base64.b64encode(case["image"].read_bytes()).decode("ascii")
        for model in models:
            record_key = (case["language"], case["start_line"], model)
            if retry_errors and record_key not in retry_keys:
                continue
            if rerun_sonnet and model != "claude-sonnet-5":
                continue
            records = [
                record
                for record in records
                if (
                    record["language"],
                    record["start_line"],
                    record["model"],
                )
                != record_key
            ]
            base_record = {
                "language": case["language"],
                "start_line": case["start_line"],
                "end_line": case["end_line"],
                "model": model,
            }
            try:
                response = client.messages.create(
                    model=model,
                    max_tokens=4096,
                    thinking={"type": "disabled"},
                    messages=[
                        {
                            "role": "user",
                            "content": [
                                {
                                    "type": "image",
                                    "source": {
                                        "type": "base64",
                                        "media_type": "image/png",
                                        "data": image_data,
                                    },
                                },
                                {"type": "text", "text": PROMPT},
                            ],
                        }
                    ],
                )
                transcription = extract_code(
                    "".join(
                        block.text for block in response.content if block.type == "text"
                    )
                )
                record = {
                    **base_record,
                    "status": (
                        "ok"
                        if transcription and response.stop_reason != "max_tokens"
                        else "incomplete"
                    ),
                    "input_tokens": response.usage.input_tokens,
                    "output_tokens": response.usage.output_tokens,
                    "stop_reason": response.stop_reason,
                    **metrics(case["expected"], transcription),
                    "transcription": transcription,
                }
                print(
                    f"{case['language']}/{case['start_line']}/{model}: "
                    f"chars={record['character_similarity']:.1%}, "
                    f"indent={record['aligned_line_indentation_accuracy']:.1%}"
                )
            except anthropic.AuthenticationError as error:
                raise SystemExit(f"Anthropic authentication failed: {error}") from error
            except anthropic.APIError as error:
                record = {**base_record, "status": "error", "error": str(error)}
                print(
                    f"{case['language']}/{case['start_line']}/{model} failed: {error}"
                )
            records.append(record)
            write_json(records)

    write_csv(records)
    write_report(records)
    print(f"Wrote fidelity results to {RESULTS_DIR}")


if __name__ == "__main__":
    main()

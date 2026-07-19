import argparse
import base64
import csv
import json
import os
from pathlib import Path
import sys
from typing import Any

import anthropic

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from config import (  # noqa: E402
    ANTHROPIC_MODELS as MODELS,
    LANGUAGE_CONFIG,
    LANGUAGES,
    LINE_COUNTS,
)

PROMPT = "Summarize what this code does in one sentence."
RESULTS_DIR = ROOT / "results" / "anthropic"
JSON_PATH = RESULTS_DIR / "token_results.json"
CSV_PATH = RESULTS_DIR / "token_results.csv"
REPORT_PATH = RESULTS_DIR / "RESULTS.md"


def api_key() -> str | None:
    if value := os.environ.get("ANTHROPIC_API_KEY"):
        return value
    env_file = ROOT / ".env"
    if not env_file.is_file():
        return None
    for raw_line in env_file.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if line.startswith("export "):
            line = line.removeprefix("export ").lstrip()
        name, separator, value = line.partition("=")
        if separator and name.strip() == "ANTHROPIC_API_KEY":
            return value.strip().strip("\"'")
    return None


def write_json(records: list[dict[str, Any]]) -> None:
    temporary = JSON_PATH.with_suffix(".json.tmp")
    temporary.write_text(json.dumps(records, indent=2) + "\n", encoding="utf-8")
    temporary.replace(JSON_PATH)


def text_content(code: str) -> list[dict[str, Any]]:
    return [
        {"type": "text", "text": code},
        {"type": "text", "text": PROMPT},
    ]


def image_content(paths: list[Path]) -> list[dict[str, Any]]:
    blocks: list[dict[str, Any]] = []
    for path in paths:
        blocks.append(
            {
                "type": "image",
                "source": {
                    "type": "base64",
                    "media_type": "image/png",
                    "data": base64.b64encode(path.read_bytes()).decode("ascii"),
                },
            }
        )
    blocks.append({"type": "text", "text": PROMPT})
    return blocks


def is_unavailable(error: anthropic.APIStatusError) -> bool:
    message = str(error).lower()
    return error.status_code in {403, 404} or (
        error.status_code == 400
        and any(word in message for word in ("model", "unavailable", "not found"))
    )


def print_summary(model: str, records: list[dict[str, Any]]) -> None:
    successful = [
        record
        for record in records
        if record["model"] == model and record["status"] == "ok"
    ]
    print(
        f"Summary {model}: {len(successful)} successful calls, "
        f"{sum(record['input_tokens'] for record in successful)} input tokens, "
        f"{sum(record['output_tokens'] for record in successful)} output tokens"
    )


def paired_rows(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    successful = {
        (
            record["language"],
            record["line_count"],
            record["model"],
            record["mode"],
        ): record
        for record in records
        if record["status"] == "ok"
    }
    rows = []
    for language in LANGUAGES:
        for model in MODELS:
            for line_count in LINE_COUNTS:
                text = successful.get((language, line_count, model, "text"))
                image = successful.get((language, line_count, model, "image"))
                if not text or not image:
                    continue
                if text["input_tokens"] <= 0:
                    raise ValueError(
                        f"Non-positive text input tokens for "
                        f"{language}/{line_count}/{model}"
                    )
                rows.append(
                    {
                        "language": language,
                        "model": model,
                        "line_count": line_count,
                        "text_input_tokens": text["input_tokens"],
                        "text_output_tokens": text["output_tokens"],
                        "image_input_tokens": image["input_tokens"],
                        "image_output_tokens": image["output_tokens"],
                        "image_ratio": image["input_tokens"] / text["input_tokens"],
                    }
                )
    return rows


def write_csv(rows: list[dict[str, Any]]) -> None:
    fields = [
        "language",
        "model",
        "line_count",
        "text_input_tokens",
        "text_output_tokens",
        "image_input_tokens",
        "image_output_tokens",
        "image_ratio",
    ]
    with CSV_PATH.open("w", newline="", encoding="utf-8") as output:
        writer = csv.DictWriter(output, fieldnames=fields)
        writer.writeheader()
        for row in rows:
            writer.writerow({**row, "image_ratio": f"{row['image_ratio']:.4f}"})


def write_report(rows: list[dict[str, Any]]) -> None:
    ratios = {
        (row["language"], row["model"], row["line_count"]): row["image_ratio"]
        for row in rows
    }
    lines = [
        "# Text vs Compact-Image Token Cost",
        "",
        "Actual Anthropic API-reported input-token measurements. Images use the "
        "compact-indent representation documented in the README.",
        "",
    ]
    for language in LANGUAGES:
        lines.extend(
            [
                f"## {language.title()}",
                "",
                "| Model | "
                + " | ".join(f"{count} lines" for count in LINE_COUNTS)
                + " |",
                "|---|" + "|".join("---:" for _ in LINE_COUNTS) + "|",
            ]
        )
        for model in MODELS:
            values = [ratios.get((language, model, count)) for count in LINE_COUNTS]
            lines.append(
                f"| {model} | "
                + " | ".join(
                    "—" if value is None else f"{value:.2f}×" for value in values
                )
                + " |"
            )

        language_ratios = [
            row["image_ratio"] for row in rows if row["language"] == language
        ]
        lines.append("")
        if language_ratios:
            mean = sum(language_ratios) / len(language_ratios)
            relation = (
                "near cost parity"
                if 0.8 <= mean <= 1.2
                else "lower cost than text"
                if mean < 0.8
                else "higher cost than text"
            )
            lines.append(
                f"Dense-image rendering averaged {mean:.2f}× the text input "
                f"tokens, so this run was {relation}. Observed ratios ranged "
                f"from {min(language_ratios):.2f}× to "
                f"{max(language_ratios):.2f}× across available models and "
                "sizes, showing how much the ratio varied in this run. "
                "Each size uses only one snippet (n=1), so this quick pilot is "
                "too small to trust strongly."
            )
        else:
            lines.append(
                "No complete text/image pairs were measured, so no conclusion "
                "can be drawn. Each size is designed to use only one snippet "
                "(n=1), making this a quick pilot rather than a rigorous study."
            )
        lines.append("")

    lines.extend(
        [
            "## Next steps",
            "",
            "Validate coding-task quality and sample multiple files per language "
            "before treating these pilot ratios as general results.",
            "",
        ]
    )
    REPORT_PATH.write_text("\n".join(lines), encoding="utf-8")


def self_check() -> None:
    sample = [
        {
            "language": "python",
            "line_count": 20,
            "model": MODELS[0],
            "mode": "text",
            "status": "ok",
            "input_tokens": 100,
            "output_tokens": 5,
        },
        {
            "language": "python",
            "line_count": 20,
            "model": MODELS[0],
            "mode": "image",
            "status": "ok",
            "input_tokens": 50,
            "output_tokens": 5,
        },
    ]
    rows = paired_rows(sample)
    assert len(rows) == 1 and rows[0]["image_ratio"] == 0.5
    print("Self-check passed")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--self-check",
        action="store_true",
        help="check result pairing without API calls",
    )
    parser.add_argument(
        "--resume",
        action="store_true",
        help="continue an incremental run without repeating successful calls",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="replace existing results instead of resuming them",
    )
    args = parser.parse_args()
    if args.self_check:
        self_check()
        return
    if JSON_PATH.is_file() and not (args.resume or args.force):
        raise SystemExit(
            f"{JSON_PATH.relative_to(ROOT)} already exists; "
            "use --resume to continue or --force to replace it."
        )

    key = api_key()
    if not key:
        raise SystemExit(
            "ANTHROPIC_API_KEY is missing from the environment or .env; "
            "results were not changed."
        )

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    records: list[dict[str, Any]] = (
        json.loads(JSON_PATH.read_text(encoding="utf-8"))
        if args.resume and JSON_PATH.is_file()
        else []
    )
    attempted = {
        (
            record["language"],
            record["line_count"],
            record["model"],
            record["mode"],
        )
        for record in records
        if record["status"] == "ok"
    }
    write_json(records)
    client = anthropic.Anthropic(api_key=key)
    unavailable_models = {
        record["model"] for record in records if record.get("model_unavailable", False)
    }

    for language in LANGUAGES:
        extension = LANGUAGE_CONFIG[language]["extension"]
        for line_count in LINE_COUNTS:
            snippet = ROOT / "corpus" / language / f"snippet_{line_count}.{extension}"
            if not snippet.is_file():
                raise SystemExit(
                    f"Missing {snippet.relative_to(ROOT)}; fetch the corpus first"
                )
            code = snippet.read_text(encoding="utf-8")
            render_dir = ROOT / "renders" / language / f"snippet_{line_count}"
            pages = sorted(
                render_dir.glob("page_*.png"),
                key=lambda path: int(path.stem.removeprefix("page_")),
            )
            if not pages:
                raise SystemExit(
                    f"Missing PNGs in {render_dir.relative_to(ROOT)}; render first"
                )

            for model in MODELS:
                if model in unavailable_models:
                    print(f"Skipping unavailable model {model}")
                    continue
                for mode, content in (
                    ("text", text_content(code)),
                    ("image", image_content(pages)),
                ):
                    call_key = (language, line_count, model, mode)
                    if call_key in attempted:
                        print(
                            f"Skipping completed {language}/{line_count}/{model}/{mode}"
                        )
                        continue
                    records = [
                        record
                        for record in records
                        if (
                            record["language"],
                            record["line_count"],
                            record["model"],
                            record["mode"],
                        )
                        != call_key
                    ]
                    base_record = {
                        "language": language,
                        "line_count": line_count,
                        "model": model,
                        "mode": mode,
                    }
                    try:
                        response = client.messages.create(
                            model=model,
                            max_tokens=1,
                            messages=[{"role": "user", "content": content}],
                        )
                    except anthropic.AuthenticationError as error:
                        raise SystemExit(
                            f"Anthropic authentication failed: {error}"
                        ) from error
                    except anthropic.APIStatusError as error:
                        if error.status_code == 429 or error.status_code >= 500:
                            raise SystemExit(
                                f"Anthropic returned HTTP {error.status_code}; "
                                "resume later to avoid repeated failures"
                            ) from error
                        record = {
                            **base_record,
                            "status": "error",
                            "error": str(error),
                            "status_code": error.status_code,
                            "model_unavailable": is_unavailable(error),
                        }
                        records.append(record)
                        attempted.add(call_key)
                        write_json(records)
                        print(f"Failed {language}/{line_count}/{model}/{mode}: {error}")
                        if record["model_unavailable"]:
                            unavailable_models.add(model)
                            print(
                                f"Marking {model} unavailable for the rest of this run"
                            )
                        print_summary(model, records)
                        break
                    except anthropic.APIError as error:
                        records.append(
                            {**base_record, "status": "error", "error": str(error)}
                        )
                        attempted.add(call_key)
                        write_json(records)
                        print(f"Failed {language}/{line_count}/{model}/{mode}: {error}")
                        print_summary(model, records)
                        continue

                    records.append(
                        {
                            **base_record,
                            "status": "ok",
                            "input_tokens": response.usage.input_tokens,
                            "output_tokens": response.usage.output_tokens,
                        }
                    )
                    attempted.add(call_key)
                    write_json(records)
                    print(
                        f"{language}/{line_count}/{model}/{mode}: "
                        f"{response.usage.input_tokens} input, "
                        f"{response.usage.output_tokens} output"
                    )
                    print_summary(model, records)

    rows = paired_rows(records)
    write_csv(rows)
    write_report(rows)
    print(f"Wrote {JSON_PATH}, {CSV_PATH}, and {REPORT_PATH}")


if __name__ == "__main__":
    main()

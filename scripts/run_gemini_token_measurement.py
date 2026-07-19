import argparse
import csv
import json
import os
from pathlib import Path
import sys
import time
from typing import Any

from google import genai
from google.genai import errors, types

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from config import GEMINI_MODELS, LANGUAGE_CONFIG, LANGUAGES, LINE_COUNTS  # noqa: E402

PROMPT = "Summarize what this code does in one sentence."
RESULTS_DIR = ROOT / "results" / "gemini"
JSON_PATH = RESULTS_DIR / "token_results.json"
CSV_PATH = RESULTS_DIR / "token_results.csv"
REPORT_PATH = RESULTS_DIR / "RESULTS.md"
REQUEST_DELAY_SECONDS = 8


def api_key() -> str | None:
    if value := os.environ.get("GEMINI_API_KEY"):
        return value
    env_file = ROOT / ".env"
    if not env_file.is_file():
        return None
    for raw_line in env_file.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if line.startswith("export "):
            line = line.removeprefix("export ").lstrip()
        name, separator, value = line.partition("=")
        if separator and name.strip() == "GEMINI_API_KEY":
            return value.strip().strip("\"'")
    return None


def write_json(records: list[dict[str, Any]]) -> None:
    temporary = JSON_PATH.with_suffix(".json.tmp")
    temporary.write_text(json.dumps(records, indent=2) + "\n", encoding="utf-8")
    temporary.replace(JSON_PATH)


def text_content(code: str) -> list[types.Part]:
    return [types.Part.from_text(text=code), types.Part.from_text(text=PROMPT)]


def image_content(paths: list[Path]) -> list[types.Part]:
    return [
        *[
            types.Part.from_bytes(data=path.read_bytes(), mime_type="image/png")
            for path in paths
        ],
        types.Part.from_text(text=PROMPT),
    ]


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
        for model in GEMINI_MODELS:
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


def write_outputs(records: list[dict[str, Any]]) -> None:
    rows = paired_rows(records)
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

    ratios = {
        (row["language"], row["model"], row["line_count"]): row["image_ratio"]
        for row in rows
    }
    lines = [
        "# Vertex AI Gemini Text vs Compact-Image Token Cost",
        "",
        "Actual Vertex AI Gemini API-reported prompt-token measurements using the "
        "compact-indent representation.",
        "",
    ]
    unavailable = sorted(
        {
            record["model"]
            for record in records
            if record["status"] == "error"
            and record.get("status_code") in {400, 403, 404}
        }
    )
    if unavailable:
        lines.extend(
            [
                "Partial run: "
                + ", ".join(unavailable)
                + " were unavailable in the configured Vertex AI region.",
                "",
            ]
        )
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
        for model in GEMINI_MODELS:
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
            lines.append(
                f"Mean image/text ratio: "
                f"{sum(language_ratios) / len(language_ratios):.2f}×; range "
                f"{min(language_ratios):.2f}×–{max(language_ratios):.2f}×. "
                "Each size uses one nested prefix snippet (n=1)."
            )
        else:
            lines.append("No complete text/image pairs were measured.")
        lines.append("")
    REPORT_PATH.write_text("\n".join(lines), encoding="utf-8")


def self_check() -> None:
    sample = [
        {
            "language": "python",
            "line_count": 20,
            "model": GEMINI_MODELS[0],
            "mode": "text",
            "status": "ok",
            "input_tokens": 100,
            "output_tokens": 1,
        },
        {
            "language": "python",
            "line_count": 20,
            "model": GEMINI_MODELS[0],
            "mode": "image",
            "status": "ok",
            "input_tokens": 50,
            "output_tokens": 1,
        },
    ]
    rows = paired_rows(sample)
    assert len(rows) == 1 and rows[0]["image_ratio"] == 0.5
    print("Gemini self-check passed")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--self-check", action="store_true")
    parser.add_argument(
        "--resume",
        action="store_true",
        help="continue without repeating successful calls",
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
            "GEMINI_API_KEY is missing from the environment or .env; "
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
    client = genai.Client(
        vertexai=True,
        api_key=key,
        http_options=types.HttpOptions(
            retry_options=types.HttpRetryOptions(attempts=1)
        ),
    )
    unavailable_models = {
        record["model"]
        for record in records
        if record["status"] == "error" and record.get("status_code") in {400, 403, 404}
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

            for model in GEMINI_MODELS:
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
                        response = client.models.generate_content(
                            model=model,
                            contents=content,
                            config=types.GenerateContentConfig(max_output_tokens=16),
                        )
                        usage = response.usage_metadata
                        record = {
                            **base_record,
                            "status": "ok",
                            "input_tokens": usage.prompt_token_count,
                            "output_tokens": (usage.candidates_token_count or 0)
                            + (usage.thoughts_token_count or 0),
                        }
                        print(
                            f"{language}/{line_count}/{model}/{mode}: "
                            f"{record['input_tokens']} input, "
                            f"{record['output_tokens']} output"
                        )
                    except errors.APIError as error:
                        if error.code == 429 or error.code >= 500:
                            raise SystemExit(
                                f"Gemini returned HTTP {error.code}; "
                                "resume later to avoid repeated failures"
                            ) from error
                        record = {
                            **base_record,
                            "status": "error",
                            "status_code": error.code,
                            "error": str(error),
                        }
                        if error.code in {400, 403, 404}:
                            unavailable_models.add(model)
                            print(f"Marking {model} unavailable for this run")
                        print(f"{language}/{line_count}/{model}/{mode} failed: {error}")
                    records.append(record)
                    attempted.add(call_key)
                    write_json(records)
                    if model in unavailable_models:
                        break
                    time.sleep(REQUEST_DELAY_SECONDS)

    write_outputs(records)
    print(f"Wrote Gemini results to {RESULTS_DIR}")


if __name__ == "__main__":
    main()

import argparse
import base64
import csv
import json
import os
from pathlib import Path
import sys
from typing import Any

import openai

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from config import (  # noqa: E402
    LANGUAGE_CONFIG,
    LANGUAGES,
    LINE_COUNTS,
    OPENAI_MODELS,
)

PROMPT = "Summarize what this code does in one sentence."
RESULTS_DIR = ROOT / "results" / "openai"
JSON_PATH = RESULTS_DIR / "token_results.json"
CSV_PATH = RESULTS_DIR / "token_results.csv"
REPORT_PATH = RESULTS_DIR / "RESULTS.md"


def api_key() -> str | None:
    if value := os.environ.get("OPENAI_API_KEY"):
        return value
    env_file = ROOT / ".env"
    if not env_file.is_file():
        return None
    for raw_line in env_file.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if line.startswith("export "):
            line = line.removeprefix("export ").lstrip()
        name, separator, value = line.partition("=")
        if separator and name.strip() == "OPENAI_API_KEY":
            return value.strip().strip("\"'")
    return None


def write_json(records: list[dict[str, Any]]) -> None:
    temporary = JSON_PATH.with_suffix(".json.tmp")
    temporary.write_text(json.dumps(records, indent=2) + "\n", encoding="utf-8")
    temporary.replace(JSON_PATH)


def text_content(code: str) -> list[dict[str, Any]]:
    return [
        {"type": "input_text", "text": code},
        {"type": "input_text", "text": PROMPT},
    ]


def image_content(paths: list[Path]) -> list[dict[str, Any]]:
    blocks: list[dict[str, Any]] = []
    for path in paths:
        data = base64.b64encode(path.read_bytes()).decode("ascii")
        blocks.append(
            {
                "type": "input_image",
                "detail": "high",
                "image_url": f"data:image/png;base64,{data}",
            }
        )
    blocks.append({"type": "input_text", "text": PROMPT})
    return blocks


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
        for model in OPENAI_MODELS:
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
        "# OpenAI Text vs Compact-Image Token Cost",
        "",
        "Actual OpenAI Responses API-reported input-token measurements. Images "
        "use high detail and the compact-indent representation.",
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
        for model in OPENAI_MODELS:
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
            "model": OPENAI_MODELS[0],
            "mode": "text",
            "status": "ok",
            "input_tokens": 100,
            "output_tokens": 1,
        },
        {
            "language": "python",
            "line_count": 20,
            "model": OPENAI_MODELS[0],
            "mode": "image",
            "status": "ok",
            "input_tokens": 50,
            "output_tokens": 1,
        },
    ]
    rows = paired_rows(sample)
    assert len(rows) == 1 and rows[0]["image_ratio"] == 0.5
    print("OpenAI self-check passed")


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
            "OPENAI_API_KEY is missing from the environment or .env; "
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
    client = openai.OpenAI(api_key=key, max_retries=0)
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

            for model in OPENAI_MODELS:
                if model in unavailable_models:
                    print(f"Skipping unavailable model {model}")
                    continue
                reasoning_effort = "low" if model == "gpt-5.3-codex" else "none"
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
                        response = client.responses.create(
                            model=model,
                            input=[{"role": "user", "content": content}],
                            reasoning={"effort": reasoning_effort},
                            max_output_tokens=16,
                        )
                        record = {
                            **base_record,
                            "status": "ok",
                            "input_tokens": response.usage.input_tokens,
                            "output_tokens": response.usage.output_tokens,
                        }
                        print(
                            f"{language}/{line_count}/{model}/{mode}: "
                            f"{response.usage.input_tokens} input, "
                            f"{response.usage.output_tokens} output"
                        )
                    except openai.AuthenticationError as error:
                        raise SystemExit("OpenAI rejected OPENAI_API_KEY") from error
                    except openai.APIStatusError as error:
                        if error.status_code == 429 or error.status_code >= 500:
                            raise SystemExit(
                                f"OpenAI returned HTTP {error.status_code}; "
                                "stop and resume later to avoid repeated failures"
                            ) from error
                        record = {
                            **base_record,
                            "status": "error",
                            "status_code": error.status_code,
                            "error": str(error),
                            "model_unavailable": error.status_code in {400, 403, 404},
                        }
                        if record["model_unavailable"]:
                            unavailable_models.add(model)
                            print(f"Marking {model} unavailable for this run")
                        print(f"{language}/{line_count}/{model}/{mode} failed: {error}")
                    except openai.APIError as error:
                        record = {
                            **base_record,
                            "status": "error",
                            "error": str(error),
                        }
                        print(f"{language}/{line_count}/{model}/{mode} failed: {error}")
                    records.append(record)
                    attempted.add(call_key)
                    write_json(records)
                    if model in unavailable_models:
                        break

    rows = paired_rows(records)
    write_csv(rows)
    write_report(rows)
    print(f"Wrote OpenAI results to {RESULTS_DIR}")


if __name__ == "__main__":
    main()

import csv
import json
import math
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from config import ANTHROPIC_MODELS, GEMINI_MODELS, OPENAI_MODELS  # noqa: E402

PROVIDERS = {
    "anthropic": ANTHROPIC_MODELS,
    "openai": OPENAI_MODELS,
    "gemini": GEMINI_MODELS,
}


def main() -> None:
    for provider, models in PROVIDERS.items():
        results_dir = ROOT / "results" / provider
        records = json.loads(
            (results_dir / "token_results.json").read_text(encoding="utf-8")
        )
        keys = [
            (
                record["language"],
                record["line_count"],
                record["model"],
                record["mode"],
            )
            for record in records
        ]
        assert len(keys) == len(set(keys)), f"{provider}: duplicate result keys"
        assert all(record["model"] in models for record in records), (
            f"{provider}: unknown model"
        )

        successful = {
            key: record
            for key, record in zip(keys, records, strict=True)
            if record["status"] == "ok"
        }
        rows = list(
            csv.DictReader((results_dir / "token_results.csv").open(encoding="utf-8"))
        )
        assert rows, f"{provider}: no complete result pairs"
        for row in rows:
            key = (row["language"], int(row["line_count"]), row["model"])
            text = successful[key + ("text",)]
            image = successful[key + ("image",)]
            ratio = image["input_tokens"] / text["input_tokens"]
            assert int(row["text_input_tokens"]) == text["input_tokens"]
            assert int(row["image_input_tokens"]) == image["input_tokens"]
            assert math.isclose(float(row["image_ratio"]), ratio, abs_tol=0.00005)

        text_total = sum(int(row["text_input_tokens"]) for row in rows)
        image_total = sum(int(row["image_input_tokens"]) for row in rows)
        savings = 1 - image_total / text_total
        print(
            f"{provider}: {len(records)} records, {len(rows)} pairs, "
            f"{savings:.1%} weighted savings"
        )


if __name__ == "__main__":
    main()

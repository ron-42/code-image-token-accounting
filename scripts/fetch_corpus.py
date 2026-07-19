from pathlib import Path
import sys

import requests

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from config import LANGUAGE_CONFIG, LANGUAGES, LINE_COUNTS  # noqa: E402


def main() -> None:
    for language in LANGUAGES:
        try:
            config = LANGUAGE_CONFIG[language]
        except KeyError as error:
            raise SystemExit(f"No LANGUAGE_CONFIG entry for {language!r}") from error

        response = requests.get(config["source_url"], timeout=30)
        response.raise_for_status()
        source_lines = response.text.splitlines()
        required_lines = max(LINE_COUNTS)
        if len(source_lines) < required_lines:
            raise RuntimeError(
                f"{language} source has {len(source_lines)} lines; "
                f"{required_lines} required"
            )

        output_dir = ROOT / "corpus" / language
        output_dir.mkdir(parents=True, exist_ok=True)
        for line_count in LINE_COUNTS:
            output = output_dir / f"snippet_{line_count}.{config['extension']}"
            output.write_text(
                "\n".join(source_lines[:line_count]) + "\n", encoding="utf-8"
            )
            print(f"Wrote {output.relative_to(ROOT)} ({line_count} lines)")


if __name__ == "__main__":
    main()

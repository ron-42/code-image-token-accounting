from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from config import LANGUAGE_CONFIG, LANGUAGES, LINE_COUNTS  # noqa: E402


def main() -> None:
    render_script = ROOT / "scripts" / "render.js"
    for language in LANGUAGES:
        try:
            extension = LANGUAGE_CONFIG[language]["extension"]
        except KeyError as error:
            raise SystemExit(f"No LANGUAGE_CONFIG entry for {language!r}") from error

        for line_count in LINE_COUNTS:
            snippet = ROOT / "corpus" / language / (f"snippet_{line_count}.{extension}")
            if not snippet.is_file():
                raise SystemExit(
                    f"Missing {snippet.relative_to(ROOT)}; run fetch_corpus.py first"
                )
            output_dir = ROOT / "renders" / language / f"snippet_{line_count}"
            try:
                command = ["node", str(render_script), str(snippet), str(output_dir)]
                completed = subprocess.run(
                    command,
                    check=True,
                    capture_output=True,
                    text=True,
                    cwd=ROOT,
                )
            except FileNotFoundError as error:
                raise SystemExit(
                    "Node.js is unavailable; install Node.js 18 or newer"
                ) from error
            except subprocess.CalledProcessError as error:
                message = error.stderr.strip() or error.stdout.strip()
                raise SystemExit(
                    f"Rendering {snippet.relative_to(ROOT)} failed:\n{message}"
                ) from error
            print(f"Rendered {snippet.relative_to(ROOT)}: {completed.stdout.strip()}")


if __name__ == "__main__":
    main()

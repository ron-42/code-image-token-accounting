LANGUAGES = ["python", "javascript", "rust", "go", "java"]
LINE_COUNTS = [20, 50, 100, 200, 400, 800, 1200, 1600, 2000]
ANTHROPIC_MODELS = [
    "claude-haiku-4-5",
    "claude-sonnet-5",
    "claude-opus-4-8",
    "claude-fable-5",
]
OPENAI_MODELS = [
    "gpt-5.6-sol",
    "gpt-5.5",
    "gpt-5.4",
    "gpt-5.6-terra",
    "gpt-5.6-luna",
    "gpt-5.3-codex",
]
GEMINI_MODELS = [
    "gemini-3-flash-preview",
    "gemini-3.1-pro-preview",
    "gemini-3.5-flash",
    "gemini-3.1-flash-lite",
    "gemini-2.5-pro",
    "gemini-2.5-flash",
    "gemini-2.5-flash-lite",
]

LANGUAGE_CONFIG = {
    "python": {
        "extension": "py",
        "source_url": "https://raw.githubusercontent.com/python/cpython/223cbffca6df7e4c8c77b360a4e6ba0472255643/Lib/asyncio/base_events.py",
        "license": "PSF-2.0",
    },
    "javascript": {
        "extension": "js",
        "source_url": "https://raw.githubusercontent.com/lodash/lodash/f299b52f39486275a9e6483b60a410e06520c538/lodash.js",
        "license": "MIT",
    },
    "rust": {
        "extension": "rs",
        "source_url": "https://raw.githubusercontent.com/rust-lang/rust/c904ba32e22c9d6fd31140b4283c5cc6c6b2fb5c/compiler/rustc_parse/src/parser/expr.rs",
        "license": "Apache-2.0 OR MIT",
    },
    "go": {
        "extension": "go",
        "source_url": "https://raw.githubusercontent.com/golang/go/e59fbed6bc5136c240d4ba6a67200d652736cd87/src/net/http/server.go",
        "license": "BSD-3-Clause",
    },
    "java": {
        "extension": "java",
        "source_url": "https://raw.githubusercontent.com/google/guava/a243588b4a99d2ad2546e7b47d490053a8c686b7/guava/src/com/google/common/cache/LocalCache.java",
        "license": "Apache-2.0",
    },
}

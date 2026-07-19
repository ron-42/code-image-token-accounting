# Text vs Compact-Image Token Cost

Actual Anthropic API-reported input-token measurements. Images use the compact-indent representation documented in the README.

## Python

| Model | 20 lines | 50 lines | 100 lines | 200 lines | 400 lines | 800 lines | 1200 lines | 1600 lines | 2000 lines |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| claude-haiku-4-5 | 0.70× | 0.42× | 0.27× | 0.21× | 0.18× | 0.17× | 0.17× | 0.17× | 0.17× |
| claude-sonnet-5 | 0.51× | 0.31× | 0.19× | 0.16× | 0.14× | 0.13× | 0.14× | 0.13× | 0.13× |
| claude-opus-4-8 | 0.51× | 0.31× | 0.19× | 0.16× | 0.14× | 0.13× | 0.14× | 0.13× | 0.13× |
| claude-fable-5 | 0.51× | 0.31× | 0.19× | 0.16× | 0.14× | 0.13× | 0.14× | 0.13× | 0.13× |

Dense-image rendering averaged 0.22× the text input tokens, so this run was lower cost than text. Observed ratios ranged from 0.13× to 0.70× across available models and sizes, showing how much the ratio varied in this run. Each size uses only one snippet (n=1), so this quick pilot is too small to trust strongly.

## Javascript

| Model | 20 lines | 50 lines | 100 lines | 200 lines | 400 lines | 800 lines | 1200 lines | 1600 lines | 2000 lines |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| claude-haiku-4-5 | 0.61× | 0.22× | 0.21× | 0.16× | 0.13× | 0.14× | 0.15× | 0.15× | 0.15× |
| claude-sonnet-5 | 0.45× | 0.15× | 0.14× | 0.11× | 0.10× | 0.11× | 0.12× | 0.12× | 0.12× |
| claude-opus-4-8 | 0.45× | 0.15× | 0.14× | 0.11× | 0.10× | 0.11× | 0.12× | 0.12× | 0.12× |
| claude-fable-5 | 0.45× | 0.15× | 0.14× | 0.11× | 0.10× | 0.11× | 0.12× | 0.12× | 0.12× |

Dense-image rendering averaged 0.17× the text input tokens, so this run was lower cost than text. Observed ratios ranged from 0.10× to 0.61× across available models and sizes, showing how much the ratio varied in this run. Each size uses only one snippet (n=1), so this quick pilot is too small to trust strongly.

## Rust

| Model | 20 lines | 50 lines | 100 lines | 200 lines | 400 lines | 800 lines | 1200 lines | 1600 lines | 2000 lines |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| claude-haiku-4-5 | 0.32× | 0.22× | 0.16× | 0.17× | 0.15× | 0.14× | 0.14× | 0.14× | 0.14× |
| claude-sonnet-5 | 0.25× | 0.16× | 0.12× | 0.13× | 0.12× | 0.11× | 0.11× | 0.11× | 0.11× |
| claude-opus-4-8 | 0.25× | 0.16× | 0.12× | 0.13× | 0.12× | 0.11× | 0.11× | 0.11× | 0.11× |
| claude-fable-5 | 0.25× | 0.16× | 0.12× | 0.13× | 0.12× | 0.11× | 0.11× | 0.11× | 0.11× |

Dense-image rendering averaged 0.15× the text input tokens, so this run was lower cost than text. Observed ratios ranged from 0.11× to 0.32× across available models and sizes, showing how much the ratio varied in this run. Each size uses only one snippet (n=1), so this quick pilot is too small to trust strongly.

## Go

| Model | 20 lines | 50 lines | 100 lines | 200 lines | 400 lines | 800 lines | 1200 lines | 1600 lines | 2000 lines |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| claude-haiku-4-5 | 0.52× | 0.34× | 0.25× | 0.21× | 0.19× | 0.19× | 0.18× | 0.18× | 0.18× |
| claude-sonnet-5 | 0.43× | 0.27× | 0.19× | 0.16× | 0.15× | 0.15× | 0.14× | 0.14× | 0.14× |
| claude-opus-4-8 | 0.43× | 0.27× | 0.19× | 0.16× | 0.15× | 0.15× | 0.14× | 0.14× | 0.14× |
| claude-fable-5 | 0.43× | 0.27× | 0.19× | 0.16× | 0.15× | 0.15× | 0.14× | 0.14× | 0.14× |

Dense-image rendering averaged 0.21× the text input tokens, so this run was lower cost than text. Observed ratios ranged from 0.14× to 0.52× across available models and sizes, showing how much the ratio varied in this run. Each size uses only one snippet (n=1), so this quick pilot is too small to trust strongly.

## Java

| Model | 20 lines | 50 lines | 100 lines | 200 lines | 400 lines | 800 lines | 1200 lines | 1600 lines | 2000 lines |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| claude-haiku-4-5 | 0.50× | 0.25× | 0.22× | 0.21× | 0.19× | 0.17× | 0.17× | 0.17× | 0.17× |
| claude-sonnet-5 | 0.37× | 0.19× | 0.16× | 0.16× | 0.14× | 0.13× | 0.13× | 0.12× | 0.12× |
| claude-opus-4-8 | 0.37× | 0.19× | 0.16× | 0.16× | 0.14× | 0.13× | 0.13× | 0.12× | 0.12× |
| claude-fable-5 | 0.37× | 0.19× | 0.16× | 0.16× | 0.14× | 0.13× | 0.13× | 0.12× | 0.12× |

Dense-image rendering averaged 0.18× the text input tokens, so this run was lower cost than text. Observed ratios ranged from 0.12× to 0.50× across available models and sizes, showing how much the ratio varied in this run. Each size uses only one snippet (n=1), so this quick pilot is too small to trust strongly.

## Next steps

Validate coding-task quality and sample multiple files per language before treating these pilot ratios as general results.

# Vertex AI Gemini Text vs Compact-Image Token Cost

Actual Vertex AI Gemini API-reported prompt-token measurements using the compact-indent representation.

Partial run: gemini-2.5-flash-lite, gemini-2.5-pro were unavailable in the configured Vertex AI region.

## Python

| Model | 20 lines | 50 lines | 100 lines | 200 lines | 400 lines | 800 lines | 1200 lines | 1600 lines | 2000 lines |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| gemini-3-flash-preview | 5.53× | 3.34× | 1.59× | 0.70× | 0.34× | 0.15× | 0.20× | 0.15× | 0.18× |
| gemini-3.1-pro-preview | 5.53× | 3.34× | 1.59× | 0.70× | 0.34× | 0.15× | 0.20× | 0.15× | 0.18× |
| gemini-3.5-flash | 5.53× | 3.34× | 1.59× | 0.70× | 0.34× | 0.15× | 0.20× | 0.15× | 0.18× |
| gemini-3.1-flash-lite | 5.53× | 3.34× | 1.59× | 0.70× | 0.34× | 0.15× | 0.20× | 0.15× | 0.18× |
| gemini-2.5-pro | — | — | — | — | — | — | — | — | — |
| gemini-2.5-flash | 19.67× | 11.64× | 5.13× | 1.95× | 1.02× | 0.34× | 0.05× | 0.04× | 0.04× |
| gemini-2.5-flash-lite | — | — | — | — | — | — | — | — | — |

Mean image/text ratio: 1.97×; range 0.04×–19.67×. Each size uses one nested prefix snippet (n=1).

## Javascript

| Model | 20 lines | 50 lines | 100 lines | 200 lines | 400 lines | 800 lines | 1200 lines | 1600 lines | 2000 lines |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| gemini-3-flash-preview | 4.93× | 1.96× | 0.97× | 0.45× | 0.16× | 0.21× | 0.16× | 0.13× | 0.15× |
| gemini-3.1-pro-preview | 4.93× | 1.96× | 0.97× | 0.45× | 0.16× | 0.21× | 0.16× | 0.13× | 0.15× |
| gemini-3.5-flash | 4.93× | 1.96× | 0.97× | 0.45× | 0.16× | 0.21× | 0.16× | 0.13× | 0.15× |
| gemini-3.1-flash-lite | 4.93× | 1.96× | 0.97× | 0.45× | 0.16× | 0.21× | 0.16× | 0.13× | 0.15× |
| gemini-2.5-pro | — | — | — | — | — | — | — | — | — |
| gemini-2.5-flash | 17.52× | 6.14× | 2.98× | 1.10× | 0.50× | 0.05× | 0.04× | 0.03× | 0.04× |
| gemini-2.5-flash-lite | — | — | — | — | — | — | — | — | — |

Mean image/text ratio: 1.44×; range 0.03×–17.52×. Each size uses one nested prefix snippet (n=1).

## Rust

| Model | 20 lines | 50 lines | 100 lines | 200 lines | 400 lines | 800 lines | 1200 lines | 1600 lines | 2000 lines |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| gemini-3-flash-preview | 3.26× | 1.43× | 0.79× | 0.43× | 0.23× | 0.23× | 0.15× | 0.17× | 0.14× |
| gemini-3.1-pro-preview | 3.26× | 1.43× | 0.79× | 0.43× | 0.23× | 0.23× | 0.15× | 0.17× | 0.14× |
| gemini-3.5-flash | 3.26× | 1.43× | 0.79× | 0.43× | 0.23× | 0.23× | 0.15× | 0.17× | 0.14× |
| gemini-3.1-flash-lite | 3.26× | 1.43× | 0.79× | 0.43× | 0.23× | 0.23× | 0.15× | 0.17× | 0.14× |
| gemini-2.5-pro | — | — | — | — | — | — | — | — | — |
| gemini-2.5-flash | 10.38× | 4.81× | 2.64× | 0.97× | 0.70× | 0.06× | 0.04× | 0.04× | 0.03× |
| gemini-2.5-flash-lite | — | — | — | — | — | — | — | — | — |

Mean image/text ratio: 1.04×; range 0.03×–10.38×. Each size uses one nested prefix snippet (n=1).

## Go

| Model | 20 lines | 50 lines | 100 lines | 200 lines | 400 lines | 800 lines | 1200 lines | 1600 lines | 2000 lines |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| gemini-3-flash-preview | 7.57× | 2.84× | 1.15× | 0.52× | 0.27× | 0.26× | 0.19× | 0.14× | 0.17× |
| gemini-3.1-pro-preview | 7.57× | 2.84× | 1.15× | 0.52× | 0.27× | 0.26× | 0.19× | 0.14× | 0.17× |
| gemini-3.5-flash | 7.57× | 2.84× | 1.15× | 0.52× | 0.27× | 0.26× | 0.19× | 0.14× | 0.17× |
| gemini-3.1-flash-lite | 7.57× | 2.84× | 1.15× | 0.52× | 0.27× | 0.26× | 0.19× | 0.14× | 0.17× |
| gemini-2.5-pro | — | — | — | — | — | — | — | — | — |
| gemini-2.5-flash | 23.36× | 9.07× | 3.72× | 1.01× | 0.86× | 0.07× | 0.05× | 0.03× | 0.04× |
| gemini-2.5-flash-lite | — | — | — | — | — | — | — | — | — |

Mean image/text ratio: 2.01×; range 0.03×–23.36×. Each size uses one nested prefix snippet (n=1).

## Java

| Model | 20 lines | 50 lines | 100 lines | 200 lines | 400 lines | 800 lines | 1200 lines | 1600 lines | 2000 lines |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| gemini-3-flash-preview | 4.41× | 1.52× | 0.87× | 0.50× | 0.28× | 0.15× | 0.21× | 0.17× | 0.20× |
| gemini-3.1-pro-preview | 4.41× | 1.52× | 0.87× | 0.50× | 0.28× | 0.15× | 0.21× | 0.17× | 0.20× |
| gemini-3.5-flash | 4.41× | 1.52× | 0.87× | 0.50× | 0.28× | 0.15× | 0.21× | 0.17× | 0.20× |
| gemini-3.1-flash-lite | 4.41× | 1.52× | 0.87× | 0.50× | 0.28× | 0.15× | 0.21× | 0.17× | 0.20× |
| gemini-2.5-pro | — | — | — | — | — | — | — | — | — |
| gemini-2.5-flash | 14.08× | 4.90× | 2.76× | 0.93× | 0.87× | 0.31× | 0.05× | 0.04× | 0.05× |
| gemini-2.5-flash-lite | — | — | — | — | — | — | — | — | — |

Mean image/text ratio: 1.27×; range 0.04×–14.08×. Each size uses one nested prefix snippet (n=1).

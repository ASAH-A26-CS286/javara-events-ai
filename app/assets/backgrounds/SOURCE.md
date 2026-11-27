# Default backgrounds

Last step of the `/generate-image` fallback chain, used when both Gemini image
models fail. Made for the `V1_EDITORIAL_DARK` archetype (dark top area for text),
one file per ratio: `default_4x5.*`, `default_9x16.*`. Any format Pillow reads
works; keep the file name stem when replacing them (e.g. with Javara photos).

| File | Source |
| --- | --- |
| `default_4x5.jpg` | AI-generated with Google Gemini (`gemini-3.1-flash-image`) from `app/prompts/image_v1.txt` + the `V1_EDITORIAL_DARK` composition, subject "Pangan warisan Nusantara (rempah, beras warisan, dan bahan pangan lokal Indonesia)". Generated 27 Nov 2026. |
| `default_9x16.jpg` | Same as above, 9:16. Generated 27 Nov 2026. |

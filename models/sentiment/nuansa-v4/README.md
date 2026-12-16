# Sentiment model nuansa-v4 (distilled nuansa-base, QUInt8)

Candidate sentiment model served by the Rust sidecar in
`sidecar/sentiment/`. TF-IDF sentiment in main stays as fallback; this
model does not switch production traffic by itself.

## Model file (not in this repo)

`model_quint8_pc.onnx`, 111,858,979 bytes (111.9 MB), is intentionally
not committed. Where the binary lives (release asset or storage) is a
team decision. Until then, obtain the file from the team and verify:

    sha256sum model_quint8_pc.onnx
    # bb56472f61a9032e04df88cc0ac02f74ecda384f16f0704278233b8bd1bdd170

Tokenizer: `tokenizer.json` from 0xrsydn/nuansa-base revision
66f8673426f2d3375b5dd76eca32d95b8f59b7bd, SHA256
04f338dfc4a8c7d1f85141b1464d937e965bedc4dc71e6b701d6a5dd0afaccce.

Runtime also needs `libonnxruntime.so` 1.32.0 via `ORT_DYLIB_PATH`.
Full checksums, config, and metrics: `RELEASE.md` and `metrics.json`
in this folder.

## Metrics

- Eval cross-generator 300 (evaluation-only, never used for training):
  macro F1 0.8528 single-text, vs TF-IDF 0.6133
- Locked test80: macro F1 0.9124
- Per style eval300: formal 1.0, implicit 0.8222, informal 0.9167,
  negation 0.9333, sarcasm 0.4, typo_slang 0.9556
- Rust sidecar RSS 225.5 MB single, 257.4 MB batch8; latency p50
  36 ms, p95 57 ms, cold start about 0.5 s
- Fits the Cloud Run 1 vCPU / 512 MiB limit with margin
- Deploy batch1: batch8 padding drops F1 to 0.8259

All sentiment data is synthetic; no real Javara participant feedback
exists yet.

# Javara Sentiment Sidecar

Own Rust CLI for the Javara sentiment QUInt8 v4 model. Single model, no
ensemble, built to replace the ensemble-only serve mode of the upstream
nuansa CLI. Source: `javara-sentiment-sidecar.tar.gz` (213 lines of Rust
in `src/main.rs`, plus Cargo.toml and Cargo.lock).

## Design

- ort 2.0.0-rc.15 with load-dynamic, tokenizers 0.21, tiny_http 0.12
- Arena allocator off, memory pattern off, 1 intra thread, 1 inter thread
- Model logits are [negative, neutral constant -20, positive]; binary
  mapping compares index 0 vs 2, softmax over those two only
- Batch cap 8, max length 128, dynamic padding per batch

## Usage

Needs `libonnxruntime.so` (tested 1.32.0) via ORT_DYLIB_PATH, the model
`model_quint8_pc.onnx` (111.9 MB, SHA256 in sentiment-v4/RELEASE.md),
and `tokenizer.json` from 0xrsydn/nuansa-base revision 66f86734.

    cargo build --release
    ORT_DYLIB_PATH=/path/libonnxruntime.so ./javara-sentiment-sidecar predict "acaranya menyenangkan" --model model_quint8_pc.onnx --tokenizer tokenizer.json
    ORT_DYLIB_PATH=/path/libonnxruntime.so ./javara-sentiment-sidecar serve --port 8080 --model model_quint8_pc.onnx --tokenizer tokenizer.json
    ORT_DYLIB_PATH=/path/libonnxruntime.so ./javara-sentiment-sidecar bench --file texts.txt --batch 8 --model model_quint8_pc.onnx --tokenizer tokenizer.json

Serve endpoints: GET /health, POST /predict with {"text": "..."} or
{"texts": ["...", "..."]} up to 8. Response: label positive/negative,
confidence, scores {negative, positive}. Over-cap batch returns 400.

## Verified on Colab T4, 16 Dec 2026

- Binary 4.1 MB, build release clean
- Parity eval300 batch1: accuracy 0.8533, macro F1 0.8528, predicted
  positive 168, negative 132, identical to the v4 release checklist
  Rust parity run. Batch8: accuracy 0.8267, macro F1 0.8259 (padding
  effect, same direction as earlier measurements)
- Peak RSS: single 225.5 MB, batch8 257.4 MB, serve process 230 MB
  after requests. Fits Cloud Run 512 MB with margin
- Latency batch1: p50 36.27 ms, p95 57.25 ms, throughput 26.2/s.
  Batch8 throughput 22.3/s
- Cold start: model load about 430 to 444 ms, fresh process wall
  about 0.50 to 0.51 s
- Sanity: known weakness example still negative 0.5451, clear negative
  0.9104, clear positive via serve 0.9336
- Serve health, single predict, batch predict, and over-cap 400 all
  verified live

## Not run

- Cloud Run deploy itself, Docker image, FastAPI integration
- GitHub push (intentionally not pushed)
- Batch16 RSS, load test beyond eval300

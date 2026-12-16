# Javara Sentiment v4 QUInt8 Release Checklist

Date: 16 Dec 2026. Verified on Google Colab T4 session javara-check (L4 capacity HTTP 503 twice, checklist is CPU/Rust work so T4 used), session stopped after.

## Artifact

- Model: model_quint8_pc.onnx, 111,858,979 bytes (111.9 MB), dynamic QUInt8 per-channel, 3-logit wrapper [negative, neutral constant -20, positive]
- SHA256 model: bb56472f61a9032e04df88cc0ac02f74ecda384f16f0704278233b8bd1bdd170
- Tokenizer source: 0xrsydn/nuansa-base revision 66f8673426f2d3375b5dd76eca32d95b8f59b7bd
- SHA256 tokenizer.json (737,938 bytes): 04f338dfc4a8c7d1f85141b1464d937e965bedc4dc71e6b701d6a5dd0afaccce
- SHA256 tokenizer_config.json (379 bytes): 9f0c2c65a70ea18113ffa2e717103e7210ea826e7acc3442b69b346686b55a48
- SHA256 config.json (1,023 bytes): c039f88185c6658134356a9e1f844f6df11f4ac0ed6a611814ba272c7bf504e1

## Config and seed

- Dataset v4 binary balanced 1,522 rows, 761 per class: orig 320, additional remaining 672, implicit_v3 binary 180, minpair downsample 400 (100 scenarios intact)
- Teacher nuansa-large: 2 epochs, lr 1e-5, label_smoothing 0.05
- Student nuansa-base distillation: T 2.5, loss 0.5 KL + 0.5 CE, 3 epochs, lr 2e-5, batch 16, max_length 128, sample_weight orig 3x, implicit 1.5x
- Balancing/downsample seed 42 (pipeline convention; exact seed value not re-verified from training script in this checklist run)
- Eval300 ChatGPT locked, never trained on. Test80 locked synthetic.

## Metrics (recorded training run)

- Teacher eval300 macro F1 0.8666, sarcasm 0.5, implicit 0.8111
- Student fp32 eval300 macro F1 0.8633, sarcasm 0.5333, implicit 0.7778; test80 F1 0.9125
- QUInt8 eval300 macro F1 0.8561, accuracy 0.8567, formal 1.0, implicit 0.8333, informal 0.9333, negation 0.9333, sarcasm 0.4, typo_slang 0.9333

## Checklist verification (16 Dec 2026, Colab)

- ONNX Python single-text re-eval: eval300 accuracy 0.8533, macro F1 0.8528, formal 1.0 (30), implicit 0.8222 (90), informal 0.9167 (60), negation 0.9333 (45), sarcasm 0.4 (30), typo_slang 0.9556 (45). Slight difference from recorded 0.8561, consistent with single-text no-padding inference vs training-run batching.
- Locked test80 QUInt8: accuracy 0.9125, macro F1 0.9124, formal 1.0 (20), implicit 0.75 (20), informal 1.0 (20), typo_slang 0.9 (20)
- Rust parity: clone 0xrsydn/nuansa, build rust-infer release (binary 6,144,488 bytes), arena-off patch (with_memory_pattern(false), CPU EP with_arena_allocator(false)), ORT libonnxruntime 1.32.0, 1 thread. Predict batch1 on eval300: agreement with ONNX Python 300/300, Rust accuracy 0.8533, labels negative 132, neutral 0, positive 168
- Cold start: load 402.5 to 412.8 ms, wall 0.455 to 0.476 s per fresh process (3 runs)
- Latency batch1 (bench, first 50 texts): p50 38.90 ms, p95 61.52 ms, mean 40.21 ms. Throughput batch8 29.3 comments/s, batch32 27.8 comments/s
- Peak RSS arena-off 1 thread: single 224.4 MB, batch8 227.0 MB, batch32 363.7 MB. Fits Cloud Run 512 MB with margin; recommended batch default 8, max 16.
- Note: Rust bench gold macro_f1 printed 0.5618 because bench scores 3-class including neutral; binary accuracy 0.8433 in bench batch mode. Parity predict batch1 is the authoritative comparison.
- Sanity: clear positive text scored positive 0.9696. Known weakness example "acaranya seru banget materinya daging semua" still negative 0.5451.

## Not run

- L4 session (capacity 503 twice), T4 used instead
- Cloud Run deploy itself, serve-mode single-model patch, batch16 RSS (interpolated between batch8 and batch32)
- Seed value not re-verified from training script; recorded as pipeline convention 42

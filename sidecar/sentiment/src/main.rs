//! Javara sentiment sidecar: single QUInt8 ONNX model, no ensemble.
//! Logits are [negative, neutral(const -20), positive]; binary mapping
//! compares index 0 vs 2 and softmaxes over those two only.
use std::env;
use std::process::exit;
use std::sync::Mutex;
use std::time::Instant;

use ort::session::Session;
use ort::value::Tensor;
use serde::Serialize;
use tokenizers::Tokenizer;
use tiny_http::{Header, Method, Response, Server};

const MAX_BATCH: usize = 8;
const MAX_LEN: usize = 128;

#[derive(Serialize, Clone)]
struct Prediction {
    label: String,
    confidence: f32,
    scores: Scores,
}
#[derive(Serialize, Clone)]
struct Scores {
    negative: f32,
    positive: f32,
}

struct Engine {
    session: Session,
    tokenizer: Tokenizer,
    input_names: Vec<String>,
}

impl Engine {
    fn load(model: &str, tokenizer_path: &str) -> Result<Self, Box<dyn std::error::Error>> {
        let env = ort::init().with_name("javara").build()?;
        let session = Session::builder(&env)?
            .with_intra_threads(1)?
            .with_inter_threads(1)?
            .with_memory_pattern(false)?
            .with_execution_providers([
                ort::ep::CPU::default().with_arena_allocator(false).build()
            ])?
            .commit_from_file(model)?;
        let input_names = session.inputs().iter().map(|i| i.name().to_string()).collect();
        let tokenizer = Tokenizer::from_file(tokenizer_path)
            .map_err(|e| format!("tokenizer load failed: {e}"))?;
        Ok(Self { session, tokenizer, input_names })
    }

    fn predict_batch(&mut self, texts: &[String]) -> Result<Vec<Prediction>, Box<dyn std::error::Error>> {
        let encodings = self.tokenizer.encode_batch(texts.to_vec(), true)
            .map_err(|e| format!("tokenize failed: {e}"))?;
        let batch = texts.len();
        let seq = encodings.iter().map(|e| e.get_ids().len()).max().unwrap_or(0).min(MAX_LEN).max(1);
        let mut ids = vec![0i64; batch * seq];
        let mut mask = vec![0i64; batch * seq];
        for (b, enc) in encodings.iter().enumerate() {
            for (t, (&id, &m)) in enc.get_ids().iter().zip(enc.get_attention_mask()).take(seq).enumerate() {
                ids[b * seq + t] = id as i64;
                mask[b * seq + t] = m as i64;
            }
        }
        let shape = [batch, seq];
        let ids_t = Tensor::from_array((shape, ids))?;
        let mask_t = Tensor::from_array((shape, mask))?;
        let zeros_t = Tensor::from_array((shape, vec![0i64; batch * seq]))?;
        // Supply only inputs the graph declares (input_ids, attention_mask,
        // optionally token_type_ids).
        let mut inputs: Vec<(String, ort::session::SessionInputValue)> = Vec::new();
        for name in &self.input_names {
            let v: ort::session::SessionInputValue = match name.as_str() {
                "input_ids" => (&ids_t).into(),
                "attention_mask" => (&mask_t).into(),
                "token_type_ids" => (&zeros_t).into(),
                other => return Err(format!("unsupported model input: {other}").into()),
            };
            inputs.push((name.clone(), v));
        }
        let outputs = self.session.run(inputs)?;
        let logits = outputs["logits"].try_extract_tensor::<f32>()?;
        let (_shape, data) = logits;
        let mut out = Vec::with_capacity(batch);
        for b in 0..batch {
            let neg = data[b * 3];
            let pos = data[b * 3 + 2];
            let m = neg.max(pos);
            let en = (neg - m).exp();
            let ep = (pos - m).exp();
            let p_neg = en / (en + ep);
            let p_pos = ep / (en + ep);
            let (label, confidence) = if p_pos >= p_neg {
                ("positive".to_string(), p_pos)
            } else {
                ("negative".to_string(), p_neg)
            };
            out.push(Prediction { label, confidence, scores: Scores { negative: p_neg, positive: p_pos } });
        }
        Ok(out)
    }
}

fn arg(args: &[String], flag: &str, default: &str) -> String {
    args.windows(2).find(|w| w[0] == flag).map(|w| w[1].clone()).unwrap_or_else(|| default.to_string())
}

fn json_response(body: String, status: u16) -> Response<std::io::Cursor<Vec<u8>>> {
    let header = Header::from_bytes(&b"Content-Type"[..], &b"application/json"[..]).unwrap();
    Response::from_string(body).with_status_code(status).with_header(header)
}

fn serve(engine: Engine, port: u16) -> Result<(), Box<dyn std::error::Error>> {
    let server = Server::http(format!("0.0.0.0:{port}")).map_err(|e| format!("bind failed: {e}"))?;
    let engine = Mutex::new(engine);
    eprintln!("javara-sentiment-sidecar listening on 0.0.0.0:{port}");
    for mut req in server.incoming_requests() {
        let url = req.url().to_string();
        let method = req.method().clone();
        let resp = match (method, url.as_str()) {
            (Method::Get, "/health") => json_response(
                serde_json::json!({"status":"ok","model":"javara-sentiment-v4-quint8","max_batch":MAX_BATCH}).to_string(), 200),
            (Method::Post, "/predict") => {
                let mut body = String::new();
                let _ = req.as_reader().read_to_string(&mut body);
                let parsed: Result<serde_json::Value, _> = serde_json::from_str(&body);
                match parsed {
                    Ok(v) => {
                        let texts: Vec<String> = if let Some(t) = v.get("text").and_then(|x| x.as_str()) {
                            vec![t.to_string()]
                        } else if let Some(arr) = v.get("texts").and_then(|x| x.as_array()) {
                            arr.iter().filter_map(|x| x.as_str().map(|s| s.to_string())).collect()
                        } else { Vec::new() };
                        if texts.is_empty() {
                            json_response(serde_json::json!({"error":"provide text or texts"}).to_string(), 400)
                        } else if texts.len() > MAX_BATCH {
                            json_response(serde_json::json!({"error":format!("batch cap is {MAX_BATCH}")}).to_string(), 400)
                        } else {
                            match engine.lock().unwrap().predict_batch(&texts) {
                                Ok(preds) if preds.len() == 1 =>
                                    json_response(serde_json::to_string(&preds[0]).unwrap(), 200),
                                Ok(preds) =>
                                    json_response(serde_json::json!({"predictions":preds}).to_string(), 200),
                                Err(e) =>
                                    json_response(serde_json::json!({"error":e.to_string()}).to_string(), 500),
                            }
                        }
                    }
                    Err(e) => json_response(serde_json::json!({"error":e.to_string()}).to_string(), 400),
                }
            }
            _ => json_response(serde_json::json!({"error":"not found"}).to_string(), 404),
        };
        let _ = req.respond(resp);
    }
    Ok(())
}

fn main() {
    let args: Vec<String> = env::args().collect();
    let cmd = args.get(1).map(|s| s.as_str()).unwrap_or("");
    let model = arg(&args, "--model", "model_quint8_pc.onnx");
    let tokenizer = arg(&args, "--tokenizer", "tokenizer.json");
    let run = |engine: &mut Engine| -> Result<(), Box<dyn std::error::Error>> {
        match cmd {
            "predict" => {
                // predict "text" [--model ..] [--tokenizer ..]
                let text = args.get(2).cloned().unwrap_or_default();
                if text.is_empty() { return Err("usage: predict \"text\"".into()); }
                let p = engine.predict_batch(&[text])?;
                println!("{}", serde_json::to_string(&p[0])?);
            }
            "bench" => {
                // bench --file texts.txt --batch 8 : one text per line
                let file = arg(&args, "--file", "texts.txt");
                let batch: usize = arg(&args, "--batch", "1").parse().unwrap_or(1);
                let content = std::fs::read_to_string(&file)?;
                let texts: Vec<String> = content.lines().map(|s| s.to_string()).collect();
                // warmup
                let _ = engine.predict_batch(&texts[..batch.min(texts.len())])?;
                let mut lat_ms: Vec<f64> = Vec::new();
                let t0 = Instant::now();
                for chunk in texts.chunks(batch) {
                    let s = Instant::now();
                    let preds = engine.predict_batch(chunk)?;
                    lat_ms.push(s.elapsed().as_secs_f64() * 1000.0);
                    for p in &preds { println!("{}", p.label); }
                }
                let total = t0.elapsed().as_secs_f64();
                lat_ms.sort_by(|a, b| a.partial_cmp(b).unwrap());
                let pct = |q: f64| lat_ms[((lat_ms.len() as f64 * q) as usize).min(lat_ms.len() - 1)];
                eprintln!("bench batch={} n={} p50_ms={:.2} p95_ms={:.2} throughput_per_s={:.1}",
                    batch, texts.len(), pct(0.50), pct(0.95), texts.len() as f64 / total);
            }
            _ => return Err("usage: predict|serve|bench".into()),
        }
        Ok(())
    };
    let t0 = Instant::now();
    let mut engine = match Engine::load(&model, &tokenizer) {
        Ok(e) => e,
        Err(e) => { eprintln!("load failed: {e}"); exit(1); }
    };
    eprintln!("model loaded in {:.1} ms, inputs={:?}", t0.elapsed().as_secs_f64() * 1000.0, engine.input_names);
    let result = if cmd == "serve" {
        let port: u16 = arg(&args, "--port", "8080").parse().unwrap_or(8080);
        serve(engine, port)
    } else {
        run(&mut engine)
    };
    if let Err(e) = result { eprintln!("error: {e}"); exit(1); }
}

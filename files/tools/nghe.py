# Chep loi bang Whisper tren may. nghe(path_clip, path_json) -> [{"s","e","t"}]
import json, os, subprocess, time, urllib.request, zlib
import numpy as np
FF = os.path.join(os.environ.get("TT_BIN") or r"D:\Claude\installers\ffmpeg\ffmpeg-9.1-essentials_build\bin", "ffmpeg.exe")
MODEL = os.environ.get("TT_WHISPER") or r"D:\Claude\whisper"
SR = 16000

def doc_tieng(clip):
    r = subprocess.run([FF, "-v", "error", "-i", clip, "-map", "0:a:0", "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True)
    if r.returncode or not r.stdout: raise SystemExit("Clip khong co tieng hoac khong doc duoc: " + r.stderr.decode(errors="replace")[-200:])
    return np.frombuffer(r.stdout, np.float32).copy()

def _card():
    import torch
    if not torch.cuda.is_available(): return "cpu", torch.float32
    if torch.cuda.mem_get_info()[0] < 5e9:                     # nho ComfyUI nha bo nho neu no dang ranh
        try:
            q = json.load(urllib.request.urlopen("http://127.0.0.1:8188/queue", timeout=3))
            if not q["queue_running"] and not q["queue_pending"]:
                urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:8188/free", b'{"unload_models":true,"free_memory":true}', {"Content-Type": "application/json"}), timeout=10)
                for _ in range(20):
                    if torch.cuda.mem_get_info()[0] > 5e9: break
                    time.sleep(.5)
        except OSError: pass
    return ("cuda", torch.float16) if torch.cuda.mem_get_info()[0] > 2.8e9 else ("cpu", torch.float32)

_GIU = None                                                    # (pr, md, dev, dt) khi nghe nhieu clip lien (giu=True)
def tha():
    global _GIU
    if _GIU: import torch; dev = _GIU[2]; _GIU = None; dev == "cuda" and torch.cuda.empty_cache()
def nghe(clip, out, x, giu=False):
    global _GIU
    if os.path.exists(out): return json.load(open(out, encoding="utf-8"))
    import torch, transformers
    from transformers import WhisperForConditionalGeneration, WhisperProcessor
    transformers.logging.set_verbosity_error(); transformers.logging.disable_progress_bar()
    if _GIU: pr, md, dev, dt = _GIU
    else:
        dev, dt = _card(); print("  nghe bang", dev, flush=True)
        pr = WhisperProcessor.from_pretrained(MODEL, local_files_only=True)
        md = WhisperForConditionalGeneration.from_pretrained(MODEL, dtype=dt, local_files_only=True).to(dev).eval()
        if giu: _GIU = (pr, md, dev, dt)
    # cat cua so 20-29s o cho im nhat
    h = SR // 10; env = np.sqrt((x[:len(x) // h * h].reshape(-1, h) ** 2).mean(1) + 1e-12)
    env = np.convolve(env, np.ones(3) / 3, "same"); cuts = [0]
    while len(env) - cuts[-1] > 290:
        a = cuts[-1] + 200; cuts.append(a + int(env[a:cuts[-1] + 290].argmin()))
    cuts.append(len(env)); W = [(a, b) for a, b in zip(cuts, cuts[1:]) if b - a > 5]
    segs = []; B = 8 if dev == "cuda" else 2
    for i in range(0, len(W), B):
        w = W[i:i + B]
        f = pr.feature_extractor([x[a * h:b * h] for a, b in w], sampling_rate=SR, return_tensors="pt").input_features.to(dev, dt)
        with torch.inference_mode():
            ids = md.generate(f, language="en", task="transcribe", return_timestamps=True, max_new_tokens=430, num_beams=1)
        for (a, b), y in zip(w, ids):
            t0, t1 = a / 10, b / 10
            for o in pr.tokenizer.decode(y, skip_special_tokens=True, output_offsets=True)["offsets"]:
                s, e = o["timestamp"]; t = o["text"].strip()
                if e is None: e = t1 - t0
                if not t or t0 + s >= t1: continue
                if len(t) > 60 and len(t.encode()) / len(zlib.compress(t.encode())) > 2.4: continue      # lap vo nghia
                if env[int((t0 + s) * 10):int(min(t1, t0 + e) * 10) + 1].max(initial=0) < 2e-3: continue   # chu ma tren doan im
                if segs and segs[-1]["t"] == t and len(t) > 25: continue
                segs.append({"s": round(t0 + s, 2), "e": round(min(t1, t0 + max(e, s + .3)), 2), "t": t})
        print(f"\r  nghe {min(100, int(100 * w[-1][1] / len(env)))}%", end="", flush=True)
    print(); json.dump(segs, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    if _GIU: return segs
    del md
    if dev == "cuda": torch.cuda.empty_cache()
    return segs

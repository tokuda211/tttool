# Tach clip tong hop (dashcam, tai nan, fail...) thanh tung vu, chay tren may, khong AI.
# python -I -B -X utf8 tach_vu.py <clip> [--nguong-cat 0.30] [--gom 0.62] [--to-anh]
# Ra: D:\Claude\tach-vu\<ten clip>\vu.json (+ to-anh.jpg neu --to-anh). In "VU i start end" va "XONG <thu muc>".
import json, os, re, subprocess, sys
import numpy as np
FF = os.path.join(os.environ.get("TT_BIN") or r"D:\Claude\installers\ffmpeg\ffmpeg-9.1-essentials_build\bin", "ffmpeg.exe")
RA = os.environ.get("TT_TACH_RA") or r"D:\Claude\tach-vu"; FPS = 10; W, H = 64, 36

def doc_khung(clip, out):
    if os.path.exists(out): return np.load(out)
    p = subprocess.Popen([FF, "-v", "error", "-hwaccel", "auto", "-i", clip, "-an", "-vf", f"fps={FPS},scale={W}:{H}:flags=area,format=rgb24", "-f", "rawvideo", "-"], stdout=subprocess.PIPE)
    b = p.stdout.read(); p.wait()
    a = np.frombuffer(b, np.uint8)[: len(b) // (W * H * 3) * W * H * 3].reshape(-1, H, W, 3); np.save(out, a); return a

def hist(f):                                                   # 3 kenh x 16 o, chuan hoa
    return np.concatenate([np.bincount(f[..., c].ravel() >> 4, minlength=16) for c in range(3)]).astype(np.float32) / (W * H)

def cat_canh(K, nguong):
    """Diem cat = khung doi dot ngot (histogram + diem anh), la dinh cuc bo."""
    Hs = np.array([hist(f) for f in K]); g = K.astype(np.float32).mean(3)
    dh = np.r_[0, np.abs(np.diff(Hs, axis=0)).sum(1) / 6]                      # 0..1
    dp = np.r_[0, np.abs(np.diff(g, axis=0)).mean((1, 2)) / 255]
    s = .6 * dh + .4 * np.clip(dp * 3, 0, 1)
    nen = np.array([np.median(s[max(0, i - 15):i + 15]) for i in range(len(s))])
    cut = [i for i in range(1, len(s) - 1) if s[i] > max(nguong, 4 * nen[i]) and s[i] >= s[i - 1] and s[i] >= s[i + 1]]
    den = g.mean((1, 2)) < 14                                                   # man den
    return cut, Hs, den, s

def dac_trung(K, Hs, a, b):
    m = slice(a + (b - a) // 5, max(a + (b - a) // 5 + 1, b - (b - a) // 5))
    h = Hs[m].mean(0); t = K[m].astype(np.float32).mean(0)
    t = t.reshape(9, 4, 16, 4, 3).mean((1, 3))                                  # anh 16x9 trung binh cua canh
    return h, (t - t.mean()) / (t.std() + 1e-6)

def giong(A, B):
    hi = np.minimum(A[0], B[0]).sum() / 3                                       # giao histogram 0..1
    co = float((A[1] * B[1]).mean())                                            # tuong quan bo cuc -1..1
    return .5 * hi + .5 * max(0, co)

def tach(clip, nguong=.30, gom=.88):
    ten = re.sub(r"[^\w.\- ]+", "", os.path.splitext(os.path.basename(clip))[0]).strip()[:60] or "clip"
    D = os.path.join(RA, ten); os.makedirs(D, exist_ok=True)
    print("BUOC Äá»c khung hÃ¬nhâ€¦", flush=True); K = doc_khung(clip, os.path.join(D, "khung.npy")); n = len(K)
    print("BUOC TÃ¬m Ä‘iá»ƒm chuyá»ƒn cáº£nhâ€¦", flush=True); cut, Hs, den, s = cat_canh(K, nguong)
    bien = [0] + cut + [n]; C = []
    for a, b in zip(bien, bien[1:]):
        if b - a < 1: continue
        if den[a:b].mean() > .8: C.append(dict(a=a, b=b, den=True)); continue
        C.append(dict(a=a, b=b, den=False, f=dac_trung(K, Hs, a, b)))
    print(f"BUOC {len(C)} cáº£nh, gom thÃ nh vá»¥â€¦", flush=True)
    V = []
    for c in C:
        if c["den"]:                                                            # man den = ranh gioi chac chan
            if V: V[-1]["dong"] = True
            continue
        if V and not V[-1].get("dong"):
            L = V[-1]; sim = max(giong(c["f"], x["f"]) for x in L["canh"][-3:])
            ngan = (c["b"] - c["a"]) < 1.2 * FPS                                 # manh chop/chuyen canh ngan: dinh vao vu truoc
            if sim >= gom or ngan:
                L["canh"].append(c); L["b"] = c["b"]; L["sim"].append(round(float(sim), 2)); continue
        V.append(dict(a=c["a"], b=c["b"], canh=[c], sim=[]))
    for i in range(len(V) - 1, 0, -1):                                          # vu qua ngan (< 3s): nhap vao vu ben canh giong hon
        v = V[i]
        if (v["b"] - v["a"]) < 3 * FPS:
            V[i - 1]["b"] = v["b"]; V[i - 1]["canh"] += v["canh"]; del V[i]
    out = [dict(vu=k + 1, tu=round(v["a"] / FPS, 1), den=round(v["b"] / FPS, 1), dai=round((v["b"] - v["a"]) / FPS, 1), so_canh=len(v["canh"]), giong=v["sim"]) for k, v in enumerate(V)]
    json.dump(dict(clip=os.path.abspath(clip), fps=FPS, so_canh=len(C), vu=out, cat=[round(i / FPS, 1) for i in cut]), open(os.path.join(D, "vu.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for o in out: print(f"VU {o['vu']} {o['tu']} {o['den']} {o['so_canh']}", flush=True)
    return D, out, K

def to_anh(clip, D, out):
    """To kiem tra: moi vu 1 hang: anh dau, giua, cuoi (lay tu video goc 320px)."""
    from PIL import Image, ImageDraw
    tw, th = 240, 135; rows = []
    for o in out:
        r = Image.new("RGB", (tw * 3 + 150, th), (20, 20, 28)); d = ImageDraw.Draw(r)
        d.text((6, 8), f"#{o['vu']}", fill=(255, 222, 0)); d.text((6, 30), f"{int(o['tu'])//60}:{int(o['tu'])%60:02d}-{int(o['den'])//60}:{int(o['den'])%60:02d}", fill=(230, 230, 230)); d.text((6, 52), f"{o['dai']:.0f}s {o['so_canh']} canh", fill=(170, 170, 185))
        for j, t in enumerate((o["tu"] + .3, (o["tu"] + o["den"]) / 2, max(o["tu"], o["den"] - .4))):
            b = subprocess.run([FF, "-v", "error", "-ss", f"{t:.2f}", "-i", clip, "-frames:v", "1", "-vf", f"scale={tw}:{th}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
            if len(b) == tw * th * 3: r.paste(Image.frombytes("RGB", (tw, th), b), (150 + j * tw, 0))
        rows.append(r)
    for k in range(0, len(rows), 25):
        P = rows[k:k + 25]; S = Image.new("RGB", (P[0].width, th * len(P) + 2 * len(P)), (0, 0, 0))
        for i, r in enumerate(P): S.paste(r, (0, i * (th + 2)))
        S.save(os.path.join(D, f"to-anh-{k // 25 + 1}.jpg"), quality=80)

if __name__ == "__main__":
    A = sys.argv[1:]; ng, gm, anh, clip = .30, .88, False, None
    while A:
        x = A.pop(0)
        if x == "--nguong-cat": ng = float(A.pop(0))
        elif x == "--gom": gm = float(A.pop(0))
        elif x == "--to-anh": anh = True
        else: clip = x
    D, out, _ = tach(clip, ng, gm)
    if anh: print("BUOC GhÃ©p tá» áº£nh kiá»ƒm traâ€¦", flush=True); to_anh(clip, D, out)
    print("XONG " + D, flush=True)


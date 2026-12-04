# Loc doan hay: python -I -B -X utf8 loc.py [--nguong 0.48] [--min 68] [--max 180] [--khong-capcut] <clip> [clip...]
# Ket qua: D:\Claude\loc-doan-hay\<ten clip>\ (loi-thoai.json, doan.json, bang.md) + du an CapCut
import json, math, os, re, subprocess, sys, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from nghe import FF, SR, doc_tieng, nghe
RA = os.environ.get("TT_LOC_RA") or r"D:\Claude\loc-doan-hay"

# ---- cau nong: (nhan, diem, regex). Diem am = cho nhat/quang cao.
TU = [(n, d, re.compile(r, re.I)) for n, d, r in [
 ("bắt giữ", 3.0, r"\b(under arrest|arrest(ed|ing)?|detain(ed|ing)?|handcuff\w*|in custody|caution you|stop and search|section \d+|obstruct\w*)\b"),
 ("cảnh sát", 1.2, r"\b(police|officer|constable|sergeant|cops?|999|911|warrant|unlawful|illegal|offen[cs]e|the law|your rights?|my rights?|id number|collar number)\b"),
 ("đuổi/cấm", 2.0, r"\b(get (out|off|back|away)|go away|back off|back up|move (back|away|on)|leave (now|me alone|the)|stop filming|stop recording|can'?t film|not allowed|no filming|turn (it|that|your camera\w*) off|trespass\w*|private (property|land)|you need to leave|permission)\b"),
 ("đụng chạm", 3.0, r"\b(don'?t (you )?(dare )?touch|touch(ed|ing)? me|get your hands|let go|hands off|push(ed|ing)? me|assault\w*|hit (me|him|her|you)|punch\w*|grab(bed|bing)?|attack\w*|fight\w*|knife|weapon|gun|bat|blood|spat|spit)\b"),
 ("đe doạ", 2.5, r"\b(i('ll| will) (kill|smash|break|knock|call|punch|hit|fuck)|kill (you|me|him)|threat\w*|smash (your|it)|watch what happens|come on then|you want some|last (chance|warning)|warning you)\b"),
 ("chửi", 1.6, r"\b(f+u+c+k\w*|shit\w*|bastard\w*|bitch\w*|wanker\w*|dickhead\w*|prick\w*|twat\w*|idiot\w*|moron\w*|clown\w*|arse\w*|asshole\w*|bollocks|piss off|shut up|scum|lunatic|bellend|f\*+\w*)"),
 ("cãi", 1.0, r"\b(no,? (you|i|it)\b|yes i (do|can|am)|you can'?t|you are|you'?re (lying|wrong|not)|why not|what do you mean|who are you|what'?s your name|listen to me|answer (me|the question)|how dare|excuse me|don'?t (tell|talk|speak|film|you)|it'?s not|i don'?t (care|have to|consent)|liar|ridiculous|disgusting)\b"),
 ("sốc", 1.8, r"\b(oh my (god|days|gosh)|what the (hell|fuck|heck)|holy|no way|are you (serious|kidding|joking)|unbelievable|insane|crazy|wow|jesus|bloody hell|can'?t believe|run|help)\b"),
 ("lừa/trộm", 2.0, r"\b(scam\w*|thie(f|ves)|pickpocket\w*|stole|stolen|steal\w*|robb\w*|fake|caught)\b"),
 ("trúng lớn", 1.5, r"\b(jackpot|look at (this|that)|brand new|worth|hundred (quid|pounds|dollars)|thousand|grand|[£$]\s?\d+|gold|silver|never (seen|found)|biggest|huge|massive|score)\b"),
 ("cười", 1.2, r"\b(haha\w*|hilarious|funny|laugh\w*|joke)\b"),
 ("quảng cáo", -3.5, r"\b(subscrib\w*|patreon|sponsor\w*|link in|description below|like and share|discount code|merch|thanks for watching|see you (in the )?next|previously|welcome back)\b"),
]]

def gauss(x, sig):
    r = np.arange(-int(3 * sig), int(3 * sig) + 1); k = np.exp(-r ** 2 / (2 * sig ** 2)); k /= k.sum()
    return np.convolve(np.pad(x, len(r) // 2, "edge"), k, "valid")

def chuyen_dong(clip, n, out):
    if os.path.exists(out): return np.load(out)
    W, H = 96, 54; p = subprocess.Popen([FF, "-v", "error", "-hwaccel", "auto", "-i", clip, "-an", "-vf", f"fps=2,scale={W}:{H}:flags=area,format=gray", "-f", "rawvideo", "-"], stdout=subprocess.PIPE)
    last, d = None, []
    while len(b := p.stdout.read(W * H)) == W * H:
        f = np.frombuffer(b, np.uint8).astype(np.int16); d.append(0 if last is None else float(np.abs(f - last).mean())); last = f
    p.wait(); d = np.array(d + [0.0] * max(0, 2 * n - len(d)))[:2 * n].reshape(-1, 2).mean(1); np.save(out, d); return d

def rel(x):                                                    # 0 = muc thuong cua clip, 1 = muc cao cua clip
    m, hi = np.percentile(x, 50), np.percentile(x, 96)
    return np.clip((x - m) / max(hi - m, 1e-9), -.5, 1.3)

def cham(x, segs, mot):
    n = len(x) // SR; fr = x[:n * SR].reshape(n, SR)
    db = 20 * np.log10(np.sqrt((fr ** 2).mean(1)) + 1e-5)
    noi = 20 * np.log10(np.array([np.abs(np.fft.rfft(f.reshape(-1, 1000) * np.hanning(1000), axis=1))[:, 63:200].mean() for f in fr]) + 1e-5)  # 1-3.2 kHz: gao
    K, R, Q = np.zeros(n), np.zeros(n), np.zeros(n); C = np.zeros(n)
    for g in segs:
        g["w"] = len(g["t"].split()); g["nhan"] = []; g["k"] = 0.0
        for ten, d, rx in TU:
            m = sum(1 for _ in rx.finditer(g["t"]))
            if m: g["nhan"].append(ten); g["k"] += d * min(m, 3) ** .7
        if "!" in g["t"]: g["k"] += .4
        a, b = int(g["s"]), min(n, max(int(g["s"]) + 1, math.ceil(g["e"])))
        if a >= n: continue
        L = b - a; K[a:b] += g["k"] / L; R[a:b] += g["w"] / L; C[a:b] = 1
        Q[a:b] += (g["t"].count("?") + (.5 if g["w"] <= 7 else 0)) / L
    nong = gauss(K, 7); KK = np.sign(nong) * (1 - np.exp(-np.abs(nong) / .45))
    LL = gauss(.5 * rel(db) + .5 * rel(noi), 3); VV = gauss(rel(mot), 4)
    RR = np.clip(gauss(R, 5) / 3.2, 0, 1.2); QQ = np.clip(gauss(Q, 8) / .22, 0, 1.2)
    S = .40 * KK + .10 * LL + .05 * VV + .27 * RR + .18 * QQ
    S -= .25 * (gauss(C, 5) < .25) * (LL < .3)                  # khong ai noi va cung khong on ao
    return S, dict(noi_dung=KK, gao=LL, hinh=VV, noi_nhanh=RR, doi_dap=QQ)

def chon(segs, S, n, T, mn, mx):
    """Chon cac doan khong chong nhau, bat dau/ket thuc o ranh cau, tong (S - T) lon nhat."""
    A = [0.0] + np.cumsum(S - T).tolist(); last = len(A) - 1
    def cum(t):
        k = int(t)
        return A[last] if k >= last else A[k] + (A[k + 1] - A[k]) * (t - k)
    avg = lambda a, b: (cum(b) - cum(a)) / max(b - a, 1e-6)
    st = [g["s"] for g in segs]; en = [g["e"] for g in segs]; m = len(segs)
    nghi = [(segs[i + 1]["s"] if i + 1 < m else n) - en[i] for i in range(m)]       # khoang nghi sau cau i
    het = [1.0 if g["t"][-1:] in ".?!" else -2.5 for g in segs]
    mo = [(-2.5 if re.match(r"(and|but|because|of|or|than|that|which|to|with|then|in|on)\b", g["t"], re.I) else 0) - (2.5 if g["t"][:1].islower() else 0) + (1.5 if "?" in g["t"] or g["k"] >= 2 else 0) for g in segs]   # cau mo dau
    best = [(0.0, None)] * (m + 1)                              # best[i]: toi uu dung cac cau < i
    for j in range(1, m + 1):
        best[j] = (best[j - 1][0], None); e = en[j - 1]
        for i in range(j - 1, -1, -1):
            L = e - st[i]
            if L > mx: break
            if L < mn: continue
            g = cum(e) - cum(st[i]) + 14 * avg(st[i], min(n, st[i] + 5)) + 7 * avg(max(0, e - 10), e)
            g += 1.5 * min(nghi[j - 1], 1.5) + (1.5 * min(nghi[i - 1], 1.5) + het[i - 1] if i else 1) + mo[i] + het[j - 1] - 4 - .02 * max(0, L - 110)
            if best[i][0] + g > best[j][0]: best[j] = (best[i][0] + g, i)
    out = []; j = m
    while j > 0:
        if best[j][1] is None: j -= 1
        else: out.append((best[j][1], j, best[j][0] - best[best[j][1]][0])); j = best[j][1]
    return [o for o in out[::-1] if o[2] > 0]

mmss = lambda t: f"{int(t) // 60:02d}:{int(t) % 60:02d}"
def sach(s): return re.sub(r"\s+", " ", re.sub(r"[^\w\s().'!-]", "", s)).strip(" .")[:60]

def lam(clip, T, mn, mx, capcut=True):
    t0 = time.time(); ten = sach(os.path.splitext(os.path.basename(clip))[0]) or "clip"
    D = os.path.join(RA, ten); os.makedirs(D, exist_ok=True); print("==", ten, flush=True)
    x = doc_tieng(clip); n = len(x) // SR
    segs = nghe(clip, os.path.join(D, "loi-thoai.json"), x)
    if not segs: print("  khong nghe ra loi nao"); return
    print("  do hinh, cham diem...", flush=True)
    mot = chuyen_dong(clip, n, os.path.join(D, "hinh.npy"))
    S, P = cham(x, segs, mot); ds = []
    for i, j, g in chon(segs, S, n, T, mn, mx):
        a, b = max(0, segs[i]["s"] - .15), min(n, segs[j - 1]["e"] + .35); sl = slice(int(a), int(b) + 1); gg = segs[i:j]
        top = np.sort(S[sl])[-max(5, int(.2 * (b - a))):].mean()
        diem = int(round(100 / (1 + math.exp(-7 * (.6 * S[sl].mean() + .4 * top - .58)))))
        dem = {}
        for q in gg:
            for k in q["nhan"]: dem[k] = dem.get(k, 0) + 1
        nh = [f"{k}×{v}" for k, v in sorted(dem.items(), key=lambda z: -z[1]) if k != "quảng cáo"][:4]
        dat = max(gg, key=lambda q: q["k"] + 2 * S[min(n - 1, int(q["s"]))] - .02 * q["w"])
        ds.append(dict(tu=round(a, 2), den=round(b, 2), dai=round(b - a, 1), diem=diem, nhan=nh, cau_dat=dat["t"], cau_dat_luc=dat["s"], cau_mo=gg[0]["t"], cau_ket=gg[-1]["t"],
                       tp={k: round(float(v[sl].mean()), 2) for k, v in P.items()}))
    ds.sort(key=lambda d: -d["diem"]); giu = []                 # canh nha hang dau clip hay lap lai doan sau
    for d in ds:
        w = re.findall(r"[a-z']+", " ".join(q["t"] for q in segs if d["tu"] <= q["s"] < d["den"]).lower()); d["_g"] = {tuple(w[k:k + 5]) for k in range(len(w) - 4)}
        tr = max(((len(d["_g"] & o["_g"]) / max(1, len(d["_g"])), k) for k, o in enumerate(giu, 1)), default=(0, 0))
        if tr[0] >= .5: continue
        if tr[0] >= .15: d["nhan"].append(f"lặp {tr[0]:.0%} cảnh #{tr[1]}")
        giu.append(d)
    ds = giu
    for d in ds: del d["_g"]
    json.dump(dict(clip=clip, dai=n, nguong=T, doan=ds), open(os.path.join(D, "doan.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    L = [f"# {ten}", f"Clip {mmss(n)} · {len(ds)} đoạn · tổng {mmss(sum(d['dai'] for d in ds))} · ngưỡng {T}", "", "| # | Điểm | Từ – đến | Dài | Vì sao | Câu đắt nhất | Câu mở |", "|---|---|---|---|---|---|---|"]
    L += [f"| {k} | {d['diem']} | {mmss(d['tu'])} – {mmss(d['den'])} | {d['dai']:.0f}s | {', '.join(d['nhan'])} | [{mmss(d['cau_dat_luc'])}] {d['cau_dat'][:110].replace('|', '/')} | {d['cau_mo'][:80].replace('|', '/')} |" for k, d in enumerate(ds, 1)]
    open(os.path.join(D, "bang.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
    print(f"  {len(ds)} doan, {time.time() - t0:.0f}s -> {os.path.join(D, 'bang.md')}", flush=True)
    if ds and capcut:
        from capcut import tao
        print("  CapCut:", tao(clip, ds, "LOC " + ten[:45]), flush=True)
    return ds

if __name__ == "__main__":
    A = sys.argv[1:]; T, mn, mx, cc, clips = .48, 68.0, 180.0, True, []
    while A:
        a = A.pop(0)
        if a == "--nguong": T = float(A.pop(0))
        elif a == "--min": mn = float(A.pop(0))
        elif a == "--max": mx = float(A.pop(0))
        elif a == "--khong-capcut": cc = False
        else: clips.append(a)
    if not clips: sys.exit("Keo tha clip vao file loc-doan-hay.bat")
    for c in clips:
        try: lam(c, T, mn, mx, cc)
        except (SystemExit, Exception) as e: print("  LOI:", e)

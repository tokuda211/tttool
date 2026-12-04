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

def cham(x, segs, mot, he={}):
    n = len(x) // SR; fr = x[:n * SR].reshape(n, SR)
    db = 20 * np.log10(np.sqrt((fr ** 2).mean(1)) + 1e-5)
    noi = 20 * np.log10(np.array([np.abs(np.fft.rfft(f.reshape(-1, 1000) * np.hanning(1000), axis=1))[:, 63:200].mean() for f in fr]) + 1e-5)  # 1-3.2 kHz: gao
    K, R, Q = np.zeros(n), np.zeros(n), np.zeros(n); C = np.zeros(n)
    for g in segs:
        g["w"] = len(g["t"].split()); g["nhan"] = []; g["k"] = 0.0
        for ten, d, rx in TU:
            m = sum(1 for _ in rx.finditer(g["t"]))
            if m: g["nhan"].append(ten); g["k"] += d * he.get(ten, 1) * min(m, 3) ** .7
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

MUC = {"rong": (.26, .38), "vua": (.31, .45), "khat": (.40, .54)}   # (giu vu, dinh vu)
LOAI = {"audit": {"lừa/trộm": .6, "trúng lớn": .3, "cười": .6}, "duong": {"lừa/trộm": 1.4, "đụng chạm": 1.2, "đe doạ": 1.2, "đuổi/cấm": .8, "bắt giữ": .9, "trúng lớn": .3}}
NOI = re.compile(r"(and|but|because|of|or|than|that|which|to|with|then|in|on|so|also)\b", re.I)

def doan_loai(segs):
    t = " ".join(g["t"] for g in segs).lower()
    a = len(re.findall(r"\b(film\w*|record\w*|drone|private|police|officer|security|permission|trespass\w*|public)\b", t))
    d = len(re.findall(r"\b(scam\w*|pickpocket\w*|thie\w*|steal\w*|fight\w*|drunk|bracelet\w*|tourist\w*|club|street)\b", t))
    return "duong" if d > a else "audit"

def tim_vu(segs, S, n, lo, hi):
    """Vu = khuc doi thoai cang lien mach, noi ve dau cuoc noi chuyen va toi het."""
    D = gauss(S, 12); on = D >= lo; R = []; i = 0
    while i < n:
        if on[i]:
            j = i
            while j < n and on[j]: j += 1
            R.append([i, j]); i = j
        else: i += 1
    M = []
    for r in R:
        if M and r[0] - M[-1][1] < 25: M[-1][1] = r[1]
        else: M.append(r)
    out = []
    for a, b in M:
        if D[a:b].max(initial=-9e9) < hi: continue
        I = [k for k, g in enumerate(segs) if g["e"] > a and g["s"] < b]
        if not I: continue
        E, dau_, cuoi_ = [], I[0], I[-1]                          # tach vu o cho im lau hoac chung xuong giua hai khuc cang
        for k in I[1:]:
            t0, t1 = segs[dau_]["s"], segs[cuoi_]["e"]; c = int(segs[k]["s"])
            if segs[k]["s"] - t0 < 75 or t1 - segs[k]["s"] < 75 or c >= n: continue
            im_ = segs[k]["s"] - segs[k - 1]["e"]; vung = D[max(0, c - 20):c + 20]
            if im_ >= 8 or (im_ >= 1 and D[c] <= vung.min() + .01 and D[c] < lo + .06): E.append([dau_, k - 1]); dau_ = k
        E.append([dau_, cuoi_])
        for e0, e1 in E[:-1]: out.append([e0, e1])
        i, j = E[-1]; k = i
        while k > 0 and segs[i]["s"] - segs[k - 1]["s"] < 30:     # lui ve dau cuoc noi chuyen
            if segs[k]["s"] - segs[k - 1]["e"] >= 2.5: break
            k -= 1
        if segs[i]["s"] - segs[k]["s"] < 30: i = k
        k = j
        while k + 1 < len(segs) and segs[k + 1]["e"] - segs[j]["e"] < 15 and segs[k + 1]["s"] - segs[k]["e"] < 2.5: k += 1
        j = k
        while segs[j]["e"] - segs[i]["s"] < 80 and (i > 0 or j + 1 < len(segs)):      # vu ngan: noi them hai dau
            L = segs[i - 1]["q"] if i > 0 else -9; P = segs[j + 1]["q"] if j + 1 < len(segs) else -9
            if max(L, P) == -9: break
            if L > P: i -= 1
            else: j += 1
        if out and i <= out[-1][1]: i = out[-1][1] + 1
        if i <= j: out.append([i, j])
    return out

def bo_nhat(segs, i, j, lo, can, pt=32):
    """Chi so cau giu lai. Bo chuoi cau nhat >= 5s; giu cap hoi - dap; thieu do dai thi tra lai cau kha nhat."""
    nhat = []; san = max(lo - .02, float(np.percentile([segs[k]["q"] for k in range(i, j + 1)], pt)))
    for k in range(i, j + 1):
        g = segs[k]; hoi = "?" in g["t"] or (k > i and "?" in segs[k - 1]["t"]); ke = max(segs[x]["k"] for x in range(max(i, k - 1), min(j, k + 1) + 1))
        nhat.append(g["q"] < san and g["k"] < .8 and (ke < 2 or g["q"] < lo - .05) and not hoi or g["k"] <= -2)
    bo = set(); k = 0
    while k < len(nhat):
        if nhat[k]:
            e = k
            while e < len(nhat) and nhat[e]: e += 1
            if segs[i + e - 1]["e"] - segs[i + k]["s"] >= 3.5 or any(segs[i + x]["k"] <= -2 for x in range(k, e)): bo.update(range(i + k, i + e))
            k = e
        else: k += 1
    giu = [k for k in range(i, j + 1) if k not in bo]; dl = lambda: sum(segs[k]["e"] - segs[k]["s"] + .2 for k in giu)
    for k in sorted(bo, key=lambda k: -segs[k]["q"]):
        if dl() >= can: break
        giu = sorted(giu + [k])
    return giu

def cat(segs, ks, env, on):
    """Cac khuc [tu, den] cua clip goc; im hon 0.8s thi bo, nhung khuc on (gao ma Whisper khong chep) thi giu."""
    C = []
    for k in ks:
        a, b = segs[k]["s"] - .12, segs[k]["e"] + .2
        if C:
            ho = segs[k]["s"] - C[-1][2]
            lien = k == C[-1][3] + 1
            if lien and (ho <= .55 or on(C[-1][2], ho)):
                C[-1][1] = b; C[-1][2] = max(C[-1][2], segs[k]["e"]); C[-1][3] = k; continue
        C.append([a, b, segs[k]["e"], k])
    out = []
    for c in C:
        a, b = c[0], c[1]
        def im(t, l, r):                                       # dich diem cat ve cho im nhat gan do
            x, y = max(0, int((t - l) * 50)), min(len(env), int((t + r) * 50)); return (x + int(env[x:y].argmin())) / 50 if y - x > 2 else t
        a, b = max(0, im(a, .25, .1)), im(b, .1, .3)
        if out and a < out[-1][1]: a = out[-1][1]
        if b - a > .3: out.append([round(a, 2), round(b, 2)])
    return out

def chia(segs, ks, toc, mn, mx, on):
    """Chia cau giu lai thanh part; part nao cung phai co cao trao."""
    m = len(ks); q = [segs[k]["q"] for k in ks]; dl = []
    for x, k in enumerate(ks):
        ho = segs[ks[x + 1]]["s"] - segs[k]["e"] if x + 1 < m and ks[x + 1] == k + 1 else 9
        dl.append(max(.3, segs[k]["e"] - segs[k]["s"]) + (max(0, ho) if ho <= .55 or on(segs[k]["e"], ho) else .32))
    K = [0.0]; V = [0.0]
    for x in range(m): K.append(K[-1] + dl[x]); V.append(V[-1] + dl[x] * q[x])
    def tb(i, j): return (V[j] - V[i]) / max(K[j] - K[i], .1)
    def dinh(i, j):
        best, y = -1, i
        for x in range(i, j):
            while y < j and K[y] - K[x] < 8: y += 1
            if K[y] - K[x] >= 6: best = max(best, tb(x, y))
        return best
    def dau(i):
        y = i
        while y < m and K[y] - K[i] < 5: y += 1
        return tb(i, y)
    def duoi(j):
        x = j
        while x > 0 and K[j] - K[x] < 7: x -= 1
        return tb(x, j)
    B = [(0.0, None)] * (m + 1)
    for j in range(1, m + 1):
        B[j] = (B[j - 1][0] - .05 * dl[j - 1], None)
        for i in range(j - 1, -1, -1):
            L = (K[j] - K[i]) / toc
            if L > mx - 3.5: break
            if L < mn + .8: continue
            o = segs[ks[i]]; z = segs[ks[j - 1]]
            g = (V[j] - V[i]) * .5 + 25 * (dinh(i, j) - .5) + 10 * (dau(i) - .45) + (10 * (duoi(j) - .45) if j < m else 2)
            g += (-4 if NOI.match(o["t"]) else 0) - (3 if o["t"][:1].islower() else 0) + (3 if "?" in o["t"] or o["k"] >= 2 else 0) + (1 if z["t"][-1:] in ".?!" else -4) - 3
            if B[i][0] + g > B[j][0]: B[j] = (B[i][0] + g, i)
    out, j = [], m
    while j > 0:
        if B[j][1] is None: j -= 1
        else: out.append(ks[B[j][1]:j]); j = B[j][1]
    return out[::-1]

def tim_hook(segs, ks, S, LL, n, toc, dau_het):
    H = []
    for x in range(len(ks)):
        for y in range(x, min(x + 3, len(ks))):
            if ks[y] - ks[x] != y - x: break
            a, b = segs[ks[x]]["s"], segs[ks[y]]["e"]
            if b - a > 3.9: break
            if b - a < 1.3 or a < dau_het: continue
            g = [segs[k] for k in ks[x:y + 1]]; w = sum(z["w"] for z in g); t = " ".join(z["t"] for z in g)
            if w < 3: continue
            d = .30 * min(6, sum(z["k"] for z in g)) / 3 + .5 * float(np.clip(LL[int(a):int(b) + 1].max(initial=0), 0, 1.2)) + .5 * float(S[int(a):min(n, int(b) + 1)].mean()) + .1 * ("!" in t) + .06 * ("?" in t) - (.25 if NOI.match(t) or t[:1].islower() else 0) - (.15 if t[-1:] not in ".?!" else 0) - .04 * abs(b - a - 3)
            H.append((d, a, b, t))
    out = []
    for d, a, b, t in sorted(H, reverse=True):
        if all(b < o["a"] - 1 or a > o["b"] + 1 for o in out): out.append(dict(a=round(max(0, a - .1), 2), b=round(b + .2, 2), t=t, d=round(d, 2)))
        if len(out) == 3: break
    return out

mmss = lambda t: f"{int(t) // 60:02d}:{int(t) % 60:02d}"
def sach(s): return re.sub(r"\s+", " ", re.sub(r"[^\w\s().'!-]", "", s)).strip(" .")[:60].rstrip(" .")      # cat xong moi bo cach/cham cuoi (Windows tu xoa, thu muc lech ten)
def tit_clip(s): return re.sub(r"\s+", " ", re.sub(r"[^\w\s.,'!?&-]|_", " ", s)).strip(" .,-")

def phan_tich(x, segs, mot, muc="vua", loai="auto", toc=1.1, mn=61, mx=100, ten=""):
    n = len(x) // SR; loai = doan_loai(segs) if loai == "auto" else loai
    S, P = cham(x, segs, mot, LOAI.get(loai, {})); lo, hi = MUC[muc]; SS = gauss(S, 3)
    for g in segs: a = min(n - 1, int(g["s"])); g["q"] = float(SS[a:max(a + 1, min(n, math.ceil(g["e"])))].mean()) + .05 * max(-2, min(3, g["k"]))
    m = len(x) // 320; env = np.sqrt((x[:m * 320].reshape(m, 320) ** 2).mean(1) + 1e-12)
    noi = np.zeros(m, bool)
    for g in segs: noi[int(g["s"] * 50):int(g["e"] * 50)] = 1
    nen = float(np.median(env[noi])) * .9 if noi.any() else 9; out = []
    on = lambda t, ho: .55 < ho <= 4 and env[int(t * 50):int((t + ho) * 50)].mean() > nen      # khoang khong chu nhung on (gao, giang co)
    for v, (i, j) in enumerate(tim_vu(segs, S, n, lo, hi), 1):
        ks = bo_nhat(segs, i, j, lo, (mn + 3) * toc); ps = chia(segs, ks, toc, mn, mx, on)
        for k, p in enumerate(ps, 1):
            C = cat(segs, p, env, on); dai = sum(b - a for a, b in C) / toc
            while dai > mx and len(p) > 5:                          # lo qua dai thi bot cau cuoi
                p = p[:-1]; C = cat(segs, p, env, on); dai = sum(b - a for a, b in C) / toc
            if dai < mn: continue
            gs = [segs[z] for z in p]; q = np.array([g["q"] for g in gs]); w = np.array([max(.3, g["e"] - g["s"]) for g in gs]); tb = float((q * w).sum() / w.sum()); top = float(np.sort(q)[-max(3, len(q) // 5):].mean())
            hs = tim_hook(segs, p, S, P["gao"], n, toc, gs[0]["s"] + 6); dau = [g for g in gs if g["s"] < gs[0]["s"] + 6][:4]
            gat = any(g["k"] >= 1.5 for g in dau) or ("?" in dau[0]["t"] and np.mean([g["q"] for g in dau]) > lo + .12)
            if dai + 3.9 / toc > mx: hs = [h for h in hs if dai + (h["b"] - h["a"]) / toc <= mx]
            dem = {}
            for g in gs:
                for z in g["nhan"]: dem[z] = dem.get(z, 0) + 1
            ng = [g for g in gs if 3 <= g["w"] <= 8 and not NOI.match(g["t"])]
            dat = max(gs, key=lambda g: g["k"] + 2 * g["q"] - .02 * g["w"]); td = max(ng, key=lambda g: g["k"] + 2 * g["q"], default=None)
            out.append(dict(vu=v, part=k, tong=len(ps), diem=int(round(100 / (1 + math.exp(-7 * (.5 * tb + .5 * top - .62))))), tu=C[0][0], den=C[-1][1], dai=round(dai, 1), bo=round(C[-1][1] - C[0][0] - sum(b - a for a, b in C), 1),
                            nhan=[f"{z}×{y}" for z, y in sorted(dem.items(), key=lambda r: -r[1]) if z != "quảng cáo"][:4], cau_dat=dat["t"], cau_mo=gs[0]["t"], cau_ket=gs[-1]["t"], cuts=C, hooks=hs, hook=-1 if gat or not hs else 0,
                            tit=[z for z in dict.fromkeys([(td["t"].strip(" .") if td and td["k"] >= 1.5 else ""), tit_clip(ten)]) if z]))
        sot = [o for o in out if o["vu"] == v]
        for k, o in enumerate(sot, 1): o["part"], o["tong"] = k, len(sot)
    so = {v: k for k, v in enumerate(sorted({o["vu"] for o in out}), 1)}
    for o in out: o["vu"] = so[o["vu"]]
    return loai, S, P, out

DIEM_TICH = {"rong": 38, "vua": 48, "khat": 65}; DIEM_TICH3 = {"rong": 35, "vua": 50, "khat": 65}; DIEM_BO = 28                  # duoi DIEM_BO moi bo; con lai hien het, tu DIEM_TICH tro len thi tich san
def dg(p):                                                                    # mot mat that manh la du, khong bat manh deu
    z = sorted((p[k] for k in ("shock", "tension", "anger", "reversal")), reverse=True)
    return round(4 * z[0] + 1.6 * z[1] + .9 * z[2] + .8 * z[3] + 1.5 * p["standalone"] + 1.2 * p["ending"])
def gemini_nhan(p):
    from gemini import NHAN
    return [NHAN[t] for t in dict.fromkeys(p["tags"]) if t in NHAN]
def hop_hook(segs, ks, hooks, N, dai, toc, mx):
    hs = []
    for h in hooks[:3]:
        a, b = h["a"], max(h["a"], h["b"])
        if not (0 <= a <= b < N): continue
        while b > a and segs[b]["e"] - segs[a]["s"] > 4.6: b -= 1
        A, E = segs[a]["s"], segs[b]["e"]
        if 1 <= E - A <= 5.5 and dai + (E - A + .3) / toc <= mx + 1 and not segs[ks[0]]["s"] - 1 < A < segs[ks[0]]["s"] + 4 and all(o["a"] != round(max(0, A - .1), 2) for o in hs): hs.append(dict(a=round(max(0, A - .1), 2), b=round(E + .2, 2), t=" ".join(segs[k]["t"] for k in range(a, b + 1)), why=h.get("why", "")))
    return hs
def mot_part(segs, ks, bo, ck, het, tr, N, do, mn, mx, toc, p, diem, ten):
    C, dai = do(ks); ks = list(ks); ck = ck if ck in ks else max(ks, key=lambda k: segs[k]["q"])
    for k in sorted(bo, key=lambda k: -segs[k]["q"]):                         # ngan qua: tra lai cau da bo
        if dai >= mn: break
        ks = sorted(ks + [k]); C, dai = do(ks)
    while dai < mn and (ks[-1] + 1 < tr or ks[0] - 1 > het):                  # van ngan: noi them boi canh
        truoc = ks[0] - 1 > het and (segs[ks[0]]["s"] - segs[ks[0] - 1]["e"] < 6 and len(ks) % 3 or ks[-1] + 1 >= tr)
        if truoc: ks.insert(0, ks[0] - 1)
        else: ks.append(ks[-1] + 1)
        C, dai = do(ks)
    while dai > mx:                                                           # dai qua: bo cau nhat xa cao trao, roi moi cat dau
        giua = [k for k in ks[2:-3] if abs(k - ck) > 4 and "?" not in segs[k]["t"] and "?" not in segs[k - 1]["t"] and segs[k]["k"] < 1]
        if giua and dai - mx < 25: ks.remove(min(giua, key=lambda k: segs[k]["q"]))
        elif ks[0] < ck - 3: ks.pop(0)
        elif len(ks) > 6 and ks[-1] > ck: ks.pop()
        else: break
        C, dai = do(ks)
    if not mn <= dai <= mx: return None
    hs = hop_hook(segs, ks, p["hooks"], N, dai, toc, mx)
    return dict(_het=ks[-1], _ks=list(ks), loi=" ".join(segs[k]["t"] for k in ks)[:600], vu=p["story"], part=1, tong=1, diem=diem, tu=C[0][0], den=C[-1][1], dai=round(dai, 1), bo=round(C[-1][1] - C[0][0] - sum(b - a for a, b in C), 1), nhan=[" · ".join(gemini_nhan(p)) + ": " + p["why_vi"]], mau_thuan=p["conflict"], cau_dat=segs[ck]["t"], cau_mo=segs[ks[0]]["t"], cau_ket=segs[ks[-1]]["t"],
                cuts=C, hooks=hs, hook=-1 if p["opening_strong"] or not hs else 0, tit=[z for z in dict.fromkeys([tt.strip() for tt in p["titles"]] + [tit_clip(ten)]) if z], tp=[p[k] for k in ("shock", "tension", "anger", "reversal", "standalone", "ending")])

def chon_chu_de(segs, loai, mo_ta, ten, luu):
    """auto: AI doc luot roi chon chu de (luu lai de lan sau khoi goi). Tra ve dict chu de."""
    import gemini, chu_de
    if loai != "auto": return chu_de.lay(loai, mo_ta)
    f = luu + "-chu-de.json"
    if os.path.exists(f): k, mo, ly = json.load(open(f, encoding="utf-8"))
    else:
        print("  AI doan chu de...", flush=True); k, mo, ly, _ = chu_de.tu_nhan(segs, ten, gemini.goi_nha); json.dump([k, mo, ly], open(f, "w", encoding="utf-8"), ensure_ascii=False)
    cd = chu_de.lay(k, mo_ta or (mo if k == "tu_do" else "")); print(f"  chu de: {cd['ten']} ({ly})", flush=True); return cd

def phan_tich_g(x, segs, muc="vua", loai="auto", toc=1.1, mn=61, mx=100, ten="", luu="", clip="", mot=None, mo_ta="", lay_mot=None):
    """Gemini/DeepSeek chon part; may lo do dai, diem cat, kiem chi so."""
    import gemini, gemini2
    n = len(x) // SR; N = len(segs); cd = chon_chu_de(segs, loai, mo_ta, tit_clip(ten), luu); loai = cd["key"]
    if clip:                                                                  # ban 3: nghe tieng, bien tap, giam khao
        mot = mot if mot is not None else np.zeros(n); Mm, can, dg_ = gemini2.luot1(clip, x, segs, mot, cd, tit_clip(ten), luu); so = len(dg_) + 2
        pp, d2 = gemini2.luot2(segs, Mm, can, cd, tit_clip(ten), toc, mn, mx, luu, so); G = dict(parts=[dict(p, hooks=[]) for p in pp], map=[dict(b, z=0) for b in Mm], _dung=dg_ + [d2])
    else:
        gc = None
        if cd["hinh"]:                                                        # chu de nhieu hinh: ghi khoang im / hinh dong vao loi de AI doan cho reveal
            m_ = lay_mot() if lay_mot else None; gc = gemini2.ghi_chu(x, segs, m_ if m_ is not None else np.zeros(n))
        G = gemini.doc(segs, cd, tit_clip(ten), toc, mn, mx, luu, gc)
    S, P = cham(x, segs, np.zeros(n), LOAI.get(loai, {})); SS = gauss(S, 3)
    for g in segs: a = min(n - 1, int(g["s"])); g["q"] = float(SS[a:max(a + 1, min(n, math.ceil(g["e"])))].mean())
    m = len(x) // 320; env = np.sqrt((x[:m * 320].reshape(m, 320) ** 2).mean(1) + 1e-12); noi = np.zeros(m, bool)
    for g in segs: noi[int(g["s"] * 50):int(g["e"] * 50)] = 1
    nen = float(np.median(env[noi])) * .9 if noi.any() else 9
    on = lambda t, ho: .55 < ho <= 4 and env[int(t * 50):int((t + ho) * 50)].mean() > nen
    out, het, hut = [], -1, []; T = []
    def am(p):                                                                # part gop au (qua dai / bo qua nua): khong tin, ghep lai tu ban do khuc
        i, j = p["start"], min(p["end"], N - 1)
        if not 0 <= i < j: return True
        L = segs[j]["e"] - segs[i]["s"]; d = sum(max(0, segs[min(x["b"], j)]["e"] - segs[max(x["a"], i)]["s"]) for x in p["drop"] if x["a"] <= x["b"] and x["a"] <= j and x["b"] >= i)
        return L > 1.8 * mx * toc or d > .5 * L
    hk_ = [(h, p["opening_strong"]) for p in G["parts"] for h in p["hooks"]]; tot = [p for p in G["parts"] if not am(p)]
    for p in sorted(tot, key=lambda p: -dg(p)):                         # trung nhau (cua so chong): giu part diem cao
        if dg(p) >= DIEM_BO and all(min(p["end"], o["end"]) - max(p["start"], o["start"]) < .25 * (p["end"] - p["start"] + 1) for o in T): T.append(p)
    phu = {k for p in T for k in range(p["start"], p["end"] + 1)}; U = []         # khuc co nhan ma Gemini quen dua vao part: may tu ghep
    for b in sorted(G["map"], key=lambda b: (b["a"], b["z"])):
        ks = [k for k in range(max(0, b["a"]), min(b["b"], N - 1) + 1) if k not in phu]
        if not ks or not b["tags"] or b["heat"] < (4 if clip else 3) or len(ks) < .6 * (b["b"] - b["a"] + 1): continue   # AI tra khuc nguoc (b < a) hoac ngoai so cau: bo
        phu.update(ks); L = U[-1] if U else None
        cach_ = segs[ks[0]]["s"] - segs[L["end"]]["e"] if L else 99
        if L and cach_ < 20 and not any(L["end"] < k < ks[0] and k in {y for p in T for y in range(p["start"], p["end"] + 1)} for k in range(L["end"] + 1, ks[0])) and segs[ks[-1]]["e"] - segs[L["start"]]["s"] <= mx * toc * 1.25: L["end"] = ks[-1]; L["_b"].append(b)
        else: U.append(dict(start=ks[0], end=ks[-1], _b=[b]))
    for z, u in enumerate(U):
        if segs[u["end"]]["e"] - segs[u["start"]]["s"] < 25: continue
        B = max(u["_b"], key=lambda b: b["heat"]); t = [x for b in sorted(u["_b"], key=lambda b: -b["heat"]) for x in b["tags"]]; h = B["heat"]
        T.append(dict(story=90000 + z, start=u["start"], end=u["end"], conflict=B["what"], climax=(max(B["a"], u["start"]) + min(B["b"], u["end"])) // 2, payoff="", drop=[], hooks=[], may=1, opening_strong=False, titles=[B["title"]], tags=t, **({m: max(b[m] for b in u["_b"]) for m in ("shock", "tension", "anger", "reversal")} if clip else dict(shock=h, tension=h, anger=h, reversal=max(0, h - 1))), standalone=h, ending=min(h, 5) if clip else h, why_vi=B["why_vi"]))
    T.sort(key=lambda p: p["start"])
    for L, p in zip(T, T[1:]):                                                # khuc may ghep nam sat part truoc: cung mot vu
        if (p.get("may") or L.get("may")) and segs[p["start"]]["s"] - segs[min(L["end"], N - 1)]["e"] < 30: p["story"] = L["story"]
    for p in T:
        if p.get("may"): p["hooks"] = [h for h, _ in hk_ if p["start"] + 2 < h["a"] <= h["b"] <= p["end"]][:3]
    for z, p in enumerate(T):
        i, j = max(p["start"], het + 1), min(p["end"], N - 1); tr = T[z + 1]["start"] if z + 1 < len(T) else N
        if j - i < 3: continue
        if clip and p.get("may") and max(p["shock"], p["tension"], p["anger"], p["reversal"]) < 4 and "hai" not in p["tags"]: continue
        diem = dg(p)
        ck = min(max(p["climax"], i), j); bo = {k for d in p["drop"] if d["b"] - d["a"] >= 0 for k in range(max(d["a"], i + 1), min(d["b"], j - 1) + 1)} - {ck}
        do = lambda ks: (lambda C: (C, sum(b - a for a, b in C) / toc))(cat(segs, ks, env, on))
        ks = [k for k in range(i, j + 1) if k not in bo]; C, dai = do(ks); khuc = [ks]
        if dai >= 2 * mn + 6:                                                 # vu dai: chia hai, part dau dung o cho cang
            cs = []
            for x in range(4, len(ks) - 4):
                A, Z = do(ks[:x])[1], do(ks[x:])[1]
                if A >= mn and Z >= mn: cs.append((segs[ks[x - 1]]["q"] + (.15 if segs[ks[x - 1]]["t"][-1:] in "?!" else .05 if segs[ks[x - 1]]["t"][-1:] == "." else -.3) - (.3 if NOI.match(segs[ks[x]]["t"]) else 0) - abs(A - Z) / 200, x))
            if cs: x = max(cs)[1]; khuc = [ks[:x], ks[x:]]
        for y, ks in enumerate(khuc):
            tr2 = khuc[y + 1][0] if y + 1 < len(khuc) else tr
            o = mot_part(segs, ks, {k for k in bo if ks[0] < k < ks[-1]}, ck, het, min(tr2, N), N, do, mn, mx, toc, p, diem, ten)
            if not o: hut.append(mmss(segs[ks[0]]["s"])); continue
            o["tich"] = diem >= DIEM_TICH[muc]; het = o.pop("_het")
            if not o["hooks"]: o["hooks"] = [h for h in tim_hook(segs, ks, S, P["gao"], n, toc, segs[ks[0]]["s"] + 6) if o["dai"] + (h["b"] - h["a"]) / toc <= mx + 1]; o["hook"] = -1 if p["opening_strong"] or not o["hooks"] or max(p["shock"], p["anger"]) < 6 else 0
            if y + 1 < len(khuc) and o["hooks"]: o["hook"] = 0                # part treo: luon co hook
            out.append(o)
    if hut: print("  bo vi khong du do dai:", ", ".join(hut), flush=True)
    if clip and out:
        try: V = gemini2.luot3(segs, out, Mm, can, cd, tit_clip(ten), mx, luu, so); G["_dung"].append(V["_dung"])
        except SystemExit as e: V = None; print("  bo luot giam khao:", str(e)[:120], flush=True)
        if V:
            hang = {z: k for k, z in enumerate(dict.fromkeys(z for z in V["ranking"] if 0 <= z < len(out)))}
            for v in V["verdicts"]:
                if not 0 <= v["id"] < len(out): continue
                o = out[v["id"]]; o["diem_cu"] = o["diem"]; o["diem"] = max(0, min(100, round(.75 * v["score"] + .25 * o["diem"]))); o["tich"] = o["diem"] >= DIEM_TICH3[muc] and v["swipe_at"] >= min(12, .2 * o["dai"])
                o["hang"] = hang.get(v["id"], 99) + 1; o["nhan"] = [o["nhan"][0].split(": ", 1)[0] + ": " + v["why_vi"]]; o["yeu"] = v["weakness"]
                h = hop_hook(segs, o["_ks"], [k for k in v["hooks"] if o["_ks"][0] <= k["a"] <= o["_ks"][-1]], N, o["dai"], toc, mx)
                o["hooks"] = h + [k for k in o["hooks"] if all(k["a"] != y["a"] for y in h)][:1] if h else o["hooks"]; o["hook"] = 0 if h and not v["opening_strong"] else -1
                o["tit"] = list(dict.fromkeys([t.strip() for t in v["titles"]] + o["tit"]))
    so = {}
    for o in out: so.setdefault(o["vu"], []).append(o)
    for v, (_, L) in enumerate(so.items(), 1):
        for k, o in enumerate(L, 1): o.update(vu=v, part=k, tong=len(L))
    for o in out: o.pop("_ks", None)
    return loai, G, out

def lam(clip, **kw):
    t0 = time.time(); goc = re.sub(r"\s*\[[A-Za-z0-9_-]{8,}\]$", "", os.path.splitext(os.path.basename(clip))[0]); ten = sach(goc) or "clip"
    D = os.path.join(RA, ten); os.makedirs(D, exist_ok=True); print("==", ten, flush=True)
    x = doc_tieng(clip); segs = nghe(clip, os.path.join(D, "loi-thoai.json"), x)
    if not segs: print("  khong nghe ra loi nao"); return
    n = len(x) // SR; cach = kw.pop("cach", "nghe"); print("  Gemini doc loi thoai..." if cach in ("nghe", "gemini") else "" if cach == "deepseek" else "  do hinh, cham diem...", flush=True)
    import gemini, deepseek
    lm = lambda: chuyen_dong(clip, n, os.path.join(D, "hinh.npy"))
    if cach == "deepseek": gemini.NHA = "deepseek"; print("  DeepSeek doc loi thoai...", flush=True); loai, G, ds = phan_tich_g(x, segs, ten=goc, luu=os.path.join(D, "deepseek"), lay_mot=lm, **kw)
    elif cach == "nghe":
        print("  do hinh, do tieng...", flush=True)
        try: loai, G, ds = phan_tich_g(x, segs, ten=goc, luu=os.path.join(D, "gemini"), clip=clip, mot=chuyen_dong(clip, n, os.path.join(D, "hinh.npy")), **kw)
        except SystemExit as e:
            if "het luot" not in str(e) or not deepseek.khoa(False): raise
            print("  Gemini het luot, chuyen sang DeepSeek doc loi thoai...", flush=True); gemini.NHA = "deepseek"
            loai, G, ds = phan_tich_g(x, segs, ten=goc, luu=os.path.join(D, "deepseek"), lay_mot=lm, **kw)
    elif cach == "gemini": loai, G, ds = phan_tich_g(x, segs, ten=goc, luu=os.path.join(D, "gemini"), lay_mot=lm, **kw)
    else: kw.pop("mo_ta", None); loai, S, P, ds = phan_tich(x, segs, chuyen_dong(clip, n, os.path.join(D, "hinh.npy")), ten=goc, **kw)
    J = dict(clip=os.path.abspath(clip), ten=ten, dai=n, loai=loai, toc=kw.get("toc", 1.1), part=ds)
    json.dump(J, open(os.path.join(D, "part.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    L = [f"# {ten}", f"Clip {mmss(n)} · loại {__import__('chu_de').lay(loai)['ten'] if loai in __import__('chu_de').CHU_DE else loai} ·{len({d['vu'] for d in ds})} vụ · {len(ds)} part", "", "| Vụ | Part | Điểm | Từ – đến | Dài | Bỏ | Vì sao | Câu đắt nhất | Hook |", "|---|---|---|---|---|---|---|---|---|"]
    L += [f"| {d['vu']} | {d['part']}/{d['tong']} | {d['diem']} | {mmss(d['tu'])} – {mmss(d['den'])} | {d['dai']:.0f}s | {d['bo']:.0f}s | {', '.join(d['nhan'])} | {d['cau_dat'][:90].replace('|', '/')} | {d['hooks'][d['hook']]['t'][:60] if d['hook'] >= 0 else 'vào thẳng: ' + d['cau_mo'][:45]} |" for d in ds]
    open(os.path.join(D, "bang.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
    print(f"  {len(ds)} part, {time.time() - t0:.0f}s -> {os.path.join(D, 'part.json')}", flush=True)
    return ds

if __name__ == "__main__":
    A = sys.argv[1:]; kw, clips = {}, []
    if "--nguong" in A or "--khong-capcut" in A:              # tool .exe ban cu dang mo
        import runpy; runpy.run_path(os.path.join(HERE, "loc-ban1.py"), run_name="__main__"); sys.exit()
    while A:
        a = A.pop(0)
        if a in ("--muc", "--loai", "--cach"): kw[a[2:]] = A.pop(0)
        elif a == "--mo-ta": kw["mo_ta"] = A.pop(0)
        elif a == "--toc": kw["toc"] = float(A.pop(0))
        elif a == "--min": kw["mn"] = float(A.pop(0))
        elif a == "--max": kw["mx"] = float(A.pop(0))
        else: clips.append(a)
    if not clips: sys.exit("Chua co clip")
    for c in clips:
        try: lam(c, **kw)
        except (SystemExit, Exception) as e:
            import traceback; o = [f"{os.path.basename(f.filename)}:{f.lineno}" for f in traceback.extract_tb(e.__traceback__)][-3:]
            print("  LOI:", " ".join(str(e).split()) or type(e).__name__, ("(" + " > ".join(o) + ")") if o and not isinstance(e, SystemExit) else "", flush=True)

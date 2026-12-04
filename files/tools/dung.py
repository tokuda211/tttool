# python -I -B -X utf8 dung.py capcut|xem <chon.json>
# chon.json: {"clip","ten","toc","lat":bool,"deep":bool,"part":[{"cuts","hook":{a,b}|null,"tit","nhan"}]}
import copy, hashlib, json, os, subprocess, sys, tempfile, time, uuid
B = os.environ.get("TT_BIN") or r"D:\Claude\installers\ffmpeg\ffmpeg-9.1-essentials_build\bin"
ROOT = os.environ.get("TT_CAPCUT_DRAFTS") or r"D:\CapCut Drafts"; MAU = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "mau")
US = 1_000_000; nid = lambda: str(uuid.uuid4()).upper()

def thong_tin(clip):
    pr = json.loads(subprocess.run([B + r"\ffprobe.exe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height:format=duration", "-of", "json", clip], capture_output=True, text=True, encoding="utf-8", check=True).stdout)
    return pr["streams"][0]["width"], pr["streams"][0]["height"], float(pr["format"]["duration"])
def khung(w, h):                                               # (cat ngang, cat doc, ti le cao) -> hinh giua vuong, keo doc nhe nhu mau
    if w / h >= 4 / 3: return (h * 4 / 3) / w, 1.0, 4 / 3
    return (1.0, w / h, 1.0) if h > w else (h / w, 1.0, 1.0)
def khuc(p): return ([[p["hook"]["a"], p["hook"]["b"]]] if p.get("hook") else []) + p["cuts"]

def capcut(J):
    A = json.load(open(MAU + r"\mau-capcut.json", encoding="utf-8")); O = json.load(open(MAU + r"\mau-mojca.json", encoding="utf-8"))
    w, h, dur = thong_tin(J["clip"]); cx, cy, ky = khung(w, h); toc = J["toc"]; p = os.path.abspath(J["clip"]).replace("\\", "/")
    ten = "LOC " + J["ten"][:45].strip(" ."); name, k = ten, 2
    while os.path.exists(os.path.join(ROOT, name)): name = f"{ten} ({k})"; k += 1
    D = copy.deepcopy(A["draft"]); D.update(id=nid(), name=name); M = D["materials"]
    def them(kind, x, **kw): y = copy.deepcopy(x); y.update(kw, id=nid()); M.setdefault(kind, []).append(y); return y["id"]
    def refs(R, bo=()): return [them(k, x) for k, x in R if k not in bo]
    def track(t, flag=0): x = {"id": nid(), "type": t, "flag": flag, "attribute": 0, "name": "", "is_default_name": True, "segments": []}; D["tracks"].append(x); return x
    vt = track("video"); at = 0; moc = []; mid = str(uuid.uuid4())
    def doan(a, b):
        nonlocal at
        s, L = round(a * US), round(min(b, dur) * US) - round(a * US); T = round(L / toc)
        m = them("videos", A["vmat"], path=p, material_name=os.path.basename(p), duration=int(dur * US), width=w, height=h, local_material_id=mid)
        c = M["videos"][-1]["crop"]
        for key in c: c[key] = .5 + (cx / 2 if "right_x" in key else -cx / 2) if key.endswith("_x") else .5 + (cy / 2 if "lower" in key else -cy / 2)
        M["videos"][-1]["crop_ratio"] = "free"; g = copy.deepcopy(O["vseg"]); r = refs(O["vref"], () if J["deep"] else ("audio_effects",))
        for sp in M["speeds"]:
            if sp["id"] in r: sp["speed"] = toc
        g.update(id=nid(), material_id=m, extra_material_refs=r, speed=toc, source_timerange={"start": s, "duration": L}, target_timerange={"start": at, "duration": T}, uniform_scale={"on": False, "value": 1.0})
        g["clip"].update(scale={"x": 1.0, "y": ky}, transform={"x": 0.0, "y": 0.0}, flip={"vertical": False, "horizontal": bool(J["lat"])})
        vt["segments"].append(g); at += T; return g, T
    for q in J["part"]:
        t0 = at
        if q.get("hook"):
            g, T1 = doan(q["hook"]["a"], q["hook"]["b"]); C = q["cuts"]; g2, T2 = doan(*C[0])
            g["extra_material_refs"].append(them("transitions", O["trans"], duration=int(min(300000, .3 * T1, .3 * T2))))
            for c in C[1:]: doan(*c)
        else:
            for c in q["cuts"]: doan(*c)
        moc.append((t0, at - t0))
    def phu(seg, kind, mat, rf, t0, L, tr, **kw):
        g = copy.deepcopy(seg); g.update(id=nid(), material_id=them(kind, mat, **kw), extra_material_refs=refs(rf), target_timerange={"start": t0, "duration": L}); tr["segments"].append(g); return g
    for e in O["effects"]: phu(e["seg"], "video_effects", e["mat"], [], 0, at, track("effect"))
    phu(O["adjust"]["seg"], "placeholders", O["adjust"]["mat"], O["adjust"]["refs"], 0, at, track("adjust"))
    if os.path.exists(O["photo"]["mat"]["path"]): phu(O["photo"]["seg"], "videos", O["photo"]["mat"], O["photo"]["refs"], 0, at, track("video", 2))["source_timerange"] = {"start": 0, "duration": at}
    tt, tp = track("text"), track("text")
    for q, (t0, L) in zip(J["part"], moc):
        for tr, chu, y, co in ((tt, q["tit"], .74, 10), (tp, q["nhan"], -.68, 9)):
            if not chu.strip(): continue
            st = json.loads(O["text"]["mat"]["content"]); st["text"] = chu; st["styles"] = st["styles"][:1]; st["styles"][0].update(range=[0, len(chu.encode("utf-16-le")) // 2], size=co)
            g = phu(O["text"]["seg"], "texts", O["text"]["mat"], O["text"]["refs"], t0, L, tr, content=json.dumps(st, ensure_ascii=False), font_size=float(co)); g["clip"]["transform"] = {"x": 0.0, "y": y}
    D["duration"] = at; now = int(time.time() * US); out = os.path.join(ROOT, name); tmp = out + ".dang-tao"; os.makedirs(tmp)
    json.dump(D, open(os.path.join(tmp, "draft_content.json"), "w", encoding="utf-8"), ensure_ascii=False)
    me = copy.deepcopy(A["meta"]); me.update(draft_id=nid(), draft_name=name, draft_fold_path=out.replace("\\", "/"), draft_root_path=ROOT.replace("\\", "/"), tm_duration=at, tm_draft_create=now, tm_draft_modified=now)
    json.dump(me, open(os.path.join(tmp, "draft_meta_info.json"), "w", encoding="utf-8"), ensure_ascii=False)
    os.rename(tmp, out); print(f"CAPCUT {name} | {len(moc)} part | " + " ".join(f"{L / US:.0f}s" for _, L in moc), flush=True)

def capcut_na(J):
    """Mau New audit: 2 lop video nghieng +-11, 4K + Film Wave + Zoom Lens + Noise, song am, adjust, tit vang nen den."""
    A = json.load(open(MAU + r"\mau-capcut.json", encoding="utf-8")); NA = json.load(open(MAU + r"\mau-new-audit.json", encoding="utf-8")); O = json.load(open(MAU + r"\mau-mojca.json", encoding="utf-8"))
    m = J.get("mau", "new")
    if m == "new": N = NA
    else:                                                      # mau rut tu du an anh (rx-<ten>.json) hoac Tron
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import reaction; N = reaction.mau_rx(m)
    if not N.get("tit"): N = dict(N, tit=NA["tit"])
    w, h, dur = thong_tin(J["clip"]); toc = J["toc"]; p = os.path.abspath(J["clip"]).replace("\\", "/")
    ten = "LOC " + J["ten"][:45].strip(" ."); name, k = ten, 2
    while os.path.exists(os.path.join(ROOT, name)): name = f"{ten} ({k})"; k += 1
    D = copy.deepcopy(A["draft"]); D.update(id=nid(), name=name); M = D["materials"]
    def them(kind, x, **kw): y = copy.deepcopy(x); y.update(kw, id=nid()); M.setdefault(kind, []).append(y); return y["id"]
    def track(L): x = {"id": nid(), "type": L["track"]["type"], "flag": L["track"]["flag"], "attribute": L["track"]["attribute"], "name": "", "is_default_name": True, "segments": []}; D["tracks"].append(x); return x
    def dat(L, tr, t0, T, **kw):
        g = copy.deepcopy(L["seg"]); r = [them(k, x) for k, x in L["refs"] if J["deep"] or k != "audio_effects"]
        for sp in M.get("speeds", []):
            if sp["id"] in r: sp["speed"] = toc
        g.update(kw, id=nid(), material_id=them(L["kind"], L["mat"]), extra_material_refs=r, target_timerange={"start": t0, "duration": T}); tr["segments"].append(g); return g
    VT = [track(L) for L in N["video"]]; at = 0; moc = []; pt0 = 0
    NL = round(float(J.get("lat_moi") or 0) * US)                  # cu NL micro giay (tinh tu dau part) lat ngang 1 lan; 0 = khong
    def doan(a, b):
        """Dat mot khuc nguon [a,b] len 2 lop; co lat deu thi chia khuc o moc lat. Tra ve (gs khuc dau, T dau, gs khuc cuoi, T cuoi)."""
        nonlocal at
        s, L = round(a * US), round(min(b, dur) * US) - round(a * US); T = round(L / toc); P = []; u = 0
        while u < T:
            k = (at + u - pt0) // NL if NL else 0; v = min(T, (k + 1) * NL + pt0 - at) if NL else T
            if NL and v - u < 100000: v = min(T, v + NL)                # khuc vun < 0.1s: gop sang khuc sau
            if T - v < 100000: v = T                                   # khuc thua < 0.1s: gop vao
            P.append((u, v, bool(J["lat"]) != bool(k % 2))); u = v
        out = []
        for u, v, lat in P:
            ss = s + round(u * toc); ll = (s + L if v == T else s + round(v * toc)) - ss; gs = []
            for Lp, tr in zip(N["video"], VT):
                Lv = dict(Lp, mat=dict(Lp["mat"], path=p, material_name=os.path.basename(p), duration=int(dur * US), width=w, height=h, local_material_id=str(uuid.uuid4())))
                g = dat(Lv, tr, at + u, v - u, speed=toc, source_timerange={"start": ss, "duration": ll})
                g["clip"]["flip"] = {"vertical": False, "horizontal": lat}; gs.append(g)
            out.append((gs, v - u))
        at += T; return out[0][0], out[0][1], out[-1][0], out[-1][1]
    for q in J["part"]:
        t0 = pt0 = at
        if q.get("hook"):
            _, _, gs, T1 = doan(q["hook"]["a"], q["hook"]["b"]); C = q["cuts"]; _, T2, _, _ = doan(*C[0])
            for g in gs: g["extra_material_refs"].append(them("transitions", O["trans"], duration=int(min(300000, .3 * T1, .3 * T2))))
            for c in C[1:]: doan(*c)
        else:
            for c in q["cuts"]: doan(*c)
        moc.append((t0, at - t0))
    for L in N["phu"]:
        g = dat(L, track(L), 0, at)
        if g.get("source_timerange"): g["source_timerange"] = {"start": 0, "duration": at}
    tt = track(N["tit"])
    for q, (t0, L) in zip(J["part"], moc):
        chu = q["tit"].strip()
        if not chu: continue
        st = json.loads(N["tit"]["mat"]["content"]); st["text"] = chu; st["styles"] = st["styles"][:1]; st["styles"][0]["range"] = [0, len(chu.encode("utf-16-le")) // 2]
        g = copy.deepcopy(N["tit"]["seg"]); g.update(id=nid(), material_id=them("texts", N["tit"]["mat"], content=json.dumps(st, ensure_ascii=False)), extra_material_refs=[them(k, x) for k, x in N["tit"]["refs"]], target_timerange={"start": t0, "duration": L}); tt["segments"].append(g)
    D["duration"] = at; now = int(time.time() * US); out = os.path.join(ROOT, name); tmp = out + ".dang-tao"; os.makedirs(tmp)
    json.dump(D, open(os.path.join(tmp, "draft_content.json"), "w", encoding="utf-8"), ensure_ascii=False)
    me = copy.deepcopy(A["meta"]); me.update(draft_id=nid(), draft_name=name, draft_fold_path=out.replace("\\", "/"), draft_root_path=ROOT.replace("\\", "/"), tm_duration=at, tm_draft_create=now, tm_draft_modified=now)
    json.dump(me, open(os.path.join(tmp, "draft_meta_info.json"), "w", encoding="utf-8"), ensure_ascii=False)
    os.rename(tmp, out); print(f"CAPCUT {name} | {len(moc)} part | " + " ".join(f"{L / US:.0f}s" for _, L in moc), flush=True)

def xem(J):
    w, h, dur = thong_tin(J["clip"]); cx, cy, ky = khung(w, h); q = J["part"][0]; K = khuc(q); a = []; f = []; ng = "--ngang" in sys.argv     # ngang: khung goc, khong lat (xem trong tool)
    for i, (s, e) in enumerate(K):
        a += ["-ss", f"{s:.3f}", "-t", f"{min(e, dur) - s:.3f}", "-i", J["clip"]]
        f.append(f"[{i}:v:0]" + ("scale=-2:480,setsar=1" if ng else f"crop=iw*{cx:.5f}:ih*{cy:.5f},scale=540:540,setsar=1{',hflip' if J['lat'] else ''}") + f",fps=30,setpts=(PTS-STARTPTS)/{J['toc']}[v{i}];[{i}:a:0]asetpts=PTS-STARTPTS,atempo={J['toc']},aresample=48000[a{i}]")
    f.append("".join(f"[v{i}][a{i}]" for i in range(len(K))) + f"concat=n={len(K)}:v=1:a=1[v][a]")
    out = os.path.join(tempfile.gettempdir(), "loc-xem-" + hashlib.md5(json.dumps([J["clip"], K, J["lat"], J["toc"], ng]).encode()).hexdigest()[:10] + ".mp4")
    if not os.path.exists(out):
        subprocess.run([B + r"\ffmpeg.exe", "-v", "error", "-y", *a, "-filter_complex", ";".join(f), "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-preset", "ultrafast", "-crf", "26", "-c:a", "aac", out + ".tmp.mp4"], check=True); os.replace(out + ".tmp.mp4", out)
    print("XEM " + out + (f"|{w / h:.4f}" if ng else ""), flush=True)
    if "--khong-mo" not in sys.argv and not ng: subprocess.run([B + r"\ffplay.exe", "-hide_banner", "-loglevel", "error", "-autoexit", "-x", "640", "-y", "640", "-window_title", f"{q['nhan']} - {q['tit']} (Esc de dong)", out], creationflags=0x08000000)

if __name__ == "__main__":
    J = json.load(open(sys.argv[-1], encoding="utf-8-sig"))
    try: {"capcut": capcut if J.get("mau") == "mojca" else capcut_na, "xem": xem}[sys.argv[1]](J)
    except (Exception, SystemExit) as e: print("LOI:", type(e).__name__, " ".join(str(e).split())[:300], flush=True); sys.exit(1)

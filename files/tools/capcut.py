# Tao du an CapCut tu cac doan da chon. tao(clip, ds, ten) -> thu muc du an. Khong sua du an co san.
import copy, json, os, subprocess, time, uuid
ROOT = os.environ.get("TT_CAPCUT_DRAFTS") or r"D:\CapCut Drafts"
MAU = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "mau", "mau-capcut.json")
FP = os.path.join(os.environ.get("TT_BIN") or r"D:\Claude\installers\ffmpeg\ffmpeg-9.1-essentials_build\bin", "ffprobe.exe")
US = 1_000_000
nid = lambda: str(uuid.uuid4()).upper()
mmss = lambda t: f"{int(t) // 60:02d}:{int(t) % 60:02d}"

def tao(clip, ds, ten):
    M0 = json.load(open(MAU, encoding="utf-8"))
    name, k = ten, 2
    while os.path.exists(os.path.join(ROOT, name)): name = f"{ten} ({k})"; k += 1
    pr = json.loads(subprocess.run([FP, "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height:format=duration", "-of", "json", clip], capture_output=True, text=True, encoding="utf-8", check=True).stdout)
    w, h, dur = pr["streams"][0]["width"], pr["streams"][0]["height"], int(float(pr["format"]["duration"]) * US)
    D = copy.deepcopy(M0["draft"]); D["id"] = nid(); D["name"] = name; M = D["materials"]; p = os.path.abspath(clip).replace("\\", "/")
    def refs(which):
        out = []
        for kind, x in M0[which]:
            y = copy.deepcopy(x); y["id"] = nid(); M.setdefault(kind, []).append(y); out.append(y["id"])
        return out
    tr = lambda t: {"id": nid(), "type": t, "flag": 0, "attribute": 0, "name": "", "is_default_name": True, "segments": []}
    vt, tt = tr("video"), tr("text"); at = 0
    for i, d in enumerate(ds, 1):
        s, L = int(d["tu"] * US), int(min(d["den"] * US, dur) - d["tu"] * US)
        v = copy.deepcopy(M0["vmat"]); v.update(id=nid(), path=p, material_name=os.path.basename(clip), duration=dur, width=w, height=h, local_material_id=str(uuid.uuid4()))
        M["videos"].append(v)
        g = copy.deepcopy(M0["vseg"]); g.update(id=nid(), material_id=v["id"], extra_material_refs=refs("vref"), source_timerange={"start": s, "duration": L}, target_timerange={"start": at, "duration": L})
        vt["segments"].append(g)
        chu = f"#{i} | {d['diem']}d | {mmss(d['tu'])} | {d['dai']:.0f}s"
        c = copy.deepcopy(M0["tmat"]); c["id"] = nid(); st = json.loads(c["content"]); st["text"] = chu; st["styles"][0]["range"] = [0, len(chu)]; c["content"] = json.dumps(st)
        M["texts"].append(c)
        q = copy.deepcopy(M0["tseg"]); q.update(id=nid(), material_id=c["id"], extra_material_refs=[], target_timerange={"start": at, "duration": min(4 * US, L)})
        tt["segments"].append(q); at += L
    D["tracks"] = [vt, tt]; D["duration"] = at; now = int(time.time() * US); out = os.path.join(ROOT, name); tmp = out + ".dang-tao"
    os.makedirs(tmp)
    json.dump(D, open(os.path.join(tmp, "draft_content.json"), "w", encoding="utf-8"), ensure_ascii=False)
    meta = copy.deepcopy(M0["meta"])
    meta.update(draft_id=nid(), draft_name=name, draft_fold_path=out.replace("\\", "/"), draft_root_path=ROOT.replace("\\", "/"), tm_duration=at, tm_draft_create=now, tm_draft_modified=now)
    json.dump(meta, open(os.path.join(tmp, "draft_meta_info.json"), "w", encoding="utf-8"), ensure_ascii=False)
    os.rename(tmp, out); return out

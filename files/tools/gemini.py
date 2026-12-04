# Gemini doc loi thoai (chi gui CHU, khong gui video/tieng), tra ve cac part dang cat. Khoa: GEMINI_API_KEY (bien moi truong/registry), khong in ra.
import hashlib, json, os, time, urllib.error, urllib.request, winreg
MODELS = ["gemini-flash-latest", "gemini-3.8-flash", "gemini-3.7-flash", "gemini-3.6-flash", "gemini-4-hydrogen", "gemini-3.5-flash", "gemini-3-flash-preview"]; BAN = "g6"
import chu_de
NHAN = chu_de.NHAN
STR, INT = {"type": "STRING"}, {"type": "INTEGER"}
S = lambda **p: {"type": "OBJECT", "properties": p, "required": list(p), "propertyOrdering": list(p)}
ARR = lambda x: {"type": "ARRAY", "items": x}
def tag_sch(cd): return ARR({"type": "STRING", "enum": list(cd["tags"])})
def schema(cd):
    T = tag_sch(cd)
    return S(clip_summary=STR, map=ARR(S(a=INT, b=INT, what=STR, tags=T, heat=INT, title=STR, why_vi=STR)), parts=ARR(S(story=INT, start=INT, end=INT, conflict=STR, climax=INT, payoff=STR, drop=ARR(S(a=INT, b=INT)),
        hooks=ARR(S(a=INT, b=INT, why=STR)), opening_strong={"type": "BOOLEAN"}, titles=ARR(STR),
        tags=T, shock=INT, tension=INT, anger=INT, reversal=INT, standalone=INT, ending=INT, why_vi=STR)))
TAG = tag_sch(chu_de.lay("audit")); SCHEMA = schema(chu_de.lay("audit"))
LOAI = {k: v["mo_ta"] for k, v in chu_de.CHU_DE.items()}

def khoa():                                                      # uu tien khoa moi trong registry (bien cua tien trinh co the cu)
    k = ""
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as r: k = winreg.QueryValueEx(r, "GEMINI_API_KEY")[0]
    except OSError: pass
    k = (k or os.environ.get("GEMINI_API_KEY") or "").strip()
    if not k: raise SystemExit("Chua co khoa GEMINI_API_KEY")
    return k

def goi(prompt, sch=None):
    body = {"contents": [{"role": "user", "parts": [{"text": prompt}]}], "generationConfig": {"temperature": .2, "maxOutputTokens": 60000, "responseMimeType": "application/json", "responseSchema": sch or SCHEMA}}
    err = ""
    global MODELS
    for lan in range(3):                                         # ban/het han muc thi doi model ngay, het vong moi cho
        for m in list(MODELS):
            rq = urllib.request.Request(f"https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent", json.dumps(body).encode(), {"Content-Type": "application/json", "x-goog-api-key": khoa(), "User-Agent": "clip-finder/1.0"})
            try:
                r = json.load(urllib.request.urlopen(rq, timeout=120)); c = r["candidates"][0]
                t = "".join(p.get("text", "") for p in c["content"]["parts"] if not p.get("thought"))
                d = json.loads(t); MODELS = [m] + [k for k in MODELS if k != m]       # model nao chay duoc thi dung tiep
                return d, r.get("usageMetadata", {}), r.get("modelVersion", m)
            except urllib.error.HTTPError as e:
                err = f"{m} {e.code} " + " ".join(e.read().decode(errors="replace").split())[:200]
                if e.code in (400, 401, 403): raise SystemExit("Gemini loi: " + err)
            except (OSError, ValueError, KeyError) as e:
                err = f"{m} {type(e).__name__} {e}"
        time.sleep(20 * (lan + 1))
    raise SystemExit("Gemini het luot hoac dang ban. " + err)

NHA = "gemini"                                                   # "deepseek" = doc bang DeepSeek; Gemini het luot thi tu chuyen
def goi_nha(P, sch=None):
    global NHA
    import deepseek
    sch = sch or SCHEMA
    if NHA == "gemini":
        try: r, u, m = goi(P, sch); return r, dict(model=m, vao=u.get("promptTokenCount"), ra=u.get("candidatesTokenCount"), nghi=u.get("thoughtsTokenCount"))
        except SystemExit as e:
            if "loi:" in str(e) or not deepseek.khoa(False): raise
            print("  Gemini het luot, chuyen sang DeepSeek", flush=True); NHA = "deepseek"
    return deepseek.goi(P, sch)

def doc(segs, cd, ten, toc, mn, mx, luu, gc=None):
    """Clip dai chia thanh cua so ~14 phut (chong 100s) de khong doc luot; tra ve cac part theo chi so cau."""
    W, i = [], 0
    while i < len(segs):
        j = i
        while j + 1 < len(segs) and segs[j + 1]["e"] - segs[i]["s"] < 840: j += 1
        if len(segs) - 1 - j and segs[-1]["e"] - segs[j]["e"] < 240: j = len(segs) - 1
        W.append((i, j))
        if j >= len(segs) - 1: break
        k = j
        while k > i and segs[j]["e"] - segs[k]["s"] < 100: k -= 1
        i = max(k, i + 1)
    R = {"parts": [], "map": [], "_dung": []}
    for z, (i, j) in enumerate(W):
        print(f"  {'DeepSeek' if NHA == 'deepseek' else 'Gemini'} doc {z + 1}/{len(W)}", flush=True); r = doc1(segs, i, j, cd, ten, toc, mn, mx, luu, gc); R["_dung"].append(r["_dung"])
        R["map"] += [dict(b, z=z) for b in r["map"]]
        for p in r["parts"]: R["parts"].append(dict(p, story=z * 1000 + p["story"]))
    return R

def doc1(segs, i0, i1, cd, ten, toc, mn, mx, luu, gc=None):
    lo, hi = round((mn + 4) * toc), round((mx - 6) * toc)
    xd = cd["tags"] is chu_de.XUNG_DOT
    dong = "\n".join(f"{i}|{g['s']:.0f}|{g['t']}{gc[i] if gc else ''}" for i, g in enumerate(segs) if i0 <= i <= i1)
    P = f"""You are the best short-form editor on TikTok. Below is the machine transcript of part of a long video ({cd['mo_ta']}). Title: {ten}
Format of each line: index|start second|text{' [measured notes: silences, loud moments, camera movement]' if gc else ''}. There are no speaker labels and some words are misheard: infer who is speaking.{'' if xd else ' The video is visual: a long silence or a stretch of camera movement with few words often means something is being SHOWN (a reveal, a montage, a find); judge it from the words around it.'}

JOB: list every stretch that can hold a stranger and {cd['viec']}, and cut it into parts. Understand the story, do not count keywords.
Take a stretch if it contains ANY of these (tags):
{chu_de.the(cd)}
{'The angry or mocking commentary of the filmer about what the opponent just did, and the exposing of the opponent, DO count (as later parts of the same story), even without the opponent on screen.' if xd else 'The reaction and commentary right after a key moment DO count as part of that moment.'}
Leave out only dead material: {cd['chet']}.
Missing a usable stretch is the WORST mistake, worse than including an average one: the human reviews your list and unticks the weak ones. Go through the excerpt from top to bottom; before answering, look at every stretch longer than 40 seconds you left out and check again that it has none of the tags. Cover a long confrontation completely with consecutive parts. If a tagged moment is shorter than a part, extend it with the context before it and the reaction after it. Never invent drama: if a stretch is weak, list it with honest low scores, and if it has no tag, leave it out.

STEP 1, map: walk through the excerpt line by line and split ALL of it, first line to last line, no gaps, into blocks of about 15-60 seconds. For each block: what happens (one short English sentence), tags (empty list = dead material), heat 0-10 ({cd['nong']}), a short truthful English on-screen title and why_vi (Vietnamese, one short sentence).
STEP 2, parts: turn the mapped blocks that have tags into parts. Every tagged block must end up inside some part (join neighbouring blocks, also with the short context between them).

Rules for each part:
- start/end are line indexes, inclusive. Source length between start of first line and end of last line must be about {lo}-{hi} seconds after removing the dropped lines (so it can be longer before dropping). Long confrontations become several consecutive parts with the same story number; every part needs its own strongest moment. Never overlap parts.
- {cd['dau']} Include just enough context for a stranger. End right after a payoff, or, if the story continues in the next part, on the most suspenseful line.
- drop: index ranges inside the part that are dead weight (filler, repetition, pauses, side chat), at most about 35% of the part. Keep every line needed to understand the next one. Never drop the first or last line or the climax.
- hooks: 1-3 best cold-open quotes from inside this part or the climax, each 1.5-4 seconds long (1-3 consecutive lines), the most shocking or curiosity-provoking, understandable alone. opening_strong = true only if the first 3 seconds of the part are already as gripping as the best hook.
- titles: 2 short English on-screen titles (max 45 characters), punchy and truthful; quoting a real line is great. No claims that are not in the transcript.
- climax: index of the climax line. payoff: one English sentence.
- tags: every tag that applies, the main one first.
- Scores 0-10 relative to typical viral clips of this genre (3 = weak, 5 = decent, 7 = strong, 9 = exceptional): {chu_de.diem_txt(cd)}, standalone (stranger understands it), ending.
- conflict and why_vi in Vietnamese, one short sentence each (why_vi: why people would keep watching).

TRANSCRIPT
{dong}"""
    h = hashlib.md5((BAN + P).encode()).hexdigest()[:10]; f = f"{luu}-{h}.json"
    if os.path.exists(f): return json.load(open(f, encoding="utf-8"))
    r, u = goi_nha(P, schema(cd)); r["_dung"] = u
    json.dump(r, open(f, "w", encoding="utf-8"), ensure_ascii=False, indent=1); return r

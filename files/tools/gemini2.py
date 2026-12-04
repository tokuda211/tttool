# Ban 3: luot 1 Gemini NGHE tieng + loi thoai (anh dong y gui tieng 2026-11-30, khong gui hinh); luot 2 bien tap ca clip; luot 3 giam khao + hook + tit.
import base64, hashlib, json, os, subprocess, time, urllib.error, urllib.request
import numpy as np
from gemini import ARR, INT, NHAN, S, STR, khoa, tag_sch
from nghe import FF, SR
import chu_de
BAN = "n2"; BOOL = {"type": "BOOLEAN"}
MODELS = ["gemini-pro-latest", "gemini-4-argon", "gemini-4-neon", "gemini-flash-latest", "gemini-3.8-flash", "gemini-3.7-flash", "gemini-3.6-flash", "gemini-4-hydrogen", "gemini-3.5-flash", "gemini-3-flash-preview"]
_RA = os.environ.get("TT_LOC_RA") or r"D:\Claude\loc-doan-hay"; GU = os.path.join(_RA, "gu.json"); GU_CC = os.path.join(_RA, "gu-capcut.json")
HET = set()
S1 = lambda cd: S(setting=STR, map=ARR(S(a=INT, b=INT, who=STR, what=STR, heard=STR, tags=tag_sch(cd), shock=INT, tension=INT, anger=INT, reversal=INT, funny=INT, title=STR, why_vi=STR)))
S2 = lambda cd: S(parts=ARR(S(story=INT, start=INT, end=INT, conflict=STR, climax=INT, payoff=STR, drop=ARR(S(a=INT, b=INT)), opening_strong=BOOL, titles=ARR(STR), tags=tag_sch(cd), shock=INT, tension=INT, anger=INT, reversal=INT, standalone=INT, ending=INT, why_vi=STR)))
S3 = S(verdicts=ARR(S(id=INT, first3s=STR, swipe_at=INT, weakness=STR, strength=STR, score=INT, why_vi=STR, hooks=ARR(S(a=INT, b=INT, why=STR)), opening_strong=BOOL, titles=ARR(STR))), ranking=ARR(INT))

def goi(parts, schema, nhiet=.2):
    body = json.dumps({"contents": [{"role": "user", "parts": parts}], "generationConfig": {"temperature": nhiet, "maxOutputTokens": 60000, "responseMimeType": "application/json", "responseSchema": schema}}).encode(); err = "het luot moi model"
    for lan in range(3):
        for m in [m for m in MODELS if m not in HET]:
            rq = urllib.request.Request(f"https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent", body, {"Content-Type": "application/json", "x-goog-api-key": khoa(), "User-Agent": "clip-finder/1.0"})
            try:
                r = json.load(urllib.request.urlopen(rq, timeout=240)); c = r["candidates"][0]
                d = json.loads("".join(p.get("text", "") for p in c["content"]["parts"] if not p.get("thought"))); u = r.get("usageMetadata", {})
                return d, dict(model=r.get("modelVersion", m), vao=u.get("promptTokenCount"), ra=u.get("candidatesTokenCount"))
            except urllib.error.HTTPError as e:
                t = " ".join(e.read().decode(errors="replace").split()); err = f"{m} {e.code} {t[:200]}"
                if e.code in (401, 403) or "API key" in t: raise SystemExit("Gemini loi khoa: " + err)
                if e.code in (400, 404) or (e.code == 429 and ("PerDay" in t or "limit: 0" in t)): HET.add(m)      # model nay hom nay khong dung duoc
                print(f"    ({m} {e.code}{' het luot ngay' if m in HET else ''})", flush=True); os.environ.get("GDEBUG") and print(t[:1500])
            except (OSError, ValueError, KeyError) as e: err = f"{m} {type(e).__name__} {e}"; print(f"    ({m} {type(e).__name__})", flush=True)
        if all(m in HET for m in MODELS): break
        time.sleep(20 * (lan + 1))
    raise SystemExit("Gemini het luot hoac dang ban, thu lai sau (phan da nghe van duoc giu). " + err)

def nho(luu, ten, prompt, lam):
    f = f"{luu}-{ten}-{hashlib.md5((BAN + prompt).encode()).hexdigest()[:10]}.json"
    if os.path.exists(f): return json.load(open(f, encoding="utf-8"))
    r, u = lam(); r["_dung"] = u; json.dump(r, open(f, "w", encoding="utf-8"), ensure_ascii=False, indent=1); return r

def ghi_chu(x, segs, mot):
    """Do to / khoang im / hinh giat, ghi vao tung dong loi."""
    n = len(x) // SR; db = 20 * np.log10(np.sqrt((x[:n * SR].reshape(n, SR) ** 2).mean(1)) + 1e-5)
    L = np.array([db[int(g["s"]):max(int(g["s"]) + 1, int(g["e"]) + 1)].max(initial=-99) for g in segs]); m = np.median(L); hi = np.percentile(mot, 93) if len(mot) and mot.max() > 0 else 9e9; out = []
    for i, g in enumerate(segs):
        t = [] if L[i] < m + 4 else ["LOUD" if L[i] < m + 7 else "VERY LOUD"]; ho = g["s"] - segs[i - 1]["e"] if i else 0
        if ho >= 3: a, b = int(segs[i - 1]["e"]), int(g["s"]); t.append(("noise without words " if db[a:b].max(initial=-99) > m - 2 else "silence ") + f"{ho:.0f}s before")
        a = int(g["s"]); v = mot[a:max(a + 1, int(g["e"]) + 1)]
        if len(v) and v.max() >= hi: t.append("camera shaking")
        out.append(" [" + ", ".join(t) + "]" if t else "")
    return out

def tieng(clip, a, b):
    r = subprocess.run([FF, "-v", "error", "-ss", f"{a:.2f}", "-t", f"{b - a:.2f}", "-i", clip, "-map", "0:a:0", "-vn", "-ac", "1", "-ar", "16000", "-c:a", "libopus", "-b:a", "24k", "-f", "ogg", "-"], capture_output=True)
    if r.returncode or not r.stdout: raise SystemExit("Khong tach duoc tieng")
    return r.stdout

TIEU = """Tags (a block may have several; empty list = dead material):
- cai_nhau: arguing, confrontation, sharp question-and-answer, shouting, insults.
- de_doa: threats (police, arrest, violence, camera), ultimatums, warnings.
- danh_nhau: fighting, pushing, grabbing, blocking, chasing, physical contact, arrest.
- vo_li: unreasonable demand or accusation, made-up rules, contradiction, lie, playing the victim, refusing to answer.
- luat_chen_ep: police, security, staff or officials using law, uniform or made-up law to pressure someone; double standards; abuse of power.
- kho_chiu: infuriating behaviour: rude, arrogant, entitled, condescending, hypocritical, scamming, theft, bullying.
- boc_phot: something embarrassing, suspicious or hypocritical about the opponent is exposed.
- lat_keo: comeback, reversal, bully backs down or is caught out or taught the law.
- hai: genuinely funny exchange."""

def mau_gu(ten):
    L = []
    if os.path.exists(GU_CC):
        for c in json.load(open(GU_CC, encoding="utf-8")):
            if c["ten"] != ten: L += ["Moments the editor kept in another clip:"] + ["+ " + t for t in c["lay"][:8]] + ["Moments the editor skipped in that clip:"] + ["- " + t for t in c["bo"][:8]]
    if os.path.exists(GU):
        D = [g for g in json.load(open(GU, encoding="utf-8")) if g["ten"] != ten][-30:]
        if D: L += ["Parts the editor rated (most trustworthy):"] + [f"{'GOOD' if g['hay'] else 'BAD' + (' (' + g['lydo'] + ')' if g.get('lydo') else '')}: {g.get('vi', '')} | {g.get('loi', '')[:260]}" for g in D]
    return "\nTASTE OF THE HUMAN EDITOR (follow it, infer the pattern, do not copy the topics):\n" + "\n".join(L) + "\n" if L else ""

def luot1(clip, x, segs, mot, loai, ten, luu):
    gc = ghi_chu(x, segs, mot); W, i, N = [], 0, len(segs)
    while i < N:
        j = i
        while j + 1 < N and segs[j + 1]["e"] - segs[i]["s"] < 600: j += 1
        if segs[-1]["e"] - segs[j]["e"] < 150: j = N - 1
        W.append((i, j))
        if j == N - 1: break
        k = j
        while k > i and segs[j]["e"] - segs[k]["s"] < 60: k -= 1
        i = max(k, i + 1)
    M, D, can = [], [], []
    for z, (i, j) in enumerate(W):
        print(f"  Gemini doc {z + 1}/{len(W) + 2}", flush=True); t0 = max(0, segs[i]["s"] - 1); t1 = segs[j]["e"] + 2; mm = lambda t: f"{int(t - t0) // 60:02d}:{int(t - t0) % 60:02d}"
        P = f"""Listen to the audio: it is {t1 - t0:.0f} seconds of a long video ({loai['mo_ta']}). Title: {ten}
Below is its machine transcript: index|mm:ss in this audio|text [measured notes]. Some words are misheard and speakers are not labelled: rely on your ears for who speaks, tone and emotion.
Walk through the WHOLE excerpt, first line to last line, no gaps, and split it into blocks of about 10-45 seconds (a new block whenever the mood, topic or opponent changes). For each block:
- who: the speakers (e.g. "filmer vs security guard").
- what: what concretely happens, one English sentence, including the key line said.
- heard: what you HEAR beyond the words: shouting, voices shaking, talking over each other, laughing, scuffle, door, siren, long silence, calm narration, music, wind, jump cut. Say "calm narration" when that is all it is.
- tags (a block may have several; empty list = dead material):
- {chu_de.diem_txt(loai)}, funny: 0-10 each, judged from what you hear, not from keywords. 0-2 = nothing, 4 = mild, 6 = strong, 8 = explosive, 10 = once a year. Narration, walking, explaining = 0-2{' even if it talks about police or law' if loai['tags'] is chu_de.XUNG_DOT else ' unless something is being shown'}. Do not give one block high marks because a neighbouring block is good.
- title: short truthful English on-screen title. why_vi: Vietnamese, one short sentence.
Missing a heated or funny moment is the worst mistake. Over-rating calm talk is the second worst.
setting: one English sentence, who is filming whom, where, why.

TRANSCRIPT
""" + "\n".join(f"{k}|{mm(segs[k]['s'])}|{segs[k]['t']}{gc[k]}" for k in range(i, j + 1))
        r = nho(luu, "nghe", P, lambda: goi([{"inlineData": {"mimeType": "audio/ogg", "data": base64.b64encode(tieng(clip, t0, t1)).decode()}}, {"text": P}], S1(loai))); D.append(r["_dung"])
        can.append(r.get("setting", "")); nua = (i + W[z - 1][1]) // 2 if z else 0; tran = (W[z + 1][0] + j) // 2 if z + 1 < len(W) else N
        for b in r["map"]:
            b["a"], b["b"] = max(i, b["a"], nua), min(j, b["b"], tran - 1 if z + 1 < len(W) else N - 1)
            if b["a"] <= b["b"]: b["heat"] = max(b["shock"], b["tension"], b["anger"], b["reversal"], b["funny"]); M.append(b)
    M.sort(key=lambda b: b["a"]); return M, can, D

def luot2(segs, M, can, loai, ten, toc, mn, mx, luu, so):
    print(f"  Gemini doc {so - 1}/{so}", flush=True); lo, hi = round((mn + 4) * toc), round((mx - 5) * toc); L = []
    for b in M:
        L.append(f"## {b['a']}-{b['b']} ({segs[b['b']]['e'] - segs[b['a']]['s']:.0f}s) {b['who']} | {b['what']} | heard: {b['heard']} | {','.join(b['tags']) or 'dead'} | shock {b['shock']} tension {b['tension']} anger {b['anger']} reversal {b['reversal']} funny {b['funny']}")
        if b["tags"] or b["heat"] >= 3: L += [f"{k}|{segs[k]['s']:.0f}|{segs[k]['t']}" for k in range(b["a"], b["b"] + 1)]
    P = f"""You are the best short-form editor on TikTok, cutting a long video ({loai['mo_ta']}) into vertical parts. Title: {ten}. {' '.join(dict.fromkeys(can))[:900]}
Another assistant listened to the whole video. Below: blocks ("## first-last line (length) who | what | heard | tags | marks") with their transcript lines "index|second|text" (text left out for dead blocks).
{mau_gu(os.path.basename(os.path.dirname(luu)))}
JOB: list every stretch that can become a part. Cover EVERY block with any mark of 4 or more. Build from the peak outwards: find the hottest moment, then take the shortest continuous run that starts where that friction begins and ends right after its payoff.
Rules:
- start/end are line indexes, inclusive. Length between start of the first and end of the last line must be {lo}-{hi} seconds after dropped lines. A longer confrontation becomes consecutive parts with the same story number, each one with its own peak; end a part that continues on its most suspenseful line. Parts never overlap.
- {"The first line must already have friction or a provocative question: never narration, greetings, walking, or a reply whose question is missing. A stranger must understand who is against whom within 5 seconds." if loai["tags"] is chu_de.XUNG_DOT else loai["dau"] + " A stranger must understand what is going on within 5 seconds."}
- Prefer continuous runs like a real conversation. drop only whole stretches of 4+ seconds that are truly dead (index ranges inside the part, total at most 20% of it); never the first or last line, the climax, or half of a question-answer pair.
- If a hot moment is too short, add the context before it and the reaction after it, never unrelated talk.
- Honest scores 0-10 (3 weak, 5 decent, 7 strong, 9 exceptional): {chu_de.diem_txt(loai)}, standalone, ending. Weak parts are allowed with low scores.
- conflict and why_vi in Vietnamese, one short sentence. payoff: one English sentence. titles: 2 short truthful English titles.

VIDEO
""" + "\n".join(L)
    r = nho(luu, "bien-tap", P, lambda: goi([{"text": P}], S2(loai))); return r["parts"], r["_dung"]

def luot3(segs, out, M, can, loai, ten, mx, luu, so):
    """Xem dung noi dung tung part sau khi cat, cham lai, chon hook va tit."""
    print(f"  Gemini doc {so}/{so}", flush=True); L = []
    for z, o in enumerate(out):
        L.append(f"=== PART {z} ({o['dai']:.0f}s) heard: " + "; ".join(dict.fromkeys(b["heard"] for b in M if b["b"] >= o["_ks"][0] and b["a"] <= o["_ks"][-1]))[:400]); p = None
        for k in o["_ks"]:
            if p is not None and k != p + 1: L.append("   (cut)")
            L.append(f"{k}|{segs[k]['t']}"); p = k
    P = f"""You are a ruthless TikTok viewer and a hook writer. A long video ({loai['mo_ta']}) was cut into the parts below. Title: {ten}. {' '.join(dict.fromkeys(can))[:600]}
{mau_gu(os.path.basename(os.path.dirname(luu)))}
For EVERY part, as a stranger scrolling with the thumb ready:
- first3s: what you get in the first 3 seconds and whether you stay. swipe_at: the second at which an average viewer leaves (the part length if nobody leaves). weakness / strength: one honest English sentence each (look for: nothing actually happens, calm talk, confusing, starts or ends in the middle, repeats another part, needs context).
- score 0-100: likelihood to hold viewers to the end. Use the whole scale: 80+ only if something {"explosive or infuriating" if loai["tags"] is chu_de.XUNG_DOT else "outstanding for this genre"} really happens on screen; 60 = solid; 40 = mild; 20 = boring. Compare the parts with each other; no two parts get the same score.
- hooks: think of 5 candidate cold opens, keep the best 2. A hook is 1-3 consecutive lines of that part (indexes a-b), 1.5-4 seconds, the most shocking, infuriating or curiosity-provoking thing said, a complete sentence, understandable alone, and it must not give away the final payoff. Never narration, names, greetings or fragments. If the part has no such line return an empty list.
- opening_strong: true only if the first line of the part is at least as gripping as the best hook.
- titles: think of 5, keep the best 2. English, at most 45 characters, concrete (who does what, or a quoted outrageous line), creates a question in the viewer's head, strictly true. No generic titles such as "Security confrontation", "Funny moment", "You won't believe".
- why_vi: Vietnamese, one short concrete sentence: why people would keep watching, or why not.
ranking: all part ids, best first.

""" + "\n".join(L)
    return nho(luu, "giam-khao", P, lambda: goi([{"text": P}], S3))

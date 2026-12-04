# Phan tich kenh TikTok/YouTube: 10 clip moi nhat + 10 clip nhieu view nhat, loi thoai (Whisper tren may), doi thu (YouTube tu tim + anh dan), DeepSeek viet bao cao.
# python -u -I -B -X utf8 kenh.py --kenh <link|ten> [--doi-thu <file.txt>] [--khong-tim]
# In ra tung buoc ("BUOC ..."), cuoi cung "XONG <thu muc>". Ket qua: <thu muc>\du-lieu.json, bao-cao.md
import json, os, re, subprocess, sys, time
sys.path.insert(0, os.environ.get("TT_TOOLS") or r"D:\Claude\.claude\skills\loc-doan-hay\tools")
import deepseek
os.environ["PATH"] = (os.environ.get("TT_BIN") or r"D:\Claude\installers\ffmpeg\ffmpeg-9.1-essentials_build\bin") + ";" + os.environ.get("PATH", "")
YT = os.path.join(os.environ["TT_BIN"], "yt-dlp.exe") if os.environ.get("TT_BIN") else r"D:\Claude\tai-clip\yt-dlp.exe"; RA = os.environ.get("TT_KENH_RA") or r"D:\Claude\phan-tich-kenh"; SEP = "|~|"
STR, INT = {"type": "STRING"}, {"type": "INTEGER"}
S = lambda **p: {"type": "OBJECT", "properties": p}
ARR = lambda x: {"type": "ARRAY", "items": x}

def buoc(t): print("BUOC " + t, flush=True)

def chuan(l):
    l = l.strip().strip('"')
    if not re.match(r"https?://", l, re.I):
        if re.match(r"^@?[\w.\-]+$", l): return "https://www.tiktok.com/@" + l.lstrip("@").lower()
        l = "https://" + l
    m = re.match(r"(https?://(?:www\.)?tiktok\.com/@)([^/?#]+)(.*)", l, re.I)
    if m: return m.group(1) + m.group(2).lower() + m.group(3).split("?")[0]
    m = re.match(r"(https?://(?:www\.)?youtube\.com/(?:@[^/?#]+|channel/[^/?#]+|c/[^/?#]+))/?$", l.split("?")[0], re.I)
    if m: return m.group(1) + "/videos"
    return l.split("?")[0] if "tiktok.com/@" in l or "/@" in l else l

def yt(args, to=600):
    r = subprocess.run([YT, "--no-warnings", "--ignore-errors", *args], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=to)
    return r.stdout

def so(x):
    try: return int(float(x))
    except (TypeError, ValueError): return None

def liet_ke(link, het=None):
    """Danh sach video cua kenh (flat): id, tieu de, dai, view, ngay, link, ten kenh."""
    f = SEP.join(["%(id)s", "%(title)s", "%(duration)s", "%(view_count)s", "%(upload_date)s", "%(timestamp)s", "%(webpage_url,url)s", "%(playlist_uploader,uploader,channel)s"])
    a = ["--flat-playlist", "--print", f] + (["--playlist-end", str(het)] if het else []) + [link]
    out = []
    for i, d in enumerate(yt(a).splitlines()):
        p = d.split(SEP)
        if len(p) < 8: continue
        ngay = p[4] if re.match(r"\d{8}$", p[4]) else (time.strftime("%Y%m%d", time.gmtime(int(float(p[5])))) if so(p[5]) else "")
        out.append(dict(id=p[0], tieu_de=p[1] if p[1] != "NA" else "", dai=so(p[2]), view=so(p[3]), ngay=ngay, link=p[6], kenh=p[7] if p[7] != "NA" else "", thu_tu=i))
    return out

MO_TA = {"ca": ("10 mới nhất + 10 nhiều view nhất", "its 10 newest and 10 most viewed clips"), "moi": ("10 mới nhất", "its 10 newest clips"), "hot": ("10 nhiều view nhất", "its 10 most viewed clips")}

def chon(ds, n=10, kieu="ca"):
    moi = sorted(ds, key=lambda v: (v["ngay"] or "", -v["thu_tu"]), reverse=True)[:n] if any(v["ngay"] for v in ds) else ds[:n]
    hot = sorted([v for v in ds if v["view"] is not None], key=lambda v: -v["view"])[:n]
    out, da = [], set()
    for nhom, L in (("Mới nhất", moi if kieu != "hot" else []), ("Nhiều view", hot if kieu != "moi" else [])):
        for v in L:
            if v["id"] in da: next(x for x in out if x["id"] == v["id"])["nhom"] += " + " + nhom; continue
            da.add(v["id"]); out.append(dict(v, nhom=nhom))
    return out

def chi_tiet(v, D):
    """Tai ban nhe de nghe loi + lay like/comment/mo ta/hashtag."""
    os.makedirs(D, exist_ok=True); base = os.path.join(D, v["id"])
    if not os.path.exists(base + ".info.json") or not [x for x in os.listdir(D) if x.startswith(v["id"] + ".") and not x.endswith(".json")]:
        yt(["-f", "w*[vcodec!=none][acodec!=none]/w/b", "--write-info-json", "-o", base + ".%(ext)s", v["link"]], 300)
    try: I = json.load(open(base + ".info.json", encoding="utf-8"))
    except (OSError, ValueError): I = {}
    for k, m in (("like", "like_count"), ("binh_luan", "comment_count"), ("chia_se", "repost_count")): v[k] = so(I.get(m))
    v["view"] = so(I.get("view_count")) or v["view"]; v["dai"] = so(I.get("duration")) or v["dai"]
    v["mo_ta"] = (I.get("description") or I.get("title") or v["tieu_de"] or "")[:600]
    v["hashtag"] = list(dict.fromkeys(re.findall(r"#\w+", v["mo_ta"]) + ["#" + t for t in (I.get("tags") or []) if t]))[:15]
    if not v["tieu_de"]: v["tieu_de"] = (I.get("title") or "")[:200]
    f = [x for x in os.listdir(D) if x.startswith(v["id"] + ".") and not x.endswith(".json") and not x.endswith(".part")]
    return os.path.join(D, f[0]) if f else None

def nghe_clip(f, v, D):
    from nghe import doc_tieng, nghe
    try: segs = nghe(f, os.path.join(D, v["id"] + ".loi.json"), doc_tieng(f), giu=True)
    except (SystemExit, Exception) as e: v["loi"] = ""; v["hook_noi"] = ""; return
    v["loi"] = " ".join(s["t"] for s in segs)[:1500]; v["hook_noi"] = " ".join(s["t"] for s in segs if s["s"] < 3.5)[:200]

def gom_doi_thu(L, chinh, n=10):
    """Tu ket qua tim YouTube: chon kenh co tong view cao, khac kenh chinh."""
    tong = {}
    for v in L:
        k = v.get("kenh_url") or v["kenh"]
        if not k or v["kenh"].lower() == chinh.lower(): continue
        t = tong.setdefault(k, dict(kenh=v["kenh"], url=v.get("kenh_url"), view=0, so=0, q=set())); t["view"] += v["view"] or 0; t["so"] += 1; t["q"].add(v.get("q"))
    # uu tien kenh hien o nhieu tu khoa / nhieu video khop, roi den tong view
    return sorted(tong.values(), key=lambda t: (-len(t["q"]), -t["so"], -t["view"]))[:n]

def tim_youtube(cau, toi_da=4):
    f = SEP.join(["%(id)s", "%(title)s", "%(view_count)s", "%(channel)s", "%(channel_url)s", "%(duration)s"]); out = []
    for q in cau[:toi_da]:
        for d in yt(["--flat-playlist", "--print", f, f"ytsearch25:{q}"]).splitlines():
            p = d.split(SEP)
            if len(p) >= 6 and p[4].startswith("http"): out.append(dict(tieu_de=p[1], view=so(p[2]), kenh=p[3], kenh_url=p[4], dai=so(p[5]), q=q))
    return out

def tom_kenh(link, anh=False):
    """Doi thu: chi lay chu + so (khong tai video): 10 moi + 10 nhieu view trong ~150 clip gan nhat."""
    ds = liet_ke(link, 150)
    if "youtube.com" in link and link.endswith("/videos"):
        ds += liet_ke(link[:-7] + "/shorts", 150)
    if not ds: return None
    c = chon(ds); vs = [v["view"] for v in ds if v["view"] is not None]
    goc = re.sub(r"/(videos|shorts)/?$", "", link)
    return dict(link=goc, ten=next((v["kenh"] for v in ds if v["kenh"]), goc), so_clip=len(ds), nguon="TikTok" if "tiktok.com" in link else "YouTube",
                view_tb=round(sum(vs) / len(vs)) if vs else None, view_max=max(vs) if vs else None, tu_tim=not anh,
                clip=[{k: v.get(k) for k in ("nhom", "tieu_de", "view", "dai", "ngay")} for v in c])

def goi_ds(P, schema): return deepseek.goi(P, schema)

def cham_giong(DT, mo_ta):
    """DeepSeek cham 0-10 muc giong + 1 cau kenh lam gi; sap xep."""
    S3 = S(cham=ARR(S(link=STR, giong=INT, lam_gi=STR)))
    P = f"""Reference content: {mo_ta}
Candidate channels (name, link, number of videos, average views, sample video titles): {json.dumps([dict(ten=t['ten'], link=t['link'], so_clip=t['so_clip'], view_tb=t['view_tb'], tieu_de=[c['tieu_de'] for c in t['clip']][:15]) for t in DT], ensure_ascii=False)}
For EVERY candidate: link (copy exactly), giong = 0-10 how similar its content is to the reference (same type of video, same subject, same audience; 10 = practically the same kind of channel; news/entertainment/gaming channels that only touch the subject = 0-3), lam_gi = one Vietnamese sentence on what the channel makes."""
    R, u = goi_ds(P, S3); cham = {(c.get("link") or "").rstrip("/"): c for c in R.get("cham", [])}
    for t in DT:
        c = cham.get(t["link"].rstrip("/"), {}); t["giong"] = c.get("giong"); t["lam_gi"] = c.get("lam_gi", "")
    DT.sort(key=lambda t: (bool(t.get("tu_tim")), -(t.get("giong") or 0), -(t.get("view_tb") or 0)))
    return u

def giong(link):
    """Che do 'tim kenh giong': dan link video hoac kenh YouTube -> danh sach kenh YouTube lam noi dung tuong tu."""
    link = link.strip().strip('"'); buoc("Đọc link: " + link)
    la_video = bool(re.search(r"(watch\?v=|youtu\.be/|/shorts/|/live/)", link))
    if la_video:
        f = SEP.join(["%(title)s", "%(channel)s", "%(channel_url)s", "%(view_count)s", "%(tags)j", "%(description)j"])
        p = (yt(["--skip-download", "--no-playlist", "--print", f, link], 120).strip().splitlines() or [""])[0].split(SEP)
        if len(p) < 6: sys.exit("Khong doc duoc video (link sai hoac video rieng tu)")
        ten, kenh_url = p[1], p[2]
        goc = dict(loai="video", tieu_de=p[0], kenh=p[1], view=so(p[3]), tags=p[4][:400], mo_ta=p[5][:600])
    else:
        kenh_url = re.sub(r"/(videos|shorts|featured|streams)/?$", "", chuan(link))
        ten = ""; goc = dict(loai="kenh")
    buoc("Xem kênh gốc: " + kenh_url)
    ds = liet_ke(kenh_url.rstrip("/") + "/videos", 80) + liet_ke(kenh_url.rstrip("/") + "/shorts", 40)
    if not ds and not la_video: sys.exit("Khong lay duoc video nao tu kenh (link sai hoac bi chan)")
    ten = ten or next((v["kenh"] for v in ds if v["kenh"]), "") or kenh_url.rsplit("/", 1)[-1]
    goc["kenh"] = ten; goc["tieu_de_kenh"] = [v["tieu_de"] for v in sorted(ds, key=lambda v: -(v["view"] or 0))[:25]]
    buoc("DeepSeek đọc nội dung, đặt từ khoá tìm kiếm")
    S1 = S(mo_ta=STR, tu_khoa_youtube=ARR(STR))
    P1 = f"""Here is a YouTube {'video and its channel' if la_video else 'channel'} (titles of its most viewed videos included): {json.dumps(goc, ensure_ascii=False)}
mo_ta: 2-3 Vietnamese sentences: what kind of content this is (subject, format, country, style). tu_khoa_youtube: 6 short, specific English YouTube search queries that would surface OTHER channels making this same kind of content (vary the wording: subject words, format words, place words; no channel names)."""
    R1, u1 = goi_ds(P1, S1)
    buoc("Tìm trên YouTube: " + " | ".join(R1.get("tu_khoa_youtube", [])[:6]))
    ung = [t for t in gom_doi_thu(tim_youtube(R1.get("tu_khoa_youtube", []), 6), ten, 14) if t["url"] and t["url"].rstrip("/") != kenh_url.rstrip("/")]
    DT = []
    for i, t in enumerate(ung, 1):
        l = t["url"].rstrip("/") + "/videos"; buoc(f"Xem kênh {i}/{len(ung)}: {t['kenh']}")
        try:
            x = tom_kenh(l)
            if x: DT.append(x)
        except Exception as e: print("  bo qua", l, type(e).__name__, flush=True)
    if not DT: sys.exit("Khong tim duoc kenh nao giong")
    buoc("DeepSeek chấm mức giống từng kênh")
    u2 = cham_giong(DT, R1.get("mo_ta", "") + " | " + json.dumps(goc, ensure_ascii=False)[:1500])
    D = os.path.join(RA, "_kenh-giong", re.sub(r"[^\w.\-]+", "_", ten).strip("_")[:50] or "kenh"); os.makedirs(D, exist_ok=True)
    J = dict(kenh=ten, link=link, kieu="giong", mo_ta="kênh giống " + ten, luc=time.strftime("%Y-%m-%d %H:%M"), goc=goc, clip=[], doi_thu=DT, dung=[u1, u2])
    json.dump(J, open(os.path.join(D, "du-lieu.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    md = [f"# Kênh giống {ten}", f"{link} · {J['luc']}", "", "## Nội dung gốc", R1.get("mo_ta", ""), "", "## Kênh tương tự (giống bao nhiêu /10)"]
    for t in DT:
        md.append(f"- {t['ten']} — giống {t.get('giong') if t.get('giong') is not None else '?'}/10 · {t['so_clip']} clip · view TB {t.get('view_tb') or 0:,} · cao nhất {t.get('view_max') or 0:,}".replace(",", ".") + f"\n  {t.get('lam_gi', '')}\n  {t['link']}")
    open(os.path.join(D, "bao-cao.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")
    print("XONG " + D, flush=True)

def main():
    A = sys.argv[1:]; link = doi = None; tim = True; kieu = "ca"
    while A:
        a = A.pop(0)
        if a == "--kenh": link = A.pop(0)
        elif a == "--doi-thu": doi = A.pop(0)
        elif a == "--khong-tim": tim = False
        elif a == "--chon": kieu = A.pop(0)
        elif a == "--giong": deepseek.khoa(); return giong(A.pop(0))
    if not link: sys.exit("Chua co link kenh")
    deepseek.khoa()
    link = chuan(link); buoc("Lấy danh sách video của kênh: " + link)
    ds = liet_ke(link)
    if not ds: sys.exit("Khong lay duoc video nao tu kenh (link sai, kenh rieng tu, hoac bi chan)")
    ten = next((v["kenh"] for v in ds if v["kenh"]), "") or re.sub(r".*/@?", "", link.rstrip("/").replace("/videos", ""))
    D = os.path.join(RA, re.sub(r"[^\w.\-]+", "_", ten).strip("_")[:50] or "kenh"); os.makedirs(D, exist_ok=True)
    if kieu not in MO_TA: kieu = "ca"
    C = chon(ds, kieu=kieu); buoc(f"Kênh {ten}: {len(ds)} video. Chọn {len(C)} clip ({MO_TA[kieu][0]})")
    for i, v in enumerate(C, 1):
        buoc(f"Tải + nghe clip {i}/{len(C)}: {v['tieu_de'][:60]}")
        f = chi_tiet(v, os.path.join(D, "clip"))
        if f: nghe_clip(f, v, os.path.join(D, "clip"))
        else: v["loi"] = v["hook_noi"] = ""
    try:
        import nghe; nghe.tha()
    except Exception: pass
    tong = dict(so_video=len(ds), view_tb=round(sum(v["view"] or 0 for v in ds) / max(1, sum(1 for v in ds if v["view"] is not None))),
                ngay_dau=min((v["ngay"] for v in ds if v["ngay"]), default=""), ngay_cuoi=max((v["ngay"] for v in ds if v["ngay"]), default=""))
    clip_txt = json.dumps([{k: v.get(k) for k in ("id", "nhom", "tieu_de", "view", "like", "binh_luan", "chia_se", "dai", "ngay", "hashtag", "hook_noi", "loi")} for v in C], ensure_ascii=False)
    buoc(f"DeepSeek đọc {len(C)} clip, gán chủ đề, tìm từ khoá đối thủ")
    S1 = S(clip=ARR(S(id=STR, chu_de=STR, hook=STR)), nhom_chu_de=ARR(STR), tu_khoa_youtube=ARR(STR))
    P1 = f"""You analyse a short-video channel. Channel: {ten} ({link}). Stats: {json.dumps(tong)}.
Below are {MO_TA[kieu][1]} (title/description, views, likes, comments, shares, duration s, date, hashtags, what is said in the first 3 seconds, transcript excerpt).
For every clip: chu_de = a short Vietnamese topic label (reuse the same labels across clips so they group, 2-6 words); hook = the opening hook in Vietnamese (what grabs the viewer in the first seconds, quote the English line if spoken).
nhom_chu_de: the 3-8 topic labels you used. tu_khoa_youtube: 4 short, specific English YouTube search queries (use the concrete words viewers would type, e.g. place/type of confrontation) that would find competing channels making the same kind of content as the channel's MOST VIEWED topic (ignore side topics with low views; no gaming, no celebrity channels unless that is the main topic).
CLIPS: {clip_txt}"""
    R1, u1 = goi_ds(P1, S1); cd = {c.get("id"): c for c in R1.get("clip", [])}
    for v in C: v["chu_de"] = cd.get(v["id"], {}).get("chu_de", ""); v["hook"] = cd.get(v["id"], {}).get("hook", "")
    doi_thu = []
    if doi and os.path.exists(doi):
        for l in open(doi, encoding="utf-8-sig").read().split():
            if l.strip(): doi_thu.append((chuan(l), True))
    if tim and R1.get("tu_khoa_youtube"):
        buoc("Tìm kênh đối thủ trên YouTube: " + " | ".join(R1["tu_khoa_youtube"][:4]))
        for t in gom_doi_thu(tim_youtube(R1["tu_khoa_youtube"]), ten):
            if t["url"] and all(t["url"].rstrip("/") not in d for d, _ in doi_thu): doi_thu.append((t["url"].rstrip("/") + "/videos", False))
    DT = []; n = min(12, len(doi_thu))
    for i, (l, anh) in enumerate(doi_thu[:n], 1):
        buoc(f"Xem đối thủ {i}/{n}: {l}")
        try:
            t = tom_kenh(l, anh)
            if t: DT.append(t)
        except Exception as e: print("  bo qua", l, type(e).__name__, flush=True)
    buoc("DeepSeek viết báo cáo")
    S2 = S(tong_quan=STR, chu_de=STR, xu_huong=STR, tit_hook=STR, hashtag=STR, doi_thu=STR, khoang_trong=STR, y_tuong=ARR(S(tit=STR, noi_dung=STR, hook=STR, vi_sao=STR)),
           cham_doi_thu=ARR(S(link=STR, giong=INT, lam_gi=STR)))
    P2 = f"""Viết báo cáo phân tích kênh bằng TIẾNG VIỆT, cụ thể, có số liệu, cho một người làm kênh TikTok cắt clip audit/cảnh sát/đường phố nước ngoài (UK, Mỹ, châu Âu) từ video YouTube dài. Không nói chung chung.
KÊNH: {ten} ({link}). Thống kê: {json.dumps(tong)}.
{len(C)} CLIP ({MO_TA[kieu][0]}, đã gán chủ đề):{json.dumps([{k: v.get(k) for k in ("nhom", "tieu_de", "view", "like", "binh_luan", "dai", "ngay", "hashtag", "chu_de", "hook", "hook_noi")} for v in C], ensure_ascii=False)}
ĐỐI THỦ (chỉ tiêu đề + view): {json.dumps(DT, ensure_ascii=False)}
Các mục (mỗi mục là đoạn văn hoặc gạch đầu dòng, dùng "- " đầu dòng):
- tong_quan: kênh làm gì, quy mô, view trung bình, nhịp đăng.
- chu_de: các nhóm chủ đề, mỗi nhóm bao nhiêu clip, view trung bình, nhóm nào ăn view nhất, ví dụ clip.
- xu_huong: {"so 10 clip mới với 10 clip nhiều view: kênh đang lên hay xuống, chủ đề cũ ăn hơn hay mới ăn hơn" if kieu == "ca" else "chỉ có " + MO_TA[kieu][0] + ": so các clip trong nhóm này với view trung bình cả kênh, clip nào trội/hụt và vì sao"}.
- tit_hook: công thức tít và câu hook của các clip nhiều view (trích ví dụ thật), độ dài clip ăn view.
- hashtag: hashtag hay dùng và hashtag ở clip nhiều view.
- doi_thu: mỗi đối thủ 1-3 dòng: làm gì, view cỡ nào, khác kênh này ở đâu, học được gì. Nếu không có đối thủ thì ghi rõ.
- khoang_trong: chủ đề/kiểu clip đang ăn view (ở kênh này hoặc đối thủ) mà kênh này chưa khai thác.
- y_tuong: đúng 10 ý tưởng clip cụ thể làm được từ nguồn audit/cảnh sát/đường phố nước ngoài: tit (tiếng Anh, ngắn, đúng sự thật), noi_dung (tiếng Việt: cảnh gì, cắt thế nào), hook (câu mở 3 giây, tiếng Anh), vi_sao (tiếng Việt, dựa trên số liệu nào ở trên).
- cham_doi_thu: MỖI kênh trong danh sách ĐỐI THỦ một mục: link (chép đúng trường link), giong = 0-10 mức giống nội dung kênh chính (cùng kiểu clip, cùng chủ đề ăn view; 10 = gần như cùng kiểu; kênh game/giải trí khác ngách = 0-2), lam_gi = 1 câu tiếng Việt kênh đó làm gì."""
    R2, u2 = goi_ds(P2, S2)
    cham = {(c.get("link") or "").rstrip("/"): c for c in R2.get("cham_doi_thu", [])}
    for t in DT:
        c = cham.get(t["link"].rstrip("/"), {}); t["giong"] = c.get("giong"); t["lam_gi"] = c.get("lam_gi", "")
    DT.sort(key=lambda t: (bool(t.get("tu_tim")), -(t.get("giong") or 0), -(t.get("view_tb") or 0)))
    J = dict(kenh=ten, link=link, kieu=kieu, mo_ta=MO_TA[kieu][0], luc=time.strftime("%Y-%m-%d %H:%M"), tong=tong, clip=C, nhom_chu_de=R1.get("nhom_chu_de", []), doi_thu=DT, bao_cao=R2, dung=[u1, u2])
    json.dump(J, open(os.path.join(D, "du-lieu.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    def muc(t, x): return f"## {t}\n{x.strip()}\n" if isinstance(x, str) and x.strip() else ""
    md = [f"# Phân tích kênh {ten}", f"{link} · {J['luc']} · {tong['so_video']} video · view TB {tong['view_tb']:,}".replace(",", "."), "",
          muc("Tổng quan", R2.get("tong_quan")), muc("Chủ đề", R2.get("chu_de")), muc("Xu hướng", R2.get("xu_huong")),
          muc("Mẫu tít & hook", R2.get("tit_hook")), muc("Hashtag", R2.get("hashtag")), muc("Đối thủ", R2.get("doi_thu")), muc("Khoảng trống chưa khai thác", R2.get("khoang_trong")), "## 10 ý tưởng clip"]
    for i, y in enumerate(R2.get("y_tuong", [])[:10], 1):
        md.append(f"{i}. **{y.get('tit', '')}**\n   - Nội dung: {y.get('noi_dung', '')}\n   - Hook: {y.get('hook', '')}\n   - Vì sao: {y.get('vi_sao', '')}")
    if DT:
        md.append("\n## Link kênh đối thủ (giống bao nhiêu /10)")
        for t in DT: md.append(f"- {t['ten']} ({t['nguon']}, giống {t.get('giong') if t.get('giong') is not None else '?'}/10, view TB {t.get('view_tb') or 0:,}): {t['link']}".replace(",", "."))
    open(os.path.join(D, "bao-cao.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")
    print(f"  DeepSeek: {sum((u or {}).get('vao') or 0 for u in (u1, u2))} token vao, {sum((u or {}).get('ra') or 0 for u in (u1, u2))} token ra", flush=True)
    print("XONG " + D, flush=True)

if __name__ == "__main__":
    try: main()
    except SystemExit as e:
        if e.code not in (None, 0): print("LOI " + str(e.code), flush=True); sys.exit(1)
    except Exception as e:
        import traceback; o = [f"{os.path.basename(f.filename)}:{f.lineno}" for f in traceback.extract_tb(e.__traceback__)][-3:]
        print("LOI " + " ".join(str(e).split()) + " (" + " > ".join(o) + ")", flush=True); sys.exit(1)

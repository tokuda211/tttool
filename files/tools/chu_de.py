# Bo chu de cho loc doan hay: moi chu de co mo ta the loai, bo nhan (tag) rieng, nghia cua 4 diem cam xuc (shock/tension/anger/reversal),
# the nao la "doan chet", dong mo dau, kieu hook. Ten 4 diem giu nguyen de cong thuc cham (loc.dg) khong doi; chi nghia doi theo chu de.
import json

XUNG_DOT = {
    "cai_nhau": ("cãi nhau", "arguing, confrontation, sharp question-and-answer, shouting, insults."),
    "de_doa": ("đe doạ", "threats (calling police, arrest, violence, taking or breaking the camera or phone), ultimatums, warnings."),
    "danh_nhau": ("đánh nhau", "fighting, pushing, grabbing, blocking, chasing, any physical contact or arrest."),
    "vo_li": ("vô lý", "someone demands, accuses or claims something unreasonable, makes up rules, contradicts themselves, lies, plays the victim, refuses to answer."),
    "luat_chen_ep": ("luật chèn ép", "police, security, staff or officials using the law, a uniform or made-up law to pressure someone: ID demands, detention, stop and search, seizure, \"it's illegal / trespass / private\", moving people on, abuse of power, double standards between the powerful and ordinary people."),
    "kho_chiu": ("gây khó chịu", "infuriating behaviour: rude, arrogant, entitled, condescending, smug, ignoring someone, hypocrisy, disrespect, scamming, theft, harassment, bullying."),
    "boc_phot": ("bóc phốt", "something embarrassing, suspicious or hypocritical about the opponent is exposed, with facts or on camera."),
    "lat_keo": ("lật kèo", "comeback, reversal, the bully backs down or gets caught out, or is taught the law."),
    "hai": ("hài", "genuinely funny exchange."),
}
DIEM_XD = dict(shock="how shocking", tension="how tense", anger="how much it would infuriate viewers: unfairness, arrogance, abuse of the law", reversal="comeback or power shift")
VIEC_XD = "make them FEEL something strong (angry, outraged, shocked, tense, amused)"
CHET_XD = "scene-setting, walking, neutral descriptions, drone scenery, technical explanation with no target, intro teasers that repeat a later scene, outros, likes and subscribe, giveaways, ads, waiting"
DAU_XD = "Begin at the line where the friction starts (never mid-sentence, never with a reply whose question is missing)."
NONG_XD = "0 = dead, 3 = mild friction or mocking commentary, 5 = clear friction, 8 = explosive"

CHU_DE = {
    "audit": dict(ten="Audit / cảnh sát", mo_ta="UK-style auditors filming/flying drones, confronted by police, security or staff", tags=XUNG_DOT, diem=DIEM_XD, viec=VIEC_XD, chet=CHET_XD, dau=DAU_XD, nong=NONG_XD, hinh=False),
    "duong": dict(ten="Đường phố", mo_ta="street confrontations: scammers, pickpockets, fights, nightlife, people being called out", tags=XUNG_DOT, diem=DIEM_XD, viec=VIEC_XD, chet=CHET_XD, dau=DAU_XD, nong=NONG_XD, hinh=False),
    "san_do": dict(ten="Săn đồ / lục thùng rác", hinh=True,
        mo_ta="treasure hunting vlog: dumpster diving / skip diving, car boot sales, storage unit or mystery box openings, charity shop and thrift finds",
        tags={
            "tim_thay": ("tìm thấy đồ", "an item is found and shown or named."),
            "do_xin": ("đồ xịn/đắt", "the find is brand new, sealed, branded, expensive, collectable, or its value or price is stated."),
            "bat_ngo": ("bất ngờ", "a surprising, weird, rare or unbelievable find, or far more of it than expected (a whole box, dozens)."),
            "hoi_hop": ("hồi hộp", "anticipation before a reveal: opening a bag, box, skip or package, \"what's in here\", digging deeper, guessing the contents."),
            "lang_phi": ("lãng phí", "disbelief or outrage that good items were thrown away."),
            "phan_ung": ("phản ứng mạnh", "strong reaction: wow, swearing in amazement, laughing, \"no way\", celebrating a jackpot."),
            "gia_tri": ("định giá", "checking what something is worth or resells for, testing that it works, a payoff that it is valuable."),
            "hai": ("hài", "genuinely funny moment or banter."),
        },
        diem=dict(shock="wow factor of the find: value, rarity, brand new, sheer quantity", tension="anticipation and suspense before the reveal", anger="disbelief or outrage that it was thrown away (waste)", reversal="payoff of the reveal: it turns out valuable, works, or is a jackpot"),
        viec="make them WANT TO SEE WHAT IS FOUND (curiosity, wow, disbelief at the value or the waste, jackpot moments)",
        chet="driving, walking to the site, greetings, long explanations of rules, rummaging with nothing found, repeated boring items, outros, likes and subscribe, sponsor reads, waiting",
        dau="Begin just before the search or opening that leads to the find (a stranger must know what is being opened or searched), never mid-sentence.",
        nong="0 = dead, 3 = ordinary find, 5 = good find or clear anticipation, 8 = jackpot or unbelievable find"),
    "do_xe": dict(ten="Độ xe / khoe đồ", hinh=True,
        mo_ta="build and showcase vlog: truck or car styling and modification, restoration, detailing, unboxing parts, before-and-after transformations",
        tags={
            "reveal": ("reveal", "the finished result or a new part is shown for the first time; it often has few words: reactions like \"look at that\", \"wow\", \"unreal\", \"mint\", or a long stretch with no speech while the camera shows it."),
            "truoc_sau": ("trước/sau", "comparing before and after, or old versus new."),
            "lap_dat": ("lắp đặt đã mắt", "a satisfying key install step: fitting lights, wrapping, a part clicking into place, switching lights on for the first time."),
            "wow": ("trầm trồ", "strong positive reaction, amazement, proud owner, crowd reacting."),
            "chi_tiet": ("chi tiết/giá", "an impressive detail, price, spec, rarity or the story behind a part."),
            "su_co": ("sự cố", "something goes wrong: it does not fit, breaks, a delay, a mistake, a problem to solve."),
            "trieu": ("trêu nhau", "friendly banter, teasing, roasting each other."),
            "hai": ("hài", "genuinely funny moment."),
        },
        diem=dict(shock="wow factor: how impressive the vehicle, part or result is", tension="anticipation or trouble: will it fit, will it work, waiting for the reveal", anger="fun factor: banter, teasing and laughs between the people", reversal="transformation payoff: the reveal, before-and-after, the problem solved"),
        viec="make them say WOW or laugh (impressive reveals, transformations, satisfying installs, funny banter)",
        chet="driving with small talk, logistics, long technical explanations with nothing shown, repeated small talk, sponsor reads, likes and subscribe, outros, waiting",
        dau="Begin where the moment is set up (what is being fitted or about to be revealed, or the first line of the banter), never mid-sentence.",
        nong="0 = dead, 3 = mildly interesting, 5 = clear wow, install or good banter, 8 = jaw-dropping reveal or very funny"),
    "hai": dict(ten="Hài / trêu chọc", hinh=False,
        mo_ta="comedy, pranks, banter and funny reactions",
        tags={
            "cau_chot": ("câu chốt", "a punchline or a perfectly timed funny line."),
            "trieu": ("trêu nhau", "teasing, roasting, banter."),
            "tro_dua": ("trò đùa", "a prank or practical joke and its reaction."),
            "phan_ung": ("phản ứng", "a funny or over-the-top reaction, someone losing it laughing."),
            "ngo_ngan": ("ngớ ngẩn", "an absurd or awkward situation, someone embarrassing themselves."),
            "bat_ngo": ("bất ngờ", "an unexpected twist."),
        },
        diem=dict(shock="surprise or absurdity", tension="build-up before the joke lands", anger="how hard viewers would laugh", reversal="punchline or twist payoff"),
        viec="make them LAUGH (punchlines, teasing, pranks, absurd situations, funny reactions)",
        chet="set-up with no jokes, walking, logistics, explanations, sponsor reads, likes and subscribe, outros",
        dau="Begin at the set-up line the joke needs, never mid-sentence.",
        nong="0 = dead, 3 = smile, 5 = clearly funny, 8 = laugh out loud"),
}
CHUNG = {
    "cao_trao": ("cao trào", "the main event or climax of a story."),
    "bat_ngo": ("bất ngờ", "surprise, twist, unexpected result."),
    "gay_can": ("gay cấn", "suspense, risk, conflict or tension."),
    "wow": ("trầm trồ", "something impressive, valuable, beautiful or rare."),
    "hai": ("hài", "genuinely funny moment."),
    "cam_dong": ("cảm động", "emotional, touching moment."),
    "kien_thuc": ("đáng biết", "surprising fact or useful insight."),
    "phan_ung": ("phản ứng", "strong reaction from people on camera."),
}
TU_DO = dict(ten="Tự gõ mô tả", hinh=True, tags=CHUNG,
    diem=dict(shock="surprise or wow factor", tension="suspense or anticipation", anger="emotional intensity for this genre (outrage, laughter or emotion, whichever fits)", reversal="payoff: twist, reveal or resolution"),
    viec="hold a stranger and give them the payoff this genre is watched for", chet="greetings, walking or driving with small talk, logistics, repetition, sponsor reads, likes and subscribe, outros, waiting",
    dau="Begin where the moment is set up, never mid-sentence.", nong="0 = dead, 3 = mild, 5 = clearly good, 8 = outstanding")

NHAN = {k: v[0] for cd in list(CHU_DE.values()) + [TU_DO] for k, v in cd["tags"].items()}     # nhan tieng Viet de hien

def lay(loai, mo_ta=""):
    """Tra ve dict chu de day du. loai = audit|duong|san_do|do_xe|hai|tu_do. mo_ta: anh tu go (tu_do) hoac AI tu nhan."""
    if loai in CHU_DE:
        cd = dict(CHU_DE[loai], key=loai)
        if mo_ta: cd["mo_ta"] = cd["mo_ta"] + ". Editor's note: " + mo_ta
        return cd
    return dict(TU_DO, key="tu_do", mo_ta=mo_ta or "a long video; find the moments a stranger would enjoy most")

def the(cd):
    """Doan mo ta tag cho prompt."""
    return "\n".join(f"- {k}: {v[1]}" for k, v in cd["tags"].items())

def diem_txt(cd):
    d = cd["diem"]; return f"shock ({d['shock']}), tension ({d['tension']}), anger ({d['anger']}), reversal ({d['reversal']})"

def tu_nhan(segs, ten, goi):
    """AI doc luot ~150 cau rai deu ca clip, chon chu de co san hoac tu viet mo ta. goi(prompt, schema) -> (dict, dung)."""
    from gemini import S, STR
    k = max(1, len(segs) // 150); mau = "\n".join(f"{g['s']:.0f}|{g['t']}" for g in segs[::k][:150])
    ds = "\n".join(f"- {key}: {cd['mo_ta']}" for key, cd in CHU_DE.items()) + "\n- tu_do: anything else (then describe it)"
    sch = S(chu_de={"type": "STRING", "enum": list(CHU_DE) + ["tu_do"]}, mo_ta=STR, ly_do_vi=STR)
    P = f"""Title of a long video: {ten}
Sample of its machine transcript (second|text), spread over the whole video:
{mau}

Which genre is it? Choose one key:
{ds}
mo_ta: one English sentence describing this genre AND what moments its viewers enjoy most (only needed for tu_do; otherwise may be empty). ly_do_vi: one short Vietnamese sentence why."""
    r, u = goi(P, sch)
    return (r.get("chu_de") or "tu_do"), (r.get("mo_ta") or "").strip(), r.get("ly_do_vi", ""), u

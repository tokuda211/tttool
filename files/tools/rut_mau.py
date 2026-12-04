# Rut mau lop tu mot du an CapCut anh da dung (CHI DOC). python -I -X utf8 rut_mau.py "<thu muc du an>" <ra.json>
# Mau New audit: track 0/1 = 2 lop video nghieng +-11, filter, 3 video_effect, sticker song am, adjust, text tit.
import copy, json, sys
d = json.load(open(sys.argv[1] + r"\draft_content.json", encoding="utf-8")); M = d["materials"]
by = {x["id"]: (k, x) for k, v in M.items() if isinstance(v, list) for x in v if isinstance(x, dict) and "id" in x}
def lop(t, i=0):
    g = copy.deepcopy(t["segments"][i]); k, m = by[g["material_id"]]
    return dict(track=dict(type=t["type"], flag=t.get("flag", 0), attribute=t.get("attribute", 0)), seg=g, kind=k, mat=copy.deepcopy(m), refs=[list(by[r]) for r in g["extra_material_refs"] if r in by])
T = d["tracks"]; vt = [t for t in T if t["type"] == "video"]
ov = {m["id"] for m in M.get("effects", []) if m.get("type") == "mix_mode"}
i = next((i for i, g in enumerate(vt[1]["segments"]) if not ov & set(g["extra_material_refs"]) and g["clip"]["alpha"] == 1), 0)     # doan chuan: khong Overlay, khong mo
O = dict(nguon=sys.argv[1], video=[lop(vt[0], i), lop(vt[1], i)],
         phu=[lop(t) for t in T if t["type"] in ("filter", "effect", "sticker", "adjust")],
         tit=lop(next(t for t in T if t["type"] == "text" and by[t["segments"][0]["material_id"]][0] == "texts")))
for v in O["video"]: v["refs"] = [r for r in v["refs"] if r[1].get("type") != "mix_mode"]      # anh khong dung Overlay
json.dump(O, open(sys.argv[2], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("video", [(x["seg"]["clip"]["rotation"], [k for k, _ in x["refs"]]) for x in O["video"]])
print("phu", [(x["track"]["type"], x["mat"].get("name")) for x in O["phu"]])
print("tit", json.loads(O["tit"]["mat"]["content"])["text"], O["tit"]["seg"]["clip"]["transform"])

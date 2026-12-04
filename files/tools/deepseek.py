# DeepSeek doc loi thoai (chi gui CHU). Khoa: DEEPSEEK_API_KEY (registry/bien moi truong), khong in ra.
import http.client, json, os, time, urllib.error, urllib.request, winreg
MODELS = ["deepseek-chat", "deepseek-reasoner"]

def khoa(bat=True):
    k = ""
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as r: k = winreg.QueryValueEx(r, "DEEPSEEK_API_KEY")[0]
    except OSError: pass
    k = (k or os.environ.get("DEEPSEEK_API_KEY") or "").strip()
    if not k and bat: raise SystemExit("Chua co khoa DEEPSEEK_API_KEY")
    return k

def mau(schema):
    """Doi schema kieu Gemini thanh khung JSON mau de DeepSeek lam theo."""
    t = schema.get("type")
    if t == "OBJECT": return {k: mau(v) for k, v in schema["properties"].items()}
    if t == "ARRAY": return [mau(schema["items"])]
    if "enum" in schema: return " | ".join(schema["enum"])
    return {"STRING": "string", "INTEGER": 0, "NUMBER": 0.0, "BOOLEAN": False}.get(t, "?")

def goi(prompt, schema):
    P = prompt + "\n\nANSWER with ONE JSON object only, exactly this shape (all keys required, integers as numbers, lists may hold many items):\n" + json.dumps(mau(schema), ensure_ascii=False)
    err = ""; mang = False
    for lan in range(4):
        for m in MODELS:
            body = {"model": m, "messages": [{"role": "user", "content": P}], "max_tokens": 8192 if m == "deepseek-chat" else 32000, "response_format": {"type": "json_object"}}
            if m == "deepseek-chat": body["temperature"] = .2
            rq = urllib.request.Request("https://api.deepseek.com/chat/completions", json.dumps(body).encode(), {"Content-Type": "application/json", "Authorization": "Bearer " + khoa(), "User-Agent": "clip-finder/1.0"})
            try:
                r = json.load(urllib.request.urlopen(rq, timeout=600)); c = r["choices"][0]
                if c.get("finish_reason") == "length": err = m + " tra loi bi cat ngan"; print(f"    ({err})", flush=True); continue
                d = json.loads(c["message"]["content"]); u = r.get("usage", {})
                return d, dict(model=r.get("model", m), vao=u.get("prompt_tokens"), ra=u.get("completion_tokens"))
            except urllib.error.HTTPError as e:
                t = " ".join(e.read().decode(errors="replace").split()); err = f"{m} {e.code} {t[:200]}"
                if e.code in (401, 403): raise SystemExit("DeepSeek loi khoa: " + err)
                if e.code == 402: raise SystemExit("DeepSeek het tien trong tai khoan: " + err)
                print(f"    ({m} {e.code})", flush=True)
            except (OSError, http.client.HTTPException) as e:          # mang rot giua chung (IncompleteRead, reset, timeout): thu lai cung model
                err = f"{m} {type(e).__name__} {e}"; print(f"    ({m} {type(e).__name__}, thu lai)", flush=True); mang = True; break
            except (ValueError, KeyError) as e: err = f"{m} {type(e).__name__} {e}"; print(f"    ({m} {type(e).__name__})", flush=True)
        time.sleep(5 if mang else 15 * (lan + 1)); mang = False
    raise SystemExit("DeepSeek dang loi, thu lai sau. " + err)

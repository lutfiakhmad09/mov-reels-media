"""Tes model gambar Gemini (gratis) dengan GEMINI_KEYS. Simpan hasil ke /tmp/imgtest/."""
import os, json, base64, urllib.request, urllib.error
keys = [k.strip() for k in os.environ["GEMINI_KEYS"].split(",") if k.strip()]
os.makedirs("/tmp/imgtest", exist_ok=True)
lst = json.load(urllib.request.urlopen(urllib.request.Request("https://generativelanguage.googleapis.com/v1beta/models?pageSize=300", headers={"x-goog-api-key": keys[0]})))
names = [m["name"].replace("models/", "") for m in lst.get("models", [])]
img = [n for n in names if "image" in n or "imagen" in n]
print("MODEL GAMBAR:", img)
prompt = "Photorealistic vertical photo, close-up of a rusty motorcycle chain and rear sprocket on a classic 1970s motorcycle after rain, water droplets, moody workshop light, no logos, no text"
for m in img:
    for ki, k in enumerate(keys):
        try:
            if m.startswith("imagen"):
                body = {"instances": [{"prompt": prompt}], "parameters": {"sampleCount": 1, "aspectRatio": "9:16"}}
                url = f"https://generativelanguage.googleapis.com/v1beta/models/{m}:predict"
            else:
                body = {"contents": [{"parts": [{"text": prompt}]}], "generationConfig": {"responseModalities": ["IMAGE", "TEXT"], "imageConfig": {"aspectRatio": "9:16"}}}
                url = f"https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent"
            r = json.load(urllib.request.urlopen(urllib.request.Request(url, json.dumps(body).encode(), {"Content-Type": "application/json", "x-goog-api-key": k}), timeout=180))
            if m.startswith("imagen"): data = r["predictions"][0]["bytesBase64Encoded"]
            else: data = next(p["inlineData"]["data"] for p in r["candidates"][0]["content"]["parts"] if "inlineData" in p)
            open(f"/tmp/imgtest/{m}.png", "wb").write(base64.b64decode(data)); print("OK", m, "key#", ki + 1); break
        except urllib.error.HTTPError as e:
            print("FAIL", m, "key#", ki + 1, e.code, e.read()[:160].decode(errors="ignore").replace("\n", " "))
            if e.code not in (429,): break
        except Exception as e:
            print("ERR", m, e); break

"""Gambar realistis per scene (gratis): Cloudflare Workers AI flux-1-schnell, kuota free 10.000 neuron/hari (~80 gambar).
python3 images.py <spec.json> <outDir>
Env CF_ACCOUNT_ID + CF_API_TOKEN (GitHub Secrets). Tanpa itu / kalau gagal: dilewati, render pakai fallback animasi.
Beat dengan scene "photo" + "prompt" -> <outDir>/<img>. Spec "hero_prompt" -> hero.png bila belum ada."""
import os, sys, json, base64, urllib.request, urllib.error, time
STYLE = ", photorealistic, shot on 35mm, natural light, high detail, vertical composition, no text, no watermark, no logo"
MODEL = os.environ.get("CB_IMG_MODEL", "@cf/black-forest-labs/flux-1-schnell")

MODELS = [os.environ.get("CB_IMG_MODEL", "@cf/black-forest-labs/flux-2-klein-4b"), "@cf/black-forest-labs/flux-1-schnell"]

def _post(url, tok, body, ctype):
    req = urllib.request.Request(url, body, {"Authorization": f"Bearer {tok}", "Content-Type": ctype})
    r = urllib.request.urlopen(req, timeout=150); ct = r.headers.get("Content-Type", ""); data = r.read()
    if "json" in ct:
        j = json.loads(data); res = j.get("result", j)
        data = base64.b64decode(res["image"])
    return data

def gen(prompt, out, acc, tok, seed):
    text = prompt + STYLE; err = None
    for model in MODELS:
        url = f"https://api.cloudflare.com/client/v4/accounts/{acc}/ai/run/{model}"
        try:
            if "flux-2" in model:  # multipart: prompt, width, height
                b = "----cbimg" + str(seed); parts = []
                for k, v in (("prompt", text), ("width", "768"), ("height", "1344"), ("seed", str(seed))):
                    parts.append(f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n')
                body = ("".join(parts) + f"--{b}--\r\n").encode()
                data = _post(url, tok, body, f"multipart/form-data; boundary={b}")
            else:
                data = _post(url, tok, json.dumps({"prompt": text, "steps": 8}).encode(), "application/json")
            open(out, "wb").write(data); print("model", model); return
        except urllib.error.HTTPError as e: err = f"{model} {e.code} {e.read()[:200]}"; print("gagal", err)
    raise RuntimeError(err)

def main():
    spec = json.load(open(sys.argv[1], encoding="utf-8")); outd = sys.argv[2]; os.makedirs(outd, exist_ok=True)
    acc, tok = os.environ.get("CF_ACCOUNT_ID", "").strip(), os.environ.get("CF_API_TOKEN", "").strip()
    if not (acc and tok): print("CF secrets belum ada -> gambar dilewati (fallback animasi)"); return
    jobs = []
    if spec.get("hero_prompt") and not os.path.exists(os.path.join(outd, "hero.png")): jobs.append(("hero.png", spec["hero_prompt"]))
    for seg in spec["segments"]:
        for b in seg["beats"]:
            if b.get("scene") == "photo" and b.get("prompt") and b.get("img"): jobs.append((b["img"], b["prompt"]))
    ok = 0
    for i, (name, pr) in enumerate(jobs):
        for attempt in range(2):
            try: gen(pr, os.path.join(outd, name), acc, tok, 1000 + i * 7 + attempt); ok += 1; print("ok", name); break
            except Exception as e: print("gagal", name, e); time.sleep(3)
    print(f"gambar {ok}/{len(jobs)}"); open(os.path.join(outd, "images.txt"), "w").write(f"{ok}/{len(jobs)}")

if __name__ == "__main__": main()

"""Gambar realistis per scene (gratis): Cloudflare Workers AI flux-1-schnell, kuota free 10.000 neuron/hari (~80 gambar).
python3 images.py <spec.json> <outDir>
Env CF_ACCOUNT_ID + CF_API_TOKEN (GitHub Secrets). Tanpa itu / kalau gagal: dilewati, render pakai fallback animasi.
Beat dengan scene "photo" + "prompt" -> <outDir>/<img>. Spec "hero_prompt" -> hero.png bila belum ada."""
import os, sys, json, base64, urllib.request, urllib.error, time
STYLE = ", photorealistic, shot on 35mm, natural light, high detail, vertical composition, no text, no watermark, no logo"
MODEL = os.environ.get("CB_IMG_MODEL", "@cf/black-forest-labs/flux-1-schnell")

def gen(prompt, out, acc, tok, seed):
    body = json.dumps({"prompt": prompt + STYLE, "steps": 8, "width": 768, "height": 1344, "seed": seed}).encode()
    req = urllib.request.Request(f"https://api.cloudflare.com/client/v4/accounts/{acc}/ai/run/{MODEL}", body,
                                 {"Authorization": f"Bearer {tok}", "Content-Type": "application/json"})
    r = urllib.request.urlopen(req, timeout=120)
    ct = r.headers.get("Content-Type", ""); data = r.read()
    if "json" in ct: data = base64.b64decode(json.loads(data)["result"]["image"])
    open(out, "wb").write(data)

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
            except urllib.error.HTTPError as e: print("gagal", name, e.code, e.read()[:200]); time.sleep(3)
            except Exception as e: print("gagal", name, e); time.sleep(3)
    print(f"gambar {ok}/{len(jobs)}"); open(os.path.join(outd, "images.txt"), "w").write(f"{ok}/{len(jobs)}")

if __name__ == "__main__": main()

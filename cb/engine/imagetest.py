"""Tes generator gambar gratis (Pollinations/Flux, tanpa key). Hasil ke /tmp/imgtest/."""
import os, urllib.request, urllib.parse, time
os.makedirs("/tmp/imgtest", exist_ok=True)
prompts = {
 "rantai": "photorealistic close-up of a rusty motorcycle chain and rear sprocket on a classic 1970s Honda CB motorcycle, water droplets after rain, moody workshop light, shallow depth of field, 35mm photo",
 "rem": "photorealistic close-up of a mechanic hand pressing the front brake lever of a classic motorcycle, Indonesian street at dusk, bokeh lights, cinematic",
 "busi": "photorealistic macro photo of a dirty black carbon fouled spark plug held in fingers, garage background, sharp detail",
 "touring": "photorealistic classic cafe racer motorcycle parked on a misty mountain road in Indonesia at sunrise, cinematic wide shot",
}
for model in ["flux", "turbo"]:
    for name, p in prompts.items():
        url = "https://image.pollinations.ai/prompt/" + urllib.parse.quote(p) + f"?width=1080&height=1920&nologo=true&model={model}&seed=7"
        t = time.time()
        try:
            data = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=180).read()
            open(f"/tmp/imgtest/{model}_{name}.jpg", "wb").write(data); print("OK", model, name, len(data), f"{time.time()-t:.0f}s")
        except Exception as e:
            print("FAIL", model, name, e)

"""Kirim ulang video yang sudah jadi ke Telegram. Contoh: resend_tg.py 2026-12-11-b  (env TG_TOKEN)"""
import glob, json, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from publish import tg_video

ROOT = os.path.join(os.path.dirname(__file__), "..")
name = sys.argv[1].strip().removesuffix(".mp4")
date, slot_b = name[:10], name.endswith("-b")
vid = os.path.join(ROOT, "videos", name + ".mp4")
if not os.path.exists(vid): raise SystemExit(f"Video {name}.mp4 tidak ada di cb/videos")
spec = glob.glob(os.path.join(ROOT, "weeks", "*", date, "spec_b.json" if slot_b else "spec.json"))
S = json.load(open(spec[0], encoding="utf-8")) if spec else {}
jam = S.get("post_time", "18:00" if slot_b else "11:45").replace(":", ".")
tg_video(vid, f"📩 Kirim ulang: video {name} (sudah dijadwalkan di Buffer, tayang {jam} WIB)\n\n{S.get('yt_title', '')}")
print("TG video ok:", name)

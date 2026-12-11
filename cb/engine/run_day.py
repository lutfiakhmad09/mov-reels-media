"""Pipeline harian. python3 run_day.py [YYYY-MM-DD] [--dry]
--dry: tidak menjadwalkan ke Buffer (cuma draft-test) & video dikirim ke Telegram berlabel TES.
Butuh env GEMINI_KEYS, BUFFER_TOKEN, TG_TOKEN. Dijalankan dari root repo."""
import datetime as dt, glob, json, os, shutil, subprocess, sys, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, ".."))
sys.path.insert(0, HERE)
from publish import tg_msg, tg_video, buffer_post

REPO_RAW = "https://raw.githubusercontent.com/lutfiakhmad09/mov-reels-media/main/"

def sh(*a): print("+", " ".join(a)); subprocess.run(a, check=True)

def git_push(paths, msg):
    sh("git", "add", *paths)
    if subprocess.run(["git", "diff", "--cached", "--quiet"]).returncode == 0: return
    sh("git", "commit", "-m", msg)
    for _ in range(4):
        if subprocess.run(["git", "pull", "--rebase", "-X", "theirs", "origin", "main"]).returncode == 0 and \
           subprocess.run(["git", "push", "origin", "HEAD:main"]).returncode == 0: return
    raise SystemExit("git push gagal")

def first_run():
    return dt.datetime.now(dt.timezone(dt.timedelta(hours=7))).hour < 6

SLOTS = [("spec.json", "", os.environ.get("CB_POST_TIME_A", "11:45")), ("spec_b.json", "-b", os.environ.get("CB_POST_TIME_B", "18:00"))]
WIB = dt.timezone(dt.timedelta(hours=7))

def due_time(today, hhmm):
    due = dt.datetime.fromisoformat(f"{today}T{hhmm}:00+07:00"); now = dt.datetime.now(WIB)
    if due < now + dt.timedelta(minutes=20): due = (now + dt.timedelta(minutes=25)).replace(second=0, microsecond=0)
    return due

def make(ep, specname, sfx, default_time, today, dry):
    spec = os.path.join(ep, specname); S = json.load(open(spec, encoding="utf-8"))
    tag = "DONE" + sfx.replace("-", "_").upper()
    if os.path.exists(os.path.join(ep, tag)) and not dry: print("sudah selesai", specname); return
    work = os.path.join("/tmp", "cbwork", today + sfx); shutil.rmtree(work, ignore_errors=True); os.makedirs(work)
    sh("python3", os.path.join(HERE, "tts.py"), spec, os.path.join(work, "raw"))
    sh("python3", os.path.join(HERE, "audio.py"), spec, os.path.join(work, "raw"), work)
    hero = os.path.join(ep, "hero" + sfx + ".png")
    if not os.path.exists(hero) and S.get("hero_url"):
        try: open(hero, "wb").write(urllib.request.urlopen(S["hero_url"], timeout=120).read())
        except Exception as e: print("hero_url gagal", e)
    if os.path.exists(hero): shutil.copy(hero, os.path.join(work, "hero.png"))
    subprocess.run(["python3", os.path.join(HERE, "images.py"), spec, work])
    imgs = open(os.path.join(work, "images.txt")).read().strip() if os.path.exists(os.path.join(work, "images.txt")) else "0"
    out = os.path.join(work, "video.mp4")
    sh("python3", os.path.join(HERE, "render.py"), os.path.join(work, "spec_timed.json"), out, os.path.join(work, "vo.wav"), os.path.join(work, "sfx.wav"))
    model = open(os.path.join(work, "raw", "model.txt")).read().strip(); hhmm = S.get("post_time", default_time)
    if dry:
        tg_video(out, f"🧪 TES pipeline CB Shorts ({today}{sfx})\n{S['yt_title']}\nVO: {model} · gambar AI: {imgs}\n(Tidak dijadwalkan ke YouTube)")
        return
    vid_rel = f"cb/videos/{today}{sfx}.mp4"; vid = os.path.join(ROOT, "videos", f"{today}{sfx}.mp4")
    os.makedirs(os.path.dirname(vid), exist_ok=True); shutil.copy(out, vid)
    git_push([vid_rel], f"cb: video {today}{sfx}")
    due = due_time(today, hhmm)
    post = buffer_post(S, REPO_RAW + vid_rel, due.isoformat())
    open(os.path.join(ep, tag), "w").write(json.dumps(post))
    git_push([os.path.relpath(os.path.join(ep, tag), os.path.join(ROOT, ".."))], f"cb: done {today}{sfx}")
    try: tg_video(out, f"✅ Video {today}{sfx} sudah dijadwalkan di Buffer → YouTube Budak Online jam {due.strftime('%H:%M')} WIB\n\n{S['yt_title']}\n\nVO: {model} · gambar AI: {imgs}\nKalau ada yang salah, hapus/ubah postingannya di Buffer sebelum jam tayang. Balas STOP untuk menghentikan otomatisasi.")
    except Exception as e: print("Video sudah dijadwalkan, tapi kirim ke Telegram gagal:", e)  # jangan bikin run failed

def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]; dry = "--dry" in sys.argv
    today = args[0] if args else dt.datetime.now(WIB).strftime("%Y-%m-%d")
    if os.path.exists(os.path.join(ROOT, "PAUSED")) and not dry: print("PAUSED"); return
    found = glob.glob(os.path.join(ROOT, "weeks", "*", today, "spec.json"))
    if not found:
        if first_run() or dry: tg_msg(f"⚠️ CB Shorts {today}: belum ada naskah untuk hari ini. Tidak ada video yang dibuat.")
        return
    ep = os.path.dirname(found[0]); week = os.path.dirname(ep)
    if not dry and not os.path.exists(os.path.join(week, "APPROVED")):
        if first_run(): tg_msg(f"⏳ CB Shorts {today}: minggu {os.path.basename(week)} belum di-OKE-kan, video hari ini tidak dibuat. Balas OKE kalau naskahnya sudah sesuai.")
        return
    if os.path.exists(os.path.join(ep, "SKIP")) and not dry: print("SKIP"); return
    errs = []
    for specname, sfx, t in SLOTS:
        if not os.path.exists(os.path.join(ep, specname)): continue
        if dry and "--slot=b" in sys.argv and not sfx: continue
        try: make(ep, specname, sfx, t, today, dry)
        except (Exception, SystemExit) as e:
            if isinstance(e, SystemExit) and e.code in (None, 0): continue
            errs.append(f"{today}{sfx}: {getattr(e, 'code', None) or e}")
        if dry and "--slot=b" not in sys.argv: break
    if errs: raise SystemExit("; ".join(errs))

if __name__ == "__main__":
    try: main()
    except SystemExit as e:
        if e.code not in (None, 0):
            try: tg_msg(f"❌ CB Shorts gagal: {e.code}\n" + ("Sistem akan coba lagi otomatis jam 10.07 dan 15.37 WIB (kuota Gemini reset ±15.00 WIB)." if first_run() else "Cek tab Actions di GitHub mov-reels-media."))
            except Exception: pass
        raise
    except Exception as e:
        try: tg_msg(f"❌ CB Shorts error: {e}\nCek tab Actions di GitHub mov-reels-media.")
        except Exception: pass
        raise

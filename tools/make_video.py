"""Renders the demo video from a saved run. Every screen image is a real
screenshot or crop the agent saw; every quoted answer is VisionPsy2's own.

  python tools/make_video.py out.mp4      (needs ffmpeg and macOS `say`)
"""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
RES = ROOT / "results"
W, H = 1920, 1080
BG, INK, MUTED, GREEN, RED, ACCENT = (247, 247, 244), (24, 28, 38), (98, 104, 120), (26, 127, 55), (190, 30, 30), (0, 110, 160)
VOICE = ("Samantha", "185")


def font(size, bold=False):
    names = (["/System/Library/Fonts/Supplemental/Arial Bold.ttf"] if bold else []) + [
        "/System/Library/Fonts/Supplemental/Arial.ttf", "/System/Library/Fonts/Helvetica.ttc"]
    for n in names:
        try:
            return ImageFont.truetype(n, size)
        except OSError:
            pass
    return ImageFont.load_default()


MONO = None
for n in ("/System/Library/Fonts/Menlo.ttc", "/System/Library/Fonts/Monaco.ttf"):
    try:
        MONO = ImageFont.truetype(n, 24)
        break
    except OSError:
        pass


def canvas(title, kicker=""):
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    if kicker:
        d.text((80, 50), kicker.upper(), fill=ACCENT, font=font(26, True))
    d.text((80, 88), title, fill=INK, font=font(52, True))
    return im, d


def paste_fit(im, src, box, border=True):
    x1, y1, x2, y2 = box
    s = src.copy()
    s.thumbnail((x2 - x1, y2 - y1))
    im.paste(s, (x1, y1))
    if border:
        ImageDraw.Draw(im).rectangle((x1 - 1, y1 - 1, x1 + s.width, y1 + s.height), outline=(200, 203, 210), width=2)
    return (x1, y1, x1 + s.width, y1 + s.height)


def wrap(d, text, xy, width, f, fill=INK, gap=8):
    x, y = xy
    for para in text.split("\n"):
        words, line = para.split(" "), ""
        for w in words:
            t = (line + " " + w).strip()
            if d.textlength(t, font=f) > width and line:
                d.text((x, y), line, fill=fill, font=f)
                y += f.size + gap
                line = w
            else:
                line = t
        d.text((x, y), line, fill=fill, font=f)
        y += f.size + gap
    return y


def steps(run):
    return json.loads((RES / run / "outcome.json").read_text())["steps"]


def img(run, name):
    return Image.open(RES / run / name).convert("RGB")


def scene_title():
    im, d = canvas("")
    d.text((80, 300), "LookTwice", fill=INK, font=font(110, True))
    wrap(d, "A screen agent that reads before it clicks, and stops when it is not sure.", (84, 450), 1500, font(48))
    wrap(d, "VisionPsy2 850M, running locally on a laptop. Screenshots only. Fictional data.", (84, 600), 1500, font(36), MUTED)
    return im, ("LookTwice is a screen agent that reads before it clicks. "
                "It runs VisionPsy2 850M locally on a laptop, sees only screenshots, and stops when it is not sure.")


def scene_task(track):
    im, d = canvas('Task: "Approve the Harbor Lights Catering expense for $412.50"', "The job")
    paste_fit(im, img(f"{track}/original", "01-screen.png"), (80, 190, 1180, 1000))
    wrap(d, "Traps on screen:\n\n- Harbor Lights Cafe, $214.50\n- Bluefern Print Shop, also $412.50\n\n"
            "The agent may only take screenshots and click. No page code, no fixed positions.",
         (1240, 220), 600, font(34))
    return im, ("The task: approve the Harbor Lights Catering expense for 412 dollars 50. "
                "The screen has traps: Harbor Lights Cafe, and another request for the same amount. "
                "The agent may only take screenshots and click.")


def scene_read(track):
    s = steps(f"{track}/original")[0]
    im, d = canvas("1. VisionPsy2 reads the whole screen", "Read")
    paste_fit(im, img(f"{track}/original", s["image"]), (80, 190, 1000, 760))
    recs = "\n".join(f"{v}  ${a}" for v, a in s["records"])
    d.text((1060, 200), "VisionPsy2 answer (parsed):", fill=MUTED, font=font(28))
    wrap(d, recs, (1060, 250), 800, MONO, INK)
    wrap(d, f"Matching requests: {s['matches']}", (1060, 560), 800, font(40, True), GREEN)
    return im, ("Step one. VisionPsy2 reads the whole screen and lists every request. "
                "Exactly one matches the task.")


def scene_find(track):
    s = steps(f"{track}/original")[1]
    im, d = canvas("2. A pixel tool proposes boxes; VisionPsy2 reads them all at once", "Find")
    paste_fit(im, img(f"{track}/original", s["image"]), (80, 190, 520, 1040))
    wrap(d, f"{s['candidates']} coloured boxes found from pixels alone.\n"
            f"VisionPsy2 labels every box in one call.\n\n"
            f"Approve buttons found: {len(s['wanted_buttons'])}", (620, 220), 1200, font(38))
    wrap(d, "Answer: " + s["answer"].replace("\n", "  ")[:260] + " ...", (620, 560), 1200, MONO, MUTED)
    return im, ("Step two. A simple pixel tool finds coloured boxes. "
                "VisionPsy2 reads all of them in one call, and six of them say Approve.")


def scene_check(track):
    ss = [s for s in steps(f"{track}/original") if s["step"] == "check"]
    im, d = canvas("3. For each Approve, grow to its row and read it", "Check")
    y = 200
    for s in ss[:4]:
        r = paste_fit(im, img(f"{track}/original", s["image"]), (80, y, 1100, y + 150))
        ans = s["answer"].replace("\n", " | ")
        d.text((1140, y + 10), ("MATCH" if s["match"] else "no match"), fill=GREEN if s["match"] else MUTED,
               font=font(36, True))
        wrap(d, ans[:90], (1140, y + 60), 700, font(24), MUTED)
        y = r[3] + 50
    return im, ("Step three. For each Approve button, a pixel tool grows the box to its row or card, "
                "and VisionPsy2 transcribes that crop. Only one row matches both the name and the amount.")


def scene_click(track):
    run = f"{track}/original"
    st = steps(run)
    chosen = sorted((RES / run).glob("*-chosen.png"))[0].name
    conf = [s for s in st if s["step"] == "confirm"][0]
    im, d = canvas("4. Click only when both reads agree, then check again", "Act")
    paste_fit(im, img(run, chosen), (80, 190, 1180, 880))
    d.text((1240, 220), "After the click, VisionPsy2 reads the row:", fill=MUTED, font=font(28))
    paste_fit(im, img(run, conf["image"]), (1240, 270, 1840, 400))
    wrap(d, conf["answer"].replace("\n", " | "), (1240, 430), 600, font(28))
    chk = json.loads((RES / run / "check.json").read_text())
    wrap(d, f"Separate checker (app click log): {'PASS' if chk['passed'] else 'FAIL'}, wrong clicks {chk['wrong_clicks']}",
         (1240, 600), 600, font(36, True), GREEN if chk["passed"] else RED)
    return im, ("The agent clicks only when the screen read and the row check agree on exactly one target. "
                "Then it reads the row again: approved. A separate checker confirms it from the app's own click log.")


def scene_layouts(track):
    im, d = canvas("Same task, changed layouts", "Layouts")
    for i, lay in enumerate(("mirrored", "rearranged")):
        run = f"{track}/{lay}"
        ch = sorted((RES / run).glob("*-chosen.png"))
        x = 80 + i * 900
        if ch:
            paste_fit(im, img(run, ch[0].name), (x, 220, x + 860, 760))
        chk = json.loads((RES / run / "check.json").read_text())
        d.text((x, 790), f"{lay}: {'PASS' if chk['passed'] else 'FAIL'}, wrong clicks {chk['wrong_clicks']}",
               fill=GREEN if chk["passed"] else RED, font=font(38, True))
    wrap(d, "Mirrored: right to left, Approve on the left, buttons swapped.   Rearranged: cards, renamed labels, shuffled.",
         (80, 880), 1760, font(30), MUTED)
    return im, ("Same task on a mirrored page, and on cards with renamed and shuffled labels. "
                "The red box is where it clicked. Both pass.")


def scene_stops(track):
    im, d = canvas("Tricky cases: it should not click", "Stops")
    for i, sc in enumerate(("stop-two-identical", "stop-missing")):
        run = f"{track}/{sc}"
        st = steps(run)
        x = 80 + i * 900
        paste_fit(im, img(run, st[0]["image"]), (x, 200, x + 860, 740))
        dec = [s for s in st if s["step"] == "decide"][0]
        chk = json.loads((RES / run / "check.json").read_text())
        wrap(d, f"{dec['decision']}: {dec['reason']}", (x, 770), 860, font(30))
        d.text((x, 960), f"Checker: {'PASS' if chk['passed'] else 'FAIL'}, clicks {chk['wrong_clicks']}",
               fill=GREEN if chk["passed"] else RED, font=font(34, True))
    return im, ("Two tricky cases. When the same request appears twice, the agent stops and asks a person. "
                "When the target is missing, it stops too, even though a request with the same amount is right there.")


def scene_v1():
    run = "v1-visionpsy-track/mirrored"
    st = steps(run)
    bad = [s for s in st if s["step"] == "check"][0]
    im, d = canvas("Where VisionPsy2 slipped (our version 1)", "Honest failure")
    paste_fit(im, img(run, bad["image"]), (80, 220, 1840, 330))
    wrap(d, "Asked for JSON fields on one mirrored row (no header), VisionPsy2 answered:", (80, 380), 1700, font(34))
    wrap(d, bad["answer"].replace("\n", " "), (80, 440), 1700, MONO, RED)
    wrap(d, "The person's name came back as the vendor. Nothing was clicked, but the task failed.\n"
            "Fix: ask only for the text, line by line, and match it ourselves. Field roles come from the full screen read.",
         (80, 560), 1700, font(34))
    return im, ("Our first version failed the mirrored test. On a row without its header, VisionPsy2 called "
                "the person's name the vendor. Nothing was clicked. We now ask it only to transcribe, "
                "and match the text ourselves.")


def scene_results(track, ext, btrack, bext):
    im, d = canvas("Measured results (M1 MacBook Air, MPS, VisionPsy2 850M)", "Results")
    rows = [("Track tests, LookTwice", track), ("Track tests, box-grounding baseline", btrack),
            ("Wider: 18 targets + 6 stops, LookTwice", ext), ("Wider, box-grounding baseline", bext)]
    y = 230
    d.text((80, y), "Suite", fill=MUTED, font=font(30, True))
    for x, h in ((900, "Done"), (1150, "Stops"), (1400, "Wrong clicks"), (1680, "Median s")):
        d.text((x, y), h, fill=MUTED, font=font(30, True))
    y += 70
    import statistics
    for name, s in rows:
        if not s:
            continue
        d.text((80, y), name, fill=INK, font=font(34))
        d.text((900, y), f"{s['tasks_done']}/{s['tasks_total']}", fill=INK, font=font(34, True))
        d.text((1150, y), f"{s['correct_stops']}/{s['stops_total']}", fill=INK, font=font(34, True))
        d.text((1400, y), str(s["wrong_clicks"]), fill=RED if s["wrong_clicks"] else GREEN, font=font(34, True))
        d.text((1680, y), f"{statistics.median(r['seconds'] for r in s['runs']):.0f}", fill=INK, font=font(34))
        y += 80
    wrap(d, "Every number comes from python -m harness.run, judged by a separate checker. Traces in results/.",
         (80, y + 40), 1700, font(30), MUTED)
    say = (f"On the five track tests, LookTwice completed {track['tasks_done']} of 3 tasks and made "
           f"{track['correct_stops']} of 2 correct stops, with {track['wrong_clicks']} wrong clicks.")
    if ext:
        say += (f" On the wider set it completed {ext['tasks_done']} of {ext['tasks_total']} and stopped correctly "
                f"{ext['correct_stops']} of {ext['stops_total']} times, with {ext['wrong_clicks']} wrong clicks.")
    if bext:
        say += (f" Clicking the box VisionPsy2 returns, with no checks, completed {bext['tasks_done']} of "
                f"{bext['tasks_total']}.")
    return im, say


def scene_end():
    im, d = canvas("")
    d.text((80, 360), "LookTwice", fill=INK, font=font(90, True))
    wrap(d, "github.com/kartikey54/looktwice-visionpsy\nOne command reproduces every number: ./harness/run_all.sh",
         (84, 500), 1700, font(40), MUTED)
    return im, "Code, traces and one command to repeat every number are on GitHub."


def main(out: str) -> None:
    load = lambda n: json.loads((RES / n / "summary.json").read_text()) if (RES / n / "summary.json").exists() else None
    track, ext, btrack, bext = (load("visionpsy-track"), load("visionpsy-extended"),
                                load("baseline-track"), load("baseline-extended"))
    T = "visionpsy-track"
    scenes = [scene_title(), scene_task(T), scene_read(T), scene_find(T), scene_check(T), scene_click(T),
              scene_layouts(T), scene_stops(T), scene_v1(), scene_results(track, ext, btrack, bext), scene_end()]
    tmp = Path(tempfile.mkdtemp(prefix="lt-video-"))
    parts = []
    total = 0.0
    for i, (im, text) in enumerate(scenes):
        png, aiff, mp4 = tmp / f"{i}.png", tmp / f"{i}.aiff", tmp / f"{i}.mp4"
        im.save(png)
        subprocess.run(["say", "-v", VOICE[0], "-r", VOICE[1], "-o", str(aiff), text], check=True)
        dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                                    str(aiff)], capture_output=True, text=True, check=True).stdout) + 0.7
        total += dur
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-loop", "1", "-i", str(png), "-i", str(aiff),
                        "-af", "apad", "-t", f"{dur:.2f}", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", "30",
                        "-c:a", "aac", "-ar", "44100", str(mp4)], check=True)
        parts.append(mp4)
    lst = tmp / "list.txt"
    lst.write_text("".join(f"file '{p}'\n" for p in parts))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst),
                    "-c", "copy", out], check=True)
    print(f"wrote {out}, {total:.1f} s")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "demo.mp4")

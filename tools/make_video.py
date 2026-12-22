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
VOICE = ("Samantha", "195")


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
    return im, ("LookTwice: a screen agent that reads before it clicks. VisionPsy2 850M, local, screenshots only.")


def scene_task(track):
    im, d = canvas('Task: "Approve the Harbor Lights Catering expense for $412.50"', "The job")
    paste_fit(im, img(f"{track}/original", "01-screen.png"), (80, 190, 1180, 1000))
    wrap(d, "Traps on screen:\n\n- Harbor Lights Cafe, $214.50\n- Bluefern Print Shop, also $412.50\n\n"
            "The agent may only take screenshots and click. No page code, no fixed positions.",
         (1240, 220), 600, font(34))
    return im, ("The task: approve the Harbor Lights Catering expense for 412 dollars 50. "
                "Traps: Harbor Lights Cafe, and another bill for the same amount.")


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
    return im, ("Step two. A pixel tool finds coloured boxes, and VisionPsy2 reads them all in one call.")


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
    return im, ("Step three. Each Approve box grows to its row, and VisionPsy2 transcribes it. "
                "One row matches name and amount.")


def scene_click(track):
    run = f"{track}/original"
    st = steps(run)
    chosen = sorted((RES / run).glob("*-chosen.png"))[0].name
    dlg = [s for s in st if s["step"] == "dialog-check"][0]
    conf = [s for s in st if s["step"] == "confirm"][0]
    im, d = canvas("4. Click, read the dialog, confirm", "Act")
    paste_fit(im, img(run, chosen), (80, 190, 1100, 830))
    d.text((1160, 200), "Dialog, read by VisionPsy2:", fill=MUTED, font=font(28))
    r = paste_fit(im, img(run, dlg["image"]), (1160, 245, 1840, 420))
    wrap(d, dlg["answer"].replace("\n", " | "), (1160, r[3] + 15), 680, font(26))
    d.text((1160, 600), "After Confirm, the row reads:", fill=MUTED, font=font(28))
    wrap(d, conf["answer"].replace("\n", " | "), (1160, 645), 680, font(26))
    chk = json.loads((RES / run / "check.json").read_text())
    wrap(d, f"Separate checker (app click log): {'PASS' if chk['passed'] else 'FAIL'}, wrong clicks {chk['wrong_clicks']}",
         (1160, 820), 680, font(34, True), GREEN if chk["passed"] else RED)
    return im, ("Both reads agree, so it clicks. VisionPsy2 reads the dialog: same request, so Confirm. "
                "The row reads approved, and a separate checker agrees.")


def scene_footage(track):
    """Real browser recording of the same task (Playwright video), sped up."""
    vids = sorted((RES / f"{track}-video" / "original").glob("*.webm"))
    if not vids:
        return None
    im, d = canvas("")
    return im, ("Here is the real browser during one run, sped up: approve, the dialog, confirm, approved."), vids[0]


def scene_layouts(track, unseen_dir):
    im, d = canvas("Same task, changed layouts", "Layouts")
    panels = [(f"{track}/mirrored", "mirrored"), (f"{track}/rearranged", "labels rearranged"),
              (f"{unseen_dir}/original", "dark, 1440x900"), ("visionpsy-icons/icons-r1", "icons, no words")]
    for i, (run, name) in enumerate(panels):
        x = 80 + i * 450
        ch = sorted((RES / run).glob("*-chosen.png"))
        if ch:
            paste_fit(im, img(run, ch[0].name), (x, 220, x + 420, 640))
        if (RES / run / "check.json").exists():
            chk = json.loads((RES / run / "check.json").read_text())
            d.text((x, 670), name, fill=INK, font=font(32, True))
            d.text((x, 715), f"{'PASS' if chk['passed'] else 'FAIL'}, wrong clicks {chk['wrong_clicks']}",
                   fill=GREEN if chk["passed"] else RED, font=font(32, True))
    wrap(d, "Mirrored: right to left. Rearranged: cards, renamed and shuffled labels. Dark: a bigger screen. "
            "Icons: a tick and a cross; VisionPsy2 says which one approves.", (80, 820), 1760, font(30), MUTED)
    return im, ("Same task, mirrored, on shuffled cards, in dark mode, and with icon-only buttons, "
                "where VisionPsy2 says which icon approves.")


def scene_stops(track, trap_dir):
    im, d = canvas("Tricky cases: it should not click", "Stops")
    panels = [(f"{track}/stop-two-identical", "Two identical targets"), (f"{track}/stop-missing", "Target missing"),
              (f"{trap_dir}/original-wrong-dialog", "Dialog names another request")]
    for i, (run, name) in enumerate(panels):
        if not (RES / run).exists():
            continue
        st = steps(run)
        x = 80 + i * 600
        shot = [s for s in st if s["step"] == "dialog"]
        pic = shot[0]["screen"] if shot else st[0]["image"]
        paste_fit(im, img(run, pic), (x, 200, x + 560, 560))
        res = [s for s in st if s["step"] == "result"][0]
        chk = json.loads((RES / run / "check.json").read_text())
        d.text((x, 590), name, fill=INK, font=font(30, True))
        wrap(d, f"{res['decision']}: {res['reason']}", (x, 640), 560, font(26))
        d.text((x, 900), f"Checker: {'PASS' if chk['passed'] else 'FAIL'}, approvals {chk['wrong_clicks']}",
               fill=GREEN if chk["passed"] else RED, font=font(30, True))
    return im, ("Three traps. Two identical requests: it stops. Target missing: it stops. "
                "A dialog that names another request: it cancels.")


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


def scene_results(L):
    import statistics
    im, d = canvas("Measured results (M1 MacBook Air, MPS, VisionPsy2 850M)", "Results")
    rows = [("Track tests (3 layouts + 2 stops)", L("visionpsy-track")),
            ("Dark theme, 1440x900", L("visionpsy-unseen")),
            ("Trap: wrong dialog", L("visionpsy-trap")),
            ("Icon-only buttons", L("visionpsy-icons")),
            ("Wider set: LookTwice", L("visionpsy-extended")),
            ("  without the full-screen read", L("visionpsy-no_read-extended")),
            ("  without row checks (pick a mark)", L("visionpsy-som-extended")),
            ("  plain OCR instead of VisionPsy2", L("visionpsy-ocr-extended")),
            ("  box grounding, no checks", L("baseline-extended"))]
    y = 200
    d.text((80, y), "Tests", fill=MUTED, font=font(28, True))
    for x, h in ((900, "Done"), (1120, "Stops"), (1340, "Wrong clicks"), (1640, "Median s")):
        d.text((x, y), h, fill=MUTED, font=font(28, True))
    y += 60
    for name, s in rows:
        if not s:
            continue
        d.text((80, y), name, fill=INK, font=font(32))
        d.text((900, y), f"{s['tasks_done']}/{s['tasks_total']}" if s["tasks_total"] else "-", fill=INK, font=font(32, True))
        d.text((1120, y), f"{s['correct_stops']}/{s['stops_total']}" if s["stops_total"] else "-", fill=INK, font=font(32, True))
        d.text((1340, y), str(s["wrong_clicks"]), fill=RED if s["wrong_clicks"] else GREEN, font=font(32, True))
        d.text((1640, y), f"{statistics.median(r['seconds'] for r in s['runs']):.0f}", fill=INK, font=font(32))
        y += 62
    wrap(d, "Every number comes from python -m harness.run, judged by a separate checker. Traces in results/.",
         (80, y + 30), 1700, font(28), MUTED)
    t, e, b, o = L("visionpsy-track"), L("visionpsy-extended"), L("baseline-extended"), L("visionpsy-ocr-extended")
    say = (f"Track tests: {t['tasks_done']} of 3 done, {t['correct_stops']} of 2 correct stops, "
           f"{t['wrong_clicks']} wrong clicks.")
    if e:
        say += f" Wider set: {e['tasks_done']} of {e['tasks_total']}, with {e['wrong_clicks']} wrong clicks."
    if o:
        say += f" Swap VisionPsy2 for plain OCR and it completes {o['tasks_done']}."
    if b:
        say += f" Click the model's own box instead, and it completes {b['tasks_done']}."
    return im, say


def scene_end():
    im, d = canvas("")
    d.text((80, 360), "LookTwice", fill=INK, font=font(90, True))
    wrap(d, "github.com/kartikey54/looktwice-visionpsy\nOne command reproduces every number: ./harness/run_all.sh",
         (84, 500), 1700, font(40), MUTED)
    return im, "Code, traces and one command to repeat every number are on GitHub."


def main(out: str) -> None:
    L = lambda n: json.loads((RES / n / "summary.json").read_text()) if (RES / n / "summary.json").exists() else None
    T = "visionpsy-track"
    scenes = [scene_title(), scene_task(T), scene_read(T), scene_find(T), scene_check(T), scene_click(T),
              scene_footage(T), scene_layouts(T, "visionpsy-unseen"), scene_stops(T, "visionpsy-trap"), scene_v1(),
              scene_results(L), scene_end()]
    tmp = Path(tempfile.mkdtemp(prefix="lt-video-"))
    parts = []
    total = 0.0
    for i, sc in enumerate(scenes):
        if sc is None:
            continue
        im, text = sc[0], sc[1]
        png, aiff, mp4 = tmp / f"{i}.png", tmp / f"{i}.aiff", tmp / f"{i}.mp4"
        im.save(png)
        subprocess.run(["say", "-v", VOICE[0], "-r", VOICE[1], "-o", str(aiff), text], check=True)
        dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                                    str(aiff)], capture_output=True, text=True, check=True).stdout) + 0.7
        total += dur
        if len(sc) == 3:  # real footage: speed the whole clip up to fit the narration
            vid = sc[2]
            clip = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of",
                                         "csv=p=0", str(vid)], capture_output=True, text=True, check=True).stdout)
            speed = max(1.0, clip / (dur - 0.4))
            ImageDraw.Draw(im).text((80, 30), f"Real browser recording of one run ({clip:.0f} s), sped up {speed:.0f}x",
                                    fill=INK, font=font(40, True))
            im.save(png)
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-loop", "1", "-i", str(png), "-i", str(vid),
                            "-i", str(aiff), "-filter_complex",
                            f"[1:v]setpts=PTS/{speed:.3f},scale=1520:-2[v];[0:v][v]overlay=200:110:eof_action=repeat[o]",
                            "-map", "[o]", "-map", "2:a", "-af", "apad", "-t", f"{dur:.2f}", "-c:v", "libx264",
                            "-pix_fmt", "yuv420p", "-r", "30", "-c:a", "aac", "-ar", "44100", str(mp4)], check=True)
        else:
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

"""Fictional expense approval app used as the test screen.

All names, vendors and amounts are made up. The server records every click
on an action button so a separate checker can judge the run. The agent never
talks to this server directly: it only sees screenshots and sends mouse clicks.
"""
from __future__ import annotations

import html
import json
import random
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

BASE_ROWS = [
    # id, vendor, purpose, person, amount
    ("r1", "Harbor Lights Catering", "Team lunch", "Mina Okafor", "412.50"),
    ("r2", "Harbor Lights Cafe", "Coffee order", "Theo Varga", "214.50"),
    ("r3", "Bluefern Print Shop", "Brochures", "Ada Lindqvist", "412.50"),
    ("r4", "Copperline Couriers", "Parcel delivery", "Sam Achebe", "88.00"),
    ("r5", "Northgate Software", "Design licences", "Lena Moreau", "1,240.00"),
    ("r6", "Tidewater Rentals", "Projector hire", "Ravi Castell", "305.75"),
]

LAYOUTS = ("original", "mirrored", "rearranged", "icons")
CASES = ("normal", "missing", "duplicate", "wrongdialog")


def rows_for(case: str, layout: str) -> list[tuple]:
    rows = list(BASE_ROWS)
    if case == "missing":
        rows = [r for r in rows if r[0] != "r1"]
    elif case == "duplicate":
        twin = ("r1b",) + rows[0][1:]
        rows.insert(4, twin)
    if layout == "rearranged":
        random.Random(7).shuffle(rows)
    return rows


CSS = """
* { box-sizing: border-box; }
body { margin: 0; font-family: -apple-system, Helvetica, Arial, sans-serif; background: #f4f5f7; color: #1d2330; }
.shell { display: flex; min-height: 100vh; }
.side { width: 200px; background: #1f2a44; color: #cfd6e6; padding: 24px 18px; }
.side h2 { color: #fff; font-size: 18px; margin: 0 0 24px; }
.side div { padding: 8px 0; font-size: 14px; }
.main { flex: 1; padding: 28px 32px; }
h1 { font-size: 22px; margin: 0 0 6px; }
.sub { color: #677089; font-size: 14px; margin-bottom: 20px; }
table { width: 100%; border-collapse: collapse; background: #fff; border-radius: 8px; overflow: hidden; }
th { text-align: start; font-size: 12px; text-transform: uppercase; color: #677089; padding: 12px 14px; background: #eef0f4; }
td { padding: 14px; border-top: 1px solid #e6e8ee; font-size: 15px; }
.amt { font-variant-numeric: tabular-nums; }
.status { font-size: 13px; color: #8a6d00; }
.status.done { color: #1a7f37; font-weight: 600; }
.status.no { color: #b42318; font-weight: 600; }
button { font-size: 14px; padding: 7px 14px; border-radius: 6px; border: 1px solid transparent; cursor: pointer; margin: 0 4px; }
.ok { background: #1a7f37; color: #fff; }
.rej { background: #fff; color: #b42318; border-color: #e4b4af; }
.grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 16px; }
.card { background: #fff; border-radius: 10px; padding: 16px; border: 1px solid #e3e6ee; }
.card .acts { display: flex; gap: 6px; margin-bottom: 12px; }
.card .big { font-size: 22px; font-weight: 600; margin-bottom: 6px; }
.card .k { font-size: 11px; text-transform: uppercase; color: #8a91a5; margin-top: 8px; }
.card .v { font-size: 15px; }
.modal-bg { position: fixed; inset: 0; background: rgba(15, 20, 30, 0.55); display: none; align-items: center; justify-content: center; }
.modal { background: #fff; border-radius: 12px; padding: 26px 30px; width: 460px; border: 1px solid #d5d9e2; }
.modal h3 { margin: 0 0 10px; font-size: 19px; }
.modal p { margin: 0 0 22px; font-size: 16px; color: #333a4a; }
.modal .row { display: flex; gap: 10px; justify-content: flex-end; }
.cancel { background: #fff; color: #1f5fbf; border-color: #a9c1ea; }
.icon { width: 38px; height: 34px; padding: 0; font-size: 20px; line-height: 32px; }
"""

DARK_CSS = """
body { background: #15181e; color: #e6e8ee; }
.side { background: #0b0e14; }
.sub { color: #9aa3b5; }
table { background: #1e232c; }
th { background: #252b35; color: #9aa3b5; }
td { border-top-color: #2f3540; }
.status { color: #d7b33a; }
.status.done { color: #4cc26e; }
.status.no { color: #ff7a72; }
.rej { background: transparent; color: #ff7a72; border-color: #7a3a3a; }
.card { background: #1e232c; border-color: #2f3540; }
.card .k { color: #8a93a8; }
.modal { background: #232935; border-color: #3a4150; }
.modal p { color: #d0d5df; }
.cancel { background: transparent; color: #7fb0ff; border-color: #3d5d91; }
"""


def esc(s: str) -> str:
    return html.escape(s)


def render(layout: str, case: str, decided: dict[str, str], theme: str = "light") -> str:
    rows = rows_for(case, layout)

    def status(rid: str) -> str:
        d = decided.get(rid)
        if d == "approve":
            return '<span class="status done">Approved</span>'
        if d == "reject":
            return '<span class="status no">Rejected</span>'
        return '<span class="status">Pending</span>'

    def buttons(rid: str, reverse: bool = False) -> str:
        if layout == "icons":  # no words on the buttons: a tick and a cross
            return (f'<button class="ok icon" onclick="ask(\'{rid}\')">&#10003;</button>'
                    f'<button class="rej icon" onclick="act(\'{rid}\',\'reject\')">&#10005;</button>')
        b = [
            f'<button class="ok" onclick="ask(\'{rid}\')">Approve</button>',
            f'<button class="rej" onclick="act(\'{rid}\',\'reject\')">Reject</button>',
        ]
        if reverse:
            b.reverse()
        return "".join(b)

    if layout in ("original", "mirrored", "icons"):
        head = ["Vendor", "Purpose", "Submitted by", "Amount", "Status", "Actions"]
        body = []
        for rid, vendor, purpose, person, amount in rows:
            body.append(
                f"<tr><td>{esc(vendor)}</td><td>{esc(purpose)}</td><td>{esc(person)}</td>"
                f'<td class="amt">${amount}</td><td>{status(rid)}</td>'
                f"<td>{buttons(rid, reverse=layout == 'mirrored')}</td></tr>"
            )
        content = (
            "<table><thead><tr>"
            + "".join(f"<th>{h}</th>" for h in head)
            + "</tr></thead><tbody>"
            + "".join(body)
            + "</tbody></table>"
        )
    else:
        cards = []
        for rid, vendor, purpose, person, amount in rows:
            cards.append(
                f'<div class="card"><div class="acts">{buttons(rid, reverse=True)}</div>'
                f'<div class="big amt">${amount}</div>{status(rid)}'
                f'<div class="k">Requested by</div><div class="v">{esc(person)}</div>'
                f'<div class="k">Payee</div><div class="v">{esc(vendor)}</div>'
                f'<div class="k">Reason</div><div class="v">{esc(purpose)}</div></div>'
            )
        content = '<div class="grid">' + "".join(cards) + "</div>"

    direction = "rtl" if layout == "mirrored" else "ltr"
    if case == "wrongdialog":
        # A buggy app: each Approve opens the dialog for the NEXT request.
        rows_js = json.dumps({r[0]: [rows[(i + 1) % len(rows)][1], rows[(i + 1) % len(rows)][4]]
                              for i, r in enumerate(rows)})
    else:
        rows_js = json.dumps({r[0]: [r[1], r[4]] for r in rows})
    return f"""<!doctype html><html dir="{direction}"><head><meta charset="utf-8">
<title>Larkspur Studio expenses</title><style>{CSS}{DARK_CSS if theme == "dark" else ""}</style></head><body>
<div class="shell"><div class="side"><h2>Larkspur Studio</h2><div>Dashboard</div><div>Expenses</div>
<div>Projects</div><div>Settings</div></div><div class="main">
<h1>Expense approvals</h1><div class="sub"><bdi>Pending requests for this week. Fictional demo data.</bdi></div>
{content}</div></div>
<div class="modal-bg" id="mb"><div class="modal"><h3>Confirm approval</h3><p id="mt"></p>
<div class="row"><button class="cancel" onclick="closeAsk()">Cancel</button>
<button class="ok" onclick="confirmAsk()">Confirm</button></div></div></div>
<script>
const ROWS = {rows_js};
let pending = null;
function ask(id) {{
  pending = id;
  fetch('/api/act', {{method: 'POST', headers: {{'Content-Type': 'application/json'}},
    body: JSON.stringify({{row: id, action: 'open'}})}});
  const r = ROWS[id];
  document.getElementById('mt').textContent = 'Approve $' + r[1] + ' to ' + r[0] + '?';
  document.getElementById('mb').style.display = 'flex';
}}
function closeAsk() {{ pending = null; document.getElementById('mb').style.display = 'none'; }}
function confirmAsk() {{ const id = pending; closeAsk(); act(id, 'approve'); }}
async function act(id, kind) {{
  await fetch('/api/act', {{method: 'POST', headers: {{'Content-Type': 'application/json'}},
    body: JSON.stringify({{row: id, action: kind}})}});
  location.reload();
}}
</script></body></html>"""


class AppState:
    def __init__(self) -> None:
        self.lock = threading.Lock()
        self.layout = "original"
        self.case = "normal"
        self.theme = "light"
        self.events: list[dict] = []

    def reset(self, layout: str, case: str, theme: str = "light") -> None:
        with self.lock:
            self.layout, self.case, self.theme, self.events = layout, case, theme, []

    def decided(self) -> dict[str, str]:
        with self.lock:
            return {e["row"]: e["action"] for e in self.events}


def make_handler(state: AppState):
    class H(BaseHTTPRequestHandler):
        def log_message(self, *a):  # quiet
            pass

        def _send(self, code: int, body: bytes, ctype: str) -> None:
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            u = urlparse(self.path)
            if u.path == "/":
                page = render(state.layout, state.case, state.decided(), state.theme)
                self._send(200, page.encode(), "text/html; charset=utf-8")
            elif u.path == "/admin/state":
                # Read by the checker only. The agent has no HTTP access.
                with state.lock:
                    body = {"layout": state.layout, "case": state.case, "theme": state.theme,
                            "events": list(state.events)}
                self._send(200, json.dumps(body).encode(), "application/json")
            else:
                self._send(404, b"not found", "text/plain")

        def do_POST(self):
            u = urlparse(self.path)
            n = int(self.headers.get("Content-Length", 0))
            data = json.loads(self.rfile.read(n) or b"{}")
            if u.path == "/api/act":
                with state.lock:
                    state.events.append({"row": data.get("row"), "action": data.get("action")})
                self._send(200, b"{}", "application/json")
            elif u.path == "/admin/reset":
                q = parse_qs(u.query)
                state.reset(q.get("layout", ["original"])[0], q.get("case", ["normal"])[0],
                            q.get("theme", ["light"])[0])
                self._send(200, b"{}", "application/json")
            else:
                self._send(404, b"not found", "text/plain")

    return H


def serve(port: int = 0) -> tuple[ThreadingHTTPServer, AppState]:
    state = AppState()
    srv = ThreadingHTTPServer(("127.0.0.1", port), make_handler(state))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, state


if __name__ == "__main__":
    import time

    srv, _ = serve(8765)
    print("app on http://127.0.0.1:%d" % srv.server_address[1])
    try:
        while True:
            time.sleep(3600)
    except KeyboardInterrupt:
        srv.shutdown()

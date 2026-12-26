"""Local-only HTML form; deliberately no external services, scripts, or tracking."""
from html import escape
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

CSS = """
:root{color:#232c39;background:#f2f5f9;font:16px/1.6 -apple-system,BlinkMacSystemFont,Segoe UI,sans-serif}
*{box-sizing:border-box}main{max-width:920px;margin:36px auto;padding:0 20px}
header{background:#15344e;color:white;border-radius:13px;padding:28px 32px;margin-bottom:24px}
.kicker{font-size:.76rem;font-weight:700;letter-spacing:.14em;text-transform:uppercase;color:#a5d9df}
h1{font-size:2rem;line-height:1.2;margin:8px 0 12px}h2{font-size:1.1rem;margin:0 0 12px}
header p{margin:0;max-width:690px;color:#e0eaf0}
section{background:white;border:1px solid #dce4ed;border-radius:12px;padding:24px;margin-bottom:18px}
label{display:block;font-weight:700;margin-bottom:8px}textarea{resize:vertical;display:block;width:100%;min-height:86px;border:1px solid #bccbda;border-radius:8px;font:inherit;padding:12px;color:#233745}
button{font:inherit;font-weight:700;color:white;background:#126b74;border:none;border-radius:8px;padding:11px 20px;cursor:pointer;margin-top:12px}
button:hover{background:#0e545b}.examples{color:#566778;font-size:.88rem;margin-bottom:0}
.badge{background:#e0f3ef;color:#165249;font-size:.75rem;padding:5px 9px;border-radius:5px;font-weight:700}
.result{white-space:pre-wrap;margin-top:16px}.citation{color:#126b74;font-weight:600;overflow-wrap:anywhere}
.source{padding:14px 0;border-top:1px solid #e4e9ed}.score{float:right;color:#617285;font-size:.8rem}
footer{font-size:.82rem;color:#586a7b;text-align:center;padding:12px}code{font-size:.84rem}
@media(max-width:600px){main{margin:16px auto}header,section{padding:20px}h1{font-size:1.55rem}}
"""

def page(question="", answer=None):
    result = ""
    if answer:
        status = "Supporting passages" if answer.status == "answered" else "Insufficient evidence"
        sources = "".join(
            f'<div class="source"><span class="score">BM25 score {h.score:.2f}</span>'
            f'<strong>{escape(h.passage.section)}</strong><br>'
            f'<span class="citation">{escape(h.passage.ref)}</span></div>'
            for h in answer.sources
        )
        result = (f'<section><h2>{status}</h2><span class="badge">Retrieval-only · '
                  f'{escape(answer.status)}</span><div class="result">{escape(answer.text)}</div></section>'
                  + (f'<section><h2>Matched sources</h2>{sources}</section>' if sources else ""))
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Cedarline | Policy Desk</title><style>{CSS}</style></head><body><main>
<header><div class="kicker">Cedarline Services · fictional demonstration</div>
<h1>Policy Desk</h1><p>A grounded document search that returns source passages or says it cannot find enough evidence.</p></header>
<section><form method="post" action="/ask">
<label for="question">Ask an HR policy question</label>
<textarea id="question" name="question" maxlength="500" required>{escape(question)}</textarea>
<button type="submit">Find supporting policy</button></form>
<p class="examples">Try: How many annual leave days do I get? · When are expenses reimbursed? · What is the home-office allowance?</p>
<p class="examples">Offline retrieval only; no LLM, external API, personal data, or analytics. Relevance scores are not probabilities.</p></section>
{result}<footer>Demo data only — do not treat this application as a real employer policy or legal guidance.</footer></main></body></html>"""

def handler_for(index):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_):
            # Don't retain submitted questions in access logs.
            pass

        def respond(self, status, body):
            encoded = body.encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(encoded)))
            self.send_header("Content-Security-Policy", "default-src 'none'; style-src 'unsafe-inline'; form-action 'self'; base-uri 'none'")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(encoded)

        def do_GET(self):
            if urlparse(self.path).path != "/":
                return self.respond(404, "Not found")
            self.respond(200, page())

        def do_POST(self):
            if urlparse(self.path).path != "/ask":
                return self.respond(404, "Not found")
            try:
                length = int(self.headers.get("Content-Length", "0"))
                if not (0 < length <= 4096):
                    return self.respond(400, "Invalid request")
                raw = self.rfile.read(length).decode("utf-8")
            except (UnicodeDecodeError, ValueError):
                return self.respond(400, "Invalid request")
            question = parse_qs(raw).get("question", [""])[0]
            result = index.answer(question)
            self.respond(200, page(question, result))
    return Handler

def run(index, port=8765):
    server = ThreadingHTTPServer(("127.0.0.1", port), handler_for(index))
    print(f"Policy Desk running at http://127.0.0.1:{port} (offline retrieval only).", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()

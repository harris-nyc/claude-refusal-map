#!/usr/bin/env python3
"""Local mock of POST /v1/messages that replays a REAL recorded Claude refusal.
Paths: /opus/v1/messages -> Opus 5.5 shape (content: [])
       /fable/v1/messages -> Fable 5.2 shape (content: [thinking block only])
Every request is appended to audit/requests.log so retries can be counted. Nothing is sent to Anthropic."""
import json, sys, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

FIX = {"opus": json.load(open("audit/refusal_opus.json")), "fable": json.load(open("audit/refusal_fable.json"))}
LOCK = threading.Lock()

class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_POST(self):
        n = int(self.headers.get("content-length", 0)); body = self.rfile.read(n)
        variant = self.path.strip("/").split("/")[0]
        tag = self.headers.get("x-audit-tag", "")
        with LOCK, open("audit/requests.log", "a") as f:
            try: rq = json.loads(body)
            except Exception: rq = {}
            last = rq.get("messages", [{}])[-1].get("content", "") if rq.get("messages") else ""
            last = last if isinstance(last, str) else json.dumps(last)
            f.write(json.dumps({"variant": variant, "path": self.path, "tag": tag, "stream": bool(rq.get("stream")), "model": rq.get("model"), "max_tokens": rq.get("max_tokens"), "n_msgs": len(rq.get("messages", [])), "last_user": last[:120], "tools": len(rq.get("tools", []))}) + "\n")
        fx = FIX.get(variant, FIX["opus"])
        try: req = json.loads(body)
        except Exception: req = {}
        if req.get("stream"):
            self.send_response(200); self.send_header("content-type", "text/event-stream"); self.end_headers()
            m = dict(fx); m["content"] = []; m["stop_reason"] = None; m["stop_details"] = None
            ev = [("message_start", {"type": "message_start", "message": m})]
            for i, b in enumerate(fx["content"]):
                ev.append(("content_block_start", {"type": "content_block_start", "index": i, "content_block": {"type": "thinking", "thinking": "", "signature": ""}}))
                ev.append(("content_block_stop", {"type": "content_block_stop", "index": i}))
            ev.append(("message_delta", {"type": "message_delta", "delta": {"stop_reason": "refusal", "stop_sequence": None, "stop_details": fx["stop_details"]}, "usage": {"output_tokens": fx["usage"]["output_tokens"]}}))
            ev.append(("message_stop", {"type": "message_stop"}))
            for e, d in ev:
                self.wfile.write(f"event: {e}\ndata: {json.dumps(d)}\n\n".encode())
            return
        out = json.dumps(fx).encode()
        self.send_response(200); self.send_header("content-type", "application/json"); self.send_header("content-length", str(len(out))); self.end_headers()
        self.wfile.write(out)

if __name__ == "__main__":
    ThreadingHTTPServer(("127.0.0.1", int(sys.argv[1]) if len(sys.argv) > 1 else 8787), H).serve_forever()

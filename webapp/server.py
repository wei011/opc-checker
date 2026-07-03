#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""一人公司验证器 Web 服务（纯标准库）。

    python3 webapp/server.py --port 8027
    打开 http://localhost:8027

API：
    GET /api/types                  业务类型列表
    GET /api/check?type=ecom        判定结果（可加 &hours=40&scale=1.5）
"""
import argparse
import json
import os
import sys
from http.server import HTTPServer, SimpleHTTPRequestHandler
from urllib.parse import urlparse, parse_qs

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src.blueprints import BLUEPRINTS, find
from src.engine import check, FOUNDER_HOURS

STATIC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=STATIC, **kw)

    def _json(self, obj, code=200):
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        u = urlparse(self.path)
        if u.path == "/api/types":
            return self._json([
                {"key": b["key"], "name": b["name"], "desc": b["desc"]}
                for b in BLUEPRINTS
            ])
        if u.path == "/api/check":
            q = parse_qs(u.query)
            query = (q.get("type") or [""])[0]
            hits = find(query)
            if not hits:
                return self._json({"error": f"未匹配到业务类型: {query}"}, 404)
            hours = float((q.get("hours") or [FOUNDER_HOURS])[0])
            scale = float((q.get("scale") or [1.0])[0])
            return self._json(check(hits[0], founder_hours=hours, scale=scale))
        return super().do_GET()

    def log_message(self, fmt, *args):
        pass


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8027)
    args = ap.parse_args()
    print(f"一人公司验证器: http://localhost:{args.port}")
    HTTPServer(("127.0.0.1", args.port), Handler).serve_forever()


if __name__ == "__main__":
    main()

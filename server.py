"""
server.py
=========
High-Performance Local Web Server for the HDLP IoT Recommender Tool
Provides REST API endpoints and serves the modern frontend application.

Run with:
    python server.py --port 8501
"""

import os
import sys
import json
import argparse
from http.server import SimpleHTTPRequestHandler
from socketserver import ThreadingMixIn, TCPServer
import urllib.parse
from model_package import get_engine

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STATIC_DIR = os.path.join(BASE_DIR, "static")

class RecommenderHTTPHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=STATIC_DIR, **kwargs)

    def log_message(self, format, *args):
        # Concise logging
        sys.stdout.write(f"[HTTP] {self.address_string()} - {format % args}\n")

    def send_json_response(self, data, status_code=200):
        body = json.dumps(data).encode("utf-8")
        self.send_response(status_code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path

        if path == "/api/status":
            engine = get_engine()
            self.send_json_response({
                "status": "online",
                "iot_dataset_size": len(engine.iot_df_pass) if engine.iot_df_pass is not None else 0,
                "has_iot_model": engine.iot_model_bundle is not None,
                "has_classic_model": engine.classic_model is not None
            })
            return

        elif path == "/api/metadata":
            engine = get_engine()
            meta = engine.get_metadata()
            self.send_json_response(meta)
            return

        elif path == "/api/download-tcl":
            # Direct TCL script download
            params = urllib.parse.parse_qs(parsed.query)
            script_content = params.get("script", ["# No script provided"])[0]
            filename = params.get("filename", ["vivado_hls_directives.tcl"])[0]

            encoded = script_content.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/x-tcl")
            self.send_header("Content-Disposition", f'attachment; filename="{filename}"')
            self.send_header("Content-Length", str(len(encoded)))
            self.end_headers()
            self.wfile.write(encoded)
            return

        elif path == "/" or path == "":
            self.path = "/index.html"
            return super().do_GET()

        return super().do_GET()

    def do_POST(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path

        content_length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(content_length)

        try:
            payload = json.loads(body.decode("utf-8")) if body else {}
        except Exception:
            self.send_json_response({"error": "Invalid JSON payload"}, 400)
            return

        engine = get_engine()

        if path == "/api/recommend":
            mode = payload.get("mode", "iot")
            if mode == "iot":
                res = engine.recommend_iot_design(
                    iot_application=payload.get("iot_application", "ANY"),
                    kernel=payload.get("kernel", "ANY"),
                    max_power_mW=float(payload.get("max_power_mW")) if payload.get("max_power_mW") else None,
                    max_area_luts=int(payload.get("max_area_luts")) if payload.get("max_area_luts") else None,
                    max_latency=int(payload.get("max_latency")) if payload.get("max_latency") else None,
                    target_clock=float(payload.get("target_clock")) if payload.get("target_clock") else None,
                    optimize_for=payload.get("optimize_for", "SPEED")
                )
            else:
                res = engine.recommend_classic_design(
                    kernel=payload.get("kernel", "ANY"),
                    data_width=payload.get("data_width", "ANY"),
                    clock=payload.get("clock", "ANY"),
                    max_power_W=float(payload.get("max_power_W")) if payload.get("max_power_W") else None,
                    max_area_luts=int(payload.get("max_area_luts")) if payload.get("max_area_luts") else None,
                    max_latency=int(payload.get("max_latency")) if payload.get("max_latency") else None,
                    optimize_for=payload.get("optimize_for", "SPEED")
                )
            self.send_json_response(res)
            return

        elif path == "/api/predict":
            # Custom surrogate prediction
            kernel = payload.get("kernel", "aes")
            clock = float(payload.get("target_clock", 10.0))
            max_unroll = int(payload.get("max_unroll", 1))
            avg_unroll = float(payload.get("avg_unroll", 1.0))
            max_partition = int(payload.get("max_partition", 1))
            num_partitions = int(payload.get("num_partitions", 0))

            pred = engine.predict_custom_knobs(kernel, clock, max_unroll, avg_unroll, max_partition, num_partitions)
            self.send_json_response({"success": True, "prediction": pred})
            return

        else:
            self.send_json_response({"error": "Unknown API endpoint"}, 404)


class ThreadedTCPServer(ThreadingMixIn, TCPServer):
    allow_reuse_address = True
    daemon_threads = True


def start_server(port=8501, host="127.0.0.1"):
    os.makedirs(STATIC_DIR, exist_ok=True)
    # Warm up engine
    print("[Server] Initializing AI Recommender Engine...")
    _ = get_engine()

    server_address = (host, port)
    httpd = ThreadedTCPServer(server_address, RecommenderHTTPHandler)
    print(f"\n" + "=" * 70)
    print(f"  HDLP IoT Recommender Web Application Active!")
    print(f"  URL: http://localhost:{port}")
    print(f"  Host: {host} | Port: {port}")
    print(f"  Press Ctrl+C to stop.")
    print("=" * 70 + "\n")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n[Server] Shutting down...")
        httpd.shutdown()
        httpd.server_close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8501)
    parser.add_argument("--host", type=str, default="127.0.0.1")
    args = parser.parse_args()
    start_server(port=args.port, host=args.host)

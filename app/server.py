"""Local HTTP server and JSON API."""
import json
import logging
import mimetypes
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse
from .config import CATEGORIES, HOST, PAKISTAN_CITIES, PLACE_TYPES, PORT, WEB_DIR
from .services import CivicPulseService

LOGGER = logging.getLogger("civicpulse.server")

class CivicPulseHandler(BaseHTTPRequestHandler):
    service = CivicPulseService()
    def log_message(self, format: str, *args) -> None: LOGGER.info("%s - %s", self.address_string(), format % args)
    def _send_json(self, payload: dict, status: int = HTTPStatus.OK) -> None:
        encoded = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status); self.send_header("Content-Type", "application/json; charset=utf-8"); self.send_header("Content-Length", str(len(encoded))); self.send_header("Cache-Control", "no-store"); self.end_headers(); self.wfile.write(encoded)
    def _send_error(self, message: str, status: int = HTTPStatus.BAD_REQUEST) -> None: self._send_json({"error": message}, status)
    def _read_json(self) -> dict:
        length = int(self.headers.get("Content-Length", "0"))
        if length > 10000: raise ValueError("Request body is too large")
        data = json.loads(self.rfile.read(length).decode("utf-8"))
        if not isinstance(data, dict): raise ValueError("JSON body must be an object")
        return data
    def do_GET(self) -> None:
        parsed = urlparse(self.path); path = parsed.path; params = parse_qs(parsed.query); city = params.get("city", [""])[0]
        if path == "/api/options": self._send_json({"cities": PAKISTAN_CITIES, "place_types": PLACE_TYPES, "categories": CATEGORIES}); return
        if path == "/api/dashboard": self._send_json(self.service.dashboard_payload(city)); return
        if path == "/api/complaints":
            limit = min(200, max(1, int(params.get("limit", [50])[0]))); place_type = params.get("place_type", [""])[0]; priority = params.get("priority", [""])[0]
            self._send_json({"complaints": [self.service.public_complaint(item) for item in self.service.db.list_complaints(limit, city=city, place_type=place_type, priority=priority)]}); return
        if path.startswith("/api/complaints/"):
            item = self.service.complaint_detail(path.rsplit("/", 1)[-1]); self._send_json(item or {"error": "Complaint not found"}, HTTPStatus.OK if item else HTTPStatus.NOT_FOUND); return
        if path == "/api/incidents": self._send_json({"incidents": self.service.db.list_incidents(city=city) if not city else self.service.dashboard_payload(city)["incidents"]}); return
        if path == "/api/warnings": self._send_json({"warnings": self.service.db.list_warnings(city) if not city else self.service.dashboard_payload(city)["warnings"]}); return
        self._serve_static(path)
    def _serve_static(self, path: str) -> None:
        relative = "index.html" if path in {"", "/"} else path.lstrip("/"); candidate = (WEB_DIR / relative).resolve()
        if WEB_DIR.resolve() not in candidate.parents and candidate != WEB_DIR.resolve() or not candidate.is_file(): self._send_error("Not found", HTTPStatus.NOT_FOUND); return
        content = candidate.read_bytes(); content_type = mimetypes.guess_type(candidate.name)[0] or "application/octet-stream"
        self.send_response(HTTPStatus.OK); self.send_header("Content-Type", content_type + ("; charset=utf-8" if content_type.startswith("text/") or content_type == "application/javascript" else "")); self.send_header("Content-Length", str(len(content))); self.end_headers(); self.wfile.write(content)
    def do_POST(self) -> None:
        if urlparse(self.path).path != "/api/complaints": self._send_error("Not found", HTTPStatus.NOT_FOUND); return
        try:
            data = self._read_json(); result = self.service.submit_complaint(str(data.get("name", "")), str(data.get("email", "")), str(data.get("location", "")), str(data.get("description", "")), int(data.get("affected_people", 0)), city=str(data.get("city", "")), place_type=str(data.get("place_type", "Public Area")), place_name=str(data.get("place_name", "")))
            self._send_json(result, HTTPStatus.CREATED)
        except (ValueError, TypeError, json.JSONDecodeError) as exc: self._send_error(str(exc))
        except Exception: LOGGER.exception("Complaint submission failed"); self._send_error("The server could not process the complaint", HTTPStatus.INTERNAL_SERVER_ERROR)

def run_server(service: CivicPulseService | None = None, host: str = HOST, port: int = PORT) -> None:
    if service is not None: CivicPulseHandler.service = service
    server = ThreadingHTTPServer((host, port), CivicPulseHandler); print(f"CivicPulse is running at http://{host}:{port}"); print("Press Ctrl+C to stop the server.")
    try: server.serve_forever()
    except KeyboardInterrupt: print("\nCivicPulse server stopped.")
    finally: server.server_close()

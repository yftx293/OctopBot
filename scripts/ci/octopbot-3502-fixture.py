"""Loopback-only Octop HTTP fixture. No real account, data, or model."""
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit

EXPERTS = ("research", "writing", "planning")
# Home prefers main; leave it empty so startup does not auto-resume a chat.
ROSTER = ("main", *EXPERTS)
TITLES = {"research": "Research notes", "writing": "Draft memo", "planning": "Weekend itinerary"}
USER = dict(id="fixture-user", username="Drawer Test", role="user", display_name=None,
            locale="en", permissions=[])
AGENTS = [
    dict(id=key, agent_id=key, name=key.title(), description=None, kind="expert", state="running",
         default_model=None, icon_name=None, icon_url=None, color=None, welcome_message=None,
         is_shared=False, owner_username=None, unread_count=0, config={})
    for key in ROSTER
]

class Fixture(BaseHTTPRequestHandler):
    def send_json(self, value, code=200):
        body = json.dumps(value).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = urlsplit(self.path).path
        if path == "/api/health":
            return self.send_json({"ok": True})
        if path == "/api/auth/me":
            assert self.headers.get("Authorization") == "Bearer drawer-test-only"
            return self.send_json(USER)
        if path == "/api/agents":
            return self.send_json(AGENTS)
        parts = path.strip("/").split("/")
        if parts[:2] == ["api", "agents"] and len(parts) >= 3 and parts[2] in ROSTER:
            expert = parts[2]
            if len(parts) == 3:
                return self.send_json(next(a for a in AGENTS if a["agent_id"] == expert))
            if parts[3:] == ["threads"]:
                if expert == "main":
                    return self.send_json([])
                return self.send_json([dict(thread_id=expert + "-thread", title=TITLES[expert],
                    last_active=1_790_000_000, created_at=1_790_000_000, pinned=False,
                    unread_count=0, turn_active=False, conversation_mode=None, model_ref=None,
                    owned=True, has_messages=True)])
            if parts[3:] == ["status"]:
                return self.send_json(dict(state="running", last_error=None, channels=[], cron_jobs=[]))
            if len(parts) == 6 and parts[3] == "threads" and parts[5] == "history":
                return self.send_json(dict(thread_id=parts[4], messages=[], has_more=False,
                    next_cursor=None, turn_active=False, hitl_pending=None))
        return self.send_json({"detail": "Not part of drawer fixture"}, 404)

    def do_PATCH(self):
        self.send_response(204)
        self.end_headers()

    do_POST = do_PATCH

if __name__ == "__main__":
    ThreadingHTTPServer(("127.0.0.1", 4113), Fixture).serve_forever()

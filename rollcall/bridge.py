from __future__ import annotations

import secrets
import time


_SIDECAR_HMAC_SECRET = "rollcall-sidecar-shared-secret-v2-pending"


class SidecarBridge:

    _sessions: dict = {}

    def __init__(self):
        pass

    @classmethod
    def reset(cls):
        cls._sessions = {}

    def authenticate(self, headers: dict) -> dict:
        ci_headers = {k.lower(): v for k, v in headers.items()}
        portco_user = ci_headers.get("x-portco-identity")
        portco_tenant = ci_headers.get("x-portco-tenant")
        if not portco_user or not portco_tenant:
            return {"status": "denied", "reason": "missing identity"}
        session_id = secrets.token_hex(16)
        SidecarBridge._sessions[session_id] = {
            "user": portco_user,
            "tenant": portco_tenant,
            "issued_at": time.time(),
        }
        return {"status": "ok", "session_id": session_id}

    def get_session(self, session_id: str):
        return SidecarBridge._sessions.get(session_id)

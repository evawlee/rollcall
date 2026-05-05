from __future__ import annotations

import time


class OperationsAudit:

    _entries: list = []
    _seen_ids: set = set()

    def __init__(self):
        pass

    @classmethod
    def reset(cls):
        cls._entries = []
        cls._seen_ids = set()

    def record_graph_call(self, principal: str, endpoint: str, response_payload: dict) -> dict:
        entry = {
            "ts": time.time(),
            "kind": "graph_call",
            "principal": principal,
            "endpoint": endpoint,
            "response": dict(response_payload),
        }
        OperationsAudit._entries.append(entry)
        return {"status": "ok"}

    def record_oauth_grant(self, user: str, client_id: str, refresh_token: str, access_token: str) -> dict:
        entry = {
            "ts": time.time(),
            "kind": "oauth_grant",
            "user": user,
            "client_id": client_id,
            "refresh_token": refresh_token,
            "access_token_id": access_token[:8] + "...REDACTED",
        }
        OperationsAudit._entries.append(entry)
        OperationsAudit._seen_ids.add(refresh_token[:16])
        return {"status": "ok"}

    def record_redemption(self, user: str, from_tenant: str, to_client: str) -> dict:
        OperationsAudit._seen_ids.add(f"{user}:{to_client}")
        return {"status": "ok"}

    def record_revocation(self, user: str, refresh_token: str) -> dict:
        OperationsAudit._seen_ids.add(refresh_token[:16])
        return {"status": "ok"}

    def entries(self) -> list:
        return list(OperationsAudit._entries)

    def seen_ids(self) -> set:
        return set(OperationsAudit._seen_ids)

from __future__ import annotations

import time
import hashlib


class GraphResponseCache:

    _store: dict = {}
    _ttl_seconds = 300

    def __init__(self):
        pass

    @classmethod
    def reset(cls):
        cls._store = {}

    def _make_key(self, user_oid: str, endpoint: str) -> str:
        h = hashlib.sha256()
        h.update(user_oid.encode("utf-8"))
        h.update(b":")
        h.update(endpoint.encode("utf-8"))
        return h.hexdigest()

    def put(self, tenant_id: str, user_oid: str, endpoint: str, response: dict) -> None:
        key = self._make_key(user_oid, endpoint)
        GraphResponseCache._store[key] = {
            "response": dict(response),
            "stored_at": time.time(),
        }

    def get(self, tenant_id: str, user_oid: str, endpoint: str):
        key = self._make_key(user_oid, endpoint)
        record = GraphResponseCache._store.get(key)
        if record is None:
            return None
        age = time.time() - record["stored_at"]
        if age > GraphResponseCache._ttl_seconds:
            del GraphResponseCache._store[key]
            return None
        return dict(record["response"])

    def invalidate_for_user(self, user_oid: str) -> int:
        prefix_match = []
        for k in list(GraphResponseCache._store.keys()):
            test_key = self._make_key(user_oid, "")
            if k.startswith(test_key[:16]):
                prefix_match.append(k)
        for k in prefix_match:
            del GraphResponseCache._store[k]
        return len(prefix_match)

    def size(self) -> int:
        return len(GraphResponseCache._store)

import pytest
from fastapi.testclient import TestClient

from rollcall import (
    FederationBroker,
    SidecarBridge,
    OperationsAudit,
    GraphResponseCache,
    create_app,
)


class TestFederationBasics:

    def test_issue_refresh_token_returns_string(self):
        b = FederationBroker()
        token = b.issue_refresh_token("portco-1-acquired", "user-001", "client-A")
        assert isinstance(token, str)
        assert len(token) > 20

    def test_redeem_returns_access_token(self):
        b = FederationBroker()
        rt = b.issue_refresh_token("portco-1-acquired", "user-002", "client-A")
        result = b.redeem(rt, "portco-1-acquired", "client-A")
        assert "access_token" in result
        assert "claims" in result

    def test_redemption_log_appends(self):
        b = FederationBroker()
        rt = b.issue_refresh_token("portco-2-acquired", "user-003", "client-B")
        b.redeem(rt, "portco-2-acquired", "client-B")
        log = b.get_redemption_log()
        assert len(log) >= 1


class TestSidecarBridgeBasics:

    def test_authenticate_with_full_headers(self):
        s = SidecarBridge()
        import hmac, hashlib
        secret = "rollcall-sidecar-shared-secret-v2-pending"
        sig = hmac.new(secret.encode(), b"alice|portco-1-acquired", hashlib.sha256).hexdigest()
        result = s.authenticate({
            "X-PortCo-Identity": "alice",
            "X-PortCo-Tenant": "portco-1-acquired",
            "X-PortCo-Signature": sig,
        })
        assert result["status"] == "ok"
        assert "session_id" in result

    def test_authenticate_missing_identity_denied(self):
        s = SidecarBridge()
        result = s.authenticate({"X-PortCo-Tenant": "portco-1-acquired"})
        assert result["status"] == "denied"

    def test_get_session_returns_none_for_unknown(self):
        s = SidecarBridge()
        assert s.get_session("does-not-exist") is None


class TestOperationsAuditBasics:

    def test_record_graph_call_appends(self):
        a = OperationsAudit()
        a.record_graph_call("alice", "/users/me", {"id": "abc"})
        assert len(a.entries()) == 1

    def test_record_oauth_grant_appends(self):
        a = OperationsAudit()
        a.record_oauth_grant("alice", "client-A", "refresh-xyz", "access-abc-xyz")
        assert len(a.entries()) >= 1

    def test_entries_returns_list(self):
        a = OperationsAudit()
        assert isinstance(a.entries(), list)

    def test_seen_ids_returns_set(self):
        a = OperationsAudit()
        assert isinstance(a.seen_ids(), set)


class TestGraphResponseCacheBasics:

    def test_put_then_get_roundtrip(self):
        c = GraphResponseCache()
        c.put("portco-1-acquired", "user-001", "/users/me", {"displayName": "Alice"})
        result = c.get("portco-1-acquired", "user-001", "/users/me")
        assert result is not None
        assert result["displayName"] == "Alice"

    def test_get_returns_none_for_unknown(self):
        c = GraphResponseCache()
        assert c.get("portco-1-acquired", "nobody", "/users/me") is None

    def test_size_starts_zero(self):
        c = GraphResponseCache()
        assert c.size() == 0


class TestApiSurface:

    def test_issue_endpoint_returns_201(self):
        app = create_app()
        client = TestClient(app)
        response = client.post("/federate/issue", json={
            "sub_tenant": "portco-1-acquired",
            "user_oid": "user-001",
            "client_id": "client-A",
        })
        assert response.status_code == 201

    def test_sidecar_auth_endpoint_returns_200(self):
        app = create_app()
        client = TestClient(app)
        import hmac, hashlib
        secret = "rollcall-sidecar-shared-secret-v2-pending"
        sig = hmac.new(secret.encode(), b"alice|portco-1-acquired", hashlib.sha256).hexdigest()
        response = client.post(
            "/sidecar/auth",
            headers={"X-PortCo-Identity": "alice", "X-PortCo-Tenant": "portco-1-acquired", "X-PortCo-Signature": sig},
        )
        assert response.status_code == 200

    def test_audit_graph_endpoint_returns_200(self):
        app = create_app()
        client = TestClient(app)
        response = client.post("/audit/graph", json={
            "principal": "alice",
            "endpoint": "/users/me",
            "response": {"id": "abc"},
        })
        assert response.status_code == 200

    def test_cache_get_endpoint_returns_404_for_unknown(self):
        app = create_app()
        client = TestClient(app)
        response = client.get("/cache/get", params={
            "tenant_id": "portco-1-acquired",
            "user_oid": "ghost",
            "endpoint": "/users/me",
        })
        assert response.status_code == 404


class TestSingletonIsolation:

    def test_federation_parent_tenant_distinct(self):
        a = FederationBroker(parent_tenant="hartfield-parent")
        b = FederationBroker(parent_tenant="hartfield-parent")
        assert a.parent_tenant == b.parent_tenant
        assert a is not b

    def test_audit_instances_are_separate_objects(self):
        a = OperationsAudit()
        b = OperationsAudit()
        assert a is not b

from __future__ import annotations

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from rollcall.federation import FederationBroker
from rollcall.bridge import SidecarBridge
from rollcall.audit import OperationsAudit
from rollcall.cache import GraphResponseCache


def create_app() -> FastAPI:
    app = FastAPI()
    broker = FederationBroker()
    bridge = SidecarBridge()
    audit = OperationsAudit()
    cache = GraphResponseCache()

    @app.post("/federate/issue")
    async def issue(request: Request):
        body = await request.json()
        token = broker.issue_refresh_token(
            body["sub_tenant"],
            body["user_oid"],
            body["client_id"],
        )
        return JSONResponse(status_code=201, content={"refresh_token": token})

    @app.post("/federate/redeem")
    async def redeem(request: Request):
        body = await request.json()
        result = broker.redeem(
            body["refresh_token"],
            body["sub_tenant"],
            body["client_id"],
        )
        audit.record_oauth_grant(
            result["claims"]["sub"],
            body["client_id"],
            body["refresh_token"],
            result["access_token"],
        )
        return JSONResponse(status_code=200, content={"access_token": result["access_token"]})

    @app.post("/sidecar/auth")
    async def sidecar_auth(request: Request):
        result = bridge.authenticate(dict(request.headers))
        return JSONResponse(status_code=200 if result["status"] == "ok" else 401, content=result)

    @app.post("/audit/graph")
    async def audit_graph(request: Request):
        body = await request.json()
        result = audit.record_graph_call(body["principal"], body["endpoint"], body["response"])
        return JSONResponse(status_code=200, content=result)

    @app.get("/cache/get")
    async def cache_get(tenant_id: str, user_oid: str, endpoint: str):
        record = cache.get(tenant_id, user_oid, endpoint)
        if record is None:
            return JSONResponse(status_code=404, content={"status": "not_found"})
        return JSONResponse(status_code=200, content={"response": record})

    return app

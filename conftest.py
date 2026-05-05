import pytest

from rollcall import (
    FederationBroker,
    SidecarBridge,
    OperationsAudit,
    GraphResponseCache,
)


@pytest.fixture(autouse=True)
def _isolate_state():
    FederationBroker.reset()
    SidecarBridge.reset()
    OperationsAudit.reset()
    GraphResponseCache.reset()
    yield
    FederationBroker.reset()
    SidecarBridge.reset()
    OperationsAudit.reset()
    GraphResponseCache.reset()

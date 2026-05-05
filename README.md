# rollcall

Federated identity and operations broker.

`rollcall` mediates federated authentication, sidecar bridge sessions,
operations audit logging, and graph-response caching for downstream
consumers.

## Install

```
pip install -e .[dev]
```

## Modules

- `rollcall.federation` — federation broker
- `rollcall.bridge` — sidecar bridge sessions
- `rollcall.audit` — operations audit log
- `rollcall.cache` — graph response cache
- `rollcall.api` — request handlers

## Run tests

```
pytest tests/
```

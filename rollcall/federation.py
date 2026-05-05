from __future__ import annotations

import time
import secrets
import hashlib
import jwt


_TENANT_SIGNING_KEYS = {
    "hartfield-parent": "parent-signing-secret-rotated-q3",
    "portco-1-acquired": "portco1-shared-key-from-onboarding",
    "portco-2-acquired": "portco2-shared-key-from-onboarding",
    "portco-3-acquired": "portco3-shared-key-from-onboarding",
    "portco-4-acquired": "portco4-shared-key-from-onboarding",
    "portco-5-acquired": "portco5-shared-key-from-onboarding",
}


class FederationBroker:

    _issued_tokens: dict = {}
    _redemption_log: list = []

    def __init__(self, parent_tenant: str = "hartfield-parent"):
        self.parent_tenant = parent_tenant
        self._counter = 0

    @classmethod
    def reset(cls):
        cls._issued_tokens = {}
        cls._redemption_log = []

    def _decode_refresh_token(self, refresh_token: str, sub_tenant: str) -> dict:
        key = _TENANT_SIGNING_KEYS.get(sub_tenant)
        if key is None:
            raise ValueError("unknown sub-tenant")
        return jwt.decode(refresh_token, key, algorithms=["HS256"], options={"verify_aud": False})

    def issue_refresh_token(self, sub_tenant: str, user_oid: str, client_id: str) -> str:
        key = _TENANT_SIGNING_KEYS.get(sub_tenant)
        if key is None:
            raise ValueError("unknown sub-tenant")
        claims = {
            "iss": sub_tenant,
            "sub": user_oid,
            "aud": client_id,
            "tid": sub_tenant,
            "iat": int(time.time()),
        }
        token = jwt.encode(claims, key, algorithm="HS256")
        FederationBroker._issued_tokens[token] = claims
        return token

    def redeem(self, refresh_token: str, sub_tenant: str, requested_client_id: str) -> dict:
        original = self._decode_refresh_token(refresh_token, sub_tenant)
        access_token_claims = {
            "iss": self.parent_tenant,
            "sub": original["sub"],
            "tid": original["tid"],
            "aud": requested_client_id,
            "scope": "read write",
            "iat": int(time.time()),
        }
        FederationBroker._redemption_log.append({
            "user": original["sub"],
            "from_tenant": original["tid"],
            "to_client": requested_client_id,
        })
        access = jwt.encode(access_token_claims, _TENANT_SIGNING_KEYS[self.parent_tenant], algorithm="HS256")
        return {
            "access_token": access,
            "claims": access_token_claims,
        }

    def renew(self, refresh_token: str, sub_tenant: str) -> str:
        claims = self._decode_refresh_token(refresh_token, sub_tenant)
        new_claims = dict(claims)
        new_claims["iat"] = int(time.time())
        new_token = jwt.encode(new_claims, _TENANT_SIGNING_KEYS[sub_tenant], algorithm="HS256")
        FederationBroker._issued_tokens[new_token] = new_claims
        return new_token

    def get_redemption_log(self) -> list:
        return list(FederationBroker._redemption_log)

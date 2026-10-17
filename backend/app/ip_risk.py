"""Opt-in reputation adapter. No account or entitlement is presumed."""

import ipaddress
from dataclasses import dataclass
from functools import lru_cache
from typing import Protocol

import httpx

from app.config import settings


@dataclass(frozen=True)
class Signals:
    vpn: bool = False
    proxy: bool = False
    datacenter: bool = False
    suspicious: bool = False

    @property
    def flagged(self) -> bool:
        return self.vpn or self.proxy or self.datacenter or self.suspicious


class RiskUnavailable(Exception):
    pass


class IPRiskProvider(Protocol):
    async def assess(self, ip: str) -> Signals: ...


class UnconfiguredRisk:
    async def assess(self, ip: str) -> Signals:
        return Signals()


class IPInfoPrivacy:
    async def assess(self, ip: str) -> Signals:
        try:
            address = ipaddress.ip_address(ip)
        except ValueError:
            return Signals()
        if not address.is_global:
            return Signals()
        try:
            async with httpx.AsyncClient(timeout=3, follow_redirects=False) as client:
                response = await client.get(
                    f"https://ipinfo.io/{address}/privacy",
                    headers={
                        "Authorization": "Bearer " + settings().ipinfo_token.get_secret_value()
                    },
                )
            response.raise_for_status()
            data = response.json()
            if not isinstance(data, dict) or any(
                type(data.get(key)) is not bool
                for key in ["vpn", "proxy", "hosting", "tor", "relay"]
            ):
                raise ValueError
            return Signals(
                data["vpn"], data["proxy"] or data["relay"], data["hosting"], data["tor"]
            )
        except (httpx.HTTPError, ValueError, TypeError):
            raise RiskUnavailable("risk_provider_unavailable") from None


@lru_cache
def get_risk_provider() -> IPRiskProvider:
    config = settings()
    if not config.ip_risk_enabled:
        return UnconfiguredRisk()
    return IPInfoPrivacy()

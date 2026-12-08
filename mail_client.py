"""Singleton-клиент для mail.gw. Retry, типизированные ошибки, одна сессия на процесс."""
import asyncio
import logging
import random
import string
from typing import Any, Optional

import aiohttp

from config import config

logger = logging.getLogger(__name__)


class MailError(Exception):
    pass


class MailAuthError(MailError):
    pass


class MailClient:
    def __init__(self) -> None:
        self._session: Optional[aiohttp.ClientSession] = None
        self._domains_cache: list[dict[str, Any]] = []
        self._domains_ts: float = 0.0
        self._domains_ttl: float = 300.0

    async def start(self) -> None:
        if not self._session or self._session.closed:
            timeout = aiohttp.ClientTimeout(total=config.request_timeout)
            self._session = aiohttp.ClientSession(
                timeout=timeout,
                headers={"Content-Type": "application/json", "Accept": "application/json"},
            )

    async def close(self) -> None:
        if self._session and not self._session.closed:
            await self._session.close()

    async def _request(
        self, method: str, endpoint: str, *, json: Optional[dict] = None,
        headers: Optional[dict] = None, retries: int = 2
    ) -> Any:
        await self.start()
        url = f"{config.mail_base_url}{endpoint}"
        last_exc: Optional[Exception] = None

        for attempt in range(retries + 1):
            try:
                async with self._session.request(method, url, json=json, headers=headers) as resp:
                    if resp.status in (200, 201):
                        return await resp.json()
                    if resp.status == 401:
                        raise MailAuthError(f"401 on {endpoint}")
                    if resp.status == 204:
                        return {}
                    if resp.status == 429:
                        wait = float(resp.headers.get("Retry-After", "2"))
                        logger.warning(f"429 on {endpoint}, retry in {wait}s")
                        await asyncio.sleep(wait)
                        continue
                    if 500 <= resp.status < 600:
                        body = await resp.text()
                        raise MailError(f"{resp.status} on {endpoint}: {body[:200]}")
                    body = await resp.text()
                    raise MailError(f"{resp.status} on {endpoint}: {body[:200]}")
            except (aiohttp.ClientError, asyncio.TimeoutError) as e:
                last_exc = e
                logger.warning(f"Network error on {endpoint} (attempt {attempt+1}): {e}")
                await asyncio.sleep(0.5 * (attempt + 1))
        raise MailError(f"Failed after retries: {last_exc}")

    async def get_domains(self) -> list[dict[str, Any]]:
        now = asyncio.get_event_loop().time()
        if self._domains_cache and now - self._domains_ts < self._domains_ttl:
            return self._domains_cache
        data = await self._request("GET", "/domains")
        domains = data.get("hydra:member", data) if isinstance(data, dict) else data
        if not domains:
            raise MailError("No domains in response")
        self._domains_cache = domains
        self._domains_ts = now
        return domains

    @staticmethod
    def _gen_username(n: int = 10) -> str:
        return "".join(random.choices(string.ascii_lowercase + string.digits, k=n))

    async def create_account(self, email: str, password: str) -> dict[str, Any]:
        return await self._request("POST", "/accounts", json={"address": email, "password": password})

    async def get_token(self, email: str, password: str) -> str:
        data = await self._request("POST", "/token", json={"address": email, "password": password})
        token = data.get("token") if isinstance(data, dict) else None
        if not token:
            raise MailAuthError("No token in response")
        return token

    async def provision(self) -> tuple[str, str, str, str]:
        """Создаёт аккаунт с ретраями на коллизию. Возвращает (email, password, token, account_id)."""
        password = "".join(random.choices(string.ascii_letters + string.digits + "!@#$%^&*", k=14))
        domains = await self.get_domains()
        last_exc: Optional[Exception] = None
        for _ in range(5):
            domain = random.choice(domains)
            domain_name = domain.get("domain") or domain.get("name") if isinstance(domain, dict) else domain
            email = f"{self._gen_username()}@{domain_name}"
            try:
                account = await self.create_account(email, password)
                token = await self.get_token(email, password)
                return email, password, token, account.get("id", "")
            except MailError as e:
                last_exc = e
                logger.warning(f"provision attempt failed for {email}: {e}")
                continue
        raise MailError(f"Could not provision account: {last_exc}")

    async def get_messages(self, token: str, page: int = 1) -> list[dict[str, Any]]:
        data = await self._request(
            "GET", f"/messages?page={page}", headers={"Authorization": f"Bearer {token}"}
        )
        if isinstance(data, list):
            return data
        if isinstance(data, dict):
            return data.get("hydra:member", [])
        return []

    async def get_message(self, message_id: str, token: str) -> dict[str, Any]:
        return await self._request(
            "GET", f"/messages/{message_id}", headers={"Authorization": f"Bearer {token}"}
        )

    async def delete_account(self, account_id: str, token: str) -> bool:
        if not account_id:
            return False
        try:
            await self._request(
                "DELETE", f"/accounts/{account_id}",
                headers={"Authorization": f"Bearer {token}"},
            )
            return True
        except MailError as e:
            logger.warning(f"delete_account failed: {e}")
            return False


mail_client = MailClient()
import logging
from typing import Any

import httpx
from supabase import create_client, Client

from api.config import settings

logger = logging.getLogger(__name__)

_supabase: Client | None = None


def get_supabase() -> Client:
    global _supabase
    if _supabase is None:
        _supabase = create_client(
            settings.supabase_url,
            settings.supabase_service_key,
        )
    return _supabase


class SupabaseServiceClient:
    """Direct REST client using the service_role key.
    Bypasses supabase-py v2.x bugs with service key auth.
    """

    def __init__(self):
        self.url = settings.supabase_url.rstrip("/")
        self.key = settings.supabase_service_key
        self.headers = {
            "apikey": self.key,
            "Authorization": f"Bearer {self.key}",
            "Content-Type": "application/json",
        }

    def table(self, name: str) -> "_TableQuery":
        return _TableQuery(self, name)


class _TableQuery:
    def __init__(self, client: SupabaseServiceClient, table: str):
        self._client = client
        self._table = table
        self._method = ""
        self._data = None
        self._filters: list[tuple[str, str, Any]] = []
        self._select_str = "*"
        self._order_col = None
        self._order_dir = "asc"
        self._range_start = None
        self._range_end = None
        self._prefer_count = None

    def select(self, columns: str = "*") -> "_TableQuery":
        self._method = "select"
        self._select_str = columns
        return self

    def insert(self, data: dict) -> "_TableQuery":
        self._method = "insert"
        self._data = data
        return self

    def update(self, data: dict) -> "_TableQuery":
        self._method = "update"
        self._data = data
        return self

    def eq(self, column: str, value: Any) -> "_TableQuery":
        self._filters.append(("eq", column, value))
        return self

    def gte(self, column: str, value: Any) -> "_TableQuery":
        self._filters.append(("gte", column, value))
        return self

    def lte(self, column: str, value: Any) -> "_TableQuery":
        self._filters.append(("lte", column, value))
        return self

    def order(self, column: str, desc: bool = False) -> "_TableQuery":
        self._order_col = column
        self._order_dir = "desc" if desc else "asc"
        return self

    def range(self, start: int, end: int) -> "_TableQuery":
        self._range_start = start
        self._range_end = end
        return self

    def execute(self) -> "_SupabaseResponse":
        url = f"{self._client.url}/rest/v1/{self._table}"
        headers = dict(self._client.headers)

        if self._method == "select":
            params = {"select": self._select_str}
            for op, col, val in self._filters:
                params[col] = f"{op}.{val}"
            if self._order_col:
                params["order"] = f"{self._order_col}.{self._order_dir}"
            if self._range_start is not None:
                headers["Range"] = f"{self._range_start}-{self._range_end}"
                headers["Prefer"] = "count=exact"

            resp = httpx.get(url, params=params, headers=headers)

        elif self._method == "insert":
            headers["Prefer"] = "return=representation"
            resp = httpx.post(url, json=self._data, headers=headers)

        elif self._method == "update":
            headers["Prefer"] = "return=representation"
            if self._filters:
                url += "?" + "&".join(f"{col}={op}.{val}" for op, col, val in self._filters)
            resp = httpx.patch(url, json=self._data, headers=headers)

        else:
            resp = httpx.get(url, headers=headers)

        if resp.status_code >= 400:
            logger.warning(f"Supabase REST {resp.status_code} {self._table}/{self._method}: {resp.text[:200]}")
            return _SupabaseResponse([])

        try:
            data = resp.json() if resp.text else []
            count = None
            content_range = resp.headers.get("content-range")
            if content_range and "/" in content_range:
                try:
                    count = int(content_range.split("/")[-1])
                except (ValueError, IndexError):
                    pass
            return _SupabaseResponse(data if isinstance(data, list) else [data], count=count)
        except Exception:
            return _SupabaseResponse([])


class _SupabaseResponse:
    def __init__(self, data: list, count: int | None = None):
        self.data = data
        self._count = count

    @property
    def count(self) -> int | None:
        return self._count


def get_rest() -> SupabaseServiceClient:
    return SupabaseServiceClient()

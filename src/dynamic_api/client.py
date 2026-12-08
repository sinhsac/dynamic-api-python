from __future__ import annotations

import json
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple, Union

from .exceptions import DynamicApiError

TransportResponse = Tuple[int, Dict[str, str], str]
TransportFn = Callable[[str, str, Dict[str, str], Optional[bytes], float], TransportResponse]


class CollectionClient:
    """Fluent collection helper for Dynamic CRUD operations on a specific schema."""

    def __init__(self, client: "DynamicApiClient", schema: str) -> None:
        self._client = client
        self.schema = schema

    def list(
        self,
        *,
        q: Optional[str] = None,
        from_date: Optional[str] = None,
        to_date: Optional[str] = None,
        range_expr: Optional[str] = None,
        fields: Optional[Union[Sequence[str], str]] = None,
        filter_dict: Optional[Dict[str, Any]] = None,
        limit: Optional[int] = None,
        skip: Optional[int] = None,
        order: Optional[str] = None,
        project_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        return self._client.list_data(
            self.schema,
            q=q,
            from_date=from_date,
            to_date=to_date,
            range_expr=range_expr,
            fields=fields,
            filter_dict=filter_dict,
            limit=limit,
            skip=skip,
            order=order,
            project_id=project_id,
        )

    def get(self, doc_id: str, *, project_id: Optional[str] = None) -> Dict[str, Any]:
        return self._client.get_data(self.schema, doc_id, project_id=project_id)

    def create(self, data: Dict[str, Any], *, project_id: Optional[str] = None) -> Dict[str, Any]:
        return self._client.create_data(self.schema, data, project_id=project_id)

    def replace(self, doc_id: str, data: Dict[str, Any], *, project_id: Optional[str] = None) -> Dict[str, Any]:
        return self._client.replace_data(self.schema, doc_id, data, project_id=project_id)

    def update(self, doc_id: str, patch: Dict[str, Any], *, project_id: Optional[str] = None) -> Dict[str, Any]:
        return self._client.update_data(self.schema, doc_id, patch, project_id=project_id)

    def delete(self, doc_id: str, *, project_id: Optional[str] = None) -> Dict[str, Any]:
        return self._client.delete_data(self.schema, doc_id, project_id=project_id)

    def bulk_import(self, items: List[Dict[str, Any]], *, project_id: Optional[str] = None) -> Dict[str, Any]:
        return self._client.bulk_import(self.schema, items, project_id=project_id)

    def bulk_delete(self, ids: List[str], *, project_id: Optional[str] = None) -> Dict[str, Any]:
        return self._client.bulk_delete(self.schema, ids, project_id=project_id)


class DynamicApiClient:
    """Official Zero-Dependency Python 3.9+ SDK for Dynamic API Platform."""

    def __init__(
        self,
        base_url: str,
        *,
        api_key: Optional[str] = None,
        token: Optional[str] = None,
        project_id: str = "default",
        timeout: float = 15.0,
        retries: int = 2,
        retry_delay: float = 0.4,
        headers: Optional[Dict[str, str]] = None,
        transport: Optional[TransportFn] = None,
    ) -> None:
        cleaned = (base_url or "").strip().rstrip("/")
        if not cleaned:
            raise DynamicApiError("DynamicApiClient requires a non-empty base_url")

        self.base_url = cleaned
        self._api_key = api_key or None
        self._token = token or None
        self._project_id = project_id or "default"
        self._timeout = max(1.0, float(timeout))
        self._retries = max(0, int(retries))
        self._retry_delay = max(0.05, float(retry_delay))
        self._custom_headers = dict(headers or {})
        self._transport = transport

    def set_token(self, token: Optional[str]) -> "DynamicApiClient":
        self._token = token or None
        return self

    @property
    def token(self) -> Optional[str]:
        return self._token

    def set_api_key(self, api_key: Optional[str]) -> "DynamicApiClient":
        self._api_key = api_key or None
        return self

    def set_project(self, project_id: str) -> "DynamicApiClient":
        self._project_id = project_id or "default"
        return self

    @property
    def project_id(self) -> str:
        return self._project_id

    def collection(self, schema: str) -> CollectionClient:
        return CollectionClient(self, schema)

    # ==================== Health & Auth ====================

    def health(self) -> Dict[str, Any]:
        return self.request("GET", "/health", auth="none")

    def get_challenge(self) -> Dict[str, Any]:
        return self.request("GET", "/auth/challenge", auth="none")

    def login(self, username: str, password: str) -> Dict[str, Any]:
        res = self.request(
            "POST",
            "/login",
            body={"username": username, "password": password},
            auth="none",
            retries=0,
        )
        if isinstance(res.get("token"), str) and res["token"]:
            self.set_token(res["token"])
        return res

    def logout(self) -> Dict[str, Any]:
        try:
            return self.request("POST", "/logout", auth="jwt", retries=0)
        finally:
            self._token = None

    def me(self) -> Dict[str, Any]:
        return self.request("GET", "/me", auth="jwt")

    def change_password(self, current_password: str, new_password: str) -> Dict[str, Any]:
        res = self.request(
            "POST",
            "/me/password",
            body={"current_password": current_password, "new_password": new_password},
            auth="jwt",
            retries=0,
        )
        if isinstance(res.get("token"), str) and res["token"]:
            self.set_token(res["token"])
        return res

    # ==================== Public Analytics & Collector ====================

    def track(
        self,
        schema: str,
        data: Dict[str, Any],
        *,
        api_key: Optional[str] = None,
    ) -> Dict[str, Any]:
        return self.request(
            "POST",
            "/public/collect",
            body={"schema": schema, "data": data},
            auth="apikey",
            api_key=api_key,
        )

    def batch(
        self,
        events: List[Dict[str, Any]],
        *,
        api_key: Optional[str] = None,
    ) -> Dict[str, Any]:
        if not events:
            return {"ok": True, "inserted": 0}

        total_inserted = 0
        for i in range(0, len(events), 50):
            chunk = events[i : i + 50]
            res = self.request(
                "POST",
                "/public/batch",
                body={"events": chunk},
                auth="apikey",
                api_key=api_key,
            )
            total_inserted += int(res.get("inserted", len(chunk)))
        return {"ok": True, "inserted": total_inserted}

    def pixel_url(
        self,
        schema: str = "pageviews",
        *,
        url: Optional[str] = None,
        title: Optional[str] = None,
        api_key: Optional[str] = None,
    ) -> str:
        key = api_key or self._api_key
        if not key:
            raise DynamicApiError("Missing API Key for pixel_url()", status_code=401)
        params: Dict[str, str] = {"api_key": key, "schema": schema}
        if url:
            params["url"] = url
        if title:
            params["t"] = title
        return f"{self.base_url}/public/pixel.gif?{urllib.parse.urlencode(params)}"

    # ==================== Public Headless CMS & Hosted Forms ====================

    def cms_list(
        self,
        schema: str,
        *,
        q: Optional[str] = None,
        from_date: Optional[str] = None,
        to_date: Optional[str] = None,
        range_expr: Optional[str] = None,
        fields: Optional[Union[Sequence[str], str]] = None,
        filter_dict: Optional[Dict[str, Any]] = None,
        limit: Optional[int] = None,
        skip: Optional[int] = None,
        order: Optional[str] = None,
        api_key: Optional[str] = None,
    ) -> Dict[str, Any]:
        query = self._build_list_query(q, from_date, to_date, range_expr, fields, filter_dict, limit, skip, order)
        return self.request(
            "GET",
            f"/public/data/{urllib.parse.quote(schema, safe='')}",
            query=query,
            auth="apikey",
            api_key=api_key,
        )

    def cms_get(
        self,
        schema: str,
        doc_id: str,
        *,
        fields: Optional[Union[Sequence[str], str]] = None,
        api_key: Optional[str] = None,
    ) -> Dict[str, Any]:
        query: Dict[str, str] = {}
        if fields:
            query["fields"] = fields if isinstance(fields, str) else ",".join(fields)
        return self.request(
            "GET",
            f"/public/data/{urllib.parse.quote(schema, safe='')}/{urllib.parse.quote(doc_id, safe='')}",
            query=query,
            auth="apikey",
            api_key=api_key,
        )

    def get_form_config(self, slug: str) -> Dict[str, Any]:
        return self.request("GET", f"/public/forms/{urllib.parse.quote(slug, safe='')}", auth="none")

    def submit_form(self, slug: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        return self.request(
            "POST",
            f"/public/forms/{urllib.parse.quote(slug, safe='')}",
            body=payload,
            auth="none",
            retries=0,
        )

    # ==================== Private Dynamic CRUD Data ====================

    def list_data(
        self,
        schema: str,
        *,
        q: Optional[str] = None,
        from_date: Optional[str] = None,
        to_date: Optional[str] = None,
        range_expr: Optional[str] = None,
        fields: Optional[Union[Sequence[str], str]] = None,
        filter_dict: Optional[Dict[str, Any]] = None,
        limit: Optional[int] = None,
        skip: Optional[int] = None,
        order: Optional[str] = None,
        project_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        query = self._build_list_query(q, from_date, to_date, range_expr, fields, filter_dict, limit, skip, order)
        return self.request(
            "GET",
            f"/data/{urllib.parse.quote(schema, safe='')}",
            query=query,
            auth="jwt",
            project_id=project_id,
        )

    def get_data(self, schema: str, doc_id: str, *, project_id: Optional[str] = None) -> Dict[str, Any]:
        return self.request(
            "GET",
            f"/data/{urllib.parse.quote(schema, safe='')}/{urllib.parse.quote(doc_id, safe='')}",
            auth="jwt",
            project_id=project_id,
        )

    def create_data(self, schema: str, data: Dict[str, Any], *, project_id: Optional[str] = None) -> Dict[str, Any]:
        return self.request(
            "POST",
            f"/data/{urllib.parse.quote(schema, safe='')}",
            body=data,
            auth="jwt",
            project_id=project_id,
        )

    def replace_data(
        self, schema: str, doc_id: str, data: Dict[str, Any], *, project_id: Optional[str] = None
    ) -> Dict[str, Any]:
        return self.request(
            "PUT",
            f"/data/{urllib.parse.quote(schema, safe='')}/{urllib.parse.quote(doc_id, safe='')}",
            body=data,
            auth="jwt",
            project_id=project_id,
        )

    def update_data(
        self, schema: str, doc_id: str, patch: Dict[str, Any], *, project_id: Optional[str] = None
    ) -> Dict[str, Any]:
        return self.request(
            "PATCH",
            f"/data/{urllib.parse.quote(schema, safe='')}/{urllib.parse.quote(doc_id, safe='')}",
            body=patch,
            auth="jwt",
            project_id=project_id,
        )

    def delete_data(self, schema: str, doc_id: str, *, project_id: Optional[str] = None) -> Dict[str, Any]:
        return self.request(
            "DELETE",
            f"/data/{urllib.parse.quote(schema, safe='')}/{urllib.parse.quote(doc_id, safe='')}",
            auth="jwt",
            project_id=project_id,
        )

    def bulk_import(
        self, schema: str, items: List[Dict[str, Any]], *, project_id: Optional[str] = None
    ) -> Dict[str, Any]:
        return self.request(
            "POST",
            f"/data/{urllib.parse.quote(schema, safe='')}/bulk-import",
            body={"items": items},
            auth="jwt",
            project_id=project_id,
            retries=0,
        )

    def bulk_delete(self, schema: str, ids: List[str], *, project_id: Optional[str] = None) -> Dict[str, Any]:
        return self.request(
            "POST",
            f"/data/{urllib.parse.quote(schema, safe='')}/bulk-delete",
            body={"ids": ids},
            auth="jwt",
            project_id=project_id,
            retries=0,
        )

    # ==================== Projects, Schemas, Keys, Webhooks, Analytics & Plans ====================

    def list_projects(self) -> Dict[str, Any]:
        return self.request("GET", "/projects", auth="jwt")

    def create_project(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        return self.request("POST", "/projects", body=payload, auth="jwt", retries=0)

    def delete_project(self, slug: str) -> Dict[str, Any]:
        return self.request("DELETE", f"/projects/{urllib.parse.quote(slug, safe='')}", auth="jwt")

    def list_schemas(self, *, project_id: Optional[str] = None) -> Dict[str, Any]:
        return self.request("GET", "/schemas", auth="jwt", project_id=project_id)

    def create_schema(self, payload: Dict[str, Any], *, project_id: Optional[str] = None) -> Dict[str, Any]:
        return self.request("POST", "/schemas", body=payload, auth="jwt", project_id=project_id, retries=0)

    def list_api_keys(self, *, project_id: Optional[str] = None) -> Dict[str, Any]:
        return self.request("GET", "/api-keys", auth="jwt", project_id=project_id)

    def create_api_key(self, payload: Dict[str, Any], *, project_id: Optional[str] = None) -> Dict[str, Any]:
        return self.request("POST", "/api-keys", body=payload, auth="jwt", project_id=project_id, retries=0)

    def list_webhooks(self, *, project_id: Optional[str] = None) -> Dict[str, Any]:
        return self.request("GET", "/webhooks", auth="jwt", project_id=project_id)

    def create_webhook(self, payload: Dict[str, Any], *, project_id: Optional[str] = None) -> Dict[str, Any]:
        return self.request("POST", "/webhooks", body=payload, auth="jwt", project_id=project_id, retries=0)

    def analytics_overview(self, days: int = 7, *, project_id: Optional[str] = None) -> Dict[str, Any]:
        return self.request("GET", "/analytics/overview", query={"days": str(days)}, auth="jwt", project_id=project_id)

    def list_plans(self) -> Dict[str, Any]:
        return self.request("GET", "/plans", auth="none")

    def request_plan_upgrade(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        return self.request("POST", "/plan-requests", body=payload, auth="jwt", retries=0)

    # ==================== Core HTTP Engine ====================

    def request(
        self,
        method: str,
        path: str,
        *,
        query: Optional[Dict[str, str]] = None,
        body: Optional[Dict[str, Any]] = None,
        auth: str = "jwt",
        api_key: Optional[str] = None,
        project_id: Optional[str] = None,
        retries: Optional[int] = None,
    ) -> Dict[str, Any]:
        verb = method.upper()
        headers: Dict[str, str] = {
            "Accept": "application/json",
            "User-Agent": "dynamic-api-python/1.0.0",
            **self._custom_headers,
        }

        payload_bytes: Optional[bytes] = None
        if body is not None:
            headers["Content-Type"] = "application/json"
            payload_bytes = json.dumps(body, ensure_ascii=False).encode("utf-8")

        if auth == "jwt":
            if not self._token:
                raise DynamicApiError("Missing JWT token. Call login() or set_token() first.", status_code=401)
            headers["Authorization"] = f"Bearer {self._token}"
            proj = project_id or self._project_id
            if proj:
                headers["X-Project-Id"] = proj
        elif auth == "apikey":
            key = api_key or self._api_key
            if not key:
                raise DynamicApiError("Missing API Key. Pass api_key or call set_api_key().", status_code=401)
            headers["X-API-Key"] = key

        qs = f"?{urllib.parse.urlencode(query)}" if query else ""
        norm_path = path if path.startswith("/") else f"/{path}"
        url = f"{self.base_url}{norm_path}{qs}"
        max_retries = self._retries if retries is None and verb in ("GET", "POST") else (retries or 0)

        for attempt in range(max_retries + 1):
            status, res_headers, raw_body = self._execute_transport(verb, url, headers, payload_bytes)
            if status == 204:
                return {"ok": True}

            parsed: Dict[str, Any] = {}
            if raw_body:
                try:
                    loaded = json.loads(raw_body)
                    parsed = loaded if isinstance(loaded, dict) else {"data": loaded}
                except json.JSONDecodeError:
                    parsed = {"raw": raw_body}

            if 200 <= status < 300:
                return parsed

            lower_headers = {k.lower(): v for k, v in res_headers.items()}
            retry_after: Optional[int] = None
            if "retry-after" in lower_headers:
                try:
                    retry_after = int(lower_headers["retry-after"])
                except ValueError:
                    retry_after = None
            elif isinstance(parsed.get("retry_after"), int):
                retry_after = parsed["retry_after"]

            if status in (429, 502, 503, 504) and attempt < max_retries:
                wait_sec = float(retry_after) if (retry_after and 0 < retry_after <= 10) else (self._retry_delay * (2**attempt))
                time.sleep(wait_sec)
                continue

            err_msg = parsed.get("error") if isinstance(parsed.get("error"), str) else f"HTTP {status}"
            raise DynamicApiError(err_msg, status_code=status, details=parsed, retry_after=retry_after)

        raise DynamicApiError("Request failed after retries", status_code=0)

    def _build_list_query(
        self,
        q: Optional[str],
        from_date: Optional[str],
        to_date: Optional[str],
        range_expr: Optional[str],
        fields: Optional[Union[Sequence[str], str]],
        filter_dict: Optional[Dict[str, Any]],
        limit: Optional[int],
        skip: Optional[int],
        order: Optional[str],
    ) -> Dict[str, str]:
        query: Dict[str, str] = {}
        if q:
            query["q"] = q
        if from_date:
            query["from"] = from_date
        if to_date:
            query["to"] = to_date
        if range_expr:
            query["range"] = range_expr
        if fields:
            query["fields"] = fields if isinstance(fields, str) else ",".join(fields)
        if filter_dict:
            query["filter"] = json.dumps(filter_dict, ensure_ascii=False)
        if limit is not None:
            query["limit"] = str(int(limit))
        if skip is not None:
            query["skip"] = str(int(skip))
        if order:
            query["order"] = order
        return query

    def _execute_transport(
        self,
        method: str,
        url: str,
        headers: Dict[str, str],
        body: Optional[bytes],
    ) -> TransportResponse:
        if self._transport is not None:
            return self._transport(method, url, headers, body, self._timeout)

        req = urllib.request.Request(url=url, data=body, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=self._timeout) as resp:
                status = int(resp.getcode() or 200)
                res_headers = dict(resp.headers.items())
                raw = resp.read().decode("utf-8", errors="replace")
                return status, res_headers, raw
        except urllib.error.HTTPError as e:
            raw = e.read().decode("utf-8", errors="replace") if e.fp else ""
            res_headers = dict(e.headers.items()) if e.headers else {}
            return int(e.code), res_headers, raw
        except urllib.error.URLError as e:
            raise DynamicApiError(f"Network error: {e.reason}", status_code=0) from e

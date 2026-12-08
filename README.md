# Dynamic API Python SDK (`dynamic-api-sdk`)

> 🌐 **Languages:** **English** | [Tiếng Việt (Vietnamese)](./README.vi.md)

[![CI](https://github.com/sinhsac/dynamic-api-python/actions/workflows/ci.yml/badge.svg)](https://github.com/sinhsac/dynamic-api-python/actions/workflows/ci.yml)
[![Release](https://github.com/sinhsac/dynamic-api-python/actions/workflows/release.yml/badge.svg)](https://github.com/sinhsac/dynamic-api-python/releases)
[![Python 3.9+](https://img.shields.io/badge/Python-3.9%2B-3776AB.svg)](https://www.python.org/)
[![Zero Dependencies](https://img.shields.io/badge/dependencies-0-emerald.svg)](./pyproject.toml)
[![License: MIT](https://img.shields.io/badge/License-MIT-indigo.svg)](./LICENSE)

Official **zero-dependency Python 3.9+ SDK** for [**Dynamic API Platform**](https://github.com/sinhsac/php-mongo-jwt-api) (live cloud: **[hotrogiaiphapso.info](https://hotrogiaiphapso.info)**).

Ideal for **FastAPI, Django, Flask, ETL pipelines, AI/data automation scripts, and server-side backends** — uses only Python's standard library (`urllib.request`, `json`) with full type hints (`py.typed`).

---

## 📦 Installation

```bash
# Install directly from GitHub
pip install git+https://github.com/sinhsac/dynamic-api-python.git

# Or install a pre-built wheel from GitHub Releases
pip install https://github.com/sinhsac/dynamic-api-python/releases/download/v1.0.0/dynamic_api_sdk-1.0.0-py3-none-any.whl
```

---

## 🚀 Quick Start

### 1. Public Analytics & Headless CMS (API Key)

```python
from dynamic_api import DynamicApiClient

api = DynamicApiClient(
    base_url="https://hotrogiaiphapso.info",
    api_key="ak_your_api_key_here",
)

# Track a single event or lead
api.track("leads", {"email": "alex@company.com", "source": "python_worker"})

# Batch ingest (automatically chunks >50 events)
api.batch([
    {"schema": "metrics", "data": {"job": "etl_sync", "rows": 1250}},
    {"schema": "metrics", "data": {"job": "ai_score", "latency_ms": 84}},
])

# Read public Headless CMS data (requires 'read' scope on API Key)
posts = api.cms_list("posts", q="api", fields=["title", "slug"], limit=10, order="desc")
print(posts["data"])
```

### 2. Authenticated Private CRUD & Multi-Project Workspaces (JWT)

```python
from dynamic_api import DynamicApiClient, DynamicApiError

api = DynamicApiClient(
    base_url="https://hotrogiaiphapso.info",
    project_id="shop",  # Sends X-Project-Id workspace header
)

# Login once — JWT token is stored automatically
api.login("your_username", "YourStrongPassword123")

orders = api.collection("orders")

created = orders.create({"customer": "Alex", "amount": 490000, "status": "paid"})
listed = orders.list(q="alex", range_expr="amount:100000..1000000", fields=["customer", "amount"])
orders.update(created["data"]["id"], {"status": "shipped"})
orders.delete(created["data"]["id"])
```

### 3. Error Handling

```python
try:
    api.me()
except DynamicApiError as err:
    if err.is_unauthorized:
        print("Session expired")
    elif err.is_rate_limited:
        print(f"Retry after {err.retry_after}s")
    elif err.is_validation_error:
        print("Schema validation failed:", err.details)
```

---

## 🔗 Official SDK Family

- **TypeScript / JavaScript:** [sinhsac/dynamic-api-sdk](https://github.com/sinhsac/dynamic-api-sdk)
- **PHP:** [sinhsac/dynamic-api-php](https://github.com/sinhsac/dynamic-api-php)
- **Python:** [sinhsac/dynamic-api-python](https://github.com/sinhsac/dynamic-api-python) *(this repo)*
- **Java:** [sinhsac/dynamic-api-java](https://github.com/sinhsac/dynamic-api-java)
- **Backend Platform:** [sinhsac/php-mongo-jwt-api](https://github.com/sinhsac/php-mongo-jwt-api) · [Live Docs](https://hotrogiaiphapso.info/docs)

## 📄 License

[MIT License](./LICENSE)

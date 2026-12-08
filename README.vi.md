# Dynamic API Python SDK (`dynamic-api-sdk`)

> 🌐 **Ngôn ngữ:** [English](./README.md) | **Tiếng Việt (Vietnamese)**

[![CI](https://github.com/sinhsac/dynamic-api-python/actions/workflows/ci.yml/badge.svg)](https://github.com/sinhsac/dynamic-api-python/actions/workflows/ci.yml)
[![Release](https://github.com/sinhsac/dynamic-api-python/actions/workflows/release.yml/badge.svg)](https://github.com/sinhsac/dynamic-api-python/releases)
[![Python 3.9+](https://img.shields.io/badge/Python-3.9%2B-3776AB.svg)](https://www.python.org/)
[![Zero Dependencies](https://img.shields.io/badge/dependencies-0-emerald.svg)](./pyproject.toml)
[![License: MIT](https://img.shields.io/badge/License-MIT-indigo.svg)](./LICENSE)

Thư viện **Python 3.9+ chính thức (0 dependency ngoài)** cho [**Dynamic API Platform**](https://github.com/sinhsac/php-mongo-jwt-api) (Cloud demo: **[hotrogiaiphapso.info](https://hotrogiaiphapso.info)**).

Tối ưu cho **FastAPI, Django, Flask, script tự động hóa, ETL dữ liệu và AI pipeline** — chỉ dùng thư viện chuẩn Python (`urllib.request`, `json`) và có đầy đủ type hints (`py.typed`).

---

## 📦 Cài đặt

```bash
# Cài trực tiếp từ GitHub
pip install git+https://github.com/sinhsac/dynamic-api-python.git

# Hoặc cài từ file Wheel dựng sẵn trên GitHub Releases
pip install https://github.com/sinhsac/dynamic-api-python/releases/download/v1.0.0/dynamic_api_sdk-1.0.0-py3-none-any.whl
```

---

## 🚀 Bắt đầu nhanh

### 1. Thu thập dữ liệu & Đọc Headless CMS (API Key)

```python
from dynamic_api import DynamicApiClient

api = DynamicApiClient(
    base_url="https://hotrogiaiphapso.info",
    api_key="ak_api_key_cua_ban",
)

# Gửi 1 sự kiện / lead
api.track("leads", {"email": "minh@congty.vn", "source": "python_worker"})

# Gửi hàng loạt (tự động chia nhóm 50 sự kiện/lần)
api.batch([
    {"schema": "metrics", "data": {"job": "etl_sync", "rows": 1250}},
    {"schema": "metrics", "data": {"job": "ai_score", "latency_ms": 84}},
])

# Đọc dữ liệu công khai Headless CMS (yêu cầu API Key có quyền 'read')
posts = api.cms_list("posts", q="api", fields=["title", "slug"], limit=10, order="desc")
print(posts["data"])
```

### 2. CRUD dữ liệu riêng tư & Multi-Project Workspace (JWT)

```python
from dynamic_api import DynamicApiClient, DynamicApiError

api = DynamicApiClient(
    base_url="https://hotrogiaiphapso.info",
    project_id="shop",  # Tự gắn header X-Project-Id
)

# Đăng nhập 1 lần — SDK tự lưu JWT token
api.login("ten_dang_nhap", "MatKhauManh123")

orders = api.collection("orders")

created = orders.create({"customer": "Nguyễn Minh", "amount": 490000, "status": "paid"})
listed = orders.list(q="minh", range_expr="amount:100000..1000000", fields=["customer", "amount"])
orders.update(created["data"]["id"], {"status": "shipped"})
orders.delete(created["data"]["id"])
```

### 3. Bắt lỗi chi tiết

```python
try:
    api.me()
except DynamicApiError as err:
    if err.is_unauthorized:
        print("Phiên đăng nhập hết hạn")
    elif err.is_rate_limited:
        print(f"Vượt giới hạn tốc độ, thử lại sau {err.retry_after}s")
    elif err.is_validation_error:
        print("Lỗi JSON Schema:", err.details)
```

---

## 🔗 Hệ sinh thái SDK chính thức

- **TypeScript / JavaScript:** [sinhsac/dynamic-api-sdk](https://github.com/sinhsac/dynamic-api-sdk)
- **PHP:** [sinhsac/dynamic-api-php](https://github.com/sinhsac/dynamic-api-php)
- **Python:** [sinhsac/dynamic-api-python](https://github.com/sinhsac/dynamic-api-python) *(repo hiện tại)*
- **Java:** [sinhsac/dynamic-api-java](https://github.com/sinhsac/dynamic-api-java)
- **Nền tảng Backend:** [sinhsac/php-mongo-jwt-api](https://github.com/sinhsac/php-mongo-jwt-api) · [Tài liệu API](https://hotrogiaiphapso.info/docs)

## 📄 Giấy phép

[MIT License](./LICENSE)

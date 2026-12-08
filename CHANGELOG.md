# Changelog

## v1.0.0 (2026-12-08)

- Initial release of `dynamic-api-sdk` for Python 3.9+ (zero runtime dependencies, PEP 561 typed).
- Supports JWT Auth, fluent `collection(schema)` CRUD, bulk import/delete, Multi-Project Workspaces (`X-Project-Id`), Public Analytics (`track`, auto-chunked `batch`, `pixel_url`), Headless CMS Read (`cms_list`, `cms_get`), Hosted Forms, Schemas, Projects, API Keys, Webhooks & Plans.
- Automatic exponential-backoff retry on transient `429`/`502`/`503`/`504` errors and typed `DynamicApiError`.
- GitHub Actions CI (Python 3.9–3.13) and automated Wheel/sdist Release workflow.

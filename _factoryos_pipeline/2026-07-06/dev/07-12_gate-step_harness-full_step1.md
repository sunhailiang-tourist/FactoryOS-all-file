# Gate 结论：`gate-step_harness-full_step1`

- 时间(UTC): 2026-07-06T07:12:19Z → 2026-07-06T07:12:21Z
- exit_code: 1
- cmd: `/Users/sunhailiang/hasen-project/FactoryOS/.venv/bin/python3 /Users/sunhailiang/hasen-project/FactoryOS/scripts/check_harness.py --tier full --pytest W-01`

## stdout
```text
OpenAPI schema refs OK (14 files)
CMV OK: 8 verbs @ CMV注册表.yaml
=== Error Registry 一致性检查（SSOT: contracts/error-registry.yaml）===
OK · Python enum 与 TypeScript ERROR_CODES 与 SSOT mirror 标记一致。

Error registry mirror OK
Import boundaries OK
OK: kernel registry aligned (13 modules)
OK: router registry aligned (16 providers)
OK: integration registry aligned
Registry annotations OK
OK: no legacy paths (snapshot forbidden list clean)
OK: repo-structure snapshot aligned (v1 · 13 kernel modules · decision D14)
OK: 项目结构与快照一致 (v1 · 13 kernel · D14)
audit_path_consistency: read=1276 forbidden_hits=38
Harness python: /Users/sunhailiang/hasen-project/FactoryOS/.venv/bin/python (project .venv)
FactoryOS Harness · full · step stop / CI · 14 check(s)

── OpenAPI schema refs (check_openapi_schema_refs.py)

── CMV sync (check_cmv_sync.py)

── Error registry SSOT mirrors (check_error_registry_sync.py)

── Import boundaries (check_import_boundaries.py)

── os_core kernel registry (check_kernel_registry.py)

── api router registry (check_router_registry.py)

── integration GIP registry (check_integration_registry.py)

── Registry annotations (check_registry_annotations.py)

── legacy path cleanup (check_legacy_paths.py)

── repo-structure snapshot sync (check_repo_structure.py)

── structure drift gate (check_structure_change.py)

── docs path consistency (audit_path_consistency.py)
```

## stderr
```text
  src/apps/h5-worker/devkit/kernel/factoryos/PATH-SNAPSHOT.md:31: - `src/apps/api/`
  src/apps/h5-worker/devkit/kernel/factoryos/PATH-SNAPSHOT.md:32: - `src/os_core/`
  src/apps/h5-worker/devkit/kernel/factoryos/PATH-SNAPSHOT.md:33: - `src/db/`
  src/apps/h5-worker/devkit/kernel/factoryos/PATH-SNAPSHOT.md:34: - `src/apps/edge-agent/`
  src/apps/h5-worker/devkit/kernel/factoryos/PATH-SNAPSHOT.md:35: - `src/server/api/routes/`
  src/apps/h5-worker/devkit/kernel/factoryos/PATH-SNAPSHOT.md:36: - `alembic/`
  src/apps/h5-worker/devkit/kernel/factoryos/PATH-SNAPSHOT.md:40: - `src/server/api/deps.py`
  src/apps/h5-worker/devkit/kernel/factoryos/PATH-SNAPSHOT.md:41: - `src/server/api/error_handlers.py`
  src/apps/h5-worker/devkit/kernel/factoryos/PATH-SNAPSHOT.md:45: - `src/apps/api`
  src/apps/h5-worker/devkit/kernel/factoryos/PATH-SNAPSHOT.md:46: - `src/os_core`
  src/apps/h5-worker/devkit/kernel/factoryos/PATH-SNAPSHOT.md:47: - `src/db`
  src/apps/h5-worker/devkit/kernel/factoryos/PATH-SNAPSHOT.md:48: - `src/apps/edge-agent`
  src/apps/h5-worker/devkit/kernel/factoryos/PATH-SNAPSHOT.md:49: - `apps.api`
  src/apps/h5-worker/devkit/kernel/factoryos/PATH-SNAPSHOT.md:50: - `src/server/api/routes`
  src/apps/h5-worker/devkit/kernel/factoryos/PATH-SNAPSHOT.md:51: - `src/server/api/deps.py`
  src/apps/h5-worker/devkit/kernel/factoryos/PATH-SNAPSHOT.md:52: - `src/server/api/error_handlers.py`
  src/apps/h5-worker/devkit/kernel/factoryos/PATH-SNAPSHOT.md:53: - `alembic/versions`
  src/apps/h5-worker/devkit/kernel/factoryos/PATH-SNAPSHOT.md:54: - `alembic/README`
  src/apps/h5-worker/devkit/kernel/factoryos/PATH-SNAPSHOT.md:55: - regex: `(?<![./])alembic/(?!ini)`
  src/apps/web-admin/devkit/kernel/factoryos/PATH-SNAPSHOT.md:31: - `src/apps/api/`
  src/apps/web-admin/devkit/kernel/factoryos/PATH-SNAPSHOT.md:32: - `src/os_core/`
  src/apps/web-admin/devkit/kernel/factoryos/PATH-SNAPSHOT.md:33: - `src/db/`
  src/apps/web-admin/devkit/kernel/factoryos/PATH-SNAPSHOT.md:34: - `src/apps/edge-agent/`
  src/apps/web-admin/devkit/kernel/factoryos/PATH-SNAPSHOT.md:35: - `src/server/api/routes/`
  src/apps/web-admin/devkit/kernel/factoryos/PATH-SNAPSHOT.md:36: - `alembic/`
  src/apps/web-admin/devkit/kernel/factoryos/PATH-SNAPSHOT.md:40: - `src/server/api/deps.py`
  src/apps/web-admin/devkit/kernel/factoryos/PATH-SNAPSHOT.md:41: - `src/server/api/error_handlers.py`
  src/apps/web-admin/devkit/kernel/factoryos/PATH-SNAPSHOT.md:45: - `src/apps/api`
  src/apps/web-admin/devkit/kernel/factoryos/PATH-SNAPSHOT.md:46: - `src/os_core`
  src/apps/web-admin/devkit/kernel/factoryos/PATH-SNAPSHOT.md:47: - `src/db`
  src/apps/web-admin/devkit/kernel/factoryos/PATH-SNAPSHOT.md:48: - `src/apps/edge-agent`
  src/apps/web-admin/devkit/kernel/factoryos/PATH-SNAPSHOT.md:49: - `apps.api`
  src/apps/web-admin/devkit/kernel/factoryos/PATH-SNAPSHOT.md:50: - `src/server/api/routes`
  src/apps/web-admin/devkit/kernel/factoryos/PATH-SNAPSHOT.md:51: - `src/server/api/deps.py`
  src/apps/web-admin/devkit/kernel/factoryos/PATH-SNAPSHOT.md:52: - `src/server/api/error_handlers.py`
  src/apps/web-admin/devkit/kernel/factoryos/PATH-SNAPSHOT.md:53: - `alembic/versions`
  src/apps/web-admin/devkit/kernel/factoryos/PATH-SNAPSHOT.md:54: - `alembic/README`
  src/apps/web-admin/devkit/kernel/factoryos/PATH-SNAPSHOT.md:55: - regex: `(?<![./])alembic/(?!ini)`

Harness FAILED at docs path consistency
```

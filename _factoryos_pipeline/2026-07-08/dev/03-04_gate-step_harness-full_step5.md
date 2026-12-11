# Gate 结论：`gate-step_harness-full_step5`

- 时间(UTC): 2026-07-08T03:04:18Z → 2026-07-08T03:04:21Z
- exit_code: 1
- cmd: `/Users/sunhailiang/hasen-project/FactoryOS/.venv/bin/python /Users/sunhailiang/hasen-project/FactoryOS/scripts/check_harness.py --tier full --pytest CMNT-05`

## stdout
```text
OpenAPI schema refs OK (14 files)
CMV OK: 8 verbs @ CMV注册表.yaml
=== Error Registry 一致性检查（SSOT: contracts/error-registry.yaml）===
OK · code 与 message_zh mirror（Python · TypeScript）与 SSOT 一致。

Error registry mirror OK
Import boundaries OK
OK: kernel registry aligned (13 modules)
OK: router registry aligned (16 providers)
OK: integration registry aligned
Registry annotations OK
OK: no legacy paths (snapshot forbidden list clean)
OK: repo-structure snapshot aligned (v1 · 13 kernel modules · decision D14)
OK: 项目结构与快照一致 (v1 · 13 kernel · D14)
OK: directory README manifest aligned
audit_path_consistency: read=1951 forbidden_hits=0
OK: no forbidden filesystem path refs in scope (snapshot-driven)
FactoryOS Harness · full · step stop / CI · 16 check(s)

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

── directory README manifest (check_directory_readmes.py)

── docs path consistency (audit_path_consistency.py)

── Code redundancy (check_code_redundancy.py)
```

## stderr
```text
Code redundancy violations:
  疑似重复逻辑 0ccb129497b5993b:
  src/server/api/config/metrics/middleware.py:16 (dispatch)
  src/server/api/config/traces/middleware.py:16 (dispatch)
  src/server/api/config/quota/middleware.py:16 (dispatch)

Harness FAILED at Code redundancy
```

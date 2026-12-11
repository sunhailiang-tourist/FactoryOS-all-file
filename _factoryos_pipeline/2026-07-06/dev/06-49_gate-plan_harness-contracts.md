# Gate 结论：`gate-plan_harness-contracts`

- 时间(UTC): 2026-07-06T06:49:19Z → 2026-07-06T06:49:19Z
- exit_code: 0
- cmd: `/Users/sunhailiang/hasen-project/FactoryOS/.venv/bin/python3 /Users/sunhailiang/hasen-project/FactoryOS/scripts/check_harness.py --tier contracts`

## stdout
```text
OpenAPI schema refs OK (14 files)
CMV OK: 8 verbs @ CMV注册表.yaml
=== Error Registry 一致性检查（SSOT: contracts/error-registry.yaml）===
OK · Python enum 与 TypeScript ERROR_CODES 与 SSOT mirror 标记一致。

Error registry mirror OK
Harness python: /Users/sunhailiang/hasen-project/FactoryOS/.venv/bin/python (project .venv)
FactoryOS Harness · L0 · contracts · 3 check(s)

── OpenAPI schema refs (check_openapi_schema_refs.py)

── CMV sync (check_cmv_sync.py)

── Error registry SSOT mirrors (check_error_registry_sync.py)

Harness OK
```

## stderr
```text

```

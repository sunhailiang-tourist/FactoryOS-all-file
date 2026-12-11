# Gate 结论：`gate-plan_harness-contracts`

- 时间(UTC): 2026-07-08T01:19:39Z → 2026-07-08T01:19:39Z
- exit_code: 0
- cmd: `/Users/sunhailiang/hasen-project/FactoryOS/.venv/bin/python3 /Users/sunhailiang/hasen-project/FactoryOS/scripts/check_harness.py --tier contracts`

## stdout
```text
OpenAPI schema refs OK (14 files)
CMV OK: 8 verbs @ CMV注册表.yaml
=== Error Registry 一致性检查（SSOT: contracts/error-registry.yaml）===
OK · code 与 message_zh mirror（Python · TypeScript）与 SSOT 一致。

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

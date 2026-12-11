# Gate 结论：`gate-step_harness-full_step1`

- 时间(UTC): 2026-07-07T07:47:12Z → 2026-07-07T07:47:18Z
- exit_code: 0
- cmd: `/Users/sunhailiang/hasen-project/FactoryOS/.venv/bin/python3 /Users/sunhailiang/hasen-project/FactoryOS/scripts/check_harness.py --tier full --pytest STU-09`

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
audit_path_consistency: read=1764 forbidden_hits=0
OK: no forbidden filesystem path refs in scope (snapshot-driven)
Code redundancy check OK
OK: web-admin DevKit harness (registry · contracts · file headers · boundaries)
OK: h5-worker DevKit harness (scaffold · file headers when src present)
DevKit · mode=umbrella · v1.0.0 · 2 profile(s)

── DevKit profile: web-admin (scripts/check_harness.py)

── DevKit profile: h5-worker (scripts/check_harness.py)

DevKit profiles OK
============================= test session starts ==============================
platform darwin -- Python 3.12.13, pytest-9.1.1, pluggy-1.6.0 -- /Users/sunhailiang/hasen-project/FactoryOS/.venv/bin/python
cachedir: .pytest_cache
rootdir: /Users/sunhailiang/hasen-project/FactoryOS
configfile: pyproject.toml
testpaths: src/tests
plugins: anyio-4.14.0, asyncio-1.4.0
asyncio: mode=Mode.AUTO, debug=False, asyncio_default_fixture_loop_scope=None, asyncio_default_test_loop_scope=function
collecting ... collected 141 items / 138 deselected / 3 selected

src/tests/integration/test_stu001_step1_stu09.py::test_STU09_operator_cannot_access_studio_flows[STU-09] PASSED [ 33%]
src/tests/integration/test_stu001_step1_stu09.py::test_STU09_integrator_can_access_studio_flows[STU-09-integrator] PASSED [ 66%]
src/tests/integration/test_stu001_step1_stu09.py::test_STU09_web_admin_studio_scaffold_exists[STU-09-scaffold] PASSED [100%]

====================== 3 passed, 138 deselected in 0.42s =======================
Harness python: /Users/sunhailiang/hasen-project/FactoryOS/.venv/bin/python (project .venv)
FactoryOS Harness · full · step stop / CI · 15 check(s)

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

── DevKit app profiles (web-admin · h5-worker) (check_devkit_profiles.py)

── pytest -k 'STU-09'

Harness OK
```

## stderr
```text

```

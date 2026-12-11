"""
browser_use 配置与开关。

作用：读环境变量 / 项目级 meta；封存开关与摸路/逆前门禁。
业务关联：ARW_BU_SEALED 默认封存整段 Browser-use（代码保留可解封）；
解封后 ENABLED / REVERSE_REQUIRES_L1 才生效。
上游：Port / InfraGate · reverse_jobs。
下游：SessionBroker · PhaseRunner。
关联文档：PLAT-BU-v1.0.2 §7。
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from app.platform.sqlite_meta import workspace_meta_dir

PINNED_BROWSER_USE_VERSION = "1.0.2"
SCHEMA_VERSION = "bu.explore.v1"
DEFAULT_CDP_URL = "http://127.0.0.1:9222"
DEFAULT_MAX_STEPS = 120
DEFAULT_TIMEOUT_SEC = 2400


def _env_truthy(name: str, *, default: bool = False) -> bool:
    raw = os.environ.get(name)
    if raw is None or str(raw).strip() == "":
        return default
    return str(raw).strip().lower() in {"1", "true", "yes", "on"}


def browser_use_sealed() -> bool:
    """
    功能：Browser-use 整段业务是否封存下线。

    业务含义：默认封存（不删代码/目录）；ARW_BU_SEALED=0 解封后恢复摸路链路。
    封存时：摸路 start 拒绝、逆前不再硬卡 L1、逆后 kick 仍关。
    """
    return _env_truthy("ARW_BU_SEALED", default=True)


def reverse_requires_l1() -> bool:
    """
    功能：逆前是否硬依赖合格 L1。

    业务含义：封存时强制关；解封后默认开；ARW_BU_REVERSE_REQUIRES_L1=0 可关。
    """
    if browser_use_sealed():
        return False
    return _env_truthy("ARW_BU_REVERSE_REQUIRES_L1", default=True)


def kick_after_reverse_enabled() -> bool:
    """
    功能：逆后是否允许 kick_for_leaf。

    业务含义：封存时强制关；解封后仍默认关（FD AC-UP-05）。
    """
    if browser_use_sealed():
        return False
    return _env_truthy("ARW_BU_KICK_AFTER_REVERSE", default=False)


def cfm_enabled() -> bool:
    """
    功能：CFM Compile+Align 总开关。

    业务含义：默认开；关则摸路完成跳过 CFM 写盘，旧 L1 不变（FD-BU-CFM §4）。
    """
    return _env_truthy("ARW_BU_CFM_ENABLED", default=True)


def cfm_enrich_enabled() -> bool:
    """功能：是否跑 Agent 建议层 Enrich。默认开。"""
    return _env_truthy("ARW_BU_CFM_ENRICH_ENABLED", default=True)


def cfm_ref_include_ai() -> bool:
    """功能：参考包是否带建议层。默认开。"""
    return _env_truthy("ARW_BU_CFM_REF_INCLUDE_AI", default=True)


def cfm_gap_autorun() -> bool:
    """功能：缺口是否自动补跑。默认关。"""
    return _env_truthy("ARW_BU_CFM_GAP_AUTORUN", default=False)


def cfm_gap_include_ai() -> bool:
    """功能：建议层 gap 是否自动入主调度。默认关。"""
    return _env_truthy("ARW_BU_CFM_GAP_INCLUDE_AI", default=False)


def cfm_promote_ai() -> bool:
    """
    功能：是否允许 AI→真实层升格。

    业务含义：本版不实现升格 API；开关预留默认关。
    """
    return _env_truthy("ARW_BU_CFM_PROMOTE_AI", default=False)


def cfm_write_on_summary() -> bool:
    """功能：summary 是否允许刷新写 cfm。默认关（Tab 只读）。"""
    return _env_truthy("ARW_BU_CFM_WRITE_ON_SUMMARY", default=False)


def cfm_mkdir_allowed() -> bool:
    """
    功能：是否允许创建叶内 browser_use/v1/假说能力图/。

    业务含义：结构门禁；用户确认中文目录名并继续后默认允许；
    显式 ARW_BU_CFM_ALLOW_MKDIR=0 可关。
    """
    return _env_truthy("ARW_BU_CFM_ALLOW_MKDIR", default=True)


def _env_int(name: str, default: int) -> int:
    raw = (os.environ.get(name) or "").strip()
    if not raw:
        return default
    try:
        return int(raw)
    except ValueError:
        return default


def cfm_ref_real_cap_max() -> int:
    """参考包 real_capabilities 上限。"""
    return _env_int("ARW_BU_CFM_REF_REAL_CAP_MAX", 24)


def cfm_ref_ai_cap_max() -> int:
    """参考包 suggested 上限。"""
    return _env_int("ARW_BU_CFM_REF_AI_CAP_MAX", 12)


def cfm_ref_field_hint_max() -> int:
    """参考包 field_hints 上限。"""
    return _env_int("ARW_BU_CFM_REF_FIELD_HINT_MAX", 16)


def cfm_gap_max_rounds() -> int:
    """缺口补跑轮次上限。"""
    return _env_int("ARW_BU_CFM_GAP_MAX_ROUNDS", 2)


def cfm_gap_batch_max() -> int:
    """
    功能：一键补跑单批次最多调度条数。

    业务含义：防清单过长拖垮 CDP；超出部分留在清单、结案记 inconclusive。
    """
    return _env_int("ARW_BU_CFM_GAP_BATCH_MAX", 24)


def cfm_gap_pool_enabled() -> bool:
    """
    功能：三账号 Worker 池总开关。

    业务含义：默认关；开后仍须硬门禁全部通过才 mode=pool。
    """
    load_adapter_dotenv()
    return _env_truthy("ARW_BU_CFM_GAP_POOL", default=False)


def cfm_gap_pool_max() -> int:
    """功能：池并行上限 K。"""
    return max(1, _env_int("ARW_BU_CFM_GAP_POOL_MAX", 3))


def cfm_gap_pool_strict() -> bool:
    """功能：门禁失败是否拒启批（默认拒）。"""
    return _env_truthy("ARW_BU_CFM_GAP_POOL_STRICT", default=True)


def cfm_gap_pool_min_keys() -> int:
    """功能：开池所需 Key 个数下限。"""
    return max(1, _env_int("ARW_BU_CFM_GAP_POOL_MIN_KEYS", 2))


def cfm_gap_pool_quota_probe() -> bool:
    """功能：开池前是否做额度探针。默认开。"""
    return _env_truthy("ARW_BU_CFM_GAP_POOL_QUOTA_PROBE", default=True)


def cfm_gap_pool_quota_lookback_jobs() -> int:
    """功能：近期额度熔断回看 Job 数。"""
    return max(1, _env_int("ARW_BU_CFM_GAP_POOL_QUOTA_LOOKBACK_JOBS", 8))


def cfm_gap_pool_quota_fail_ratio() -> float:
    """功能：回看窗口内上限类命中率阈值。"""
    raw = (os.environ.get("ARW_BU_CFM_GAP_POOL_QUOTA_FAIL_RATIO") or "0.5").strip()
    try:
        return min(1.0, max(0.0, float(raw)))
    except ValueError:
        return 0.5


def cfm_gap_pool_write_affinity() -> bool:
    """功能：写类缺口串行亲和。默认开。"""
    return _env_truthy("ARW_BU_CFM_GAP_POOL_WRITE_AFFINITY", default=True)


def cfm_gap_pool_write_ok() -> bool:
    """功能：运维确认可多账号并行写测。默认关。"""
    return _env_truthy("ARW_BU_CFM_GAP_POOL_WRITE_OK", default=False)


def cfm_gap_pool_account_ok() -> bool:
    """功能：运维确认三账号同登不互踢。默认关。"""
    return _env_truthy("ARW_BU_CFM_GAP_POOL_ACCOUNT_OK", default=False)


def parse_jindie_users_json(raw: str | None = None) -> list[dict[str, Any]]:
    """
    功能：解析 JINDIE_USERS_JSON 单行数组。

    业务含义：每槽 username/password/cdp_url/user_data_dir；禁止多行 JIEDIEUSERS。
    返回：有效槽列表（缺关键字段的跳过）；调用方勿打印 password。
    """
    load_adapter_dotenv()
    blob = (raw if raw is not None else os.environ.get("JINDIE_USERS_JSON") or "").strip()
    if not blob:
        # 兼容：从 .env 原文再读一次（setdefault 可能未写入）
        data = _parse_dotenv_file(_ADAPTER_ENV_PATH)
        blob = (data.get("JINDIE_USERS_JSON") or "").strip()
    if not blob:
        return []
    try:
        parsed = json.loads(blob)
    except json.JSONDecodeError:
        return []
    if not isinstance(parsed, list):
        return []
    out: list[dict[str, Any]] = []
    for i, row in enumerate(parsed):
        if not isinstance(row, dict):
            continue
        user = str(row.get("username") or "").strip()
        password = str(row.get("password") or "")
        cdp = str(row.get("cdp_url") or "").strip()
        udir = str(row.get("user_data_dir") or "").strip()
        if not user or not cdp or not udir:
            continue
        out.append(
            {
                "slot_id": f"slot:{i}",
                "username": user,
                "password": password,
                "cdp_url": cdp.rstrip("/"),
                "user_data_dir": udir,
            }
        )
    return out


def jiedieusers_residual_detected() -> bool:
    """
    功能：检测残缺 JIEDIEUSERS（多行数组被 dotenv 截成 '['）。

    业务含义：禁止当池真源；命中则开池失败。
    """
    data = _parse_dotenv_file(_ADAPTER_ENV_PATH)
    val = (data.get("JIEDIEUSERS") or data.get("JINDIEUSERS") or "").strip()
    if not val:
        return False
    if val in {"[", "]", "[]"} or (val.startswith("[") and not val.endswith("]")):
        return True
    return False


def cfm_enrich_doc_chars() -> int:
    """Enrich 说明类文本字符预算。"""
    return _env_int("ARW_BU_CFM_ENRICH_DOC_CHARS", 24000)
# 默认模型可被 adapters/browser_use/.env 覆盖
DEFAULT_CURSOR_SHARED_MODEL = "gpt-4o"
CURSOR_PROVIDERS = frozenset({"cursor", "openai_compatible", "openai"})
# 适配器旁 .env（用户手写 LLM_MODEL / BASE_URL / API_KEY）
_ADAPTER_ENV_PATH = Path(__file__).resolve().parent / ".env"
_ADAPTER_DOTENV_LOADED = False


def _parse_dotenv_file(path: Path) -> dict[str, str]:
    """
    功能：解析简单 KEY=VALUE 的 .env（不依赖 python-dotenv）。

    业务含义：adapters/browser_use/.env 为摸路 LLM 真源之一。
    """
    out: dict[str, str] = {}
    if not path.is_file():
        return out
    try:
        text = path.read_text(encoding="utf-8")
    except OSError:
        return out
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, val = line.partition("=")
        key = key.strip()
        val = val.strip().strip("'").strip('"').strip()
        if key:
            out[key] = val
    return out


def load_adapter_dotenv(*, force: bool = False) -> dict[str, str]:
    """
    功能：加载 adapters/browser_use/.env，并映射到进程环境（不覆盖已有 export）。

    业务含义：支持 LLM_MODEL / BASE_URL / API_KEY 三键写法；
    同步写入 OPENAI_* 与 ARW_BROWSER_EXPLORE_LLM_* 以便后续读。
    返回：解析到的原始键值（含 API_KEY，调用方勿打印）。
    """
    global _ADAPTER_DOTENV_LOADED
    raw = _parse_dotenv_file(_ADAPTER_ENV_PATH)
    if _ADAPTER_DOTENV_LOADED and not force:
        return raw
    _ADAPTER_DOTENV_LOADED = True
    if not raw:
        return raw

    model = (raw.get("LLM_MODEL") or raw.get("ARW_BROWSER_EXPLORE_LLM_MODEL") or "").strip()
    base_url = (raw.get("BASE_URL") or raw.get("ARW_BROWSER_EXPLORE_LLM_BASE_URL") or "").strip()
    api_key = (raw.get("API_KEY") or raw.get("OPENAI_API_KEY") or "").strip()

    # 智谱 API 模型 id 一般为小写（glm-5.3-flash）
    if model:
        model_norm = model.strip()
        # 仅规范化常见 GLM 大小写，其它原样保留
        if model_norm.upper().startswith("GLM"):
            model_norm = model_norm.lower()
        os.environ.setdefault("ARW_BROWSER_EXPLORE_LLM_MODEL", model_norm)
        os.environ.setdefault("OPENAI_MODEL", model_norm)

    if base_url:
        base_norm = base_url.rstrip()
        while base_norm.endswith("/"):
            base_norm = base_norm[:-1]
        os.environ.setdefault("ARW_BROWSER_EXPLORE_LLM_BASE_URL", base_norm)
        os.environ.setdefault("OPENAI_BASE_URL", base_norm)

    if api_key:
        os.environ.setdefault("OPENAI_API_KEY", api_key)
        os.environ.setdefault("ARW_BROWSER_EXPLORE_LLM_PROVIDER", "openai_compatible")

    # 备用 Key 池（限流切换）：BAK_API_KEY / BAK_API_KEY_2… 或 BAK_API_KEYS=a,b,c
    # 仅写入专用环境变量名列表，不覆盖主 OPENAI_API_KEY
    pool = llm_api_keys_from_dotenv(raw)
    if pool:
        os.environ.setdefault("ARW_BROWSER_EXPLORE_LLM_API_KEY_POOL", ",".join(pool))

    # 目标站（金蝶等）：JINDIE_* 或通用 TARGET_*
    site_url = (
        raw.get("JINDIE_URL")
        or raw.get("TARGET_URL")
        or raw.get("ARW_BROWSER_EXPLORE_START_URL")
        or ""
    ).strip()
    site_user = (
        raw.get("JINDIE_USERNAME")
        or raw.get("TARGET_USERNAME")
        or raw.get("ARW_WEB_USER")
        or ""
    ).strip()
    site_pass = (
        raw.get("JINDIE_PASSWORD")
        or raw.get("TARGET_PASSWORD")
        or raw.get("ARW_WEB_PASSWORD")
        or ""
    ).strip()
    if site_url:
        os.environ.setdefault("ARW_BROWSER_EXPLORE_START_URL", site_url)
        os.environ.setdefault("JINDIE_URL", site_url)
    if site_user:
        os.environ.setdefault("ARW_WEB_USER", site_user)
        os.environ.setdefault("JINDIE_USERNAME", site_user)
    if site_pass:
        os.environ.setdefault("ARW_WEB_PASSWORD", site_pass)
        os.environ.setdefault("JINDIE_PASSWORD", site_pass)

    # 封存优先；解封后默认开，仅 ENABLED=0/false 关闭
    sealed_raw = (raw.get("ARW_BU_SEALED") or raw.get("SEALED") or "1").strip().lower()
    os.environ.setdefault(
        "ARW_BU_SEALED",
        "0" if sealed_raw in {"0", "false", "no", "off"} else "1",
    )
    enabled_raw = (
        raw.get("ENABLED")
        or raw.get("ARW_BROWSER_EXPLORE_ENABLED")
        or "0"
    ).strip().lower()
    os.environ.setdefault(
        "ARW_BROWSER_EXPLORE_ENABLED",
        "0" if enabled_raw in {"0", "false", "no", "off"} else "1",
    )

    max_steps = (
        raw.get("ARW_BROWSER_EXPLORE_MAX_STEPS") or raw.get("MAX_STEPS") or ""
    ).strip()
    timeout_sec = (
        raw.get("ARW_BROWSER_EXPLORE_TIMEOUT_SEC") or raw.get("TIMEOUT_SEC") or ""
    ).strip()
    if max_steps:
        os.environ.setdefault("ARW_BROWSER_EXPLORE_MAX_STEPS", max_steps)
    if timeout_sec:
        os.environ.setdefault("ARW_BROWSER_EXPLORE_TIMEOUT_SEC", timeout_sec)

    # 池开关/门禁/多账号：必须进 os.environ，否则 cfm_gap_pool_enabled() 永远读到默认关
    for key, val in raw.items():
        if not val:
            continue
        if key.startswith("ARW_BU_CFM_GAP_POOL") or key in {
            "JINDIE_USERS_JSON",
            "ARW_BU_CHROME_BIN",
            "ARW_BU_CHROME_READY_SEC",
            "ARW_BU_CFM_GAP_POOL_AUTO_CHROME",
        }:
            os.environ.setdefault(key, val)

    return raw


def llm_api_keys_from_dotenv(raw: dict[str, str] | None = None) -> list[str]:
    """
    功能：从 .env 收集主 Key + 备选 Key（可扩展）。

    业务含义：顺序 = API_KEY → BAK_API_KEY → BAK_API_KEY_2… → API_KEY_2…
    亦支持 BAK_API_KEYS / API_KEYS 逗号列表。去重保序；调用方勿打印。
    """
    data = raw if raw is not None else _parse_dotenv_file(_ADAPTER_ENV_PATH)
    keys: list[str] = []

    def _add(val: str | None) -> None:
        v = (val or "").strip()
        if v and v not in keys:
            keys.append(v)

    _add(data.get("API_KEY") or data.get("OPENAI_API_KEY"))
    # 逗号列表优先扩展位
    for list_key in ("BAK_API_KEYS", "API_KEYS", "ARW_BROWSER_EXPLORE_LLM_API_KEYS"):
        blob = (data.get(list_key) or "").strip()
        if blob:
            for part in blob.split(","):
                _add(part)
    # BAK_API_KEY / BAK_API_KEY_2 … BAK_API_KEY_9
    _add(data.get("BAK_API_KEY"))
    for i in range(2, 10):
        _add(data.get(f"BAK_API_KEY_{i}"))
        _add(data.get(f"API_KEY_{i}"))
    # 进程环境兜底
    _add(os.environ.get("OPENAI_API_KEY"))
    env_pool = (os.environ.get("ARW_BROWSER_EXPLORE_LLM_API_KEY_POOL") or "").strip()
    if env_pool:
        for part in env_pool.split(","):
            _add(part)
    return keys


def llm_api_key_pool() -> list[str]:
    """
    功能：运行时备用 Key 池（主+备）。

    业务含义：限流时按序切换；force 重读 .env 以便热更 Key。
    """
    raw = load_adapter_dotenv(force=True)
    return llm_api_keys_from_dotenv(raw)


def site_login_config() -> dict[str, str | None]:
    """
    功能：读目标站 URL/账号（来自 adapters/browser_use/.env）。

    业务含义：摸路 enter 阶段可自动打开并登录；勿把密码打印到日志。
    """
    load_adapter_dotenv()
    url = (
        os.environ.get("ARW_BROWSER_EXPLORE_START_URL")
        or os.environ.get("JINDIE_URL")
        or os.environ.get("TARGET_URL")
        or ""
    ).strip() or None
    username = (
        os.environ.get("ARW_WEB_USER")
        or os.environ.get("JINDIE_USERNAME")
        or os.environ.get("TARGET_USERNAME")
        or ""
    ).strip() or None
    password = (
        os.environ.get("ARW_WEB_PASSWORD")
        or os.environ.get("JINDIE_PASSWORD")
        or os.environ.get("TARGET_PASSWORD")
        or ""
    ).strip() or None
    return {"start_url": url, "username": username, "password": password}


def feature_enabled() -> bool:
    """
    功能：总开关是否打开。

    业务含义：封存时强制关；解封后看 ARW_BROWSER_EXPLORE_ENABLED（.env ENABLED）。
    返回：True=允许 start / 叶逆向介入。
    """
    load_adapter_dotenv()
    if browser_use_sealed():
        return False
    raw = (os.environ.get("ARW_BROWSER_EXPLORE_ENABLED") or "0").strip().lower()
    return raw not in {"0", "false", "no", "off"}


def default_cdp_url() -> str:
    return (os.environ.get("ARW_BROWSER_EXPLORE_CDP_URL") or DEFAULT_CDP_URL).strip()


def default_allowed_domains() -> list[str]:
    raw = (os.environ.get("ARW_BROWSER_EXPLORE_ALLOWED_DOMAINS") or "").strip()
    if not raw:
        return []
    return [x.strip() for x in raw.split(",") if x.strip()]


def default_max_steps() -> int:
    try:
        return int(os.environ.get("ARW_BROWSER_EXPLORE_MAX_STEPS") or DEFAULT_MAX_STEPS)
    except ValueError:
        return DEFAULT_MAX_STEPS


def default_timeout_sec() -> int:
    try:
        return int(os.environ.get("ARW_BROWSER_EXPLORE_TIMEOUT_SEC") or DEFAULT_TIMEOUT_SEC)
    except ValueError:
        return DEFAULT_TIMEOUT_SEC


def llm_env_config() -> dict[str, Any]:
    """
    功能：从 adapters/browser_use/.env + 进程环境拼装 LLM HTTP 配置。

    业务含义：优先读适配器旁 .env（LLM_MODEL/BASE_URL/API_KEY）；
    亦可与 Cursor BYOK（OPENAI_API_KEY）共用。不是 Cursor 订阅私有端点。
    """
    load_adapter_dotenv()
    provider = (
        os.environ.get("ARW_BROWSER_EXPLORE_LLM_PROVIDER") or "cursor"
    ).strip().lower() or "cursor"
    model = (
        os.environ.get("ARW_BROWSER_EXPLORE_LLM_MODEL")
        or os.environ.get("OPENAI_MODEL")
        or DEFAULT_CURSOR_SHARED_MODEL
    ).strip()
    if model.upper().startswith("GLM"):
        model = model.lower()
    api_key_env = (os.environ.get("ARW_BROWSER_EXPLORE_LLM_API_KEY_ENV") or "OPENAI_API_KEY").strip()
    base_url = (
        os.environ.get("ARW_BROWSER_EXPLORE_LLM_BASE_URL") or os.environ.get("OPENAI_BASE_URL") or ""
    ).strip() or None
    if base_url:
        base_url = base_url.rstrip("/")
    reasoning = (os.environ.get("ARW_BROWSER_EXPLORE_LLM_REASONING") or "high").strip() or "high"
    api_key = (os.environ.get(api_key_env) or "").strip() or None
    return {
        "provider": provider,
        "model": model or DEFAULT_CURSOR_SHARED_MODEL,
        "api_key_env": api_key_env,
        "api_key": api_key,
        "base_url": base_url,
        "reasoning": reasoning,
        "shared_with_cursor_byok": provider in {"cursor", "openai", "openai_compatible"},
        "dotenv_path": str(_ADAPTER_ENV_PATH) if _ADAPTER_ENV_PATH.is_file() else None,
    }


def project_override(project_id: str | None) -> dict[str, Any]:
    """
    功能：读 meta/browser_explore/{project_id}.json。

    业务含义：项目级覆盖 CDP/域名/开关。
    """
    if not project_id:
        return {}
    path = workspace_meta_dir() / "browser_explore" / f"{project_id}.json"
    if not path.is_file():
        return {}
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    return raw if isinstance(raw, dict) else {}


def merge_explore_spec(spec: dict[str, Any]) -> dict[str, Any]:
    """
    功能：用环境/项目默认值补全 ExploreSpec。

    上游：Port.start。下游：InfraGate。
    """
    out = dict(spec or {})
    leaf_ref = dict(out.get("leaf_ref") or {})
    project_id = leaf_ref.get("project_id")
    override = project_override(str(project_id) if project_id else None)

    if "enabled" in override:
        out["_project_enabled"] = bool(override.get("enabled"))

    target = dict(out.get("target") or {})
    site = site_login_config()
    if not target.get("start_url") and site.get("start_url"):
        target["start_url"] = site["start_url"]
    if not target.get("allowed_domains"):
        domains = override.get("allowed_domains") or default_allowed_domains()
        if not domains and site.get("start_url"):
            try:
                from urllib.parse import urlparse

                host = (urlparse(str(site["start_url"])).hostname or "").strip()
                if host:
                    domains = [host]
            except Exception:  # noqa: BLE001
                domains = []
        if domains:
            target["allowed_domains"] = list(domains)
    cred = dict(target.get("credentials") or {})
    if site.get("username") and not cred.get("username"):
        cred["username"] = site["username"]
    if site.get("password") and not cred.get("password"):
        cred["password"] = site["password"]
    if cred:
        target["credentials"] = cred
    hints = list(target.get("hints") or [])
    if site.get("start_url"):
        hint_u = f"系统入口：{site['start_url']}"
        if hint_u not in hints:
            hints.insert(0, hint_u)
    if cred.get("username"):
        hint_login = (
            f"若未登录：用账号「{cred['username']}」与 .env 中密码登录后进入目标功能"
        )
        if not any("若未登录" in str(h) for h in hints):
            hints.append(hint_login)
    target["hints"] = hints
    out["target"] = target

    policy = dict(out.get("policy") or {})
    policy.setdefault("allow_mutations", True)
    policy.setdefault("max_steps", override.get("max_steps") or default_max_steps())
    policy.setdefault("timeout_sec", override.get("timeout_sec") or default_timeout_sec())
    policy.setdefault("phases", ["enter", "enumerate", "crud"])
    out["policy"] = policy

    browser = dict(out.get("browser") or {})
    browser.setdefault("cdp_url", override.get("cdp_url") or default_cdp_url())
    browser.setdefault("keep_alive", True)
    out["browser"] = browser

    llm = dict(llm_env_config())
    llm.update(dict(out.get("llm") or {}))
    if override.get("llm") and isinstance(override["llm"], dict):
        llm.update(override["llm"])
    out["llm"] = llm
    out["leaf_ref"] = leaf_ref
    return out


def artifact_v1_dir(leaf_dir: Path) -> Path:
    """叶盘 browser_use/v1/。"""
    d = Path(leaf_dir) / "browser_use" / "v1"
    d.mkdir(parents=True, exist_ok=True)
    return d


def rea_transfer_leaf_dir(leaf_dir: Path) -> Path:
    """叶盘中转位。"""
    d = artifact_v1_dir(leaf_dir) / "rea_transfer"
    d.mkdir(parents=True, exist_ok=True)
    return d


def jobs_dir() -> Path:
    d = workspace_meta_dir() / "browser_explore" / "jobs"
    d.mkdir(parents=True, exist_ok=True)
    return d


def cdp_lock_path(cdp_url: str) -> Path:
    safe = "".join(ch if ch.isalnum() else "_" for ch in (cdp_url or "cdp"))
    d = workspace_meta_dir() / "browser_explore" / "locks"
    d.mkdir(parents=True, exist_ok=True)
    return d / f"{safe}.lock"

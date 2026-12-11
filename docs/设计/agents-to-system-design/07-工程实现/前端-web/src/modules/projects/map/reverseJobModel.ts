/**
 * 逆向 Job 视图模型与文案（抽屉壳 / 锁屏人确面板共用）。
 */
export type ReverseProgressStep = {
  id: string;
  label: string;
  status: "pending" | "running" | "done" | string;
};

/** R1/R2 裁决对象（与后端 source_adjudication 对齐） */
export type ReverseAdjudication = {
  authoritative?: boolean | null;
  form_id?: string;
  field_keys?: string[];
  candidate?: { form_id?: string | null; kind?: string; note?: string };
  banned_sources?: Array<string | { hint?: string; reason?: string }>;
  [key: string]: unknown;
};

/** advance 返回的金样核验摘要（只数条；字段级核验见 liveVerify / R5） */
export type ReverseGoldVerify = {
  ok?: boolean;
  sample_count?: number;
  required_min?: number;
  note?: string;
  [key: string]: unknown;
};

/** R5 live_verify 摘要（字段级；非 R3 只数条） */
export type ReverseLiveVerify = {
  ok?: boolean;
  sample_count?: number;
  usable_sample_count?: number;
  required_min?: number;
  field_keys?: string[];
  form_id?: string;
  reasons?: string[];
  capability_id?: string;
  note?: string;
  gold_align?: string;
  gold_policy?: string;
  skipped_unnormalizable?: number[];
  library_row_count?: number;
  seed_incomplete?: boolean;
  checked_at?: string;
  agent_corroboration?: Record<string, unknown>;
  [key: string]: unknown;
};

/** 本轮人确步完成锁：成功后不可再点；仅「重新逆向」清零 */
export type ReverseHitlCompleted = {
  r2: boolean;
  r3: boolean;
  r5: boolean;
};

export const EMPTY_HITL_COMPLETED: ReverseHitlCompleted = {
  r2: false,
  r3: false,
  r5: false,
};

/** 人确完成锁只升不降；清零仅靠 empty / 重新逆向 */
export function mergeHitlCompleted(
  prev: ReverseHitlCompleted | undefined,
  patch?: Partial<ReverseHitlCompleted>,
): ReverseHitlCompleted {
  const base = prev || EMPTY_HITL_COMPLETED;
  if (!patch) return base;
  return {
    r2: Boolean(base.r2 || patch.r2),
    r3: Boolean(base.r3 || patch.r3),
    r5: Boolean(base.r5 || patch.r5),
  };
}

export type ReverseJobView = {
  nodeName: string;
  verb: string;
  formId: string;
  loading: boolean;
  error: string;
  jobId: string;
  status: string;
  phase: string;
  message: string;
  flowNotice: string;
  compareNotice: string;
  blockers: string[];
  adjudication: ReverseAdjudication | null;
  goldVerify: ReverseGoldVerify | null;
  liveVerify: ReverseLiveVerify | null;
  capabilityPath: string;
  capabilityId: string;
  layout: Record<string, unknown> | null;
  /** 证据目录（Job payload.evidence_dir；只读展示，不扫盘） */
  evidenceDir: string;
  /** 实时节点进度（排队→取证→绑定→核对→策略） */
  progress: ReverseProgressStep[];
  progressCurrent: string;
  progressMessage: string;
  /** 人确按钮完成锁（会话态，非后端字段） */
  hitlCompleted: ReverseHitlCompleted;
};

export const BLOCKER_ZH: Record<string, string> = {
  missing_matched_har: "主粮里没有本功能的录包",
  gold_suite_lt_3: "黄金样例不足（须真实查询回包或节点样例，验证期门禁 ≥2，不编造）",
  gold_suite_lt_min: "黄金样例不足（须真实查询回包或节点样例，验证期门禁 ≥2，不编造）",
  gold_verify_not_run: "自动核对未通过，还没写成执行策略",
  flow_not_reverified: "流程图已驳回或核查未通过，这次没有带入",
  field_keys_mismatch: "录包字段和对照不一致",
  banned_form_id: "拆到了禁止的表单",
  chain_evidence_unbound: "主粮没有本 FormId 的录包，自动绑定失败",
  rea_cli_absent: "本机没有 rea（策略可为草稿）",
  rea_not_configured: "本机没有可用的 rea",
  rea_install_needed: "请安装 rea：npm install -g rea-agents",
  rea_scenario_failed: "REA 场景执行失败（常见：npx 缓存冲突或未登录）",
  cdp_not_running: "调试 Chrome 未能自动拉起",
  chrome_missing: "本机未找到 Chrome",
  chrome_launch_failed: "自动启动 Chrome 失败",
  cdp_wait_timeout: "Chrome 已启动但 CDP 未就绪",
  cdp_capture_failed: "开单取证失败",
  cdp_proxy_blocked: "本机 CDP 被系统代理拦截（已改为直连，请再点逆向）",
  auto_login_failed: "自动登录失败（已改为手动登录：在调试 Chrome 登录后再点逆向）",
  manual_login_timeout: "等待手动登录超时（请在调试 Chrome 登录进控制台后再点逆向）",
  form_open_requires_cdp: "开单需要调试 Chrome CDP",
  chrome_or_cdp_required: "未找到 Chrome，且 CDP 不可用",
  scenario_disabled: "受控取证已在设置中关闭",
  missing_web_secret: "项目缺少 Web 凭证",
  form_id_absent_in_capture: "取证录包里没有本 FormId",
  endpoint_mismatch: "录包端点和对照不一致",
  endpoint_missing_in_gold: "对照缺少端点",
  form_id_mismatch: "录包 FormId 和对照不一致",
  chain_evidence_unreadable: "自动绑定的材料读不了",
  rea_not_confirmed: "REA 检查录包未通过",
  rea_env_unavailable: "REA 本机环境受限（非录包内容问题）",
  awaiting_gold_verify_r3: "真源已确认，可点下方「推进黄金门禁」",
  awaiting_r5_code_and_live_verify: "能力草稿已落盘；可点下方「R5 代码包与字段核验」",
  awaiting_r6_publish_or_agent: "R5 功能包已就绪；AI 对接/发布属 R6",
};

type NextStep = { title: string; how: string; to?: string };

export function nextSteps(blockers: string[], verb: string, compareNotice: string): NextStep[] {
  const steps: NextStep[] = [];
  const seen = new Set<string>();
  const add = (key: string, step: NextStep) => {
    if (seen.has(key)) return;
    seen.add(key);
    steps.push(step);
  };

  for (const code of blockers) {
    if (code === "rea_install_needed" || code === "rea_not_configured") {
      add("install_rea", {
        title: "安装 rea 后直接再点逆向",
        how:
          "终端执行：npm install -g rea-agents\n" +
          "装好后不用手填路径，再点一次「逆向」即可（平台会自动识别）。\n" +
          "若已用调试 Chrome（--remote-debugging-port=9222）并登录目标系统，也可只靠 CDP 开单。",
        to: "/settings/rea",
      });
    }
    if (
      code === "cdp_not_running" ||
      code === "chrome_missing" ||
      code === "chrome_launch_failed" ||
      code === "cdp_wait_timeout"
    ) {
      add("chrome_boot", {
        title: "自动拉起 Chrome 失败",
        how: "平台本应自己启动调试 Chrome。请确认已安装 Google Chrome，再到「本地 REA」点「重新识别并检测」后重试逆向。",
        to: "/settings/rea",
      });
    }
    if (code === "cdp_proxy_blocked") {
      add("proxy", {
        title: "再点一次逆向（已改为直连本机 CDP）",
        how: "刚才失败是因为系统 SOCKS/HTTP 代理拦了本机调试端口。平台已绕过代理直连 9222，直接再点「逆向」即可。",
        to: "/settings/rea",
      });
    }
    if (code === "auto_login_failed" || code === "manual_login_timeout") {
      add("manual_login", {
        title: "在调试 Chrome 里手动登录后再继续",
        how:
          "平台会拉起调试 Chrome 并打开项目地址，不再自动填账密。\n" +
          "请在弹出的 Chrome 窗口完成登录（含身份/数据中心），进入控制台后：\n" +
          "· 若本轮还在等：登录成功会自动继续取证；\n" +
          "· 若已超时：直接再点一次「逆向」即可（已登录会话会接着开单）。",
        to: "/settings/rea",
      });
    }
    if (
      code === "cdp_capture_failed" ||
      code === "form_id_absent_in_capture" ||
      code === "form_open_requires_cdp" ||
      code === "rea_scenario_failed"
    ) {
      add("cdp_retry", {
        title: "再点一次逆向",
        how: "平台会自动开 Chrome、用项目账密登录并开本功能。若仍失败，再到「本地 REA」看选择器。",
        to: "/settings/rea",
      });
    }
    if (code === "chrome_or_cdp_required" || code === "scenario_disabled") {
      add("rea_settings", {
        title: "环境未就绪",
        how: "打开「本地 REA」看自动识别结果；或安装 Chrome / 打开受控取证开关。",
        to: "/settings/rea",
      });
    }
    if (code === "chain_evidence_unbound" || code === "missing_matched_har") {
      add("capture", {
        title: "再点一次逆向（自动取证）",
        how:
          "平台会自动发现本机 rea/Chrome/CDP 并取证，一般不用手填。\n" +
          "若仍失败：安装 npm i -g rea-agents，或开调试 Chrome 9222 并登录后再点。\n" +
          "不要手写 chain.json。",
      });
    }
    if (
      code === "field_keys_mismatch" ||
      code === "form_id_mismatch" ||
      code === "endpoint_mismatch" ||
      code === "banned_form_id"
    ) {
      add("wrong_har", {
        title: "录包和本功能对不上（自动已尝试）",
        how:
          "平台已按 FormId 自动绑过主粮。请换一份真正打开本功能时抓到的录包放进 har/，再点「逆向」。",
      });
    }
    if (code === "gold_suite_lt_3" || code === "gold_suite_lt_min") {
      add("gold", {
        title: "样例不足（可选加强）",
        how:
          "执行策略若已写出，可先往下。若要过样例门：左侧「黄金样例 JSON」填 ≥2 条并「仅保存」，或在对照文件里备 ≥2 行 rows，再点「逆向」。",
      });
    }
    if (code === "rea_cli_absent") {
      add("rea", {
        title: "装 rea 可升确认（可选）",
        how: "本机安装 rea 后重跑逆向，策略从草稿升为 REA 确认。不装也能看自动写出的执行策略草稿。",
      });
    }
    if (code === "rea_env_unavailable") {
      add("rea_env", {
        title: "REA 本机环境受限（可选）",
        how:
          "录包内容对照可继续。这是 REA 进程清理/权限类故障，不是 FormId 对不上。可直接再点「推进黄金门禁」；修好本机权限后重跑逆向可升确认。",
      });
    }
    if (code === "rea_not_confirmed" || code === "rea_inspect_failed") {
      add("rea_fail", {
        title: "REA 未通过这份录包",
        how: "换一份本功能的录包，或检查 rea 对本 HAR 的输出是否含对照里的 FormId 与端点，再点「逆向」。",
      });
    }
    if (code === "flow_not_reverified") {
      add("flow", {
        title: "流程图",
        how: "左侧核查确认，或逆向弹窗选择不带这张图。不带图也可以继续。",
      });
    }
    if (code === "awaiting_gold_verify_r3") {
      add("r3_gate", {
        title: "黄金门禁（R3）",
        how:
          "真源已确认。请点下方「推进黄金门禁」：机器检查对照是否通过、黄金样例是否 ≥2 条真实回包（禁止编造）。过关后同请求写入能力草稿目录。",
      });
    }
    if (code === "awaiting_r5_code_and_live_verify") {
      add("r5_gate", {
        title: "代码包与字段核验（R5）",
        how:
          "草稿已落。请点下方「R5」：写入独立可执行功能包（MVC+sql+一键 init）并对黄金做核验。过关=功能包就绪；AI 对接属 R6。",
      });
    }
    if (code === "awaiting_r6_publish_or_agent") {
      add("r6_later", {
        title: "R5 已过（待 R6）",
        how: "代码包与字段核验已过。平台发布 / Agent 注册另开 R6；本抽屉不再假绿 succeeded。",
      });
    }
  }

  if (!steps.length && compareNotice) {
    steps.push({
      title: "本轮结果",
      how: compareNotice,
    });
  }
  return steps;
}

export function phaseZh(phase: string): string {
  if (phase === "r1_evidence_skeleton") return "R1 证据骨架";
  if (phase === "r2_adjudicated") return "R2 真源已确认";
  if (phase === "strategy_not_ready") return "执行策略未就绪";
  if (phase === "r3_gold_blocked") return "R3 黄金不足";
  if (phase === "r4_capability_draft") return "R4 能力草稿";
  if (phase === "r5_code_verified") return "R5 代码已核验";
  if (phase === "r5_blocked") return "R5 字段核验未过";
  return phase || "—";
}

export function statusZh(status: string): string {
  if (status === "needs_human") return "等人操作";
  if (status === "failed") return "失败";
  if (status === "running") return "进行中";
  return status || "—";
}

export function hintList(adj: ReverseAdjudication | null): string[] {
  const out: string[] = [];
  for (const item of adj?.banned_sources || []) {
    if (typeof item === "object" && item && item.hint) {
      out.push(String(item.hint));
    }
  }
  return out;
}

export function defaultFormId(view: ReverseJobView): string {
  const fromAdj =
    String(view.adjudication?.form_id || "").trim() ||
    String(view.adjudication?.candidate?.form_id || "").trim();
  return fromAdj || String(view.formId || "").trim();
}


export type ReverseJobUpdatePatch = {
  status: string;
  phase: string;
  message: string;
  blockers: string[];
  adjudication: ReverseAdjudication | null;
  compareNotice?: string;
  goldVerify?: ReverseGoldVerify | null;
  liveVerify?: ReverseLiveVerify | null;
  capabilityPath?: string;
  capabilityId?: string;
  layout?: Record<string, unknown> | null;
  evidenceDir?: string;
  /** 合并人确完成锁（只升不降；清零靠重新逆向） */
  hitlCompleted?: Partial<ReverseHitlCompleted>;
};

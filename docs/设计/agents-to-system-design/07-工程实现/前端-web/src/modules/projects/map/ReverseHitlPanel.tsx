/**
 * 逆向人确面板（R2/R3/R4/R5）：锁屏弹窗与侧栏抽屉共用，禁止再嵌一套抽屉壳。
 */
import { useEffect, useState } from "react";
import {
  Alert,
  Button,
  Checkbox,
  Chip,
  FormControlLabel,
  Stack,
  TextField,
  Typography,
} from "@mui/material";
import { Link as RouterLink } from "react-router-dom";
import { postJson } from "../../../platform/apiClient";
import {
  BLOCKER_ZH,
  defaultFormId,
  hintList,
  nextSteps,
  phaseZh,
  statusZh,
  type ReverseAdjudication,
  type ReverseGoldVerify,
  type ReverseJobUpdatePatch,
  type ReverseJobView,
  type ReverseLiveVerify,
} from "./reverseJobModel";

export type { ReverseJobUpdatePatch, ReverseJobView };

export default function ReverseHitlPanel(props: {
  view: ReverseJobView;
  onJobUpdated?: (patch: ReverseJobUpdatePatch) => void;
}) {
  const steps = nextSteps(props.view.blockers, props.view.verb, props.view.compareNotice);

  const authoritative = props.view.adjudication?.authoritative === true;
  const showR2Form =
    !!props.view.jobId &&
    !props.view.loading &&
    props.view.status !== "running" &&
    !props.view.error &&
    !authoritative &&
    (props.view.phase === "r1_evidence_skeleton" ||
      props.view.phase === "" ||
      props.view.adjudication?.authoritative == null);
  /** 与 advance API 对齐：authoritative 即可；失败相位仍可重试；已 r4 改文案可重推 */
  const showR3Gate =
    !!props.view.jobId &&
    !props.view.loading &&
    props.view.status !== "running" &&
    !props.view.error &&
    authoritative;
  const isR4 = props.view.phase === "r4_capability_draft";
  const isR5Verified = props.view.phase === "r5_code_verified";
  const isR5Blocked = props.view.phase === "r5_blocked";
  const hasCapabilityPath = Boolean(String(props.view.capabilityPath || "").trim());
  /** R4 §5：主=phase r4；辅=有 path 且相位已回退（不含已进入 R5 的相位） */
  const showR4Primary =
    isR4 && !props.view.loading && props.view.status !== "running" && !props.view.error;
  const showR4Fallback =
    hasCapabilityPath &&
    !isR4 &&
    !isR5Verified &&
    !isR5Blocked &&
    !props.view.loading &&
    props.view.status !== "running" &&
    !props.view.error;
  const showR4Panel = showR4Primary || showR4Fallback;
  const awaitingR5 = props.view.blockers.includes("awaiting_r5_code_and_live_verify");
  const showR5Gate =
    !!props.view.jobId &&
    !props.view.loading &&
    props.view.status !== "running" &&
    !props.view.error &&
    hasCapabilityPath &&
    (isR4 || isR5Blocked || isR5Verified || awaitingR5);
  const showR5Panel =
    (isR5Verified || isR5Blocked || Boolean(props.view.liveVerify)) &&
    !props.view.loading &&
    !props.view.error;
  const layout = props.view.layout;
  const adjFormId = String(props.view.adjudication?.form_id || "").trim();
  const hitlDone = props.view.hitlCompleted || { r2: false, r3: false, r5: false };
  // 会话锁 ∪ 已过关相位：成功即「已完成」；失败相位仍可点；清零靠「重新逆向」
  const r2Done = hitlDone.r2 || authoritative;
  const r3Done =
    hitlDone.r3 || isR4 || isR5Verified || isR5Blocked || awaitingR5;
  const r5Done = hitlDone.r5 || isR5Verified;

  const [formId, setFormId] = useState("");
  const [fieldKeysText, setFieldKeysText] = useState("");
  const [bannedText, setBannedText] = useState("");
  const [confirmAuth, setConfirmAuth] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [formError, setFormError] = useState("");
  const [advancing, setAdvancing] = useState(false);
  const [advanceError, setAdvanceError] = useState("");
  const [runningR5, setRunningR5] = useState(false);
  const [r5Error, setR5Error] = useState("");

  useEffect(() => {
    setFormId(defaultFormId(props.view));
    const keys = props.view.adjudication?.field_keys;
    setFieldKeysText(Array.isArray(keys) ? keys.join(", ") : "");
    setBannedText("");
    setConfirmAuth(false);
    setFormError("");
    setAdvanceError("");
    setR5Error("");
  }, [
    props.view.jobId,
    props.view.phase,
    props.view.formId,
    // 仅在权威态翻转时重置表单，避免父级每帧新对象刷掉输入
    authoritative,
  ]);

  const submitAdjudicate = async () => {
    const fid = formId.trim();
    if (!fid) {
      setFormError("FormId 不能为空（禁止命名猜测留下空白）");
      return;
    }
    if (!confirmAuth) {
      setFormError("请勾选：确认以上 FormId 为权威真源");
      return;
    }
    setSubmitting(true);
    setFormError("");
    try {
      const field_keys = fieldKeysText
        .split(/[,，\s]+/)
        .map((s) => s.trim())
        .filter(Boolean);
      const banned_sources = bannedText
        .split("\n")
        .map((s) => s.trim())
        .filter(Boolean);
      const r = await postJson<{
        status?: string;
        result?: Record<string, unknown>;
      }>(`/api/v1/projects/jobs/${props.view.jobId}/adjudicate`, {
        form_id: fid,
        field_keys,
        banned_sources,
        confirm_authoritative: true,
      });
      if (r.code !== "ARW_OK") {
        setFormError(`${r.code}: ${r.message}`);
        return;
      }
      const result = r.data?.result || {};
      const adjRaw = result.adjudication;
      const adjudication =
        adjRaw && typeof adjRaw === "object" ? (adjRaw as ReverseAdjudication) : null;
      props.onJobUpdated?.({
        status: String(r.data?.status || result.status || "needs_human"),
        phase: String(result.phase || "r2_adjudicated"),
        message: String(result.message || "真源已确认，仍为等人操作（非假绿）"),
        blockers: Array.isArray(result.blockers)
          ? (result.blockers as unknown[]).map((b) => String(b))
          : ["awaiting_gold_verify_r3"],
        adjudication,
        hitlCompleted: { r2: true },
      });
    } catch (e) {
      setFormError(e instanceof Error ? e.message : String(e));
    } finally {
      setSubmitting(false);
    }
  };

  const submitAdvance = async () => {
    setAdvancing(true);
    setAdvanceError("");
    try {
      const r = await postJson<{
        status?: string;
        result?: Record<string, unknown>;
      }>(`/api/v1/projects/jobs/${props.view.jobId}/advance`, {});
      if (r.code !== "ARW_OK") {
        setAdvanceError(`${r.code}: ${r.message}`);
        return;
      }
      const result = r.data?.result || {};
      const adjRaw = result.adjudication;
      const adjudication =
        adjRaw && typeof adjRaw === "object"
          ? (adjRaw as ReverseAdjudication)
          : props.view.adjudication;
      const gvRaw = result.gold_verify;
      const goldVerify =
        gvRaw && typeof gvRaw === "object" ? (gvRaw as ReverseGoldVerify) : null;
      const layoutRaw = result.layout;
      const layout =
        layoutRaw && typeof layoutRaw === "object"
          ? (layoutRaw as Record<string, unknown>)
          : null;
      const phase = String(result.phase || "");
      const blockers = Array.isArray(result.blockers)
        ? (result.blockers as unknown[]).map((b) => String(b))
        : [];
      let message = String(result.message || "");
      if (!message) {
        if (phase === "strategy_not_ready") message = "对照未过，未写能力草稿";
        else if (phase === "r3_gold_blocked") message = "黄金样例条数不足，未写能力草稿";
        else if (phase === "r4_capability_draft") message = "已过黄金门禁，能力草稿已落盘（仍等人操作）";
        else message = "黄金门禁已执行";
      }
      // 仅门禁过关才锁死；对照未过 / 金样不足可继续点
      const r3Ok = phase === "r4_capability_draft";
      if (!r3Ok) {
        // ARW_OK 但未过关时也必须红字提示，避免「点了没反应」
        setAdvanceError(
          blockers.length
            ? `${message}（${blockers.join(" · ")}）`
            : message,
        );
      }
      props.onJobUpdated?.({
        status: String(r.data?.status || result.status || "needs_human"),
        phase,
        message,
        blockers,
        adjudication,
        goldVerify,
        // 失败回退时 payload 仍保留 path/layout；勿用空串抹掉
        capabilityPath:
          result.capability_path != null
            ? String(result.capability_path)
            : props.view.capabilityPath,
        layout:
          layout ??
          (phase === "r4_capability_draft" ? null : props.view.layout),
        evidenceDir:
          result.evidence_dir != null
            ? String(result.evidence_dir)
            : props.view.evidenceDir,
        ...(r3Ok ? { hitlCompleted: { r3: true } } : {}),
      });
    } catch (e) {
      setAdvanceError(e instanceof Error ? e.message : String(e));
    } finally {
      setAdvancing(false);
    }
  };

  const submitR5 = async () => {
    setRunningR5(true);
    setR5Error("");
    try {
      const r = await postJson<{
        status?: string;
        result?: Record<string, unknown>;
      }>(`/api/v1/projects/jobs/${props.view.jobId}/r5`, {});
      if (r.code !== "ARW_OK") {
        setR5Error(`${r.code}: ${r.message}`);
        return;
      }
      const result = r.data?.result || {};
      const adjRaw = result.adjudication;
      const adjudication =
        adjRaw && typeof adjRaw === "object"
          ? (adjRaw as ReverseAdjudication)
          : props.view.adjudication;
      const gvRaw = result.gold_verify;
      const goldVerify =
        gvRaw && typeof gvRaw === "object"
          ? (gvRaw as ReverseGoldVerify)
          : props.view.goldVerify;
      const lvRaw = result.live_verify;
      const liveVerify =
        lvRaw && typeof lvRaw === "object" ? (lvRaw as ReverseLiveVerify) : null;
      const layoutRaw = result.layout;
      const layout =
        layoutRaw && typeof layoutRaw === "object"
          ? (layoutRaw as Record<string, unknown>)
          : props.view.layout;
      const phase = String(result.phase || "");
      let message = String(result.message || "");
      if (!message) {
        if (phase === "r5_code_verified") message = "R5 功能包已就绪（待 R6 AI 对接）";
        else if (phase === "r5_blocked") message = "R5 核验未过（禁假绿）";
        else message = "R5 已执行";
      }
      // 仅字段核验通过才锁死；r5_blocked 可继续点
      const r5Ok = phase === "r5_code_verified";
      if (phase === "r5_blocked" && liveVerify) {
        const ga = String(liveVerify.gold_align || "");
        const rs = Array.isArray(liveVerify.reasons)
          ? liveVerify.reasons.map(String).join("；")
          : "";
        setR5Error(ga ? `${ga}${rs ? ` · ${rs}` : ""}` : rs || "R5 核验未过");
      }
      props.onJobUpdated?.({
        status: String(r.data?.status || result.status || "needs_human"),
        phase,
        message,
        blockers: Array.isArray(result.blockers)
          ? (result.blockers as unknown[]).map((b) => String(b))
          : [],
        adjudication,
        goldVerify,
        liveVerify,
        capabilityPath:
          result.capability_path != null
            ? String(result.capability_path)
            : props.view.capabilityPath,
        capabilityId:
          result.capability_id != null
            ? String(result.capability_id)
            : props.view.capabilityId,
        layout,
        evidenceDir:
          result.evidence_dir != null
            ? String(result.evidence_dir)
            : props.view.evidenceDir,
        ...(r5Ok ? { hitlCompleted: { r5: true } } : {}),
      });
    } catch (e) {
      setR5Error(e instanceof Error ? e.message : String(e));
    } finally {
      setRunningR5(false);
    }
  };


  const hints = hintList(props.view.adjudication);

  const ready =
    !!props.view.jobId &&
    !props.view.loading &&
    props.view.status !== "running" &&
    !props.view.error;

  if (!ready) {
    return null;
  }

  return (
<Stack spacing={1.5}>
  <Stack direction="row" spacing={1} flexWrap="wrap">
    <Chip size="small" label={statusZh(props.view.status)} />
    <Chip size="small" variant="outlined" label={phaseZh(props.view.phase)} />
  </Stack>
  {props.view.message ? (
    <Alert severity="info" sx={{ whiteSpace: "pre-wrap" }}>
      {props.view.message}
    </Alert>
  ) : null}
  {props.view.flowNotice ? (
    <Stack spacing={0.5}>
      <Typography variant="subtitle2">流程图</Typography>
      <Typography variant="body2">{props.view.flowNotice}</Typography>
    </Stack>
  ) : null}
  {props.view.compareNotice ? (
    <Stack spacing={0.5}>
      <Typography variant="subtitle2">自动核对</Typography>
      <Typography variant="body2">{props.view.compareNotice}</Typography>
    </Stack>
  ) : null}
  {props.view.blockers.length ? (
    <Stack spacing={0.5}>
      <Typography variant="subtitle2">待处理</Typography>
      {props.view.blockers.map((item) => (
        <Typography key={item} variant="body2">
          {BLOCKER_ZH[item] || item}
        </Typography>
      ))}
    </Stack>
  ) : null}

  {showR2Form ? (
    <Stack spacing={1.25} sx={{ pt: 0.5 }}>
      <Typography variant="subtitle2">真源确认（R2）</Typography>
      <Alert severity="warning" sx={{ whiteSpace: "pre-wrap" }}>
        <Typography variant="body2" fontWeight={700} gutterBottom>
          这一步在钉：哪个 FormId 才是「{props.view.verb || "本功能"}」的查询真源
        </Typography>
        <Typography variant="body2" component="div">
          <strong>为什么重要：</strong>
          确认后会写进能力草稿。菜单能打开 ≠ 业务对；搞错会把易混单（如「最新价」冒充「成交价」）锁死进后续步骤。
          {"\n\n"}
          <strong>上面预填的只是候选：</strong>
          来自菜单/待命包，系统不会自动当成权威。
          {"\n\n"}
          <strong>去哪核实（按这个做）：</strong>
          {"\n"}
          1. 打开目标系统，用下面 FormId 进对应单据/列表，按本功能动词真正查一笔数据；
          {"\n"}
          2. 对照本抽屉「自动核对」结论，以及证据目录里的执行策略 / 黄金样例是否同口径；
          {"\n"}
          3. 若有易混说明：确认那个易混功能的 FormId，填进「禁用来源」，避免以后再绑错。
        </Typography>
      </Alert>
      <Typography variant="body2" color="text.secondary">
        系统候选 FormId：
        {String(props.view.adjudication?.candidate?.form_id || props.view.formId || "（空）")}
      </Typography>
      {hints.length ? (
        <Stack spacing={0.25}>
          <Typography variant="caption" color="text.secondary">
            易混提醒（只读；若已知对方 FormId，请写到下方「禁用来源」）
          </Typography>
          {hints.map((h) => (
            <Typography key={h} variant="body2">
              · {h}
            </Typography>
          ))}
        </Stack>
      ) : null}
                      <TextField
                        size="small"
                        label="权威 FormId（你核定后的真源）"
                        helperText="在目标系统里能查出本业务数据的那个单据/列表 FormId，不要凭名字猜"
                        value={formId}
                        onChange={(e) => setFormId(e.target.value)}
                        disabled={submitting || r2Done}
                        fullWidth
                      />
                      <TextField
                        size="small"
                        label="关键字段 FieldKeys（可空）"
                        helperText="本能力要对齐的字段，逗号分隔；暂不清可留空，后续再补"
                        value={fieldKeysText}
                        onChange={(e) => setFieldKeysText(e.target.value)}
                        disabled={submitting || r2Done}
                        fullWidth
                      />
                      <TextField
                        size="small"
                        label="禁用来源（每行一个 FormId 或明确名称）"
                        helperText="容易搞混、但不能当本能力真源的项；没有可留空"
                        value={bannedText}
                        onChange={(e) => setBannedText(e.target.value)}
                        disabled={submitting || r2Done}
                        fullWidth
                        multiline
                        minRows={2}
                      />
                      <FormControlLabel
                        control={
                          <Checkbox
                            checked={confirmAuth}
                            onChange={(e) => setConfirmAuth(e.target.checked)}
                            disabled={submitting || r2Done}
                          />
                        }
                        label="我已按上面方式核实：此 FormId 就是本功能权威真源（禁止未核实就猜）"
                      />
                      {formError ? <Alert severity="error">{formError}</Alert> : null}
                      <Button
                        variant="contained"
                        color={r2Done ? "success" : "primary"}
                        onClick={() => void submitAdjudicate()}
                        disabled={submitting || r2Done}
                      >
                        {submitting ? "提交中…" : r2Done ? "已完成" : "确认真源并写入"}
                      </Button>
    </Stack>
  ) : null}

  {authoritative ? (
    <Stack spacing={1}>
      <Alert severity="success" sx={{ whiteSpace: "pre-wrap" }}>
        真源已确认。FormId：
        {String(
          props.view.adjudication?.form_id ||
            props.view.adjudication?.candidate?.form_id ||
            "—",
        )}
        。状态仍为「等人操作」。请确认该 FormId 与自动核对 / 对照
        expect_form_id 同口径后再推进黄金门禁。
      </Alert>
      {r2Done ? (
        <Button variant="contained" color="success" disabled>
          真源确认 · 已完成
        </Button>
      ) : null}
    </Stack>
  ) : null}

  {showR3Gate ? (
    <Stack spacing={1.25} sx={{ pt: 0.5 }}>
      <Typography variant="subtitle2">黄金门禁（R3）</Typography>
      <Alert severity="info" sx={{ whiteSpace: "pre-wrap" }}>
        <Typography variant="body2" component="div">
          <strong>机器检查：</strong>
          证据里对照是否通过（compare.ok）+ 黄金样例是否 ≥2 条真实回包（只数条；禁止编造）。
          {"\n"}
          <strong>为何重要：</strong>
          过关才会写能力目录草稿；不够就停，防假绿。真源已确认 ≠ 对照已过。
          {"\n"}
          <strong>去哪补：</strong>
          目标系统备出可查行 → 再点「逆向」抽 samples；或节点填已核实真样例后再推进。
          {"\n"}
          点一次会在同请求里做门禁；过关则直接落 R4 草稿目录（本步不做代码 / live 回放）。
        </Typography>
      </Alert>
      {props.view.goldVerify ? (
        <Typography variant="body2" color="text.secondary">
          上次核验：样例 {String(props.view.goldVerify.sample_count ?? "—")} /
          下限 {String(props.view.goldVerify.required_min ?? "—")}；
          {props.view.goldVerify.ok ? "条数已够" : "条数未够"}
          {props.view.goldVerify.note
            ? `（${String(props.view.goldVerify.note)}）`
            : ""}
        </Typography>
      ) : null}
      {!showR4Panel && props.view.capabilityPath ? (
        <Typography variant="body2" sx={{ wordBreak: "break-all" }}>
          能力路径：{props.view.capabilityPath}
        </Typography>
      ) : null}
      {!r3Done && (isR4 || showR4Fallback) ? (
        <Typography variant="caption" color="text.secondary">
          未过关时可再推进；过关后按钮锁定为已完成，需「重新逆向」才解锁。
        </Typography>
      ) : null}
      {advanceError ? <Alert severity="error">{advanceError}</Alert> : null}
      <Button
        variant="contained"
        color={r3Done ? "success" : "primary"}
        onClick={() => void submitAdvance()}
        disabled={advancing || submitting || r3Done}
      >
        {advancing ? "推进中…" : r3Done ? "已完成" : "推进黄金门禁"}
      </Button>
    </Stack>
  ) : null}

  {showR4Panel ? (
    <Stack
      spacing={1.25}
      sx={{
        pt: 1.5,
        mt: 0.5,
        borderTop: "1px solid",
        borderColor: "divider",
      }}
    >
      <Typography variant="subtitle2">能力草稿（R4）</Typography>
      {showR4Fallback ? (
        <Alert severity="warning" sx={{ whiteSpace: "pre-wrap" }}>
          相位已回退为「{phaseZh(props.view.phase)}」，不在 R4 正常态。
          磁盘上的能力草稿可能仍在；请先处理上方黄金门禁，再核对路径。
          {"\n"}
          草稿 ≠ 可跑能力（无业务实现 / 无 live 回放）。
        </Alert>
      ) : (
        <Alert severity="success" sx={{ whiteSpace: "pre-wrap" }}>
          已按功能地图层级写入能力草稿（status=draft）。
          {"\n"}
          <strong>草稿 ≠ 可跑：</strong>
          仅登记契约与空代码位；请继续下方 R5 写入「代码包/」并做字段核验。
        </Alert>
      )}
      <Typography variant="body2">
        地图路径：
        {String(layout?.root || "项目组")} / {String(layout?.project || "—")} /{" "}
        {String(layout?.module || "—")} / {String(layout?.function || "—")}
      </Typography>
      {layout?.repo_relative ? (
        <Typography variant="body2" sx={{ wordBreak: "break-all" }} color="text.secondary">
          相对路径：{String(layout.repo_relative)}
        </Typography>
      ) : null}
      <Typography variant="body2" sx={{ wordBreak: "break-all" }}>
        能力路径：{props.view.capabilityPath}
      </Typography>
      <Typography variant="body2">
        FormId（adjudication）：{adjFormId || "—"}
      </Typography>
      <Typography variant="body2" color="text.secondary">
        黄金样例：{String(props.view.goldVerify?.sample_count ?? "—")} / 下限{" "}
        {String(props.view.goldVerify?.required_min ?? "—")}
        {props.view.goldVerify
          ? props.view.goldVerify.ok
            ? "（条数已够）"
            : "（条数未够）"
          : ""}
      </Typography>
      {props.view.evidenceDir ? (
        <Typography variant="body2" sx={{ wordBreak: "break-all" }} color="text.secondary">
          证据目录：{props.view.evidenceDir}
        </Typography>
      ) : null}
    </Stack>
  ) : null}

  {showR5Gate ? (
    <Stack
      spacing={1.25}
      sx={{
        pt: 1.5,
        mt: 0.5,
        borderTop: "1px solid",
        borderColor: "divider",
      }}
    >
      <Typography variant="subtitle2">代码包与字段核验（R5）</Typography>
      <Alert severity="info" sx={{ whiteSpace: "pre-wrap" }}>
        <Typography variant="body2" component="div">
          <strong>本步：</strong>
          契约桥 → 写出独立可执行「R5/代码包/」（MVC+sql+一键 init）→ local_db/真 live 对齐黄金。
          {"\n"}
          <strong>真源：</strong>
          只写「R5/代码包/」，不写 pool/；仓顶目录名写死「项目组」。AI 对接属 R6。
          {"\n"}
          <strong>禁假绿：</strong>
          即使核验通过仍为「等人操作」；ExecuteBillQuery 真 live 在线另扩，本切片不假称已查目标系统。
        </Typography>
      </Alert>
      {showR5Panel ? (
        <Stack spacing={0.75}>
          <Typography variant="body2">
            相位：{phaseZh(props.view.phase)}
            {props.view.capabilityId
              ? ` · capability_id=${props.view.capabilityId}`
              : ""}
          </Typography>
                          {props.view.liveVerify ? (
                            <Typography variant="body2" color="text.secondary" sx={{ whiteSpace: "pre-wrap" }}>
                              {String(props.view.liveVerify.mode || "") === "live_execute_bill_query"
                                ? "真 live 核验："
                                : String(props.view.liveVerify.mode || "") === "local_db_contract" ||
                                    String(props.view.liveVerify.mode || "") === "offline_contract"
                                  ? "功能包 local_db 核验："
                                  : "字段核验："}
                              {props.view.liveVerify.ok ? "通过" : "未过"}
                              {props.view.liveVerify.gold_align
                                ? ` · gold_align=${String(props.view.liveVerify.gold_align)}`
                                : ""}
                              {props.view.liveVerify.mode
                                ? ` · mode=${String(props.view.liveVerify.mode)}`
                                : ""}
                              {" · 可用 "}
                              {String(
                                props.view.liveVerify.usable_sample_count ??
                                  props.view.liveVerify.sample_count ??
                                  "—",
                              )}
                              {" / 库行 "}
                              {String(props.view.liveVerify.library_row_count ?? "—")}
                              {" / 跳过 "}
                              {Array.isArray(props.view.liveVerify.skipped_unnormalizable)
                                ? String(props.view.liveVerify.skipped_unnormalizable.length)
                                : "—"}
                              {props.view.liveVerify.checked_at
                                ? `\nchecked_at=${String(props.view.liveVerify.checked_at)}`
                                : ""}
                              {props.view.liveVerify.gold_align === "soft_pass"
                                ? "\n说明：已跳过不可规范化样例；非整单失败。"
                                : ""}
                              {Array.isArray(props.view.liveVerify.reasons) &&
                              props.view.liveVerify.reasons.length
                                ? `\n原因：${props.view.liveVerify.reasons.map(String).join("；")}`
                                : ""}
                            </Typography>
                          ) : null}
        </Stack>
      ) : null}
      {r5Error ? <Alert severity="error">{r5Error}</Alert> : null}
      <Button
        variant="contained"
        color={r5Done ? "success" : "primary"}
        onClick={() => void submitR5()}
        disabled={runningR5 || advancing || submitting || r5Done}
      >
        {runningR5
          ? "R5 执行中…"
          : r5Done
            ? "已完成"
            : isR5Blocked
              ? "重试 R5 核验"
              : "R5 代码包与字段核验"}
      </Button>
    </Stack>
  ) : null}

  {steps.length ? (
    <Stack spacing={1}>
      <Typography variant="subtitle2">下一步</Typography>
      {steps.map((step) => (
        <Stack key={step.title} spacing={0.5}>
          <Typography variant="body2" fontWeight={700}>
            {step.title}
          </Typography>
          <Typography variant="body2" sx={{ whiteSpace: "pre-wrap" }}>
            {step.how}
          </Typography>
          {step.to ? (
            <Button
              size="small"
              component={RouterLink}
              to={step.to}
              variant="outlined"
              sx={{ alignSelf: "flex-start" }}
            >
              打开本地 REA 设置
            </Button>
          ) : null}
        </Stack>
      ))}
    </Stack>
  ) : null}
  <Typography variant="caption" color="text.secondary" sx={{ wordBreak: "break-all" }}>
    Job {props.view.jobId}
  </Typography>
</Stack>
  );
}

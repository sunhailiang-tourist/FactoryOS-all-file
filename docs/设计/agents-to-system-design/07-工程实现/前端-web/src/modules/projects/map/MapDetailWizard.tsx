/**
 * 功能详情向导：整页按原顺序铺满宽度；档案卡内分栏，流程图保持内容高度。
 * 业务流：按核查/元数据渲染 UML 式流程图；点选叠加编辑；可增删节点。
 * 关联：架构落地-优化步骤-业务流A方案-描述输入与AI建议映射.md
 * 禁止万能抽象三问独占；确认必须绑本卡证据。
 */
import { useMemo, useState } from "react";
import {
  Accordion,
  AccordionDetails,
  AccordionSummary,
  Alert,
  Box,
  Button,
  Checkbox,
  Chip,
  FormControlLabel,
  Stack,
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableRow,
  TextField,
  Typography,
} from "@mui/material";
import { explainStructureReason, gradePlain, lifePlain } from "./reasonMap";
import { BusinessFlowDiagram, type BusinessFlow } from "./BusinessFlowDiagram";

export type DetailNode = {
  id: string;
  name: string;
  path: string;
  status: string;
  lifecycle?: string;
  sop_grade?: string;
  closed_loop: boolean;
  verb: string;
  confuse_with: string;
  gold_samples: unknown[];
  inputs: Record<string, unknown>;
  structure?: Record<string, unknown>;
  provenance?: Record<string, unknown>;
};

export type DetailDraft = {
  closed_loop: boolean;
  verb: string;
  confuse_with: string;
  goldText: string;
};

type Profile = {
  schema?: string;
  identity?: {
    menu_name?: string;
    object_name?: string;
    form_id?: string;
    path?: string;
  };
  classify?: {
    kind?: string;
    label_zh?: string;
    evidence?: string[];
  };
  structure?: {
    main_table?: string;
    entry_tables?: string[];
    physical_table_ok?: boolean;
    tables_sampled?: string[];
  };
  fields?: Array<{ key?: string; name?: string }>;
  ops?: Array<{ id?: string; name?: string }>;
  blurb?: {
    text?: string;
    evidence_refs?: string[];
    mode?: string;
  };
  human_gate?: { questions?: string[] };
  provenance?: { note?: string; sources?: string[] };
  business_flow?: BusinessFlow;
};

function isSopOpenable(g?: string) {
  return g === "sop_ready" || g === "rea_reachable";
}

/** 详情页正文偏小，统一抬到接近 17px，说明文字不再用 12px */
const detailTypeSx = {
  width: "100%",
  "& .MuiTypography-body1": { fontSize: "1.125rem", lineHeight: 1.7 },
  "& .MuiTypography-body2": { fontSize: "1.0625rem", lineHeight: 1.65 },
  "& .MuiTypography-caption": { fontSize: "1rem", lineHeight: 1.6 },
  "& .MuiTypography-h5": { fontSize: "1.75rem" },
  "& .MuiFormHelperText-root": { fontSize: "1rem", lineHeight: 1.55, mt: 0.75 },
  "& .MuiInputBase-root": { fontSize: "1.0625rem" },
  "& .MuiInputLabel-root": { fontSize: "1.05rem" },
  "& .MuiFormControlLabel-label": { fontSize: "1.0625rem", lineHeight: 1.55 },
  "& .MuiChip-label": { fontSize: "0.95rem" },
  "& .MuiAlert-message": { fontSize: "1.0625rem" },
  "& .MuiButton-root": { fontSize: "1.05rem" },
  "& .MuiTableCell-root": { fontSize: "1.0625rem", lineHeight: 1.55 },
  "& .MuiTableCell-head": { fontWeight: 800 },
  "& li": { fontSize: "1.0625rem", lineHeight: 1.7 },
} as const;

function readProfile(structure?: Record<string, unknown>): Profile | null {
  const p = structure?.profile;
  if (!p || typeof p !== "object") return null;
  return p as Profile;
}

type Props = {
  projectId: string;
  node: DetailNode;
  draft: DetailDraft;
  onDraft: (p: Partial<DetailDraft>) => void;
  onSaveOnly: () => Promise<void>;
  onSaveAndStandby: () => Promise<void>;
  onReverse: () => Promise<void>;
  onBackToList: () => void;
  onRefreshNode: () => Promise<void>;
  busy?: boolean;
};

function ProfileCard({
  node,
  profile,
  formId,
}: {
  node: DetailNode;
  profile: Profile | null;
  formId: string;
}) {
  const identity = profile?.identity;
  const classify = profile?.classify;
  const st = profile?.structure;
  const fields = profile?.fields || [];
  const ops = profile?.ops || [];
  const mainTable =
    st?.main_table ||
    String((node.structure as { main_table?: string } | undefined)?.main_table || "") ||
    "—";
  const physOk =
    st?.physical_table_ok ??
    Boolean((node.structure as { physical_table_ok?: boolean } | undefined)?.physical_table_ok) ??
    Boolean((node.structure as { ok?: boolean } | undefined)?.ok);

  const title = identity?.object_name || identity?.menu_name || node.name;
  const kind = classify?.kind || "";
  const formCode = identity?.form_id || formId || "无";
  const commonGates = [
    {
      expect: "要符合",
      title: "只打开这一个菜单，就能把事办完",
      detail: "办事的人不用再去点同一个模块里的其它菜单",
    },
    {
      expect: "要符合",
      title: "你能用一句白话讲清它干什么",
      detail: "拿来什么，在这里做什么，最后得到什么",
    },
  ];
  const gateItems =
    kind === "bill"
      ? [
          ...commonGates,
          {
            expect: "要符合",
            title: "这是一张自己能保存的单据",
            detail: "不是挂在别的单据下面、自己不能保存的附页",
          },
        ]
      : kind === "setting"
        ? [
            ...commonGates,
            {
              expect: "碰到就别勾",
              title: "如果它主要是改设置、管权限",
              detail: "这种不要勾下面的确认，也不要拿去逆向",
            },
          ]
        : kind === "report"
          ? [
              ...commonGates,
              {
                expect: "碰到就别勾",
                title: "如果它主要是看报表",
                detail: "只看、不办事的，不要勾下面的确认",
              },
            ]
          : [
              ...commonGates,
              {
                expect: "碰到就别勾",
                title: "如果它主要是改设置、管权限、导入导出，或只看报表",
                detail: "是这些的话，不要勾下面的确认",
              },
            ];

  return (
    <Box
      sx={{
        p: 2.5,
        border: "1px solid",
        borderColor: "divider",
        borderRadius: 2,
        bgcolor: "background.paper",
      }}
    >
      <Stack
        direction={{ xs: "column", sm: "row" }}
        spacing={1.5}
        justifyContent="space-between"
        alignItems={{ sm: "flex-start" }}
        sx={{ mb: 2.5 }}
      >
        <Box>
          <Typography variant="body2" color="text.secondary">
            本功能档案
          </Typography>
          <Typography fontWeight={800} sx={{ fontSize: "1.5rem", lineHeight: 1.3 }}>
            {title}
          </Typography>
        </Box>
        <Stack direction="row" spacing={1} flexWrap="wrap" useFlexGap>
          <Chip
            color={kind && kind !== "unknown" ? "primary" : "default"}
            label={classify?.label_zh || "类型待定"}
            sx={{ cursor: "default" }}
          />
          <Chip color="success" variant="outlined" label={gradePlain(node.sop_grade)} sx={{ cursor: "default" }} />
        </Stack>
      </Stack>

      {!profile ? (
        <Typography color="warning.main" sx={{ mb: 2 }}>
          还没有档案。先点返回栏里的「功能重新预核」。
        </Typography>
      ) : null}

      <Box
        sx={{
          display: "grid",
          gridTemplateColumns: { xs: "1fr", md: "1fr 1fr 1.2fr" },
          columnGap: 3,
          rowGap: 2.5,
        }}
      >
        <Box>
          <Typography fontWeight={700} color="primary.main" sx={{ mb: 1 }}>
            是什么
          </Typography>
          <Fact label="菜单" value={identity?.menu_name || node.name} />
          <Fact label="对象" value={identity?.object_name || node.name} />
          <Fact label="编号" value={formCode} mono />
          <Fact label="路径" value={identity?.path || node.path || "—"} muted />
        </Box>

        <Box sx={{ borderLeft: { md: "1px solid" }, borderColor: "divider", pl: { md: 3 } }}>
          <Typography fontWeight={700} color="primary.main" sx={{ mb: 1 }}>
            结构
          </Typography>
          <Fact label="主表" value={mainTable} mono />
          <Fact label="库中有表" value={physOk ? "是" : "否 / 未确认"} />
          {(st?.entry_tables || []).length > 0 ? (
            <Box sx={{ mt: 1.25 }}>
              <Typography fontWeight={700} sx={{ mb: 0.75 }}>
                相关表
              </Typography>
              <Stack direction="row" spacing={0.75} flexWrap="wrap" useFlexGap>
                {(st?.entry_tables || []).map((name) => (
                  <Chip key={name} size="small" variant="outlined" label={name} sx={{ cursor: "default" }} />
                ))}
              </Stack>
            </Box>
          ) : null}
          {fields.length > 0 || ops.length > 0 ? (
            <SampleTable fields={fields} ops={ops} />
          ) : null}
        </Box>

        <Box sx={{ borderLeft: { md: "1px solid" }, borderColor: "divider", pl: { md: 3 } }}>
          <Typography fontWeight={700} color="primary.main" sx={{ mb: 0.5 }}>
            需要你确认
          </Typography>
          <Typography variant="body2" color="text.secondary" sx={{ mb: 1.25 }}>
            三句都符合，才勾页面下方的确认。有一句不符合，就不要勾。
          </Typography>
          <Stack spacing={1.25}>
            {gateItems.map((item) => (
              <Stack key={item.title} direction="row" spacing={1.25} alignItems="flex-start">
                <Box
                  sx={{
                    flexShrink: 0,
                    mt: 0.2,
                    px: 0.9,
                    py: 0.2,
                    borderRadius: 1,
                    fontWeight: 700,
                    fontSize: "0.95rem",
                    lineHeight: 1.6,
                    color: item.expect === "要符合" ? "success.dark" : "warning.dark",
                    bgcolor: item.expect === "要符合" ? "rgba(46, 125, 50, 0.12)" : "rgba(237, 108, 2, 0.14)",
                  }}
                >
                  {item.expect}
                </Box>
                <Box>
                  <Typography fontWeight={700}>{item.title}</Typography>
                  <Typography variant="body2" color="text.secondary">
                    {item.detail}
                  </Typography>
                </Box>
              </Stack>
            ))}
          </Stack>
        </Box>
      </Box>
    </Box>
  );
}

function FunctionHeading({
  name,
  grade,
  life,
  formId,
  path,
  gradeColor,
}: {
  name: string;
  grade?: string;
  life: string;
  formId: string;
  path: string;
  gradeColor: "success" | "warning";
}) {
  const labelSx = {
    fontWeight: 800,
    width: 132,
    bgcolor: "grey.50",
    color: "primary.main",
    whiteSpace: "nowrap",
    fontSize: "1.0625rem",
  } as const;
  return (
    <Box sx={{ mb: 2 }}>
      <Stack direction="row" spacing={2} alignItems="center" flexWrap="wrap" useFlexGap sx={{ mb: 1.25 }}>
        <Typography variant="h5" fontWeight={800}>
          {name}
        </Typography>
      </Stack>
      <Table size="medium" sx={{ maxWidth: 1080, border: "1px solid", borderColor: "divider" }}>
        <TableBody>
          <TableRow>
            <TableCell sx={labelSx}>预核</TableCell>
            <TableCell>
              <Chip size="small" color={gradeColor} label={gradePlain(grade)} sx={{ cursor: "default" }} />
            </TableCell>
            <TableCell sx={labelSx}>生命周期</TableCell>
            <TableCell>
              {life}
              <Typography component="span" variant="body2" color="text.secondary" sx={{ ml: 1 }}>
                只读
              </Typography>
            </TableCell>
          </TableRow>
          <TableRow>
            <TableCell sx={labelSx}>业务对象</TableCell>
            <TableCell sx={{ fontFamily: "ui-monospace, SFMono-Regular, Menlo, monospace", fontWeight: 700 }}>
              {formId || "—"}
            </TableCell>
            <TableCell sx={labelSx}>路径</TableCell>
            <TableCell>{path || "—"}</TableCell>
          </TableRow>
        </TableBody>
      </Table>
    </Box>
  );
}

function SampleTable({
  fields,
  ops,
}: {
  fields: Array<{ key?: string; name?: string }>;
  ops: Array<{ id?: string; name?: string }>;
}) {
  const fieldNames = fields.map((f) => f.name || f.key).filter(Boolean) as string[];
  const opNames = ops.map((o) => o.name || o.id).filter(Boolean) as string[];
  const rows = Math.max(fieldNames.length, opNames.length);
  const labelCell = {
    fontWeight: 800,
    width: 112,
    bgcolor: "grey.50",
    color: "primary.main",
    verticalAlign: "top",
    fontSize: "1.0625rem",
  } as const;
  return (
    <Box sx={{ mt: 1.5 }}>
      <Typography fontWeight={800} color="primary.main" sx={{ mb: 1, fontSize: "1.125rem" }}>
        抽样
      </Typography>
      <Table size="medium" sx={{ border: "1px solid", borderColor: "divider" }}>
        <TableHead>
          <TableRow>
            <TableCell sx={{ fontWeight: 700, bgcolor: "grey.100" }}>类别</TableCell>
            <TableCell sx={{ fontWeight: 700, bgcolor: "grey.100" }}>名称</TableCell>
          </TableRow>
        </TableHead>
        <TableBody>
          {fieldNames.map((name, i) => (
            <TableRow key={`f-${name}-${i}`}>
              {i === 0 ? (
                <TableCell rowSpan={fieldNames.length} sx={labelCell}>
                  字段
                </TableCell>
              ) : null}
              <TableCell sx={{ fontWeight: 700 }}>{name}</TableCell>
            </TableRow>
          ))}
          {opNames.map((name, i) => (
            <TableRow key={`o-${name}-${i}`}>
              {i === 0 ? (
                <TableCell rowSpan={opNames.length} sx={labelCell}>
                  按钮
                </TableCell>
              ) : null}
              <TableCell sx={{ fontWeight: 700 }}>{name}</TableCell>
            </TableRow>
          ))}
          {rows === 0 ? (
            <TableRow>
              <TableCell colSpan={2}>无</TableCell>
            </TableRow>
          ) : null}
        </TableBody>
      </Table>
    </Box>
  );
}

function Fact({
  label,
  value,
  mono,
  muted,
}: {
  label: string;
  value: string;
  mono?: boolean;
  muted?: boolean;
}) {
  return (
    <Stack direction="row" spacing={1.25} alignItems="baseline" sx={{ py: 0.4 }}>
      <Typography variant="body2" color="text.secondary" sx={{ width: 72, flexShrink: 0 }}>
        {label}
      </Typography>
      <Typography
        fontWeight={muted ? 500 : 700}
        color={muted ? "text.secondary" : "text.primary"}
        sx={{ wordBreak: "break-all", fontFamily: mono ? "ui-monospace, SFMono-Regular, Menlo, monospace" : undefined }}
      >
        {value}
      </Typography>
    </Stack>
  );
}

export default function MapDetailWizard(props: Props) {
  const { projectId, node, draft, onDraft, busy, onRefreshNode } = props;
  const openable = isSopOpenable(node.sop_grade);
  const isStandby = (node.lifecycle || "") === "standby";
  const isBlocked = (node.sop_grade || "") === "blocked";
  const formId = String(node.inputs?.form_id || "").trim();
  const reasonCode = String((node.structure as { reason?: string } | undefined)?.reason || "");
  const profile = readProfile(node.structure);

  const checks = useMemo(() => {
    const loopOk = !!draft.closed_loop;
    const verbOk = draft.verb.trim().length > 0;
    return {
      loopOk,
      verbOk,
      standbyOk: isStandby,
      canPrimary: openable && loopOk && verbOk && !isStandby,
    };
  }, [draft.closed_loop, draft.verb, isStandby, openable]);

  const missing: string[] = [];
  if (openable && !isStandby) {
    if (!checks.loopOk) missing.push("勾选「基于本档案卡确认标准能力」");
    if (!checks.verbOk) missing.push("填写能力动词");
    if (checks.loopOk && checks.verbOk) missing.push("点击「保存并升待命」");
  }

  const [localMsg, setLocalMsg] = useState("");

  if (isBlocked || !openable) {
    return (
      <Box sx={detailTypeSx}>
        <Alert severity="warning" sx={{ mb: 2 }}>
          <Typography fontWeight={700} gutterBottom>
            本页目标：看清阻断原因（当前不能升待命）
          </Typography>
          结构预核未通过时，不能进入「确认闭环 → 升待命」主路径，避免误操作。
        </Alert>
        <FunctionHeading
          name={node.name}
          grade={node.sop_grade}
          life={lifePlain(node.lifecycle)}
          formId={formId}
          path={node.path}
          gradeColor="warning"
        />
        <Alert severity="info" sx={{ mb: 2 }}>
          <Typography fontWeight={600}>阻断原因</Typography>
          <Typography variant="body2" sx={{ mt: 0.5 }}>
            {reasonCode ? `${reasonCode} — ${explainStructureReason(reasonCode)}` : "无 reason 码"}
          </Typography>
        </Alert>
        <Stack spacing={2}>
          <ProfileCard node={node} profile={profile} formId={formId} />
          <BusinessFlowDiagram
            projectId={projectId}
            nodeId={node.id}
            rootTitle={node.name}
            flow={profile?.business_flow}
            ops={profile?.ops}
            busy={busy}
            onRefreshNode={onRefreshNode}
          />
          <Button variant="contained" size="large" onClick={props.onBackToList} sx={{ alignSelf: "flex-start" }}>
            返回功能列表
          </Button>
          <Accordion>
            <AccordionSummary>
              <Typography variant="body2">▶ 技术证据（可选查看）</Typography>
            </AccordionSummary>
            <AccordionDetails>
              <Typography component="pre" variant="caption" sx={{ whiteSpace: "pre-wrap" }}>
                {JSON.stringify({ structure: node.structure, provenance: node.provenance }, null, 2)}
              </Typography>
            </AccordionDetails>
          </Accordion>
        </Stack>
      </Box>
    );
  }

  return (
    <Box sx={detailTypeSx}>
      <Box
        sx={{
          display: "grid",
          gridTemplateColumns: { xs: "1fr", md: "1.4fr 1fr" },
          gap: 2,
          mb: 2,
        }}
      >
        <Alert severity="info" sx={{ mb: 0 }}>
          <Typography fontWeight={700} gutterBottom>
            本页目标：确认「{node.name}」可独立开拆，并升为待命
          </Typography>
          <Typography variant="body2">
            先读档案卡，再勾确认。升待命后才能点逆向；将落证据骨架，缺 HAR/黄金时为 needs_human。
          </Typography>
        </Alert>

        <Alert severity={missing.length && !isStandby ? "warning" : "success"} sx={{ mb: 0 }}>
          <Typography fontWeight={600} gutterBottom>
            还差什么
          </Typography>
          {isStandby ? (
            <Typography variant="body2">已全部完成 · 状态：已待命</Typography>
          ) : (
            <Box component="ul" sx={{ m: 0, pl: 2 }}>
              <li style={{ opacity: checks.loopOk ? 0.45 : 1 }}>
                {checks.loopOk ? "✓" : "○"} 基于档案卡确认闭环
              </li>
              <li style={{ opacity: checks.verbOk ? 0.45 : 1 }}>
                {checks.verbOk ? "✓" : "○"} 填写能力动词
              </li>
              <li>○ 保存并升待命</li>
            </Box>
          )}
        </Alert>
      </Box>

      <FunctionHeading
        name={node.name}
        grade={node.sop_grade}
        life={lifePlain(node.lifecycle)}
        formId={formId}
        path={node.path}
        gradeColor="success"
      />

      {isStandby ? (
        <Alert severity="success" sx={{ mb: 2 }}>
          已升待命。可尝试「逆向」；若提示未实现，说明真逆向 Job 尚未接入（门禁预期）。
        </Alert>
      ) : null}

      <Stack spacing={2.5}>
        <ProfileCard node={node} profile={profile} formId={formId} />

        <BusinessFlowDiagram
          projectId={projectId}
          nodeId={node.id}
          rootTitle={node.name}
          flow={profile?.business_flow}
          ops={profile?.ops}
          busy={busy}
          onRefreshNode={onRefreshNode}
        />

        <Box>
          <FormControlLabel
            control={
              <Checkbox
                checked={draft.closed_loop}
                onChange={(e) => onDraft({ closed_loop: e.target.checked })}
                disabled={isStandby}
              />
            }
            label="基于本档案卡：我确认这是可独立使用的标准能力（必填）"
          />
          <Typography variant="caption" color="text.secondary" display="block" sx={{ pl: 4 }}>
            上面三句都符合，才勾这一项。
          </Typography>
        </Box>

        <Box>
          <Typography fontWeight={700} gutterBottom>
            能力动词（升待命必填）
          </Typography>
          <Typography variant="body2" color="text.secondary" sx={{ mb: 1 }}>
            不填不能点「保存并升待命」。这是一个英文词，会写进待命包。后面做逆向时，用它给这项能力起名，并用来对上 HAR 文件。它不描述业务步骤，例如 lookup_operator。
          </Typography>
          <TextField
            label="能力动词"
            value={draft.verb}
            onChange={(e) => onDraft({ verb: e.target.value })}
            fullWidth
            disabled={isStandby}
            required
          />
        </Box>

        <Box>
          <Typography fontWeight={700} gutterBottom>
            易混说明（可不填，不挡升待命）
          </Typography>
          <Typography variant="body2" color="text.secondary" sx={{ mb: 1 }}>
            写这个功能容易和哪个菜单搞混。有内容会抄进待命包和逆向笔记，提醒后面的人别用错。抓目录时机器可能已经写了一句分类说明，那不是易混对象，看不懂就改掉或清空。
          </Typography>
          <TextField
            label="易混说明"
            value={draft.confuse_with}
            onChange={(e) => onDraft({ confuse_with: e.target.value })}
            fullWidth
            multiline
            minRows={2}
            disabled={isStandby}
          />
        </Box>

        <Accordion>
          <AccordionSummary>
            <Typography variant="body2">▶ 可选：黄金样例 JSON（真逆向阶段再用）</Typography>
          </AccordionSummary>
          <AccordionDetails>
            <TextField
              value={draft.goldText}
              onChange={(e) => onDraft({ goldText: e.target.value })}
              fullWidth
              multiline
              minRows={4}
              disabled={isStandby}
              helperText="此刻可留 []；不挡升待命"
            />
          </AccordionDetails>
        </Accordion>

        {localMsg ? (
          <Alert severity="info" onClose={() => setLocalMsg("")}>
            {localMsg}
          </Alert>
        ) : null}

        <Stack spacing={1}>
          <Stack direction="row" spacing={1} alignItems="center" flexWrap="wrap">
            <Button
              variant="contained"
              size="large"
              disabled={busy || isStandby || !checks.canPrimary}
              onClick={async () => {
                setLocalMsg("");
                try {
                  await props.onSaveAndStandby();
                } catch (e) {
                  setLocalMsg(e instanceof Error ? e.message : String(e));
                }
              }}
            >
              {isStandby ? "已待命" : "保存并升待命"}
            </Button>
            {!checks.canPrimary && !isStandby ? (
              <Typography variant="body2" color="warning.main">
                还不能点：{missing.filter((m) => !m.includes("升待命")).join("；") || "请完成清单"}
              </Typography>
            ) : null}
          </Stack>
          <Stack direction="row" spacing={1} flexWrap="wrap">
            <Button
              variant="outlined"
              disabled={busy || isStandby}
              onClick={async () => {
                setLocalMsg("");
                try {
                  await props.onSaveOnly();
                } catch (e) {
                  setLocalMsg(e instanceof Error ? e.message : String(e));
                }
              }}
            >
              仅保存
            </Button>
            <Button
              color="secondary"
              variant="outlined"
              disabled={busy || !isStandby}
              onClick={async () => {
                setLocalMsg("");
                try {
                  await props.onReverse();
                } catch (e) {
                  setLocalMsg(e instanceof Error ? e.message : String(e));
                }
              }}
            >
              逆向
            </Button>
            {!isStandby ? (
              <Typography variant="caption" color="text.secondary" alignSelf="center">
                逆向须先升待命；未接入时会提示未实现（预期）
              </Typography>
            ) : (
              <Typography variant="caption" color="text.secondary" alignSelf="center">
                将启动逆向 Job；缺 HAR/黄金时为 needs_human（非假绿）
              </Typography>
            )}
          </Stack>
        </Stack>

        <Accordion>
          <AccordionSummary>
            <Typography variant="body2">▶ 技术证据（可选查看）</Typography>
          </AccordionSummary>
          <AccordionDetails>
            <Typography component="pre" variant="caption" sx={{ whiteSpace: "pre-wrap" }}>
              {JSON.stringify({ structure: node.structure, provenance: node.provenance }, null, 2)}
            </Typography>
          </AccordionDetails>
        </Accordion>
      </Stack>
    </Box>
  );
}

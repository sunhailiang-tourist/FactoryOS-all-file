/**
 * WebAPI 抓取预览 · FoxAPI 风格可折叠目录。
 * 列表：名称+描述；展开：入参/返回字段（分组默认收起，分页，避免大元数据卡死主线程）。
 */
import { startTransition, useMemo, useState } from "react";
import {
  Accordion,
  AccordionDetails,
  AccordionSummary,
  Box,
  Button,
  Chip,
  Stack,
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableRow,
  Typography,
} from "@mui/material";

export type WebApiField = {
  name: string;
  label?: string;
  type?: string;
  required?: boolean;
  description?: string;
  children?: WebApiField[];
};

export type WebApiItem = {
  id: string;
  name: string;
  summary?: string;
  group?: string;
  method?: string;
  path?: string;
  /** business_meta | form_operation | 普通 HTTP */
  kind?: string;
  request_fields?: WebApiField[];
  response_fields?: WebApiField[];
  /** 后端标记：入参/返回共用同一字段树 */
  fields_shared?: boolean;
};

export type WebApiCatalog = {
  version?: number;
  style?: string;
  api_count?: number;
  apis?: WebApiItem[];
};

const LEAF_PAGE = 40;
const DESC_MAX = 180;

function truncateDesc(s: string | undefined): string {
  const t = (s || "").trim();
  if (!t) return "—";
  if (t.length <= DESC_MAX) return t;
  return `${t.slice(0, DESC_MAX)}…`;
}

function fieldsSignature(fields: WebApiField[]): string {
  return fields
    .map((f) => `${f.name}:${(f.children || []).length}:${f.type || ""}`)
    .join("|");
}

function LeafTable(props: { fields: WebApiField[] }) {
  const { fields } = props;
  const [shown, setShown] = useState(LEAF_PAGE);
  const slice = fields.slice(0, shown);
  return (
    <Box>
      <Table size="small" sx={{ bgcolor: "#fff", border: "1px solid", borderColor: "divider" }}>
        <TableHead>
          <TableRow sx={{ bgcolor: "#F5F7FB" }}>
            <TableCell width="22%">字段</TableCell>
            <TableCell width="12%">类型</TableCell>
            <TableCell width="10%">必填</TableCell>
            <TableCell>说明</TableCell>
          </TableRow>
        </TableHead>
        <TableBody>
          {slice.map((f, idx) => (
            <TableRow key={`${f.name}-${idx}`} hover>
              <TableCell sx={{ verticalAlign: "top" }}>
                <Typography
                  variant="body2"
                  fontWeight={600}
                  sx={{ fontFamily: "ui-monospace, Menlo, monospace", fontSize: "0.8rem" }}
                >
                  {f.name}
                </Typography>
                {f.label && f.label !== f.name ? (
                  <Typography variant="caption" color="text.secondary" display="block">
                    {f.label}
                  </Typography>
                ) : null}
              </TableCell>
              <TableCell sx={{ verticalAlign: "top" }}>
                <Typography variant="caption">{f.type || "—"}</Typography>
              </TableCell>
              <TableCell sx={{ verticalAlign: "top" }}>
                {f.required ? (
                  <Chip size="small" color="warning" label="必填" />
                ) : (
                  <Typography variant="caption" color="text.secondary">
                    可选
                  </Typography>
                )}
              </TableCell>
              <TableCell sx={{ verticalAlign: "top" }}>
                <Typography variant="caption" sx={{ wordBreak: "break-word" }}>
                  {truncateDesc(f.description)}
                </Typography>
              </TableCell>
            </TableRow>
          ))}
        </TableBody>
      </Table>
      {fields.length > shown ? (
        <Button size="small" sx={{ mt: 0.75 }} onClick={() => setShown((n) => n + LEAF_PAGE)}>
          显示更多（还有 {fields.length - shown}）
        </Button>
      ) : null}
    </Box>
  );
}

/** 分组字段（entry）默认折叠；叶子字段分页表。 */
function FieldSection(props: { title: string; fields: WebApiField[] }) {
  const { title, fields } = props;
  const [openEntry, setOpenEntry] = useState<string | false>(false);

  if (!fields.length) {
    return (
      <Typography variant="body2" color="text.secondary" sx={{ mb: 1.5 }}>
        {title}：无结构化字段（见原文）
      </Typography>
    );
  }

  const groups = fields.filter((f) => (f.children && f.children.length > 0) || f.type === "entry");
  const leaves = fields.filter((f) => !(f.children && f.children.length > 0) && f.type !== "entry");

  return (
    <Box sx={{ mb: 2 }}>
      <Typography variant="subtitle2" sx={{ mb: 0.75, fontWeight: 800 }}>
        {title}
        <Typography component="span" variant="caption" color="text.secondary" sx={{ ml: 1 }}>
          {groups.length ? `${groups.length} 组` : ""}
          {leaves.length ? ` · ${leaves.length} 字段` : ""}
        </Typography>
      </Typography>
      {leaves.length ? <LeafTable fields={leaves} /> : null}
      {groups.map((g, i) => {
        const key = `${g.name}-${i}`;
        const kids = g.children || [];
        return (
          <Accordion
            key={key}
            disableGutters
            elevation={0}
            expanded={openEntry === key}
            onChange={(_, on) => {
              startTransition(() => setOpenEntry(on ? key : false));
            }}
            slotProps={{ transition: { unmountOnExit: true } }}
            sx={{
              mt: 0.75,
              border: "1px solid",
              borderColor: "divider",
              borderRadius: "6px !important",
              "&:before": { display: "none" },
            }}
          >
            <AccordionSummary sx={{ minHeight: 40 }}>
              <Stack direction="row" spacing={1} alignItems="center" flexWrap="wrap" useFlexGap>
                <Typography variant="caption" color="text.secondary">
                  {openEntry === key ? "▼" : "▶"}
                </Typography>
                <Typography variant="body2" fontWeight={700} sx={{ fontFamily: "ui-monospace, Menlo, monospace" }}>
                  {g.name}
                </Typography>
                {g.label && g.label !== g.name ? (
                  <Typography variant="caption" color="text.secondary">
                    {g.label}
                  </Typography>
                ) : null}
                <Chip size="small" variant="outlined" label={`${kids.length} 字段`} />
              </Stack>
            </AccordionSummary>
            <AccordionDetails sx={{ pt: 0 }}>
              {g.description ? (
                <Typography variant="caption" color="text.secondary" display="block" sx={{ mb: 0.75 }}>
                  {truncateDesc(g.description)}
                </Typography>
              ) : null}
              {openEntry === key ? <LeafTable fields={kids} /> : null}
            </AccordionDetails>
          </Accordion>
        );
      })}
    </Box>
  );
}

function ApiDetail(props: { api: WebApiItem }) {
  const { api } = props;
  const req = api.request_fields || [];
  const res = api.response_fields || [];
  const shared =
    Boolean(api.fields_shared) ||
    (req.length > 0 &&
      res.length === 0) ||
    (req.length > 0 &&
      res.length > 0 &&
      (req === res || fieldsSignature(req) === fieldsSignature(res)));

  if (shared) {
    const title =
      api.kind === "form_operation"
        ? "对象字段 Entrys（各操作共用 · 点开组分观测）"
        : "字段（入参 / 返回共用）";
    return <FieldSection title={title} fields={req.length ? req : res} />;
  }
  return (
    <>
      <FieldSection title="入参（Request）" fields={req} />
      <FieldSection title="返回（Response）" fields={res} />
    </>
  );
}

export function WebApiFoxPreview(props: { catalog: WebApiCatalog }) {
  const apis = props.catalog?.apis || [];
  const [expanded, setExpanded] = useState<string | false>(false);

  const groups = useMemo(() => {
    const map = new Map<string, WebApiItem[]>();
    for (const api of apis) {
      const g = api.group || "默认";
      const list = map.get(g) || [];
      list.push(api);
      map.set(g, list);
    }
    return [...map.entries()];
  }, [apis]);

  if (!apis.length) {
    return (
      <Typography variant="body2" color="text.secondary">
        暂无结构化 WebAPI 目录
      </Typography>
    );
  }

  return (
    <Box
      sx={{
        flex: 1,
        minHeight: 0,
        overflow: "auto",
        border: "1px solid",
        borderColor: "divider",
        borderRadius: 1,
        bgcolor: "#FAFBFD",
        p: 1,
      }}
    >
      <Stack direction="row" alignItems="center" spacing={1} sx={{ mb: 1, px: 0.5 }}>
        <Typography variant="subtitle2" fontWeight={800}>
          接口目录
        </Typography>
        <Chip size="small" label={`${apis.length} 个`} />
        <Typography variant="caption" color="text.secondary">
          可逐条点开观测。业务对象：首条=整包元数据；其后每条「操作」=源 Operations[]（字段为 Entrys，非独立 HTTP）
        </Typography>
      </Stack>

      {groups.map(([group, items]) => (
        <Box key={group} sx={{ mb: 1.5 }}>
          {groups.length > 1 ? (
            <Typography
              variant="caption"
              color="text.secondary"
              sx={{ px: 0.5, mb: 0.5, display: "block", fontWeight: 700 }}
            >
              {group}
            </Typography>
          ) : null}
          {items.map((api) => {
            const key = api.id;
            const isOpen = expanded === key;
            return (
              <Accordion
                key={key}
                disableGutters
                elevation={0}
                expanded={isOpen}
                onChange={(_, on) => {
                  startTransition(() => setExpanded(on ? key : false));
                }}
                slotProps={{ transition: { unmountOnExit: true } }}
                sx={{
                  mb: 0.75,
                  border: "1px solid",
                  borderColor: isOpen ? "#0B5FFF" : "divider",
                  borderRadius: "8px !important",
                  "&:before": { display: "none" },
                  bgcolor: "#fff",
                }}
              >
                <AccordionSummary sx={{ minHeight: 52 }}>
                  <Stack spacing={0.25} sx={{ width: "100%", pr: 1 }}>
                    <Stack direction="row" spacing={1} alignItems="center" flexWrap="wrap" useFlexGap>
                      <Typography variant="caption" color="text.secondary" sx={{ width: 14 }}>
                        {isOpen ? "▼" : "▶"}
                      </Typography>
                      {api.method ? (
                        <Chip
                          size="small"
                          label={api.method}
                          color={api.kind === "form_operation" ? "secondary" : "default"}
                          sx={{
                            fontWeight: 800,
                            bgcolor:
                              api.kind === "form_operation"
                                ? "rgba(156,39,176,0.1)"
                                : "rgba(11,95,255,0.08)",
                          }}
                        />
                      ) : null}
                      <Typography
                        variant="body1"
                        fontWeight={800}
                        sx={{ fontFamily: "ui-monospace, Menlo, monospace" }}
                      >
                        {api.name}
                      </Typography>
                    </Stack>
                    <Typography variant="body2" color="text.secondary">
                      {api.summary || "（无描述）"}
                    </Typography>
                    {api.path ? (
                      <Typography variant="caption" color="text.secondary" sx={{ wordBreak: "break-all" }}>
                        {api.kind === "form_operation" ? `元数据来源 · ${api.path}` : api.path}
                      </Typography>
                    ) : null}
                  </Stack>
                </AccordionSummary>
                <AccordionDetails sx={{ pt: 0, pb: 2 }}>
                  {isOpen ? <ApiDetail api={api} /> : null}
                </AccordionDetails>
              </Accordion>
            );
          })}
        </Box>
      ))}
    </Box>
  );
}

/**
 * 资料仓库 · GitHub 仓树预览（结构→点文件→正文）。
 *
 * 作用：对齐资料台 GitHubRepoPreview 交互；走 warehouse 只读通道读文件。
 * 上游：PriorLibraryPanel。
 * 下游：warehouseApi.fetchWarehouseGithubFile；不改 priorApi / 资料台。
 */
import { useCallback, useState } from "react";
import { Box, Chip, CircularProgress, Stack, Typography } from "@mui/material";
import { fetchWarehouseGithubFile } from "./warehouseApi";

export type WarehouseGithubTreeNode = {
  name: string;
  path: string;
  type: "file" | "dir" | string;
  size?: number;
  language?: string;
  previewable?: boolean;
  children?: WarehouseGithubTreeNode[];
};

export type WarehouseGithubBundle = {
  ok?: boolean;
  owner?: string;
  repo?: string;
  default_branch?: string;
  commit_sha?: string;
  bundle_mode?: string;
  tree?: { root?: WarehouseGithubTreeNode[]; file_count?: number; truncated?: boolean };
  zipball?: { present?: boolean; bytes?: number; rel_path?: string };
  markdown_summary?: string;
};

function TreeItem(props: {
  node: WarehouseGithubTreeNode;
  depth: number;
  activePath: string;
  onOpenFile: (path: string) => void;
}) {
  const { node, depth, activePath, onOpenFile } = props;
  const [open, setOpen] = useState(depth < 1);
  const isDir = node.type === "dir";
  const selected = !isDir && activePath === node.path;

  return (
    <Box>
      <Box
        onClick={() => {
          if (isDir) setOpen((v) => !v);
          else onOpenFile(node.path);
        }}
        sx={{
          pl: 1 + depth * 1.25,
          py: 0.35,
          cursor: "pointer",
          bgcolor: selected ? "rgba(11,95,255,0.08)" : "transparent",
          borderRadius: 0.5,
          "&:hover": { bgcolor: "rgba(11,95,255,0.04)" },
          display: "flex",
          alignItems: "center",
          gap: 0.5,
        }}
      >
        <Typography variant="caption" color="text.secondary" sx={{ width: 14 }}>
          {isDir ? (open ? "▼" : "▶") : "·"}
        </Typography>
        <Typography
          variant="body2"
          fontWeight={isDir ? 700 : 500}
          sx={{ fontFamily: isDir ? undefined : "ui-monospace, Menlo, monospace", fontSize: "0.82rem" }}
        >
          {node.name}
        </Typography>
      </Box>
      {isDir && open
        ? (node.children || []).map((c) => (
            <TreeItem
              key={c.path}
              node={c}
              depth={depth + 1}
              activePath={activePath}
              onOpenFile={onOpenFile}
            />
          ))
        : null}
    </Box>
  );
}

export default function WarehouseGithubTreePreview(props: {
  projectId: string;
  bundle: WarehouseGithubBundle;
}) {
  const { projectId, bundle } = props;
  const owner = String(bundle.owner || "");
  const repo = String(bundle.repo || "");
  const roots = bundle.tree?.root || [];
  const [activePath, setActivePath] = useState("");
  const [loading, setLoading] = useState(false);
  const [fileBody, setFileBody] = useState("");
  const [fileMeta, setFileMeta] = useState("");
  const [fileKind, setFileKind] = useState<"text" | "image">("text");
  const [imageSrc, setImageSrc] = useState("");
  const [err, setErr] = useState("");

  const onOpenFile = useCallback(
    async (path: string) => {
      setActivePath(path);
      setLoading(true);
      setErr("");
      setFileKind("text");
      setImageSrc("");
      setFileBody("");
      try {
        const r = await fetchWarehouseGithubFile(projectId, {
          owner,
          repo,
          path,
          ref: bundle.commit_sha || bundle.default_branch || undefined,
        });
        const data = r.data as {
          ok?: boolean;
          content?: string;
          truncated?: boolean;
          source?: string;
          detail?: string;
          error?: string;
          language?: string;
          encoding?: string;
          content_type?: string;
          preview_kind?: string;
        };
        if (r.code !== "ARW_OK" || !data?.ok) {
          setErr(data?.detail || data?.error || r.message || "读取失败");
          return;
        }
        setFileMeta(
          `${path} · ${data.source || ""}${data.truncated ? " · truncated" : ""} · ${data.language || ""}`,
        );
        const isImg =
          data.preview_kind === "image" ||
          data.language === "image" ||
          (data.encoding === "base64" && String(data.content_type || "").startsWith("image/"));
        if (isImg && data.content) {
          const mime = data.content_type || "image/png";
          setFileKind("image");
          setImageSrc(`data:${mime};base64,${data.content}`);
        } else {
          setFileKind("text");
          setFileBody(String(data.content || ""));
        }
      } catch (e) {
        setErr(String(e));
      } finally {
        setLoading(false);
      }
    },
    [projectId, owner, repo, bundle.commit_sha, bundle.default_branch],
  );

  return (
    <Box
      sx={{
        flex: 1,
        minHeight: 0,
        height: "100%",
        maxHeight: "100%",
        display: "grid",
        gridTemplateColumns: { xs: "1fr", md: "minmax(200px, 34%) minmax(0, 1fr)" },
        gridTemplateRows: "minmax(0, 1fr)",
        gap: 1,
        border: "1px solid",
        borderColor: "divider",
        borderRadius: 1,
        overflow: "hidden",
        bgcolor: "#FAFBFD",
      }}
    >
      <Box
        sx={{
          minHeight: 0,
          overflowX: "hidden",
          overflowY: "auto",
          borderRight: "1px solid",
          borderColor: "divider",
          p: 1,
        }}
      >
        <Stack direction="row" spacing={0.75} alignItems="center" flexWrap="wrap" useFlexGap sx={{ mb: 1 }}>
          <Typography variant="subtitle2" fontWeight={800}>
            {owner}/{repo}
          </Typography>
          <Chip size="small" label={bundle.default_branch || "branch"} />
          <Chip size="small" color="primary" variant="outlined" label={bundle.bundle_mode || "full"} />
          {bundle.tree?.truncated ? <Chip size="small" color="warning" label="树已截断" /> : null}
          {bundle.zipball?.present ? (
            <Chip size="small" label={`zip ${(Number(bundle.zipball.bytes || 0) / 1024 / 1024).toFixed(1)}MB`} />
          ) : null}
        </Stack>
        {roots.map((n) => (
          <TreeItem
            key={n.path}
            node={n}
            depth={0}
            activePath={activePath}
            onOpenFile={(p) => void onOpenFile(p)}
          />
        ))}
        {!roots.length ? (
          <Typography variant="body2" color="text.secondary">
            无文件树
          </Typography>
        ) : null}
      </Box>
      <Box
        sx={{
          minHeight: 0,
          overflowX: "hidden",
          overflowY: "auto",
          p: 1.5,
          bgcolor: "#fff",
        }}
      >
        {loading ? <CircularProgress size={22} /> : null}
        {err ? (
          <Typography color="error" variant="body2">
            {err}
          </Typography>
        ) : null}
        {!activePath && !loading ? (
          <Typography variant="body2" color="text.secondary" sx={{ whiteSpace: "pre-wrap" }}>
            {bundle.markdown_summary || "点左侧文件查看真实内容"}
          </Typography>
        ) : null}
        {activePath && !loading && !err ? (
          <>
            <Typography variant="caption" color="text.secondary" display="block" sx={{ mb: 1 }}>
              {fileMeta}
            </Typography>
            {fileKind === "image" && imageSrc ? (
              <Box
                component="img"
                src={imageSrc}
                alt={activePath}
                sx={{
                  display: "block",
                  maxWidth: "100%",
                  maxHeight: "min(50vh, 480px)",
                  objectFit: "contain",
                  borderRadius: 1,
                  border: "1px solid",
                  borderColor: "divider",
                  bgcolor: "#fff",
                }}
              />
            ) : (
              <Box
                component="pre"
                sx={{
                  m: 0,
                  p: 1.5,
                  bgcolor: "#F5F7FB",
                  borderRadius: 1,
                  fontSize: "0.78rem",
                  fontFamily: "ui-monospace, Menlo, monospace",
                  whiteSpace: "pre-wrap",
                  wordBreak: "break-word",
                }}
              >
                {fileBody}
              </Box>
            )}
          </>
        ) : null}
      </Box>
    </Box>
  );
}

/**
 * 正文内图片预览条：从 markdown/HTML/裸 URL 抽出图片，不改编辑逻辑。
 * 查找步与资料库 Tab 共用；无图时不渲染。
 */
import { Box, Stack, Typography } from "@mui/material";

const MD_IMG_RE = /!\[[^\]]*]\(([^)\s]+)(?:\s+"[^"]*")?\)/g;
const HTML_IMG_RE = /<img[^>]+src=["']([^"']+)["'][^>]*>/gi;
const BARE_IMG_RE =
  /https?:\/\/[^\s"'<>]+\.(?:png|jpe?g|gif|webp|svg|bmp|ico)(?:\?[^\s"'<>]*)?/gi;

export function extractImageUrls(text: string): string[] {
  const raw = String(text || "");
  if (!raw.trim()) return [];
  const found: string[] = [];
  const push = (u: string) => {
    const s = String(u || "").trim();
    if (!s || found.includes(s)) return;
    if (s.startsWith("http://") || s.startsWith("https://") || s.startsWith("data:image/")) {
      found.push(s);
    }
  };
  for (const re of [MD_IMG_RE, HTML_IMG_RE, BARE_IMG_RE]) {
    re.lastIndex = 0;
    let m: RegExpExecArray | null;
    while ((m = re.exec(raw))) {
      push(m[1] || m[0]);
    }
  }
  return found.slice(0, 24);
}

export function PriorContentImages(props: { text: string; title?: string }) {
  const urls = extractImageUrls(props.text);
  if (!urls.length) return null;
  return (
    <Box
      sx={{
        mb: 1.5,
        p: 1,
        border: "1px solid",
        borderColor: "divider",
        borderRadius: 1,
        bgcolor: "#F7F9FC",
      }}
    >
      <Typography variant="caption" color="text.secondary" sx={{ display: "block", mb: 0.75 }}>
        {props.title || `图片预览（${urls.length}）`}
      </Typography>
      <Stack direction="row" spacing={1} flexWrap="wrap" useFlexGap>
        {urls.map((src) => (
          <Box
            key={src}
            component="a"
            href={src}
            target="_blank"
            rel="noreferrer"
            sx={{
              display: "block",
              maxWidth: 220,
              maxHeight: 160,
              overflow: "hidden",
              borderRadius: 1,
              border: "1px solid",
              borderColor: "divider",
              bgcolor: "#fff",
            }}
          >
            <Box
              component="img"
              src={src}
              alt=""
              loading="lazy"
              sx={{
                display: "block",
                maxWidth: "100%",
                maxHeight: 160,
                objectFit: "contain",
              }}
              onError={(e) => {
                (e.currentTarget as HTMLImageElement).style.display = "none";
              }}
            />
          </Box>
        ))}
      </Stack>
    </Box>
  );
}

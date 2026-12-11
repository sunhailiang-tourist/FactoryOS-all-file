# REA 主粮目录（K3Cloud Web 路径）

依据 REA 官方：Websites → Chrome；Saved captures → **HAR/SAZ**；JS → 本地应用目录。

| 子目录 | 放入什么 | 谁提供 |
|--------|----------|--------|
| `har/` | `<业务链>.har`（Chrome Network → Save all as HAR） | **你**登录操作后导出 |
| `js_app/` | 可选：抓到的前端静态资源目录 | 你或后续脚本落盘 |
| `notes.md` | 菜单路径、操作步骤、版本号 | **你** |

SQL / Schema 证据仍在 `结构证据/`、`验收样例/`——与 REA **并行**，不是替换。

`.har` 默认 gitignore（可能含 Cookie/业务数据）。

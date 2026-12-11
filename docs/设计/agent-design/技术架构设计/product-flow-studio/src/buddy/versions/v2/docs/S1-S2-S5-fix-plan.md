# S1 / S2 / S5 六条偏差 · 结案记录

原核查表已过时。P1–P6 **已落地**。下文只留对照，避免再按旧「存在」列改代码。

| # | 原问题 | 现状 |
|---|--------|------|
| 1 | 规划 S5 ≠ Demo S5 | `PLAN-IM.md` 已加对照；Demo S5 = 回写解散；规划 S6 = SLA Mock |
| 2 | 顶栏可不回写就散 | `openCloseConfirm` / `confirmCloseAndDissolve` 仅 `settling` 可散 |
| 3 | 猎群 | `findAndonTargetConv` 已删 |
| 4 | 关键字开 Andon | `isAndonSuggest` 只认 `scene === 'andon'` |
| 5 | 王车间 | v2 `tasks.ts` / `PERSON_BY_JOB.workshop` 为王班长 |
| 6 | A-17 钉 10:28 置顶 | 列表用 `ago()` 的 `updatedAt` / `lastActiveAt` |

2026-10-08 再核脚本全绿（含 S4），口径见 [S1-S2-S3-S4-S5-S6.md](./S1-S2-S3-S4-S5-S6.md) §10。

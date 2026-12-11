# 项目组 · AI 产物仓（目录名写死）

本目录是逆向按界面层级落盘的**唯一真源**（相对 `工作区-workspace`）。  
**目录名必须是「项目组」**，不要改成系统名；系统名落在下一级。

## 层级（绝对强约束 · 2026-11-02）

```text
项目组/
 └── {真实系统项目}/              ← 如 system_label「金蝶云星空」
      ├── README.md
      ├── 注册文档.md
      ├── 先验资料数据/           ← 先验资料台产出（跟项目走；先 UI）
      ├── 系统规则文档/           ← 「添加规则文档」落点（跟项目走）
      └── 系统模块/               ← 固定层写死
           └── {模块}/
                ├── README.md
                ├── 注册文档.md
                └── {功能}/
                     ├── README.md
                     ├── 注册文档.md    ← AI 注册入口
                     ├── R1/            ← 取证（har/gold/notes…）；无 job 子目录
                     ├── R2/            ← source_adjudication
                     ├── R3/            ← 金样门禁报告
                     ├── R4/            ← capability.draft.json
                     ├── R5/
                     │    ├── 代码包/   ← 可执行真源
                     │    ├── capability.bridge.json
                     │    └── live_verify.json
                     └── R6/            ← 发布/Agent（另立）
```

## 变更纪律

- 每次生成：**全量覆盖**对应 `Rn/`（新开逆向清空该功能 `R1`…`R6`），磁盘只留一份  
- 禁止再引入 `capabilities_repo/`  
- 禁止 `pool/` 冒充叶代码真源  
- 禁止把功能叶直接挂在项目根下（必须经 `系统模块/`）

关联：`app/platform/workspace.py` · 真逆向 Job 增强 §1.7。

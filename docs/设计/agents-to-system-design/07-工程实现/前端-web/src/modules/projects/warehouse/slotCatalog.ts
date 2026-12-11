/**
 * 资料仓库 · 槽位目录（前端静态占位）。
 *
 * 作用：观察仓一眼看到「有哪些类资料、能力上限是什么」；本文件不含读写逻辑。
 * 业务关联：总仓意图（Agent 后置）；与抓取/预核/先验台解耦。
 * 上游：WarehousePage 只读展示。
 * 下游：后续设计接入只读 API 时按 id 对齐，禁止夸大 label。
 */

export type WarehouseSlotStatus = "planned" | "wired_later";

export type WarehouseSlot = {
  /** 槽位稳定 id（日后 API 对齐） */
  id: string;
  /** 仓面主名：须体现来源与上限，禁止夸大 */
  label: string;
  /** 一句话：是什么 */
  summary: string;
  /** 能力上限（不得暗示已裁定业务功能/SOP，除非该槽本身如此） */
  ceiling: string;
  /** 当前壳状态 */
  status: WarehouseSlotStatus;
};

/** 总仓槽位登记（设计中；UI 只展示，不假装已入库） */
export const WAREHOUSE_SLOTS: WarehouseSlot[] = [
  {
    id: "sql_menu_catalog",
    label: "SQL菜单识别",
    summary: "目标库菜单元数据全量读取后的模块/功能叶底图（含 FormId 锚点）。",
    ceiling: "仅菜单树识别 · 非功能定稿 · 非独立SOP · 非整库表结构",
    status: "wired_later",
  },
  {
    id: "sql_schema_structure",
    label: "SQL整库表结构",
    summary: "只读导出整库表/列等结构材料（不要业务行数据）。",
    ceiling: "仅结构元数据 · 不导出行数据 · 与菜单识别分槽",
    status: "wired_later",
  },
  {
    id: "structure_precheck",
    label: "L1结构预核结论",
    summary: "ObjectType→主表→物理表裁定后的 sop_ready/blocked 与档案卡摘要。",
    ceiling: "证到结构可开拆 · 不自动等于业务闭环 · 非待命",
    status: "wired_later",
  },
  {
    id: "prior_library",
    label: "先验资料库",
    summary: "资料台入库的官网/OpenAPI/GitHub 等外部语料。",
    ceiling: "外部文档与接口语料 · 不替代目标库菜单/表结构真源",
    status: "planned",
  },
  {
    id: "system_rules",
    label: "系统规则文档",
    summary: "项目根规则文档旁路（方法/规范类）。",
    ceiling: "人工规范材料 · 非系统运行时元数据",
    status: "planned",
  },
  {
    id: "supplement_docs",
    label: "补充资料",
    summary: "项目根补充资料旁路（不进先验 library）。",
    ceiling: "人工旁路材料 · 与规则/先验分槽",
    status: "planned",
  },
];

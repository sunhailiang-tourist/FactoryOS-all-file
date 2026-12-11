/**
 * 资料仓库 · 顶层仓面分区（静态登记）。
 *
 * 作用：横向主 Tab；先验资料库内再分「网络材料 / 规则文档 / 补充资料」。
 * 上游：WarehousePage。
 * 下游：PriorHubPanel / 壳面板；禁止改资料台。
 */

export type WarehouseSection = {
  id: string;
  title: string;
  summary: string;
  ceiling: string;
  emptyHint: string;
};

/** 顶层三区（规则/补充隶属先验资料库，不单独占主 Tab） */
export const WAREHOUSE_SECTIONS: WarehouseSection[] = [
  {
    id: "prior_library",
    title: "先验资料库",
    summary: "网络材料（已入库 library）+ 规则文档 + 补充资料。",
    ceiling: "只读观察 · 不改先验资料台 · 不替代目标库菜单/表结构真源",
    emptyHint: "内含子 Tab：网络材料 / 规则文档 / 补充资料（Browser-use 已封存隐藏）。",
  },
  {
    id: "sql_menu_catalog",
    title: "SQL识库",
    summary: "子 Tab：全量功能抓取 · SOP功能预核 · 完整sql结构。",
    ceiling: "菜单识别 / 预核结论 / 整库结构分槽 · 本仓不跑 Job · 非待命",
    emptyHint: "三子 Tab 已接线；预核空则去功能地图跑 L1。",
  },
  {
    id: "rea_library",
    title: "REA资料库",
    summary: "REA 主粮 / 有界可达等相关材料观察区。",
    ceiling: "有界证据材料 · 禁止冒充全站盲爬结论 · 不自动升待命",
    emptyHint: "分区壳已落地，只读列表待接线。本仓不触发 REA Job。",
  },
];

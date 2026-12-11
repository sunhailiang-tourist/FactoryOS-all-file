/**
 * Browser-use 整段业务封存开关（前端）。
 *
 * 作用：封存时隐藏资料库 Tab、切断地图→摸路→逆向挂接，工作台仅展示封存页。
 * 业务关联：与后端 ARW_BU_SEALED 对齐；代码与路由保留，改 false 即解封。
 * 上游：MapPage · PriorHubPanel · BrowserExploreWorkbenchPage · registry。
 * 下游：无（纯常量）。
 * 关联文档：封存下线，非删除。
 */
export const BROWSER_USE_SEALED = true;

# Product Atlas · 宏观体系版图

**点块下钻说明页，不是 Vue Flow 节点属性。**

## 怎么看

1. `#/` 三端总览：Agent / 服务端 / 应用端  
2. `#/pillar/...` 这一端解决什么、下属应用  
3. `#/pillar/.../app/...` 应用有哪些功能  
4. `#/pillar/.../app/.../feature/...` 功能处理什么、产出形态  
5. `#/links` 三端如何衔接  

```bash
npm install && npm run dev
# 必须打开：http://127.0.0.1:5173/#/
# 硬刷新；不要打开旧「产品流程台 / 系统拓扑」标签页
```

真源：`src/shared/product/atlas.ts`

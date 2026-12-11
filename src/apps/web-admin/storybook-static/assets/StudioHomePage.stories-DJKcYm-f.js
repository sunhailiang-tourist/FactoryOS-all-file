import{e as g,j as n,m as M,q as N,h as q}from"./DefaultPropsProvider-BKdXdod3.js";import{s as A,S as F,a as D,w as H}from"./Stack-Beladw_o.js";import{r as p}from"./index-C3JiJ1qr.js";import{u as K,Q,d as X,h as W}from"./client-xM85eS_M.js";import{g as C,a as y,c as v,b as w,s as x,m as V,T as j}from"./Typography-CtJ7YiaN.js";import{P as z}from"./Paper-wHb7FUL2.js";function G(t){return String(t).match(/[\d.\-+]*\s*(.*)/)[1]||""}function J(t){return parseFloat(t)}function L(t,e){return K({...t,enabled:!0,suspense:!0,throwOnError:X,placeholderData:void 0},Q)}function Y(t){return C("MuiCard",t)}y("MuiCard",["root"]);const Z=t=>{const{classes:e}=t;return w({root:["root"]},Y,e)},tt=x(z,{name:"MuiCard",slot:"Root",overridesResolver:(t,e)=>e.root})({overflow:"hidden"}),T=p.forwardRef(function(e,s){const a=g({props:e,name:"MuiCard"}),{className:o,raised:r=!1,...i}=a,l={...a,raised:r},d=Z(l);return n.jsx(tt,{className:v(d.root,o),elevation:r?8:void 0,ref:s,ownerState:l,...i})});function et(t){return C("MuiCardContent",t)}y("MuiCardContent",["root"]);const st=t=>{const{classes:e}=t;return w({root:["root"]},et,e)},at=x("div",{name:"MuiCardContent",slot:"Root",overridesResolver:(t,e)=>e.root})({padding:16,"&:last-child":{paddingBottom:24}}),U=p.forwardRef(function(e,s){const a=g({props:e,name:"MuiCardContent"}),{className:o,component:r="div",...i}=a,l={...a,component:r},d=st(l);return n.jsx(at,{as:r,className:v(d.root,o),ownerState:l,ref:s,...i})});async function nt(){return W.get("/v1/studio/flows")}function ot(){return L({queryKey:A.flows(),queryFn:nt})}function rt(t){return C("MuiSkeleton",t)}y("MuiSkeleton",["root","text","rectangular","rounded","circular","pulse","wave","withChildren","fitContent","heightAuto"]);const it=t=>{const{classes:e,variant:s,animation:a,hasChildren:o,width:r,height:i}=t;return w({root:["root",s,a,o&&"withChildren",o&&!r&&"fitContent",o&&!i&&"heightAuto"]},rt,e)},h=M`
  0% {
    opacity: 1;
  }

  50% {
    opacity: 0.4;
  }

  100% {
    opacity: 1;
  }
`,f=M`
  0% {
    transform: translateX(-100%);
  }

  50% {
    /* +0.5s of delay between each loop */
    transform: translateX(100%);
  }

  100% {
    transform: translateX(100%);
  }
`,lt=typeof h!="string"?N`
        animation: ${h} 2s ease-in-out 0.5s infinite;
      `:null,dt=typeof f!="string"?N`
        &::after {
          animation: ${f} 2s linear 0.5s infinite;
        }
      `:null,ct=x("span",{name:"MuiSkeleton",slot:"Root",overridesResolver:(t,e)=>{const{ownerState:s}=t;return[e.root,e[s.variant],s.animation!==!1&&e[s.animation],s.hasChildren&&e.withChildren,s.hasChildren&&!s.width&&e.fitContent,s.hasChildren&&!s.height&&e.heightAuto]}})(V(({theme:t})=>{const e=G(t.shape.borderRadius)||"px",s=J(t.shape.borderRadius);return{display:"block",backgroundColor:t.vars?t.vars.palette.Skeleton.bg:q(t.palette.text.primary,t.palette.mode==="light"?.11:.13),height:"1.2em",variants:[{props:{variant:"text"},style:{marginTop:0,marginBottom:0,height:"auto",transformOrigin:"0 55%",transform:"scale(1, 0.60)",borderRadius:`${s}${e}/${Math.round(s/.6*10)/10}${e}`,"&:empty:before":{content:'"\\00a0"'}}},{props:{variant:"circular"},style:{borderRadius:"50%"}},{props:{variant:"rounded"},style:{borderRadius:(t.vars||t).shape.borderRadius}},{props:({ownerState:a})=>a.hasChildren,style:{"& > *":{visibility:"hidden"}}},{props:({ownerState:a})=>a.hasChildren&&!a.width,style:{maxWidth:"fit-content"}},{props:({ownerState:a})=>a.hasChildren&&!a.height,style:{height:"auto"}},{props:{animation:"pulse"},style:lt||{animation:`${h} 2s ease-in-out 0.5s infinite`}},{props:{animation:"wave"},style:{position:"relative",overflow:"hidden",WebkitMaskImage:"-webkit-radial-gradient(white, black)","&::after":{background:`linear-gradient(
                90deg,
                transparent,
                ${(t.vars||t).palette.action.hover},
                transparent
              )`,content:'""',position:"absolute",transform:"translateX(-100%)",bottom:0,left:0,right:0,top:0}}},{props:{animation:"wave"},style:dt||{"&::after":{animation:`${f} 2s linear 0.5s infinite`}}}]}})),c=p.forwardRef(function(e,s){const a=g({props:e,name:"MuiSkeleton"}),{animation:o="pulse",className:r,component:i="span",height:l,style:d,variant:E="text",width:I,...S}=a,_={...a,animation:o,component:i,variant:E,hasChildren:!!S.children},O=it(_);return n.jsx(ct,{as:i,ref:s,className:v(O.root,r),ownerState:_,...S,style:{width:I,height:l,...d}})});function P(){return n.jsx(T,{variant:"outlined",sx:{maxWidth:720},"aria-label":"加载页面内容",children:n.jsx(U,{children:n.jsxs(F,{spacing:1.5,children:[n.jsx(c,{variant:"text",width:"55%",height:40}),n.jsx(c,{variant:"text",width:"90%"}),n.jsx(c,{variant:"text",width:"80%"}),n.jsx(c,{variant:"rounded",height:36,width:160})]})})})}P.__docgenInfo={description:`功能：PageContentSkeleton 导出函数。
业务含义：web-admin 模块对外入口。
上游：同文件文件头。
下游：见调用链。`,methods:[],displayName:"PageContentSkeleton"};const ut={enter:"animate__animated animate__fadeIn",enterUp:"animate__animated animate__fadeInUp",pulse:"animate__animated animate__pulse"};function pt(t){return ut[t]}function $({children:t,preset:e="enter",className:s}){const a=[pt(e),s].filter(Boolean).join(" ");return n.jsx("div",{className:a,children:t})}$.__docgenInfo={description:`功能：MotionContainer 导出函数。
业务含义：web-admin 模块对外入口。
上游：同文件文件头。
下游：见调用链。`,methods:[],displayName:"MotionContainer",props:{children:{required:!0,tsType:{name:"ReactNode"},description:""},preset:{required:!1,tsType:{name:"union",raw:"keyof typeof MOTION_PRESETS",elements:[{name:"literal",value:"enter"},{name:"literal",value:"enterUp"},{name:"literal",value:"pulse"}]},description:"",defaultValue:{value:'"enter"',computed:!1}},className:{required:!1,tsType:{name:"string"},description:""}}};const mt="_pageShell_19jsj_1",ht="_heroTitle_19jsj_8",ft="_stepBadge_19jsj_12",m={pageShell:mt,heroTitle:ht,stepBadge:ft};function gt(){var a;const{data:t}=ot(),e=t.title??"Integration Studio",s=((a=t.steps)==null?void 0:a.length)??0;return n.jsx($,{preset:"enterUp",className:`${m.pageShell} mx-auto p-6`,children:n.jsx(T,{variant:"outlined",className:"shadow-fos-sm",children:n.jsxs(U,{children:[n.jsx(j,{variant:"h4",gutterBottom:!0,className:m.heroTitle,children:e}),n.jsx(j,{variant:"body1",color:"text.secondary",paragraph:!0,children:"从左侧选择六步向导步骤，完成新客户零仓库接入。"}),n.jsxs("span",{className:m.stepBadge,children:["已注册 ",s," 个向导步骤"]})]})})})}function B(){return n.jsx(p.Suspense,{fallback:n.jsx(P,{}),children:n.jsx(gt,{})})}B.__docgenInfo={description:"",methods:[],displayName:"StudioHomePage"};const _t={title:"Pages/Studio/Home",component:B,decorators:[D(),t=>H(n.jsx(t,{}))],tags:["autodocs"]},u={};var b,k,R;u.parameters={...u.parameters,docs:{...(b=u.parameters)==null?void 0:b.docs,source:{originalSource:"{}",...(R=(k=u.parameters)==null?void 0:k.docs)==null?void 0:R.source}}};const jt=["Default"];export{u as Default,jt as __namedExportsOrder,_t as default};

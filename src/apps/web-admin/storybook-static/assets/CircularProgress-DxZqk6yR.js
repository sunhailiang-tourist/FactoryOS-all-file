import{n as w,s as j,o as I,p as T,j as u,b as E,d as F,e as U,i as p,m as $,q as D}from"./DefaultPropsProvider-BKdXdod3.js";import{c as M,a as N,C as z,g as A,b as G,s as C,m as B,d as K}from"./Typography-CtJ7YiaN.js";import{r as R}from"./index-C3JiJ1qr.js";function V(r={}){const{themeId:e,defaultTheme:s,defaultClassName:o="MuiBox-root",generateClassName:n}=r,m=w("div",{shouldForwardProp:t=>t!=="theme"&&t!=="sx"&&t!=="as"})(j);return R.forwardRef(function(f,c){const i=I(s),{className:d,component:h="div",...l}=T(f);return u.jsx(m,{as:h,ref:c,className:M(d,n?n(o):o),theme:e&&i[e]||i,...l})})}const q=N("MuiBox",["root"]),H=F(),re=V({themeId:E,defaultTheme:H,defaultClassName:q.root,generateClassName:z.generate});function O(r){return A("MuiCircularProgress",r)}N("MuiCircularProgress",["root","determinate","indeterminate","colorPrimary","colorSecondary","svg","circle","circleDeterminate","circleIndeterminate","circleDisableShrink"]);const a=44,v=$`
  0% {
    transform: rotate(0deg);
  }

  100% {
    transform: rotate(360deg);
  }
`,y=$`
  0% {
    stroke-dasharray: 1px, 200px;
    stroke-dashoffset: 0;
  }

  50% {
    stroke-dasharray: 100px, 200px;
    stroke-dashoffset: -15px;
  }

  100% {
    stroke-dasharray: 1px, 200px;
    stroke-dashoffset: -126px;
  }
`,W=typeof v!="string"?D`
        animation: ${v} 1.4s linear infinite;
      `:null,Z=typeof y!="string"?D`
        animation: ${y} 1.4s ease-in-out infinite;
      `:null,_=r=>{const{classes:e,variant:s,color:o,disableShrink:n}=r,m={root:["root",s,`color${p(o)}`],svg:["svg"],circle:["circle",`circle${p(s)}`,n&&"circleDisableShrink"]};return G(m,O,e)},J=C("span",{name:"MuiCircularProgress",slot:"Root",overridesResolver:(r,e)=>{const{ownerState:s}=r;return[e.root,e[s.variant],e[`color${p(s.color)}`]]}})(B(({theme:r})=>({display:"inline-block",variants:[{props:{variant:"determinate"},style:{transition:r.transitions.create("transform")}},{props:{variant:"indeterminate"},style:W||{animation:`${v} 1.4s linear infinite`}},...Object.entries(r.palette).filter(K()).map(([e])=>({props:{color:e},style:{color:(r.vars||r).palette[e].main}}))]}))),L=C("svg",{name:"MuiCircularProgress",slot:"Svg",overridesResolver:(r,e)=>e.svg})({display:"block"}),Q=C("circle",{name:"MuiCircularProgress",slot:"Circle",overridesResolver:(r,e)=>{const{ownerState:s}=r;return[e.circle,e[`circle${p(s.variant)}`],s.disableShrink&&e.circleDisableShrink]}})(B(({theme:r})=>({stroke:"currentColor",variants:[{props:{variant:"determinate"},style:{transition:r.transitions.create("stroke-dashoffset")}},{props:{variant:"indeterminate"},style:{strokeDasharray:"80px, 200px",strokeDashoffset:0}},{props:({ownerState:e})=>e.variant==="indeterminate"&&!e.disableShrink,style:Z||{animation:`${y} 1.4s ease-in-out infinite`}}]}))),se=R.forwardRef(function(e,s){const o=U({props:e,name:"MuiCircularProgress"}),{className:n,color:m="primary",disableShrink:k=!1,size:t=40,style:f,thickness:c=3.6,value:i=0,variant:d="indeterminate",...h}=o,l={...o,color:m,disableShrink:k,size:t,thickness:c,value:i,variant:d},x=_(l),g={},P={},S={};if(d==="determinate"){const b=2*Math.PI*((a-c)/2);g.strokeDasharray=b.toFixed(3),S["aria-valuenow"]=Math.round(i),g.strokeDashoffset=`${((100-i)/100*b).toFixed(3)}px`,P.transform="rotate(-90deg)"}return u.jsx(J,{className:M(x.root,n),style:{width:t,height:t,...P,...f},ownerState:l,ref:s,role:"progressbar",...S,...h,children:u.jsx(L,{className:x.svg,ownerState:l,viewBox:`${a/2} ${a/2} ${a} ${a}`,children:u.jsx(Q,{className:x.circle,style:g,ownerState:l,cx:a,cy:a,r:(a-c)/2,fill:"none",strokeWidth:c})})})});export{re as B,se as C};

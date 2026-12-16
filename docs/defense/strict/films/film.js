// Одна камера, один писатель трансформации. Предметы сцены: центр (x,y,z), масштаб s, повороты.
// Экраны — PNG 2880×1800, рамки элементов (boxes.json) — в координатах 1920×1200, поэтому ×1.5.
const P=1800,K=1.5,$=s=>document.querySelector(s);
const cam={x:0,y:0,z:0,rx:0,ry:0,rz:0},items=[];
function item(sel,o){const el=$(sel),w=2880,h=1800;Object.assign(el.style,{width:w+"px",height:h+"px",left:-w/2+"px",top:-h/2+"px"});const it={el,w,h,x:0,y:0,z:0,s:1,rx:0,ry:0,rz:0,o:1,...o};items.push(it);return it}
function apply(){$(".world").style.transform=`translate3d(${cam.x}px,${cam.y}px,${cam.z}px) rotateZ(${cam.rz}deg) rotateX(${cam.rx}deg) rotateY(${cam.ry}deg)`;for(const i of items){i.el.style.transform=`translate3d(${i.x}px,${i.y}px,${i.z}px) rotateZ(${i.rz}deg) rotateX(${i.rx}deg) rotateY(${i.ry}deg) scale(${i.s})`;i.el.style.opacity=i.o}}
// поза камеры, при которой точка (px,py) предмета в позе i стоит в кадре на (960+dx,540+dy) с увеличением k
const at=(i,px,py,k,dx=0,dy=0)=>({x:-(i.x+(px-i.w/2)*i.s)+dx/k,y:-(i.y+(py-i.h/2)*i.s)+dy/k,z:P-P/k-i.z,rx:0,ry:0,rz:0});
// то же по рамкам из boxes.json: центр их общего прямоугольника; pose — поза предмета на момент кадра
const atB=(it,pose,bs,k,dx,dy)=>{const x0=Math.min(...bs.map(b=>b[0])),y0=Math.min(...bs.map(b=>b[1])),x1=Math.max(...bs.map(b=>b[0]+b[2])),y1=Math.max(...bs.map(b=>b[1]+b[3]));return at({...it,...pose},(x0+x1)/2*K,(y0+y1)/2*K,k,dx,dy)};
// кольцо вокруг рамки b внутри предмета: sq — прямоугольное, иначе круг по ширине рамки
function ring(parent,id,b,sq=true,pad=12){const r=document.createElement("div");r.className="ring"+(sq?" sq":"");r.id=id;const [x,y,w,h]=b.map(v=>v*K),hh=sq?h:w;Object.assign(r.style,{left:x-pad+"px",top:y-pad+"px",width:w+2*pad+"px",height:hh+2*pad+"px"});$(parent).appendChild(r);return "#"+id}
const tl=gsap.timeline({paused:true,onUpdate:apply});
const go=(o,v,t,d,e="power3.inOut")=>tl.to(o,{...v,duration:d,ease:e},t);
const fade=(s,v,t,d=.4)=>tl.to(s,{opacity:v,duration:d,ease:"power1.inOut"},t);
const ping=(r,t,d=1.1)=>tl.fromTo(r,{opacity:1,scale:.6},{opacity:0,scale:1.6,duration:d,ease:"power2.out",immediateRender:false},t);
const frame=(r,t,d)=>{tl.fromTo(r,{opacity:0,scale:1.08},{opacity:1,scale:1,duration:.35,ease:"power2.out",immediateRender:false},t);fade(r,0,t+d,.35)};
const cap=(q,t,d)=>{tl.fromTo(q,{opacity:0,y:26},{opacity:1,y:0,duration:.45,ease:"power3.out",immediateRender:false},t);fade(q,0,t+d,.3)};
// курсор: из (x0,y0) к центру рамки b, щелчок в t+1
function cur(c,x0,y0,b,t){const x=(b[0]+b[2]/2)*K,y=(b[1]+b[3]/2)*K;tl.set(c,{x:x0,y:y0},0);fade(c,1,t-.1,.2);tl.to(c,{x:x-20,y:y-12,duration:.95,ease:"power3.inOut"},t);tl.to(c,{scale:.8,duration:.09,yoyo:true,repeat:1},t+1)}
// медленный дрейф фона, без дрожания
function sky(D){tl.fromTo(".sky",{scale:1,x:0},{scale:1.08,x:-30,duration:D,ease:"none"},0)}
function done(){tl.set({},{},Number($("#root").dataset.duration));apply();window.__timelines=window.__timelines||{};window.__timelines.main=tl}

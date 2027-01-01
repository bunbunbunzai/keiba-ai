// 長尺動画の部品。draw.js（動画ごとの絵）から使う。画面は1920×1080、絵は上の850px、字幕は下の230px
const c=document.getElementById('c').getContext('2d');
const cl=v=>Math.max(0,Math.min(1,v)),ez=v=>{v=cl(v);return 1-(1-v)**3};
const BG='#0d1626',W='#fff',Y='#ffd800',R='#ff5a4f',G='#93a3bd',LINE='#2a3852',MID='#7d8ca6',CARD='#17233a',GR='#4fd08a';
function tx(s,x,y,z,col=W,al='left',a=1,mw){if(a<=0)return;c.globalAlpha=a;c.font=z+'px N';c.textAlign=al;c.fillStyle=col;c.fillText(s,x,y,mw);c.globalAlpha=1}
// 写真や絵の上に置く字（ふちどり）
function tb(s,x,y,z,col=W,al='center',a=1){if(a<=0)return;c.globalAlpha=a;c.font=z+'px N';c.textAlign=al;c.lineJoin='round';c.lineWidth=z*.2;c.strokeStyle=BG;c.strokeText(s,x,y);c.fillStyle=col;c.fillText(s,x,y);c.globalAlpha=1}
const num=v=>Math.round(v).toLocaleString('en-US').replace('-','−'),yen=v=>num(v)+'円';
// 12億3,456万円 の形。d=万の位まで
function oku(v){const s=v<0?'−':'';v=Math.abs(Math.round(v));const o=Math.floor(v/1e8),m=Math.floor(v%1e8/1e4);return s+(o?o+'億':'')+(m||!o?num(m)+'万':'')+'円'}
function box(x,y,w,h,col,a=1,r=16){if(a<=0||w<=0)return;c.globalAlpha=a;c.fillStyle=col;c.beginPath();c.roundRect(x,y,w,h,Math.min(r,w/2,h/2));c.fill();c.globalAlpha=1}
function bar(x,y,w,h,col,a=1){if(w<=0||a<=0)return;c.globalAlpha=a;c.fillStyle=col;c.fillRect(x,y,w,h);c.globalAlpha=1}
function line(P,col,w=6,dash){if(P.length<2)return;c.strokeStyle=col;c.lineWidth=w;c.lineJoin=c.lineCap='round';c.setLineDash(dash||[]);c.beginPath();P.forEach((q,i)=>i?c.lineTo(...q):c.moveTo(...q));c.stroke();c.setLineDash([])}
function head(s,sub){tx(s,100,120,58,W,'left',1,1720);if(sub)tx(sub,1820,118,36,G,'right')}
function ticket(x,y,w,h,label,hot,a,sub='100円'){if(a<=0)return;box(x,y,w,h,hot?Y:'#dfe5ee',a,12);tx(label,x+w/2,y+h*.47,Math.round(h*.27),BG,'center',a,w*.92);tx(sub,x+w/2,y+h*.78,Math.round(h*.2),BG,'center',a)}
function coin(x,y,r,label,col,a=1,tc=BG){if(a<=0)return;c.globalAlpha=a;c.fillStyle=col;c.beginPath();c.arc(x,y,r,0,7);c.fill();c.lineWidth=r*.07;c.strokeStyle='rgba(13,22,38,.35)';c.beginPath();c.arc(x,y,r*.84,0,7);c.stroke();c.globalAlpha=1;tx(label,x,y+r*.17,Math.round(r*.5),tc,'center',a,r*1.55)}
function dark(a=.6,h=850){c.fillStyle=`rgba(13,22,38,${a})`;c.fillRect(0,0,1920,h)}
// サムネイル（file://）でも同じ絵が使えるように、/ から始まる置き場を読みかえる
const RT=location.protocol=='file:'?document.currentScript.src.replace(/tools\/long\/kit\/lib\.js.*$/,''):'/';
const IM={};async function img(u){if(!IM[u]){const m=new Image();m.src=u[0]=='/'?RT+u.slice(1):u;await m.decode();IM[u]=m;const k=Object.keys(IM).filter(z=>z.includes('/run/'));if(k.length>4)delete IM[k[0]]}return IM[u]}
const ART='/site/assets/';
// 水彩の絵を画面いっぱいに。k=0〜1でゆっくり寄る（s=寄りの大きさ、fx=見せる横の位置0〜1）
async function art(name,k=0,fx=.5,a=1,s=.1){if(a<=0)return;const m=await img(ART+name),z=Math.max(1920/m.width,850/m.height)*(1+s*cl(k)),w=m.width*z,h=m.height*z;c.save();c.beginPath();c.rect(0,0,1920,850);c.clip();c.globalAlpha=a;c.drawImage(m,(1920-w)*fx,(850-h)/2,w,h);c.restore();c.globalAlpha=1}
// 案内役の絵（zk-*.png）
async function zk(name,x,y,h,a=1){if(a<=0)return;const m=await img(ART+'zk-'+name+'.png');c.globalAlpha=a;c.drawImage(m,x,y,h*m.width/m.height,h);c.globalAlpha=1}
// 3Dのレース（AIのシミュレーション）
async function run3d(t,off=0){await img('/run/p'+String(1+(Math.floor(t*30)+off)%900).padStart(5,'0')+'.jpg').then(m=>c.drawImage(m,0,-110,1920,1080));box(40,40,430,64,'rgba(7,12,22,.78)',1,10);tx('AIのシミュレーション',62,85,38,W)}
async function horse(k,x,y,h,t,a=1){const m=await img(`/tools/long/kit/sp/h${k}_${String(t==null?4:Math.floor(t*18.6)%14).padStart(2,'0')}.png`);if(a<=0)return;c.globalAlpha=a;c.drawImage(m,x,y,h*m.width/m.height,h);c.globalAlpha=1}
/* 折れ線。S=[{v:[値],col}]、p=何個目まで描いたか、lo/hi/step=縦の目盛り、f=目盛りの字、X=[[番号,字]]横の目盛り。返り値=[x,y]の関数 */
function plot({S,p,lo,hi,step,f,X=[],n,x0=270,x1=1800,y0=190,y1=750,zero}){n=n||S[0].v.length-1;const px=i=>x0+(x1-x0)*i/n,py=v=>y1-(v-lo)/(hi-lo)*(y1-y0);
 for(let v=lo;v<=hi+step/1e3;v+=step){line([[x0,py(v)],[x1,py(v)]],LINE,2);tx(f(v),x0-24,py(v)+12,32,G,'right')}
 X.forEach(([i,l])=>tx(l,px(i),y1+50,30,G,'center'));if(zero!=null)line([[x0,py(zero)],[x1,py(zero)]],G,3,[10,12]);
 const tip=S.map(s=>{const q=Math.min(p,s.v.length-1),k=Math.floor(q),P=s.v.slice(0,k+1).map((v,i)=>[px(i),py(v)]);let val=s.v[k];if(q>k){val+=(s.v[k+1]-val)*(q-k);P.push([px(q),py(val)])}line(P,s.col,s.w||8);const e=P.at(-1);c.fillStyle=s.col;c.beginPath();c.arc(...e,13,0,7);c.fill();return{val,x:e[0],y:e[1]}});return{px,py,tip}}
/* 横棒の一覧。L=[[名前,値,色?]]、a(i)=i番目の出方0〜1 */
function hbars({L,max,f,a=()=>1,x=100,lw=260,y=180,h=620,w=1160,z=48,base=0}){const s=h/L.length;L.forEach(([n,v,col],i)=>{const k=a(i),yy=y+s*i;tx(n,x,yy+s*.62,z,W,'left',k>0?1:.18,lw-20);bar(x+lw,yy+s*.14,(w)*(v-base)/(max-base)*ez(k),s*.66,col||Y);tx(f(v),x+lw+w*(v-base)/(max-base)*ez(k)+20,yy+s*.62,z,col||Y,'left',cl(k*3-1.6))})}
// 最後の9秒（終了画面の置き場所）
function endcard(t,E){const a=ez((t-E+9)/.5);tx('ほかの検証も見る',960,160,80,W,'center',a);box(150,270,860,484,CARD,a,20);tx('次の動画',580,540,64,G,'center',a);coin(1470,470,160,'登録',Y,a);tx('続きも公開中',1470,735,60,W,'center',a)}

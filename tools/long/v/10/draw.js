// 10本目：直線で先頭の馬。見せ方は「レース中継のテロップ」＋「電光掲示板」
const INK='#101a38',RD='#e5322d',AM='#ffb52e',LG='#62e887',CY='#46c8f5',PK='#ff6f61',DIM='#3a3f4c',SL='#aebfe6';
const wd=(s,z)=>{c.font=z+'px N';return c.measureText(s).width};
function studio(t,hue=0){const g=c.createLinearGradient(0,0,1920,850);g.addColorStop(0,hue?'#4a1650':'#17408f');g.addColorStop(1,hue?'#14061f':'#06102f');c.fillStyle=g;c.fillRect(0,0,1920,850);c.save();c.beginPath();c.rect(0,0,1920,850);c.clip();for(let j=0;j<7;j++){const x=((j*390+t*46)%2700)-500;c.fillStyle=`rgba(${hue?'230,120,255':'90,170,255'},${.05+.03*(j%3)})`;c.beginPath();c.moveTo(x,0);c.lineTo(x+150+j%3*60,0);c.lineTo(x-190+j%3*60,850);c.lineTo(x-340,850);c.fill()}c.restore();bar(0,836,1920,14,RD)}
// 斜めのテロップ。cx,cy=まん中（al='left'なら左はし）
function tp(s,cx,cy,z,{k=1,c1='#ff4a3a',c2='#b3120e',fg='#fff',al='center',mw}={}){k=ez(k);if(k<=0)return;let w=wd(s,z);if(mw&&w>mw){z=Math.floor(z*mw/w);w=wd(s,z)}const W=w+z*1.1,H=z*1.5,x=al=='left'?cx+W/2:cx;c.save();c.translate(x,cy);c.transform(1,0,-.16,1,0,0);c.beginPath();c.rect(-W/2-20,-H/2-20,(W+40)*k,H+50);c.clip();c.shadowColor='rgba(0,0,0,.45)';c.shadowBlur=18;c.shadowOffsetY=8;const g=c.createLinearGradient(0,-H/2,0,H/2);g.addColorStop(0,c1);g.addColorStop(1,c2);c.fillStyle=g;c.fillRect(-W/2,-H/2,W,H);c.shadowColor='transparent';c.fillStyle='rgba(255,255,255,.85)';c.fillRect(-W/2,H/2-6,W,6);c.fillStyle=fg;c.textAlign='center';c.font=z+'px N';c.fillText(s,0,z*.36);c.restore()}
const BLU={c1:'#2f7df0',c2:'#123a94'},YEL={c1:'#ffe14a',c2:'#f0a800',fg:INK},WHT={c1:'#ffffff',c2:'#d7e0f2',fg:INK};
// 電光掲示板
function led(x,y,w,h,fn,a=1){if(a<=0)return;c.globalAlpha=a;box(x-16,y-16,w+32,h+32,'#39414f',a,18);box(x-6,y-6,w+12,h+12,'#11141b',a,10);c.save();c.beginPath();c.rect(x,y,w,h);c.clip();c.fillStyle='#07090d';c.fillRect(x,y,w,h);fn();c.fillStyle='rgba(0,0,0,.34)';for(let i=x;i<x+w;i+=7)c.fillRect(i,y,2,h);for(let j=y;j<y+h;j+=7)c.fillRect(x,j,w,2);c.restore();c.globalAlpha=1}
function lt(s,x,y,z,col=AM,al='left',a=1,mw){if(a<=0)return;c.save();c.shadowColor=col;c.shadowBlur=z*.16;tx(s,x,y,z,col,al,a,mw);c.restore()}
// 1コマずつ点く棒（横）
function seg(x,y,w,h,v,max,k,col=AM,n=40){const s=w/n,on=n*v/max*ez(k);for(let j=0;j<n;j++){c.fillStyle=j<on?col:'#191d27';c.fillRect(x+j*s,y,s-4,h)}}
// 3Dの映像の窓
async function vid(x,y,w,h,f,lab,tint){const m=await img('/run/p'+String(1+Math.floor(f)%900).padStart(5,'0')+'.jpg');box(x-8,y-8,w+16,h+16,'#fff',1,10);c.save();c.beginPath();c.rect(x,y,w,h);c.clip();const z=Math.max(w/m.width,h/m.height);c.drawImage(m,x+(w-m.width*z)/2,y+(h-m.height*z)/2,m.width*z,m.height*z);if(tint){c.fillStyle=tint;c.fillRect(x,y,w,h)}c.restore();if(lab){box(x+14,y+14,wd(lab,40)+36,62,'rgba(7,12,22,.82)',1,8);tx(lab,x+32,y+60,40,W)}}
const sim=()=>{box(40,40,430,64,'rgba(7,12,22,.78)',1,10);tx('AIのシミュレーション',62,85,38,W)};
async function race(t,f0){const m=await img('/run/p'+String(1+Math.min(899,Math.max(0,Math.floor(t*30)+f0))).padStart(5,'0')+'.jpg');c.drawImage(m,0,-110,1920,1080);sim()}
const pop=(s,x,y,z,k,col=W,al='center',mw)=>{if(k<=0)return;tx(s,x,y,Math.round(z*(1.25-.25*ez(k))),col,al,cl(k*2),mw)};
// 直線を上から見た図。右が前
function turf(t,y=170,h=480,dirt=0){const g=c.createLinearGradient(0,y,0,y+h);g.addColorStop(0,dirt?'#c39a62':'#5fa552');g.addColorStop(1,dirt?'#a87f4a':'#468a3c');c.fillStyle=g;c.fillRect(0,y,1920,h);c.fillStyle='rgba(255,255,255,.06)';for(let x=-((t*300)%320);x<1920;x+=320)c.fillRect(x,y,160,h);line([[0,y],[1920,y]],'#fff',10);line([[0,y+h],[1920,y+h]],'#fff',10)}
const disc=(x,y,r,s,col='#eef3fb',tc=INK,a=1)=>coin(x,y,r,s,col,a,tc);
const P1=[23.6,15.9,11.7,10,7.7,6.2,4.9,3.8,2.7,2.1,1.7,1.4];
const TURF=[['函館',27],['小倉',27],['札幌',25],['福島',23],['中山',21],['阪神',20],['京都',20],['新潟',19],['中京',16],['東京',15]],DIRT=[['小倉',42],['函館',41],['札幌',38],['福島',33],['中山',28],['京都',27],['新潟',27],['阪神',25],['中京',21],['東京',18]];
const TB=[27.5,26.6,25.3,23.2,21.4,20.3,19.5,18.8,16,14.8],DB=[41.8,40.7,37.7,32.6,27.8,27.2,26.9,25.3,20.8,18.4];
const board=(L,V,ttl,t,t0,f=()=>1,max=44)=>led(60,110,1800,700,()=>{L.forEach(([n,v],j)=>{const y=110+70*j,k=(t-t0-j*.07)/.5,on=f(j),col=on==2?LG:on==3?PK:on?AM:'#5d4a20';lt(j+1+'',170,y+56,50,col,'right',cl(k*3));lt(n,220,y+56,54,col,'left',cl(k*3));seg(420,y+14,1150,44,V[j],max,k,col,46);lt(v+'%',1830,y+57,56,col,'right',cl(k*3-1))});});
const D=[
// 最後の直線、先頭の馬
async(t,A,i,E)=>{
 if(t<A(3)){await race(t,525);if(t<A(1)){tp('最後の直線',1500,90,76,{k:(t-.2)/.35});tp('先頭で入ってきた 1頭',60,752,84,{k:(t-1.6)/.35,al:'left',...BLU})}else if(t<A(2)){tp('逃げ切る？',60,752,110,{k:(t-A(1))/.3,al:'left',...YEL});tp('差される？',1460,752,110,{k:(t-A(1)-2)/.3})}else tp('いちばん、声が出る瞬間',960,752,96,{k:(t-A(2)-.2)/.35,...YEL})}
 else if(t<A(4)){studio(t);tx('先頭の馬は、そのまま',960,300,110,W,'center',i(3));tp('何回に 1回 勝つ？',960,540,180,{k:(t-A(3)-1.2)/.4,...YEL})}
 else if(t<A(5)){studio(t);led(260,180,1400,420,()=>{lt(num(9939*cl((t-A(4)-.9)/1.1)),960,500,330,AM,'center')});tx('3年分のレース数',960,100,80,W,'center',i(4))}
 else if(t<A(6)){studio(t);tp('おもしろいこと',1300,430,138,{k:(t-A(5)-.6)/.35});await zk('surprise',80,150,600,1)}
 else if(t<A(7)){studio(t);tx('先頭の馬だけを、全部買えていたら',960,160,92,W,'center',i(6));led(160,250,1600,430,()=>{lt('100円',200,540,190,'#c9d3ea','left');lt('→',860,535,170,'#c9d3ea','center',cl((t-A(6)-1.8)*3));lt('231円',1740,555,270,LG,'right',cl((t-A(6)-2.6)*4))});tx('※スタート後に馬券は買えません',960,790,48,SL,'center',ez((t-A(6)-2.6)/.3))}
 else{studio(t);await vid(90,130,820,520,560+(t-A(7))*30,'AIのシミュレーション');tx('その馬を、レースの前に',1420,300,76,W,'center',i(7),900);tp('当てられる？',1420,500,130,{k:(t-A(7)-1.6)/.35,...YEL})}},
// そのまま勝つのは
async(t,A,i,E)=>{const Q=(y,n,v,s,k,col)=>{lt(n,110,y+88,84,'#c9d3ea','left',cl(k*3));seg(640,y+26,700,76,v,100,k,col,35);lt(s,1830,y+96,100,col,'right',cl(k*3-1))};
 if(t<A(1)){studio(t);tp('答え合わせ',960,430,230,{k:(t-.2)/.4})}
 else if(t<A(2)){await race(t-A(1),600);tp('直線の入口で、先頭',60,752,84,{k:(t-A(1)-.2)/.35,al:'left',...BLU});tp('1着は？',1560,752,110,{k:(t-A(1)-2)/.35,...YEL})}
 else if(t<A(4)){studio(t);tx('9,939レースのうち 2,350回',960,140,90,W,'center',i(2));led(360,220,1200,440,()=>lt(Math.round(24*cl((t-A(2)-.8)/.9))+'%',960,590,400,AM,'center'));if(t>A(3))tp('およそ、4回に 1回',960,742,92,{k:(t-A(3)-.2)/.35,...YEL})}
 else{studio(t);tx('直線の入口で先頭だった馬は、どうなった？',960,86,68,W,'center');led(60,140,1800,670,()=>{Q(170,'1着',23.6,'24%',1,AM);Q(380,'3着まで',50.2,'50%',(t-A(4)-.9)/.6,LG);Q(590,'最下位',3.7,'27回に1回',(t-A(5)-.9)/.6,PK)})}},
// 前から何番手
async(t,A,i,E)=>{const eq=(hot)=>{led(60,96,1800,600,()=>{P1.forEach((v,j)=>{const x=100+j*145,k=j==0?1:j==1?(t-A(1))/.5:j==2?(t-A(1)-2)/.5:j==4?(t-A(2))/.5:j==9?(t-A(2)-1.9)/.5:(t-A(3)-j*.08)/.4,n=Math.round(v*ez(k)),col=hot.includes(j)?LG:AM;for(let q=0;q<24;q++){c.fillStyle=q<n?col:'#141821';c.fillRect(x,670-q*20,112,16)}lt(Math.round(v)+'%',x+56,660-Math.max(n,1)*20,46,col,'center',cl(k*3-1.5))})});P1.forEach((v,j)=>disc(156+j*145,762,46,j+1+'',j==0?'#ffd83d':'#eef3fb'))};
 if(t<A(1)){studio(t);turf(t,190,470);[[1690,430],[1440,330],[1230,540],[1010,390],[820,520],[640,330],[470,560],[300,400],[150,520]].forEach(([x,y],j)=>disc(x+9*Math.sin(t*3+j),y,64,j+1+'',j==0?'#ffd83d':'#eef3fb'));tp('2番手は？',500,96,92,{k:(t-.5)/.3,...BLU});tp('3番手は？',1300,96,92,{k:(t-1.3)/.3,...BLU})}
 else if(t<A(4)){studio(t);tx('直線の入口の順位と、勝率',960,70,56,W,'center');eq([])}
 else if(t<A(5)){studio(t);tx('勝った馬の、直線の入口の順位',960,120,76,W,'center');for(let j=0;j<10;j++){const k=ez((t-A(4)-.2-j*.08)/.3),f=j<6;disc(222+(j%5)*369,300+Math.floor(j/5)*260,112,f?'3番手内':'後ろ',f?'#ffd83d':'#8fa0c4',INK,k)}tp('10頭のうち 6頭は、3番手以内',960,760,88,{k:(t-A(4)-1.6)/.35})}
 else if(t<A(6)){studio(t);turf(t,190,470);[[1690,430],[1440,330],[1230,540],[1010,390],[820,520],[640,330]].forEach(([x,y],j)=>disc(x+9*Math.sin(t*3+j),y,60,j+1+'','#eef3fb',INK,.5));disc(200,430,110+6*Math.sin(t*6),'最後','#ff8a7d');tp('ここからは、もう無理？',960,760,96,{k:(t-A(5)-.8)/.35,...YEL})}
 else if(t<A(7)){studio(t);tx('いちばん後ろから、勝った馬',960,120,84,W,'center');led(160,210,1600,430,()=>{lt('12,972頭のうち',960,350,104,'#c9d3ea','center');lt('114頭',960,590,230,AM,'center',cl((t-A(6)-3.4)*4))})}
 else{await race(t-A(7),690);tp('114頭に 1頭の、大逆転',960,752,110,{k:(t-A(7)-.2)/.35,...YEL})}},
// 競馬場
async(t,A,i,E)=>{
 if(t<A(1)){studio(t);tp('どの競馬場なら、残れる？',960,300,130,{k:(t-.3)/.4});['函館','札幌','福島','新潟','東京','中山','中京','京都','阪神','小倉'].forEach((n,j)=>disc(240+(j%5)*360,520+Math.floor(j/5)*190,84,n,'#eef3fb',INK,ez((t-.9-j*.05)/.3)))}
 else if(t<A(3)){studio(t);tx('芝　先頭の馬の勝率',60,74,58,W);board(TURF,TB,'芝',t,A(1)-.1,j=>t>A(2)?(j==9?3:0):t>A(1)+1.8?(j==0?2:0):1)}
 else if(t<A(4)){studio(t);tp('理由は',400,420,120,{k:(t-A(3))/.3,...BLU});tp('直線の長さ',1250,420,160,{k:(t-A(3)-.9)/.35,...YEL})}
 else if(t<A(5)){studio(t);const u=Math.max(0,t-A(4)-1);for(const[y,n,m,L,s]of[[120,'函館','262m',868,0],[480,'東京','526m',1740,0]]){c.fillStyle='#5fa552';c.fillRect(0,y+90,1920,220);line([[0,y+90],[1920,y+90]],'#fff',8);line([[0,y+310],[1920,y+310]],'#fff',8);const gx=90+L;line([[gx,y+50],[gx,y+310]],RD,12);box(gx-70,y+8,140,58,RD,1,8);tx('ゴール',gx,y+52,40,W,'center');const end=Math.min((gx-340)/520,(gx-150)/620),q=Math.min(u,end),x1=90+520*q,x2=-100+620*q;await horse(2,x2,y+132,170,u<end?t:0);await horse(0,x1,y+104,170,u<end?t+.2:.2);tx(n,40,y+66,70,W);tx(m,210,y+66,70,'#ffe14a');if(u>end)tp(y<200?'逃げ切り':'差された',y<200?1330:1080,y+200,84,{k:(u-end-.15)/.3,...(y<200?YEL:{})})}}
 else if(t<A(7)+.0){studio(t);tx('ダート　先頭の馬の勝率',60,74,58,W);board(DIRT,DB,'ダート',t,A(5)-.1,j=>t>A(6)+2.4?(j==0?2:j==9?3:0):t>A(6)?(j==0?2:0):1)}
 else{studio(t);tx('小倉のダートなら',960,170,100,W,'center',i(7));for(let j=0;j<5;j++)disc(300+j*330,420,140,j<2?'勝ち':'負け',j<2&&t>A(7)+1.2?'#ffd83d':'#8fa0c4',INK,ez((t-A(7)-.2-j*.08)/.3));tp('5回に 2回',960,720,120,{k:(t-A(7)-1.5)/.35,...YEL})}},
// 距離
async(t,A,i,E)=>{const L=[['ダート 1,000m',46.8,'47%',A(1)],['芝 1,200m',25.8,'26%',A(2)],['芝 2,000m',21.1,'21%',A(2)+2.6]];
 if(t<A(1)){studio(t);tp('距離で、もっと変わる',960,430,150,{k:(t-.2)/.4})}
 else if(t<A(3)){studio(t);tx('先頭の馬の勝率',60,74,58,W);led(60,120,1800,680,()=>L.forEach(([n,v,s,at],j)=>{const y=150+j*220,k=(t-at-.3)/.6,col=j?AM:LG;lt(n,110,y+78,76,t>at-.1?col:DIM,'left');seg(110,y+104,1380,62,v,50,k,col,50);lt(s,1830,y+160,110,col,'right',cl(k*3-1))}));if(t<A(2))tp('ほぼ、2回に 1回',1140,206,58,{k:(t-A(1)-2.4)/.3,...YEL})}
 else if(t<A(4)){await art('ban-g-derby.jpg',(t-A(3))/5,.5,1,.08);dark(.42);tb('東京の 芝2,400m',960,330,130,W,'center',i(3));tb('日本ダービーの舞台',960,570,150,Y,'center',ez((t-A(3)-1.8)/.35))}
 else if(t<A(5)){studio(t);tx('先頭で直線に入った 87回のうち',960,100,76,W,'center');for(let j=0;j<87;j++){const x=130+(j%18)*98,y=200+Math.floor(j/18)*98,w=[9,22,37,48,59,70,81].includes(j),k=ez((t-A(4)-j*.008)/.3);disc(x,y,42,w&&t>A(4)+1.4?'勝':'',w&&t>A(4)+1.4?'#ffd83d':'#5d6f9b',INK,k)}tp('勝ったのは 7回だけ',960,764,100,{k:(t-A(4)-1.7)/.35})}
 else{await race(t-A(5),640);tp('逃げ切るのは、とても難しい',960,752,96,{k:(t-A(5)-.8)/.35})}},
// 人気
async(t,A,i,E)=>{const pan=(x,ttl,v,col,k,s)=>{led(x,160,840,530,()=>{lt(ttl,x+420,262,80,'#c9d3ea','center',cl(k*3));lt(v,x+420,540,280,col,'center',cl((k-.5)*3));lt(s,x+420,655,62,'#c9d3ea','center',cl((k-1.4)*2))},1)};
 if(t<A(1)){studio(t);tp('先頭に立ったのは、何番人気？',960,430,108,{k:(t-.2)/.4})}
 else if(t<A(4)){studio(t);tx('先頭の馬の勝率',960,110,80,W,'center');pan(80,'1番人気が先頭','55%',LG,(t-A(1))/.9,'2回に 1回以上');if(t>A(2))pan(1000,'10番人気より下','6%',PK,(t-A(2))/.9,'1,548頭のうち 93頭');else led(1000,160,840,530,()=>{},1);if(t>A(3))tp('でも、当たると大きい',960,768,76,{k:(t-A(3)-.2)/.35,...YEL})}
 else{studio(t);tx('10番人気より下の、先頭の馬だけを',960,130,84,W,'center');led(160,220,1600,430,()=>{lt('100円',200,510,190,'#c9d3ea','left');lt('→',860,505,170,'#c9d3ea','center');if(t>A(5))lt('453円',1740,530,270,LG,'right',cl((t-A(5)-.6)*4));else lt('？',1480,530,270,'#c9d3ea','center')});tx('※もし、買えていたらの計算',960,770,52,SL,'center')}},
// 未来が見えたら
async(t,A,i,E)=>{const fut=async f=>{const m=await img('/run/p'+String(1+Math.floor(f)%900).padStart(5,'0')+'.jpg');c.drawImage(m,0,-110,1920,1080);c.fillStyle='rgba(88,24,140,.45)';c.fillRect(0,0,1920,850);c.fillStyle='rgba(255,255,255,.05)';for(let y=(t*60)%8;y<850;y+=8)c.fillRect(0,y,1920,3);sim()};
 if(t<A(1)){studio(t,1);tp('もしも',960,420,300,{k:(t-.2)/.4,c1:'#b45cf0',c2:'#5a1690'})}
 else if(t<A(2)){await fut(590+(t-A(1))*30);tp('未来の映像',1480,92,76,{k:(t-A(1)-.1)/.3,c1:'#b45cf0',c2:'#5a1690'});tp('先頭に立つ馬が、わかる',960,752,104,{k:(t-A(1)-1.8)/.35,...YEL})}
 else if(t<A(6)){studio(t,1);tx('先頭の馬を、9,939レース 100円ずつ',960,90,72,W,'center');led(100,150,1720,640,()=>{const k=t>A(3),q=t>A(4);lt('使うお金',150,290,76,'#c9d3ea');if(k)lt(num(993900*cl((t-A(3))/1))+'円',1780,315,180,AM,'right');lt('戻るお金',150,520,76,q?'#c9d3ea':DIM);if(q)lt(num(2293160*cl((t-A(4))/1.2))+'円',1780,545,180,LG,'right');if(t>A(5))lt('プラス 130万円',1780,750,120,LG,'right',cl((t-A(5)-.2)*4))})}
 else if(t<A(7)){studio(t,1);[['勝つ馬','わからなくていい','#8fa0c4',0],['先頭に立つ馬','これが、わかればいい','#ffd83d',1.9]].forEach(([a,b,col,at],j)=>{const k=ez((t-A(6)-at)/.35),y=130+j*330;box(200,y,1520,280,j?'rgba(255,216,61,.16)':'rgba(255,255,255,.08)',k,24);tx(a,270,y+175,j?108:100,col,'left',k);tx(b,1670,y+172,58,W,'right',k)})}
 else{studio(t);tp('前もって、当てられる？',960,430,138,{k:(t-A(7)-.5)/.4,...YEL})}},
// 実験1
async(t,A,i,E)=>{
 if(t<A(1)){studio(t);tp('実験 1',960,330,240,{k:(t-.2)/.35});tx('いちばん簡単な方法',960,640,110,W,'center',ez((t-1.6)/.3))}
 else if(t<A(3)){studio(t);await vid(70,190,840,470,600+(t-A(1))*18,'前のレース');const k=ez((t-A(2))/.35);if(k>0){c.globalAlpha=k;await vid(1010,190,840,470,120+(t-A(2))*18,'今回のレース');c.globalAlpha=1}else{box(1010,190,840,470,'rgba(255,255,255,.07)',1,12);tx('今回のレース',1430,440,70,SL,'center')}tp('先頭だった馬を',490,92,80,{k:(t-A(1)-.2)/.3,...BLU});if(t>A(1)+1.6)tp(t>A(2)?'また先頭に、立つはず？':'今回、買う',1430,92,80,{k:t>A(2)?(t-A(2)-.9)/.3:(t-A(1)-1.6)/.3,...YEL});tx('映像は、AIのシミュレーション',960,760,48,SL,'center')}
 else if(t<A(4)){studio(t);tx('2026年10月26日〜12月31日',960,170,90,W,'center',i(3));led(360,260,1200,400,()=>lt(num(4110*cl((t-A(3)-3)/.9))+'頭',960,560,260,AM,'center'));tx('中央と地方（ばんえいをのぞく）',960,770,60,SL,'center',i(3))}
 else if(t<A(5)){studio(t);tx('また先頭に立ったのは',960,140,90,W,'center',i(4));for(let j=0;j<3;j++)disc(480+j*480,400,180,j==1?'先頭':'だめ',j==1&&t>A(4)+2?'#ffd83d':'#8fa0c4',INK,ez((t-A(4)-.2-j*.1)/.3));tp('33%　3頭に 1頭',960,720,110,{k:(t-A(4)-2.4)/.35,...YEL})}
 else{studio(t);tx('前のレースで先頭だった馬を、買うと',960,120,80,W,'center');led(160,200,1600,360,()=>{lt('100円',200,460,180,'#c9d3ea','left');lt('→',860,450,160,'#c9d3ea','center');lt('69円',1740,475,250,PK,'right',cl((t-A(5)-1)*4))});if(t>A(6)){tx('未来が見えたら',560,720,76,SL,'center',i(6));tx('231円',1180,735,140,LG,'center',i(6));tx('遠い…',1600,725,90,W,'center',ez((t-A(6)-1.4)/.3))}}},
// なぜ当たらないのか
async(t,A,i,E)=>{
 if(t<A(1)){studio(t);tp('なぜ、当たらない？',1290,430,112,{k:(t-.3)/.35});await zk('lost',60,150,600,1)}
 else if(t<A(3)){studio(t);tp('理由 1　ライバルがいる',60,92,80,{k:(t-A(1))/.3,al:'left',...BLU});turf(t,190,500);const n=t>A(2)?3:2,g=ez((t-A(1)-1)/1.2);box(1500,300,330,280,'rgba(255,216,61,.28)',1,18);tx('先頭',1665,285,64,W,'center');[[500,300],[430,440],[520,580]].slice(0,n).forEach(([x,y],j)=>{const q=j==2?ez((t-A(2)-.3)/.8):g,X=x+q*(790+40*Math.sin(t*5+j*2)),Y=y+(440-y)*q*.12;disc(X,Y,64,'先頭へ','#ffd83d');line([[X+84,Y],[X+150,Y]],W,10)});if(t>A(2))tp('3頭以上、ぶつかると',960,768,84,{k:(t-A(2)-1)/.3,...YEL})}
 else if(t<A(4)){studio(t);tx('3頭以上いるとき、また先頭に立てたのは',960,140,80,W,'center');for(let j=0;j<4;j++)disc(345+j*410,400,165,j==2?'先頭':'だめ',j==2&&t>A(3)+.8?'#ffd83d':'#8fa0c4',INK,1);tp('4頭に 1頭（26%）',960,720,110,{k:(t-A(3)-1.1)/.35})}
 else if(t<A(6)){studio(t);tp('理由 2　思わぬ馬が来る',60,92,80,{k:(t-A(4))/.3,al:'left',...BLU});const P=[[1700,470],[1500,340],[1320,560],[1130,400],[950,560],[780,330],[600,520],[420,360],[240,540]];turf(t,190,500);const q=ez((t-A(5)-1.6)/1.5),h=7;P.forEach(([x,y],j)=>{if(j==h)return;disc(x-220*q,y,62,j+1+'','#eef3fb')});const[x,y]=P[h];disc(x+(1700-x)*q,y+(450-y)*q,108,'前走8番手','#ff8a7d');if(t>A(5))tp('6頭に 1頭は、前走7番手以下',960,768,84,{k:(t-A(5)-.6)/.3,...YEL})}
 else{studio(t);tp('理由 3　みんなも買う',60,92,80,{k:(t-A(6))/.3,al:'left',...BLU});led(60,190,1800,600,()=>{const k=(t-A(6)-.8)/.6,q=(t-A(7)-.9)/.5;lt('勝つ確率',110,270,60,'#c9d3ea');[['ふつうの馬',9,'9%','#8d96ac',320],['前走で先頭の馬',19.4,'19%',LG,450]].forEach(([n,v,z,co,y],j)=>{const u=k-j*1.2;lt(n,110,y+66,72,co,'left',cl(u*3+1));seg(690,y+12,860,64,v,22,u,co,34);lt(z,1820,y+74,100,co,'right',cl(u*3-1))});if(q>0){lt('戻るお金',110,710,72,'#c9d3ea');lt('100円 → 69円',1820,735,160,PK,'right',cl(q*3))}})}},
// 実験2
async(t,A,i,E)=>{const R=[['目をつぶって','8回に1回',12.5,A(4),'#8d96ac'],['最近5回の順位','38%',38,A(5),AM],['AI','41%',41.4,A(6),LG]];
 if(t<A(1)){studio(t);tp('実験 2',960,330,240,{k:(t-.2)/.35});tx('AIなら、どうか',960,640,120,W,'center',ez((t-1)/.3))}
 else if(t<A(3)){studio(t);box(120,90,1680,660,'#fbfcff',1,24);box(120,90,1680,120,'#1f6b52',1,24);bar(120,170,1680,40,'#1f6b52');tx('競馬全頭ログ',170,172,64,W);tx('見本',1750,170,44,'#cfe8da','right');tx('展開の予想',170,310,56,'#1f6b52');const s='逃げ候補は、8番 ○○○○○。3番 △△△△ も前に行く。先行馬が少なく、流れは落ち着きそう。',n=Math.floor((t-A(1)-.5)*16);const z=66,L=['逃げ候補は、8番 ○○○○○。','3番 △△△△ も、前に行けそう。','先行馬が少なく、流れは落ち着きそう。'];let q=n;const k=t>A(2);if(k)bar(160,352,(wd(L[0],z)+20)*ez((t-A(2)-.2)/.5),94,'#ffe14a');L.forEach((l,j)=>{tx(l.slice(0,Math.max(0,q)),170,424+j*120,z,INK);q-=l.length})}
 else if(t<A(4)){studio(t);tx('発走の前に書いた「逃げ候補」を',960,160,84,W,'center',i(3));led(360,250,1200,400,()=>lt(num(1571*cl((t-A(3)-2.4)/.9)),960,550,290,AM,'center'));tp('レースで、答え合わせ',960,742,92,{k:(t-A(3)-3)/.35,...YEL})}
 else if(t<A(8)){studio(t);if(t<A(7))tx('選んだ馬が、直線で先頭だった割合',960,78,64,W,'center');led(60,120,1800,690,()=>R.forEach(([n,s,v,at,col],j)=>{const y=150+j*220,k=(t-at-.5)/.6;lt(n,110,y+78,80,t>at-.1?col:DIM);seg(110,y+104,1180,62,v,50,k,col,48);lt(s,1830,y+162,j?130:100,col,'right',cl(k*3-1))}));if(t>A(7)){tp('AIの勝ち。でも、差は 3ポイント',960,54,62,{k:(t-A(7)-.2)/.35,...YEL})}}
 else{studio(t);tx('AIの「逃げ候補」を、買うと',960,140,84,W,'center');led(160,230,1600,400,()=>{lt('100円',200,510,180,'#c9d3ea','left');lt('→',860,500,160,'#c9d3ea','center');lt('66円',1740,525,250,PK,'right',cl((t-A(8)-1.2)*4))});tp('まだまだ、です',960,742,96,{k:(t-A(8)-3)/.35})}},
// 直線で、ここを見る
async(t,A,i,E)=>{const S=[[1,1640,'64%',A(2),LG,'先頭'],[2,1190,'28%',A(3),AM,'2〜3番手'],[3,740,'16%',A(4),AM,'4〜6番手'],[4,290,'7%',A(4)+2.4,PK,'7番手以下']];
 if(t<A(1)){studio(t);tp('見るときに、役に立つ数字',960,430,136,{k:(t-.4)/.4,...YEL})}
 else if(t<A(2)){await race(t-A(1),560);tp('直線に入った瞬間',60,752,92,{k:(t-A(1)-.2)/.35,al:'left',...BLU});tp('本命は、どこ？',1480,752,100,{k:(t-A(1)-1.8)/.35,...YEL})}
 else if(t<A(5)){studio(t);tx('AIの本命が勝つ確率',960,76,64,W,'center');turf(t,110,330);S.forEach(([_,x,s,at,col,n],j)=>{const on=t>at,k=ez((t-at)/.35);c.globalAlpha=1;disc(x,275,on?104:80,on?'本命':'',on?'#ffd83d':'rgba(238,243,251,.35)');tx(n,x,420,50,W,'center');led(x-205,490,410,290,()=>{if(on)lt(s,x,690,170,col,'center',k)})})}
 else{await race(t-A(5),600);tp('本命が先頭なら',60,752,92,{k:(t-A(5)-.1)/.3,al:'left',...BLU});tp('声を出そう！',1440,752,124,{k:(t-A(5)-2)/.3})}},
// まとめ
async(t,A,i,E)=>{const q=t-E+9.6;if(q>0){c.fillStyle=BG;c.fillRect(0,0,1920,850);if(t>E-9)endcard(t,E);return}
 if(t<A(1)){studio(t);tp('まとめ',960,430,260,{k:(t-.1)/.3})}
 else if(t<A(3)){studio(t);led(60,90,1800,690,()=>{lt('直線で先頭の馬が、そのまま勝つのは',960,190,68,'#c9d3ea','center');lt('4回に 1回',960,370,170,AM,'center',cl((t-A(1)-1.4)*4));if(t>A(2)){lt('小倉ダート',110,540,84,LG);seg(640,478,820,62,41.8,44,(t-A(2)-.4)/.5,LG,36);lt('42%',1830,545,110,LG,'right',cl((t-A(2)-.9)*4));lt('東京の芝',110,710,84,PK);seg(640,648,820,62,14.8,44,(t-A(2)-2.4)/.5,PK,36);lt('15%',1830,715,110,PK,'right',cl((t-A(2)-2.9)*4))}})}
 else if(t<A(5)){studio(t);const s=t>A(4),n=s?4+Math.min(2,Math.max(0,Math.floor((t-A(4)-.6)/.9)+1)):4;tx('先頭の馬を、前もって当てる',960,120,80,W,'center');for(let j=0;j<10;j++)disc(222+(j%5)*369,300+Math.floor(j/5)*240,106,j<n?(j>3?'目標':'当たり'):'はずれ',j<4?'#ffd83d':j<n?'#62e887':'#8fa0c4',INK,ez((t-A(3)-.3-j*.05)/.3));tp(s?'5回に、6回に。私たちの宿題':'AIでも、10回に 4回',960,752,90,{k:s?(t-A(4)-.5)/.35:(t-A(3)-2.4)/.35,...(s?YEL:BLU)})}
 else if(t<A(6)){await art('ban-strategy.jpg',(t-A(5))/7,.5,1,.05);dark(.45);tb('当たりも外れも、全部公開',960,330,110,W,'center',ez((t-A(5)-2)/.35));tb('目標は、1円でも増やす',960,590,140,Y,'center',i(5))}
 else if(t<A(7)){studio(t);tx('今日の全レースの展開予想',960,300,110,W,'center',i(6));tp('無料　リンクは、説明欄',960,520,120,{k:(t-A(6)-2)/.35,...YEL})}
 else if(t<A(9)){studio(t);tx('あなたが好きなのは',960,160,90,W,'center',i(7));await horse(0,200,300,330,t);await horse(2,1180,300,330,t+.4);tp('逃げ馬',480,730,120,{k:(t-A(7)-1.2)/.3,...YEL});tp('追い込み馬',1420,730,120,{k:(t-A(7)-2.4)/.3});tx('コメントで、教えてください',960,262,58,'#ffe14a','center',t>A(8)?1:0)}
 else{studio(t);tx('馬券は、20歳になってから',960,460,110,W,'center',i(9))}}
];

// 9本目：最低人気だけを3年買い続けた通帳。見せ方は「通帳に1行ずつ印字される」＋「季節が流れる連敗カウンター」
const INK='#1d2a33',PAP='#fbf8ec',GRN='#1f6b52',RW='#e6f1e7',LN='#a9cdb6',RD='#d8362a',GD='#e0a01a',SB='#5f7a6c',BL='#2f6fb8';
const wd=(s,z)=>{c.font=z+'px N';return c.measureText(s).width};
function cloth(a=1){c.globalAlpha=a;const g=c.createLinearGradient(0,0,1920,850);g.addColorStop(0,'#2a7a60');g.addColorStop(1,'#154536');c.fillStyle=g;c.fillRect(0,0,1920,850);c.strokeStyle='rgba(255,255,255,.05)';c.lineWidth=2;for(let x=-850;x<1920;x+=34){c.beginPath();c.moveTo(x,0);c.lineTo(x+850,850);c.stroke()}c.globalAlpha=1}
async function page(x,y,w,h,fn,{rot=0,k=1,col=PAP,r=14}={}){k=ez(k);if(k<=0)return;c.save();c.translate(x+w/2,y+h/2+(1-k)*950);c.rotate(rot);c.translate(-w/2,-h/2);c.shadowColor='rgba(5,25,18,.5)';c.shadowBlur=32;c.shadowOffsetY=14;c.fillStyle=col;c.beginPath();c.roundRect(0,0,w,h,r);c.fill();c.shadowColor='transparent';c.shadowBlur=c.shadowOffsetY=0;c.beginPath();c.roundRect(0,0,w,h,r);c.clip();await fn();c.restore();c.globalAlpha=1}
// 通帳の1ページ。L=[{at:印字の時刻,d:日付,s:内容,o:出したお金,i:戻ったお金,b:残高,hot}]。up=上にずらす行数
const RH=92;
const book=(L,t,{up=0,sub='中央競馬の全レース・単勝100円ずつ',k=1}={})=>(cloth(),page(80,26,1760,800,async()=>{for(let j=0;j<8;j++)bar(0,176+j*RH,1760,RH,(j+Math.floor(up))%2?PAP:RW);
 c.save();c.beginPath();c.rect(0,170,1760,630);c.clip();L.forEach((r,j)=>{const y=176+(j-up)*RH;if(t<r.at||y<80||y>800)return;if(r.hot)bar(0,y,1760,RH,'#ffe48a');const n=Math.floor((t-r.at)*55),col=r.hot?RD:INK;let q=n;const P=(s,x,al,co,z=50)=>{s=String(s);if(!s||s=='undefined'||q<=0)return;const v=s.slice(0,q);q-=s.length;if(al=='right'){const w=wd(s,z);tx(v,x-w,y+64,z,co)}else tx(v,x,y+64,z,co)};
  P(r.d,40,'left',SB,44);P(r.s,300,'left',col);P(r.o?num(r.o):'',1110,'right',INK);P(r.i?num(r.i):'',1400,'right',r.hot?RD:BL);P(r.b==null?'':typeof r.b=='string'?r.b:num(r.b),1720,'right',INK)});c.restore();
 bar(0,0,1760,106,GRN);tx('最低人気 通帳',40,76,62,'#fff');tx(sub,1720,72,38,'#cfe8da','right');bar(0,106,1760,64,'#d3e6d8');[['年月日',40,'left'],['内容',300,'left'],['使ったお金',1110,'right'],['戻ったお金',1400,'right'],['残高（円）',1720,'right']].forEach(([s,x,al])=>tx(s,x,152,34,GRN,al));[270,830,1135,1425].forEach(x=>bar(x,106,2,694,LN))},{k}));
// 大きい数字の画面
function burst(t,c1='#ffcf33',c2='#ffdd69'){c.fillStyle=c1;c.fillRect(0,0,1920,850);c.fillStyle=c2;for(let j=0;j<16;j++){c.beginPath();c.moveTo(960,430);c.arc(960,430,1200,t*.2+j*Math.PI/8,t*.2+j*Math.PI/8+Math.PI/16);c.fill()}}
const pop=(s,x,y,z,k,col=INK,al='center',mw)=>{if(k<=0)return;tx(s,x,y,Math.round(z*(1.25-.25*ez(k))),col,al,cl(k*2),mw)};
function stamp(s,x,y,z,k,{col=RD,rot=-.1,fill}={}){if(k<=0)return;const q=1+(1-ez(k))*1.2;c.save();c.translate(x,y);c.rotate(rot);c.scale(q,q);c.globalAlpha=cl(k*3);const w=wd(s,z)+z*.62;c.beginPath();c.roundRect(-w/2,-z*.78,w,z*1.52,z*.18);if(fill){c.fillStyle=fill;c.fill()}c.strokeStyle=col;c.lineWidth=z*.09;c.stroke();c.fillStyle=col;c.textAlign='center';c.fillText(s,0,z*.35);c.restore();c.globalAlpha=1}
// 競馬の場面（地面が流れる）。u=0〜1で主役が前に出る
async function track(t,u,{dirt=0,lab,main=0,tag}={}){const g=c.createLinearGradient(0,0,0,850);g.addColorStop(0,'#b9dcf2');g.addColorStop(.4,'#eef7f5');g.addColorStop(.41,'#86b573');g.addColorStop(.5,'#6fa35c');g.addColorStop(.51,dirt?'#c9a06a':'#7cb866');g.addColorStop(1,dirt?'#a97d48':'#559243');c.fillStyle=g;c.fillRect(0,0,1920,850);line([[0,434],[1920,434]],'#fff',10);for(let x=0;x<2100;x+=180)line([[x-(t*420)%180,434],[x-(t*420)%180,506]],'#fff',6);c.fillStyle='rgba(255,255,255,.16)';for(let j=0;j<14;j++)c.fillRect(1920-((t*900+j*331)%2200),560+j*19,120,5);
 const Q=[[2,300,322,0],[1,560,336,.3],[0,760,352,.5],[2,980,410,.15],[1,420,432,.7]];for(const[k,x,y,o]of Q)await horse(k,x+40*Math.sin(t*.9+o*9)-u*220,y,250,t+o);const X=-200+ez(u)*1400;await horse(main,X,446,350,t*1.08);if(tag){const w=wd(tag,46)+50;box(X+190-w/2,362,w,78,RD,1,12);tx(tag,X+190,418,46,'#fff','center');line([[X+190,440],[X+190,490]],RD,8)}if(lab)tb(lab,960,150,110,W,'center')}
// 季節の背景。m=月
function sky(m,t){const P={1:['#dce8f4','#a9c0d9'],2:['#dce8f4','#a9c0d9'],3:['#fdf0f3','#eac3d2'],4:['#fff3f6','#f8c6d4'],5:['#e4f6e3','#9fd6a6'],6:['#c3d0dc','#7f97ad']}[m];const g=c.createLinearGradient(0,0,0,850);g.addColorStop(0,P[0]);g.addColorStop(1,P[1]);c.fillStyle=g;c.fillRect(0,0,1920,850);
 const R=(j,a,b)=>{const h=Math.sin(j*127.1+11.7)*43758.5453;return a+(h-Math.floor(h))*(b-a)};
 if(m<3){c.fillStyle='#fff';for(let j=0;j<90;j++){const s=R(j,70,190),x=(R(j+31,0,1920)+Math.sin(t+j)*40)%1920,y=(R(j+77,0,850)+t*s)%850;c.globalAlpha=.9;c.beginPath();c.arc(x,y,R(j+5,5,15),0,7);c.fill()}c.globalAlpha=1;c.beginPath();c.moveTo(0,850);for(let x=0;x<=1920;x+=60)c.lineTo(x,780+Math.sin(x/170)*22);c.lineTo(1920,850);c.fill()}
 else if(m<5){const n=m==3?16:80;for(let j=0;j<n;j++){const x=(R(j+31,-100,1920)+t*R(j,40,120))%2000-40,y=(R(j+77,0,850)+t*R(j+3,60,150))%880-20;c.save();c.translate(x,y);c.rotate(t*R(j,.5,2)+j);c.fillStyle=j%3?'#f59ab4':'#fbc0d0';c.beginPath();c.ellipse(0,0,17,10,0,0,7);c.fill();c.restore()}}
 else if(m==5){c.fillStyle='rgba(255,255,255,.35)';for(let j=0;j<5;j++){c.beginPath();c.moveTo(1750,-60);const q=1.9+j*.24+Math.sin(t*.4)*.03;c.lineTo(1750+Math.cos(q)*1700,-60+Math.sin(q)*1700);c.lineTo(1750+Math.cos(q+.1)*1700,-60+Math.sin(q+.1)*1700);c.fill()}for(let j=0;j<26;j++){const x=(R(j+31,0,1920)+t*60)%2000-40,y=(R(j+77,0,850)+t*R(j+3,20,70))%880-20;c.save();c.translate(x,y);c.rotate(t*.6+j);c.fillStyle=j%2?'#5fb26a':'#86cc7f';c.beginPath();c.ellipse(0,0,26,11,0,0,7);c.fill();c.restore()}}
 else{c.strokeStyle='rgba(255,255,255,.75)';c.lineWidth=4;for(let j=0;j<120;j++){const x=R(j+31,-50,1970),y=(R(j+77,0,900)+t*1100)%920-40;c.beginPath();c.moveTo(x,y);c.lineTo(x-9,y+58);c.stroke()}for(let j=0;j<13;j++)for(let k=0;k<9;k++){c.fillStyle=['#7f86d6','#9a7fd0','#6fa3dc'][j%3];c.beginPath();c.arc(j*160+20+Math.cos(k*.7)*46,838+Math.sin(k*.7)*34,25,0,7);c.fill()}}}
// 連敗のカウンター
function count(n,mon,bal){tx(mon,120,170,110,INK);tx(num(n),960,560,400,RD,'center');tx('連敗',960,740,130,INK,'center');if(bal){box(1290,70,510,130,'rgba(255,255,255,.8)',1,18);tx('残高',1320,154,46,SB);tx(num(bal)+'円',1775,156,64,INK,'right')}}
// コインの山。1枚=10円
function pile(x,y,v,k,w,col=GD,h=36){if(k<=0)return;const n=v/10*ez(k);for(let j=0;j<Math.ceil(n);j++){const f=Math.min(1,n-j),H=h*f;c.fillStyle=col==GD?(j%2?'#f0b93a':'#e8ab27'):col;c.beginPath();c.roundRect(x-w/2+(j%2?3:-3),y-j*h-H,w,Math.max(3,H-3),6);c.fill();c.strokeStyle='rgba(90,55,0,.35)';c.lineWidth=2;c.stroke()}}
const JRA=[78.8,80.1,78.7,76.7,78.6,81.1,78.3,72.3,74.1,74,66,67.9,62.3,59.8,44.9,53.9,20.8,44],NAR=[78.7,75.5,73.8,74,74.5,72.3,71.5,66,61.3,58,53.3,49.2,68.4,38.9,2.4,12.6];
const piles=(V,ttl,sub,t0,t,hot=[],g=.05)=>page(40,24,1840,806,async()=>{tx(ttl,50,86,56,INK);tx(sub,1790,84,36,SB,'right');bar(40,700,1760,4,INK);const s=1740/V.length;V.forEach((v,i)=>{const x=50+s*(i+.5),k=(t-t0-i*g)/.5,h=hot.includes(i),d=hot.length&&!h;c.globalAlpha=1;pile(x,700,v,k,s*.7,h?RD:d?'#e6d6ac':GD,58);tx(Math.round(v)+'',x,690-v*5.8*ez(k)-8,h?60:46,h?RD:d?'#9aa79f':INK,'center',cl(k*2-1));tx(i+1+'',x,752,42,h?RD:SB,'center')});tx('番人気',1800,792,32,SB,'right');tx('100円が、いくらで戻ったか（円）',50,792,32,SB)});
// 天びん。q=傾き（+で右が下がる）
function scale(q,l,r,k=1){const X=960,Y=180;c.globalAlpha=k;line([[X,Y],[X,760]],'#e9f3ec',18);box(X-170,752,340,34,'#e9f3ec',k,14);c.globalAlpha=k;const ex=560,dx=Math.cos(q)*ex,dy=Math.sin(q)*ex;line([[X-dx,Y-dy],[X+dx,Y+dy]],'#e9f3ec',18);coin(X,Y,30,'',GD,k);[[X-dx,Y-dy,l],[X+dx,Y+dy,r]].forEach(([x,y,f])=>{line([[x,y],[x-190,y+330]],'#cfe3d6',6);line([[x,y],[x+190,y+330]],'#cfe3d6',6);c.fillStyle='#e9f3ec';c.beginPath();c.moveTo(x-230,y+330);c.quadraticCurveTo(x,y+450,x+230,y+330);c.fill();f(x,y+330)});c.globalAlpha=1}
const bag=(x,y,s,k=1)=>{c.globalAlpha=k;c.fillStyle='#d9a13a';c.beginPath();c.ellipse(x,y-s*.42,s*.56,s*.46,0,0,7);c.fill();c.beginPath();c.moveTo(x-s*.22,y-s*.8);c.lineTo(x+s*.22,y-s*.8);c.lineTo(x+s*.34,y-s*1.06);c.lineTo(x-s*.34,y-s*1.06);c.fill();bar(x-s*.26,y-s*.84,s*.52,s*.08,'#8a5c14',k);tx('¥',x,y-s*.24,s*.56,'#fff','center',k)};
// 点の集まり（何回に1回か）
function dots(n,x,y,w,cols,k,hot,col='#9dbcab'){const s=w/cols;for(let j=0;j<n*cl(k);j++){const X=x+s*(j%cols+.5),Y=y+s*(Math.floor(j/cols)+.5),h=hot.includes(j);c.fillStyle=h?RD:col;c.beginPath();c.arc(X,Y,s*(h?.62:.34),0,7);c.fill()}}
const TOP=[['388倍','2026年1月31日','小倉 6R','18頭中 18番人気'],['347倍','2025年4月12日','福島 5R','16頭中 16番人気'],['262倍','2026年8月9日','中京 10R','16頭中 16番人気'],['246倍','2025年3月1日','小倉 1R','16頭中 16番人気'],['207倍','2024年10月／2025年6月','新潟 2R・東京 11R','2回ありました']];
const gold=(j,x,y,w,h,k,z=1)=>page(x,y,w,h,async()=>{const[m,d,r,p]=TOP[j];bar(0,0,w,h*.2,j?GRN:'#b8790a');tx(j+1+'位',28*z,h*.15,h*.13,'#fff');tx(z<1&&j==4?'新潟・東京':r,w-28*z,h*.145,h*(z<1?.085:.1),'#fff','right',1,w*.58);tx(m,w/2,h*.6,Math.min(h*.34,w*.31),j?INK:RD,'center',1,w*.9);tx(d,w/2,h*.78,h*.085,SB,'center',1,w*.9);tx(p,w/2,h*.91,h*.085,SB,'center',1,w*.9)},{k,col:j?PAP:'#fff3c4'});
const ROWS=DATA.D.map(([d,n,b,f,p])=>({at:0,d:d.slice(0,2)+'.'+(+d.slice(2,4))+'.'+(+d.slice(4)),s:p?'当たり！':n+'レース はずれ',o:n*100,i:p,b:1e6+b,hot:p>0}));
const paper=(x,y,w,h,k,rot,fn)=>page(x,y,w,h,fn,{k,rot,col:'#efe3c6',r:4});
const D=[
// 18番人気が、1着
async(t,A,i,E)=>{
 if(t<A(1))await track(t,0,{lab:t>1.6?'小倉 第6レース':'2026年1月31日'});
 else if(t<A(2)){cloth();const k=ez((t-A(1)-1.5)/.7);for(let j=0;j<18;j++){const l=j==17,x=250+(j%9)*178,y=j<9?430:640;if(l){const X=x+(960-x)*k,Y=y+(190-y)*k;coin(X,Y,86+60*k,'18',RD,1,'#fff')}else coin(x,y,74,j+1+'','#dbe8df',1-.35*k,INK)}tx('人気の順番',250-74,320,50,'#cfe8da','left',1-k);if(k>.9){stamp('1着',1290,190,110,(t-A(1)-2.2)/.25,{fill:'#fff'});tx('18番人気',640,220,84,'#fff','center',1)}}
 else if(t<A(3)){burst(t);tx('単勝',960,200,110,INK,'center');pop('388倍',960,560,380,(t-A(2))/.35,RD);pop('100円が、38,820円',960,750,90,(t-A(2)-.7)/.3)}
 else if(t<A(4)){burst(t,'#f6b21c','#ffc63c');tx('3連単',960,170,100,INK,'center');pop('58,367,060円',960,470,250,(t-A(3)-.2)/.35,RD,'center',1760);if(t>A(3)+2.6)stamp('中央競馬の 史上最高額',960,670,100,(t-A(3)-2.6)/.25,{fill:'#fff',rot:-.03})}
 else if(t<A(5)){await art('col-areru-race.jpg',0,.5,1,.05);dark(.55);tb('こんな一発を、ずっと',960,330,110,W,'center',i(4));tb('待ち続けたら？',960,560,200,Y,'center',ez((t-A(4)-1.2)/.4))}
 else if(t<A(6)){cloth();await page(520,40,880,770,async()=>{bar(0,0,880,770,GRN);c.strokeStyle='#e7c667';c.lineWidth=6;c.strokeRect(36,36,808,698);tx('通帳',440,210,120,'#f3dc94','center');tx('最低人気だけ',440,420,116,'#fff','center');tx('3年間',440,590,140,'#fff','center')},{k:(t-A(5)+.1)/.5,rot:-.03})}
 else if(t<A(7)){cloth();const u=cl((t-A(6)-.2)/1.3);tx(num(1593*u),960,540,430,'#ffd84a','center');tx('連敗',960,760,170,'#fff','center')}
 else await book([{at:0,d:'23.11.4',s:'お預け入れ',i:1000000,b:1000000},{at:0,d:'',s:'……'},{at:0,d:'24.1.13',s:'？'},{at:0,d:'24.6.23',s:'？'},{at:0,d:'',s:'……'},{at:A(7)+1,d:'26.10.25',s:'3年後',b:'？？？円',hot:1}],t)},
// 通帳をつくる
async(t,A,i,E)=>{
 if(t<A(1)){await book([{at:.9,d:'23.11.4',s:'お預け入れ',i:1000000,b:1000000}],t,{k:(t+.1)/.5});if(t>2.2)stamp('スタート',1100,560,130,(t-2.2)/.25,{rot:-.08})}
 else if(t<A(2)){cloth();tb('ルールは、1つだけ',1200,470,130,'#fff','center',i(1));await zk('point',120,170,600,1)}
 else if(t<A(3)){cloth();[['中央競馬の','全レースで','#fff'],['最低人気の','単勝を','#ffd84a'],['100円ずつ','買う','#fff']].forEach(([a,b,col],j)=>{const k=ez((t-A(2)-.2-j*1.35)/.35),x=70+j*605;box(x,170,570,510,'rgba(0,0,0,.25)',k,26);tx(a,x+285,390,92,col,'center',k,530);tx(b,x+285,560,120,col,'center',k,530)})}
 else if(t<A(4)){if(t<A(3)+1.3){sky(6,t);await zk('rain',1180,120,640,1);tb('雨の日も',560,480,170,W,'center',i(3))}else{sky(5,t);await zk('trophy',1180,120,640,1);tb('ダービーの日も',590,430,140,W,'center');tb('休まず、買う',590,620,140,Y,'center',ez((t-A(3)-2.4)/.35))}}
 else if(t<A(5)){cloth();['2023','2024','2025','2026'].forEach((y,r)=>{tx(y+'年',90,218+r*172,76,'#fff');for(let m=0;m<12;m++){const on=r==0?m>=10:r==3?m<10:1,n=r*12+m-10,k=ez((t-A(4)-.3-n*.07)/.25);box(430+m*118,138+r*172,106,120,on?(k>.5?'#ffd84a':'rgba(255,255,255,.14)'):'rgba(0,0,0,.18)',1,12);if(on)tx(m+1+'月',483+m*118,214+r*172,44,k>.5?INK:'#cfe8da','center')}})}
 else if(t<A(6)){burst(t,'#2a7a60','#2f8468');tx('全部で',960,230,100,'#fff','center');pop(num(10330*cl((t-A(5)-.2)/1)),960,540,360,1,'#ffd84a');tx('レース',960,730,130,'#fff','center')}
 else if(t<A(7)){cloth();for(let j=0;j<3;j++){const k=ez((t-A(6)-j*.25)/.3),x=390+j*570,w=j==1;coin(x,410,210,w?'勝ち':'負け',w&&t>A(6)+1.6?'#ffd84a':'#dbe8df',k,INK)}tx('1番人気は、3レースに 1回',960,760,90,'#fff','center',i(6))}
 else if(t<A(8)){cloth();tx('最低人気は',960,230,120,'#fff','center',i(7));pop('？レースに 1回',960,520,220,(t-A(7)-1)/.35,'#ffd84a')}
 else{cloth();tx('最低人気が勝つのは？',960,150,90,'#fff','center');[['50レース','に1回'],['100レース','に1回'],['300レース','に1回']].forEach(([a,b],j)=>{const k=ez((t-A(8)-j*.25)/.3),x=70+j*605;box(x,230,570,500,PAP,k,26);tx('ABC'[j],x+285,370,110,GRN,'center',k);tx(a,x+285,540,110,INK,'center',k,530);tx(b,x+285,660,80,INK,'center',k)})}},
// 最初の当たり
async(t,A,i,E)=>{const L=[{at:-9,d:'23.11.4',s:'お預け入れ',i:1000000,b:1000000},{at:.9,d:'23.11.4',s:'36レース はずれ',o:3600,b:996400},{at:A(1)+.2,d:'23.11.5',s:'36レース はずれ',o:3600,b:992800},{at:A(2)+.3,d:'23.11.26',s:'11月は、0勝',b:973600},{at:A(3)+.2,d:'23.12.28',s:'12月も、0勝',b:944900}];
 if(t<A(4))await book(L,t);
 else if(t<A(5)){sky(1,t);await zk('newyear',1180,150,600,ez((t-A(4)-1.4)/.4));tb('有馬記念も、はずれ',600,330,110,W,'center',i(4));tb('600レースをこえて、0勝',610,560,92,Y,'center',ez((t-A(4)-1.6)/.4))}
 else if(t<A(6))await track(t,0,{lab:t<A(5)+1.9?'2024年1月13日':'小倉 第10レース'});
 else if(t<A(7)){await track(t,cl((t-A(6))/2.2),{tag:'11番人気'});if(t>A(6)+2.9)stamp('1着！',560,190,150,(t-A(6)-2.9)/.25,{fill:'#fff'})}
 else if(t<A(8)){burst(t);tx('651レース目の',960,300,150,INK,'center',i(7));pop('初勝利',960,620,300,(t-A(7)-1.2)/.35,RD)}
 else{cloth();await page(160,70,1600,710,async()=>{tx('使ったお金',80,230,80,SB);tx(num(65100*cl((t-A(8)-.3)/1.2))+'円',1520,250,190,INK,'right');bar(60,355,1480,5,LN);const k=i(9);tx('戻ったお金',80,540,80,SB,'left',k);if(t>A(9))pop('4,360円',1520,560,190,(t-A(9)-.5)/.35,RD,'right')})}},
// 1,593連敗
async(t,A,i,E)=>{const C=(a,b,t0,d)=>a+(b-a)*cl((t-t0)/d);
 if(t<A(1)){cloth();tb('本当に長かったのは',960,350,130,'#fff','center',i(0));tb('ここから',960,620,230,Y,'center',ez((t-A(0)-1.5)/.4))}
 else if(t<A(2)){const f=(t-A(1))/(A(2)-A(1));sky(1,t);count(C(0,476,A(1)+.2,A(2)-A(1)-.5),f<.45?'1月':'2月',938460-46800*cl(f*1.1))}
 else if(t<A(3)){sky(3,t);count(C(476,812,A(2),2),'3月',891660-33600*cl((t-A(2))/2))}
 else if(t<A(4)){sky(4,t);count(C(812,1100,A(3),2.2),'4月',858060-28800*cl((t-A(3))/2.2))}
 else if(t<A(5)){sky(5,t);count(C(1100,1364,A(4),2),'5月',829260-26400*cl((t-A(4))/2));tb('ダービーの日も、はずれ',790,160,72,W,'center',ez((t-A(4)-1.1)/.3))}
 else if(t<A(6)){sky(6,t);count(C(1364,1592,A(5),2.2),'6月',802860-22800*cl((t-A(5))/2.2))}
 else if(t<A(7)){cloth();[['1着','0回',300,'#ffd84a',0],['2着','7回',210,'#dfe7ea',.5],['3着','17回',140,'#e3b183',2]].forEach(([n,v,h,col,d],j)=>{const k=ez((t-A(6)-d)/.35),x=[960,420,1500][j];box(x-250,760-h*k,500,h*k+40,col,1,12);tx(n,x,760-h*k+78,70,INK,'center',k);pop(v,x,730-h*k-20,170,(t-A(6)-d-.1)/.35,j?'#fff':'#ffd84a')})}
 else if(t<A(8)){cloth();await page(260,120,1400,600,async()=>{tx('単勝は、1着だけ',700,190,110,INK,'center');tx('2着 → 0円',700,370,120,SB,'center',ez((t-A(7)-.6)/.3));tx('3着 → 0円',700,520,120,SB,'center',ez((t-A(7)-1)/.3))},{rot:-.015})}
 else if(t<A(9))await track(t,0,{lab:t<A(8)+1.9?'2024年6月23日':'東京 第1レース'});
 else if(t<A(10)){await track(t,cl((t-A(9))/2),{tag:'10番人気',main:1});if(t>A(9)+2.5)stamp('1着！',560,190,150,(t-A(9)-2.5)/.25,{fill:'#fff'})}
 else if(t<A(11)){burst(t);tx('1,593連敗',960,330,200,INK,'center',i(10));if(t>A(10)+1.5)stamp('ストップ！',960,550,170,(t-A(10)-1.5)/.25,{fill:'#fff',rot:-.05});tx('単勝 174倍',960,800,88,INK,'center',ez((t-A(10)-2.2)/.3))}
 else{cloth();await page(70,50,1780,750,async()=>{tx('いちばん長い連敗',60,110,70,INK);tx('1番人気',60,300,64,BL);bar(60,330,20*1660/1593*ez((t-A(11)-.6)/.3),110,BL);tx('およそ 20回',110,412,84,BL,'left',ez((t-A(11)-1.6)/.3));tx('最低人気',60,540,64,RD);bar(60,570,1660*ez((t-A(11)-.3)/1.2),110,RD);tx('1,593回',1690,650,84,'#fff','right',ez((t-A(11)-1.2)/.3))})}},
// ベスト5
async(t,A,i,E)=>{
 if(t<A(1)){cloth();tx('3年間の当たり',960,210,100,'#fff','center');pop('32回',960,560,360,(t-A(0)-1.2)/.35,'#ffd84a');tx('10,330レースのうち',960,730,80,'#cfe8da','center',ez((t-1.6)/.3))}
 else if(t<A(4)||t<A(4)+.3){cloth();const at=j=>[A(4)+.2,A(3)+1.5,A(3),A(2)+1.6,A(2)][j],P=[[40,0],[410,1],[785,2],[1160,3],[1535,4]];tx('大当たり ベスト5',960,120,86,'#ffd84a','center');for(const[x,j]of P){const q=4-j;if(t<at(q)){box(x,210,345,500,'rgba(0,0,0,.22)',1,16);tx(q+1+'位',x+172,490,100,'rgba(255,255,255,.35)','center')}else await gold(q,x,210,345,500,(t-at(q))/.35,.6)}}
 else if(t<A(5)){cloth();await gold(0,420,50,1080,750,(t-A(4)+.1)/.4)}
 else if(t<A(6)){burst(t);coin(330,430,170,'100円','#f4f0e2',1);tx('→',620,490,150,INK,'center');pop('38,820円',1230,520,260,(t-A(5)-.8)/.35,RD,'center',1080);tx('夢のような、当たり',960,780,84,INK,'center',ez((t-A(5)-2.4)/.35))}
 else{cloth();await page(70,50,1780,750,async()=>{tx('388倍で、取り返せるのは',60,110,70,INK);tx('大当たり 1回',60,290,64,'#b8790a');bar(60,320,388*1660/1593*ez((t-A(6)-.5)/.6),120,GD);tx('388レース分',490,410,84,'#b8790a','left',ez((t-A(6)-1.1)/.3));const k=(t-A(7)-.2)/1;if(k>0){tx('いちばん長い連敗',60,540,64,RD);bar(60,570,1660*ez(k),120,RD);tx('1,593レース分',1690,658,84,'#fff','right',cl(k*3-2))}})}},
// 3年後の残高
async(t,A,i,E)=>{
 if(t<A(1)){const u=cl((t-.3)/(A(1)-.4));await book(ROWS,1e3,{up:1+u*u*310})}
 else if(t<A(2)){cloth();await page(70,40,1780,770,async()=>{tx('最低人気が勝つのは',60,110,70,INK);dots(323,60,150,1660,34,(t-A(1)+.2)/.8,[31]);});if(t>A(1)+1.1)stamp('323レースに 1回',960,450,150,(t-A(1)-1.1)/.25,{fill:'#fff',rot:-.04})}
 else if(t<A(6)){cloth();await page(40,24,1840,806,async()=>{tx('通帳の残高',50,86,56,INK);const v=[1e6,...DATA.D.map(d=>1e6+d[2])],p=323*cl((t-A(2)-.1)/(A(3)-A(2)+.4)),X=j=>230+1500*j/323,Y=q=>700-(q-3e5)/7.6e5*560;for(let q=4e5;q<=1e6;q+=2e5){line([[230,Y(q)],[1730,Y(q)]],LN,3);tx(q/1e4+'万',210,Y(q)+16,46,SB,'right')}line([[230,Y(1e6)],[1730,Y(1e6)]],RD,4,[14,12]);tx('はじめの 100万円',1730,Y(1e6)-22,46,RD,'right');[['2024年',20],['2025年',128],['2026年',236]].forEach(([s,j])=>tx(s,X(j),762,44,SB));
   const P=[];for(let j=0;j<=p;j++)P.push([X(j),Y(v[j])]);line(P,GRN,10);DATA.W.forEach(w=>{const j=DATA.D.findIndex(d=>d[0]==w[0].slice(2))+1;if(j<=p){c.fillStyle=GD;c.beginPath();c.arc(X(j),Y(v[j]),w[4]>20000?20:12,0,7);c.fill()}});tx('● 当たった日',260,660,44,GD)});
   if(t>A(4)){dark(.45);await page(360,180,1200,480,async()=>{tx('3年後の残高',600,140,76,SB,'center');pop('372,130円',600,335,220,(t-A(4))/.35,RD,'center',1120);tx('100万円から 627,870円のマイナス',600,445,54,INK,'center',ez((t-A(4)-1)/.3))},{k:1});if(t>A(5)){await page(360,180,1200,480,async()=>{coin(330,240,160,'100円','#dbe8df',1,INK);tx('→',600,290,120,INK,'center');coin(880,240,Math.round(160*.72),'39円','#f0b3a8',ez((t-A(5)-.5)/.35),INK)})}}}
 else{cloth();const k2=t>A(7),k3=t>A(8);await page(70,40,1780,770,async()=>{tx('3年後、100万円は',60,110,70,INK);const B=(y,n,v,col,k,s)=>{tx(n,60,y-26,64,col,'left',cl(k*3));bar(60,y,1660,130,'#ece9da');bar(60,y,1660*v/1e6*ez(k),130,col);tx(s,Math.max(90,60+1660*v/1e6*ez(k)-26),y+94,84,'#fff','right',cl(k*3-2))};B(260,'1番人気',782570,BL,(t-A(6)-.5)/.8*(k2?3:1),k2?'782,570円':'？');B(520,'最低人気',372130,RD,(t-A(6)+.4)/.5,'372,130円');if(k3)tx('減る速さは、およそ 3倍',1720,738,70,RD,'right',ez((t-A(8)-1.4)/.3))})}},
// 10年分の集計
async(t,A,i,E)=>{
 if(t<A(1)){cloth();tb('3年だけなら',1180,350,140,'#fff','center',i(0));tb('たまたま？',1180,590,200,Y,'center',ez((t-A(0)-1.4)/.35));await zk('question',110,150,620,1)}
 else if(t<A(2)){cloth();await page(200,90,1520,670,async()=>{tx('公開されている集計',760,170,84,SB,'center');pop('10年分',760,440,270,(t-A(1)-1)/.35,GRN);tx('2016年10月〜2026年10月',760,590,76,INK,'center',ez((t-A(1)-1.5)/.3))},{rot:-.015})}
 else if(t<A(6)){cloth();await piles(JRA,'中央競馬の、人気ごとの成績','10年間の単勝',A(2)-.1,t,t>A(5)?(t>A(5)+1.7?[16,17]:[17]):t>A(4)?[10,11,12,13,14,15,16,17]:t>A(3)?(t>A(3)+1.6?[4,6]:[4]):t>A(2)+2.6?[0]:[])}
 else if(t<A(9)){cloth();await piles(NAR,'地方競馬の、人気ごとの成績','10年間の単勝',A(6),t,t>A(7)?[14]:[]);if(t>A(8)){dark(.5);await page(460,170,1000,500,async()=>{tx('地方の 15番人気',500,110,70,SB,'center');coin(260,300,140,'100円','#dbe8df',1,INK);tx('→',500,340,110,INK,'center');pop('2円',760,370,200,(t-A(8)-1.2)/.35,RD);tx('10年で 2,116頭',500,468,54,INK,'center')})}}
 else{cloth();tb('10年分でも',960,350,150,'#fff','center',i(9));tb('答えは、同じ',960,610,210,Y,'center',ez((t-A(9)-1)/.35))}},
// なぜ損なのか
async(t,A,i,E)=>{
 if(t<A(1)){cloth();await page(700,110,1120,640,async()=>{tx('人気のない馬は',560,260,120,INK,'center');tx('なぜ、損なのか',560,470,140,RD,'center',ez((t-1.4)/.35))},{rot:.015});await zk('think',90,160,600,1)}
 else if(t<A(2)){cloth();tx('みんなの売り上げ',480,110,80,'#fff','center');for(let j=0;j<10;j++){const k=ez((t-A(1)-.1-j*.08)/.3),out=j>7,g=ez((t-A(1)-2)/.5),x=480+(j%2?150:-150)+(j<8?g*780:0),y=610-Math.floor(j/2)*104;box(x-130,y-46,260,92,out?'#8fa79b':'#ffd84a',k,14);tx('10%',x,y+20,54,INK,'center',k)}tx('当たった人に 80%',1260,770,84,'#ffd84a','center',ez((t-A(1)-2.3)/.3));tx('20%',480,770,70,'#cfe8da','center',ez((t-A(1)-2.3)/.3))}
 else if(t<A(4)){cloth();const q=Math.sin(t*1.5)*.02;scale(q,(x,y)=>{tx('実力',x,y-40,110,'#fff','center')},(x,y)=>{bag(x,y+6,170);tx('お金',x,y+130,64,'#cfe8da','center')});if(t>A(3)){box(620,290,680,190,'rgba(10,45,34,.92)',i(3),20);tx('100円 → およそ80円',960,412,68,'#ffd84a','center',i(3),640)}}
 else if(t<A(5)){cloth();const k=i(4);scale(.015,(x,y)=>tx('実力',x,y-40,110,'#fff','center'),(x,y)=>bag(x,y+6,176));box(620,290,680,190,'rgba(10,45,34,.92)',k,20);tx('1番人気 79円',960,416,84,'#ffd84a','center',k,640)}
 else if(t<A(7)){cloth();const u=ez((t-A(5))/1),two=t>A(6);scale(.02+.2*u,(x,y)=>tx('実力',x,y-40,80,'#fff','center'),(x,y)=>{bag(x-(two?90:0),y+6,176);if(two)bag(x+95,y+6,176,ez((t-A(6))/.3))});box(600,290,720,190,'rgba(10,45,34,.92)',1,20);tx(two?'実力の 2倍も買われる':'最低人気 39円',960,414,two?64:84,'#ffd84a','center',1,680)}
 else if(t<A(8)){await art('ban-morning.jpg',(t-A(7))/6,.5,1,.06);dark(.35);tb('少しのお金で',960,360,140,W,'center',i(7));tb('大きな夢を',960,610,220,Y,'center',ez((t-A(7)-1.1)/.35))}
 else{cloth();await page(260,90,1400,660,async()=>{tx('商品名　夢',80,170,100,INK);bar(60,230,1280,5,LN);tx('本当の値段',80,370,76,SB);tx('39円',1320,380,140,SB,'right');tx('売られている値段',80,560,76,INK);pop('80円',1320,580,180,(t-A(8)-1.4)/.35,RD,'right')},{rot:-.02});if(t>A(8)+2)stamp('割高',1340,190,110,(t-A(8)-2)/.25,{fill:'#fff'})}},
// 勝つ日の共通点
async(t,A,i,E)=>{
 if(t<A(1)){cloth();for(let j=0;j<32;j++){const k=ez((t-.2-j*.03)/.25);coin(206+(j%11)*151,200+Math.floor(j/11)*190,66,'勝ち','#ffd84a',k,INK)}box(1320,505,520,150,'rgba(0,0,0,0)',0);tx('32回の勝ちに、共通点は？',960,770,96,'#fff','center',ez((t-A(0)-2)/.35))}
 else if(t<A(2)){cloth();tb('共通点 その1',960,330,110,'#fff','center',i(1));pop('頭数',960,640,270,(t-A(1)-.9)/.35,'#ffd84a')}
 else if(t<A(5)){cloth();await page(40,24,900,806,async()=>{tx('12頭以上',450,96,72,INK,'center');dots(530,40,120,820,31,(t-A(2)+.2)/.8,[311]);tx('530回に 1回',450,752,92,RD,'center',ez((t-A(2)-1.6)/.3))});await page(980,24,900,806,async()=>{tx('11頭以下',450,96,72,INK,'center',t>A(3)?1:.3);if(t>A(3)){dots(140,160,170,580,14,(t-A(3)+.1)/.5,[123]);tx('140回に 1回',450,752,92,RD,'center',ez((t-A(3)-1.3)/.3))}});if(t>A(4))stamp('4倍近い',960,430,150,(t-A(4)-1.4)/.25,{fill:'#fff'})}
 else if(t<A(6)){cloth();tb('共通点 その2',960,330,110,'#fff','center',i(5));pop('位置',960,640,270,(t-A(5)-.9)/.35,'#ffd84a')}
 else if(t<A(9)){const g=c.createLinearGradient(0,0,0,850);g.addColorStop(0,'#6fa85d');g.addColorStop(1,'#5b9449');c.fillStyle=g;c.fillRect(0,0,1920,850);for(let x=0;x<1920;x+=160)if((x/160)%2)bar(x,0,160,850,'rgba(255,255,255,.06)');line([[0,160],[1920,160]],'#fff',10);line([[0,700],[1920,700]],'#fff',10);
  bar(1200,166,640,528,'rgba(255,216,74,.32)');tx('最後の直線の入口',60,110,64,'#fff');tx('3番手以内',1520,260,80,'#fff6cf','center');const Q=[[1740,420],[1560,520],[1370,380],[1130,560],[1010,340],[880,470],[760,600],[640,360],[520,500],[400,620],[300,400],[180,540]];Q.forEach(([x,y],j)=>coin(x+8*Math.sin(t*3+j),y,50,j+1+'',j<3?'#ffd84a':'#eef4ef',1,INK));
  if(t<A(7)){box(0,714,1920,136,'rgba(16,60,40,.9)',1,0);tx('ここに入れる最低人気は',60,805,72,'#fff','left',i(6));pop('10頭に 1頭未満',1400,815,104,(t-A(6)-2.6)/.35,'#ffd84a')}
  else if(t<A(8)){box(0,714,1920,136,'rgba(16,60,40,.9)',1,0);tx('でも、勝った32頭のうち',60,805,72,'#fff');pop('16頭',1240,820,130,(t-A(7)-1.8)/.35,'#ffd84a');tx('が、前の3頭',1880,805,72,'#fff','right',ez((t-A(7)-2.1)/.3))}
  else{dark(.35);tb('大穴の半分は',960,360,130,W,'center',i(8));tb('前で粘った馬',960,600,200,Y,'center',ez((t-A(8)-1)/.35))}}
 else{cloth();await page(200,80,1520,690,async()=>{tx('11頭以下の、最低人気だけ',760,150,84,INK,'center');coin(400,390,160,'100円','#dbe8df',i(9),INK);tx('→',760,450,140,INK,'center');coin(1120,390,126,'63円','#f0b3a8',ez((t-A(9)-1.8)/.35),INK);tx('まだ、赤字',760,640,90,RD,'center',ez((t-A(9)-3)/.35))})}},
// ひっくり返った日
async(t,A,i,E)=>{const V=[14,3,7,2,9,5,11,4,12,6,8,10,13,1];
 if(t<A(1)){cloth();tb('3年間で、1度だけ',960,370,140,'#fff','center',i(0));tb('不思議なレース',960,620,190,Y,'center',ez((t-A(0)-1.7)/.35))}
 else if(t<A(2))await track(t,0,{lab:t<A(1)+1.9?'2025年6月15日':'東京 第11レース'});
 else{cloth();const q=t>A(4)?ez((t-A(4)-1.3)/.8):0;c.save();c.translate(960,425);c.rotate(Math.PI*q);c.translate(-960,-425);const up=(s,x,y,z,col,a=1)=>{c.save();c.translate(x,y);c.rotate(-Math.PI*q);tx(s,0,z*.36,z,col,'center',a);c.restore()};
  [[0,150,'1着','14番人気',RD,A(2)+.9,'#fff3c4'],[1,700,'14着','1番人気',BL,A(3)+1.2,'#e3ecf7']].forEach(([_,y,r,p,col,at,bg])=>{box(240,y-100,1440,200,bg,1,22);up(r,460,y,110,INK);up(t>at?p:'？',1130,y,150,col)});
  for(let j=0;j<12;j++){const x=300+(j%6)*264,y=330+Math.floor(j/6)*105;box(x-118,y-42,236,84,'rgba(255,255,255,.16)',1,12);up(j+2+'着',x,y,44,'#cfe8da')}c.restore()}},
// 最低人気がG1を勝った日
async(t,A,i,E)=>{const S=[['1989年','エリザベス女王杯','サンドピアリス','20頭中 20番人気','430倍'],['2000年','スプリンターズS','ダイタクヤマト','16頭中 16番人気','257倍'],['2014年','フェブラリーS','コパノリッキー','16頭中 16番人気','272倍']];
 if(t<A(1)){await art('ban-graded.jpg',t/5,.5,1,.06);dark(.45);tb('伝説の、3頭',960,500,210,Y,'center',ez((t-.6)/.35))}
 else if(t<A(2)){cloth();tx('平地のG1を、最低人気が勝ったのは',960,210,84,'#fff','center',i(1));pop('3回だけ',960,540,300,(t-A(1)-2.2)/.35,'#ffd84a');tx('1984年から、2026年まで',960,740,70,'#cfe8da','center',ez((t-A(1)-2.6)/.3))}
 else if(t<A(5)){c.fillStyle='#57503f';c.fillRect(0,0,1920,850);for(let j=0;j<3;j++)await paper(40+j*625,50+(j%2)*24,590,730,(t-A(2+j)+.1)/.4,[-.02,.012,.025][j],async()=>{const[y,g,h,p,o]=S[j],K='#3a3226';bar(24,24,542,8,K);tx(y,295,116,80,K,'center');tx(g,295,186,56,K,'center',1,530);bar(24,214,542,4,K);tx(h,295,330,76,K,'center',1,540);tx(p,295,420,54,K,'center');bar(24,452,542,4,K);tx('単勝',295,530,54,K,'center');tx(o,295,670,146,'#a8271c','center')})}
 else if(t<A(6)){cloth();await page(700,110,1120,640,async()=>{tx('大穴で勝った馬の',560,250,110,INK,'center');tx('次のレースは？',560,460,140,RD,'center',ez((t-A(5)-1.4)/.35))},{rot:.015});await zk('binoculars',90,160,600,1)}
 else if(t<A(7)){cloth();await page(40,24,1840,806,async()=>{tx('大穴で勝った馬の、次のレース',60,92,62,INK);const H=Array.from({length:21},(_,j)=>(j*23+11)%497);dots(497,50,126,1740,36,(t-A(6)+.1)/1,t>A(6)+2.4?H:[])});if(t>A(6)+2.6)stamp('また勝ったのは 21頭',960,430,130,(t-A(6)-2.6)/.25,{fill:'#fff',rot:-.03})}
 else if(t<A(8)){await track(t,cl((t-A(7))/2.4),{dirt:1,main:2});tb('コパノリッキーは',960,140,100,W,'center',i(7));tb('勝ち続ける',960,290,130,Y,'center',ez((t-A(7)-2)/.35))}
 else if(t<A(9)){cloth();const n=Math.min(11,Math.floor((t-A(8)-.4)/.17)+1);for(let j=0;j<11;j++){const x=190+(j%6)*308+(j>5?154:0),y=250+Math.floor(j/6)*270;coin(x,y,112,j<n?'G1級':'',j<n?'#ffd84a':'rgba(255,255,255,.12)',1,INK)}tx('G1級のレース',520,800,84,'#fff','center');pop('11勝',1290,810,150,(t-A(8)-2)/.35,'#ffd84a')}
 else if(t<A(10)){burst(t);tx('G1級の勝ち数',960,260,110,INK,'center');pop('日本の最多記録',960,560,220,(t-A(9)-.2)/.35,RD,'center',1700);tx('（2017年の引退まで）',960,720,70,INK,'center',ez((t-A(9)-.9)/.3))}
 else{cloth();[['2014年2月','16頭中 16番人気','#dbe8df',INK,0],['2017年12月','勝ち星 日本一','#ffd84a',RD,1.9]].forEach(([d,s,bg,col,at],j)=>{const k=ez((t-A(10)-at)/.4),x=90+j*930;box(x,180,810,500,bg,k,28);tx(d,x+405,310,70,INK,'center',k);tx(s,x+405,510,j?112:92,col,'center',k,760)});tx('→',960,470,100,'#fff','center',ez((t-A(10)-1.6)/.3))}},
// まとめ
async(t,A,i,E)=>{const q=t-E+9.6;
 if(q>0){c.fillStyle=BG;c.fillRect(0,0,1920,850);if(t>E-9)endcard(t,E);return}
 if(t<A(1)){cloth();await page(520,40,880,770,async()=>{bar(0,0,880,770,GRN);c.strokeStyle='#e7c667';c.lineWidth=6;c.strokeRect(36,36,808,698);tx('まとめ',440,330,180,'#f3dc94','center');tx('最低人気の 3年間',440,520,84,'#fff','center')},{rot:-.03,k:1})}
 else if(t<A(3)){await book([{at:-9,d:'23.11.4',s:'お預け入れ',i:1000000,b:1000000},{at:A(1)+2,d:'26.10.25',s:'3年後の残高',b:372130,hot:1},{at:A(2)+.1,d:'勝つのは',s:'323レースに1回'},{at:A(2)+3,d:'最長連敗',s:'1,593回'}],t)}
 else if(t<A(4)){await art('ban-pause.jpg',(t-A(3))/6,.5,1,.06);dark(.45);tb('買い続けるには',960,360,130,W,'center',i(3));tb('高すぎる夢',960,620,220,Y,'center',ez((t-A(3)-1.2)/.35))}
 else if(t<A(5)){cloth();for(let j=0;j<18;j++){const h=Math.floor(t*6)%18==j;coin(250+(j%9)*178,330+Math.floor(j/9)*220,82,'？',h?'#ffd84a':'#dbe8df',1,INK)}tx('次に来るのは、どの馬か',960,760,90,'#fff','center',i(4))}
 else if(t<A(6)){cloth();await page(60,40,1800,770,async()=>{tx('競馬全頭ログ',60,110,70,GRN);tx('見本',1740,108,40,SB,'right');[['1番人気','○○○○○','38点','前走は0.2秒差の2着。ここでも上位。'],['8番人気','△△△△','27点','近走は5着前後。展開の助けが要る。'],['18番人気','□□□□□','18点','近5走は8〜12着。今回は距離が変わる。']].forEach(([p,n,s,m],j)=>{const y=160+j*198,k=ez((t-A(5)-.5-j*.5)/.35);box(40,y,1720,176,j==2?'#fff3c4':'#eef5ef',k,14);tx(p,70,y+72,46,j==2?RD:SB,'left',k);tx(n,70,y+142,56,INK,'left',k);tx(s,640,y+120,92,j==2?RD:INK,'right',k);tx(m,690,y+112,50,INK,'left',k,1040)})})}
 else if(t<A(7)){await art('ban-results.jpg',(t-A(6))/7,.5,1,.05);dark(.5);tb('当たりも外れも、隠さない',960,330,110,W,'center',i(6));tb('目標は、1円でも増やす',960,580,140,Y,'center',ez((t-A(6)-2.2)/.35))}
 else if(t<A(8)){cloth();tx('今日の予想は、無料',960,300,130,'#fff','center',i(7));box(360,400,1200,190,'#ffd84a',ez((t-A(7)-1.6)/.35),30);tx('リンクは、説明欄',960,530,110,INK,'center',ez((t-A(7)-1.6)/.35))}
 else if(t<A(10)){cloth();tx('あなたが当てた',1230,240,90,'#fff','center',i(8));tx('いちばん人気のなかった馬',1230,370,84,'#fff','center',i(8),1260);pop('何番人気？',1230,620,190,(t-A(8)-2.4)/.35,'#ffd84a');await zk('letter',60,190,560,1)}
 else{cloth();tx('馬券は、20歳になってから',960,460,110,'#fff','center',i(10))}}
];

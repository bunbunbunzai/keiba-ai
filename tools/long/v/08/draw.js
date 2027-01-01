// 8本目：AIの答案を、赤ペンで採点する。見せ方は「机の上の答案用紙」
const INK='#1b2942',RD='#dc2b23',PP='#fffdf6',SB='#66738a',YL='#ffd530',BL='#2f6fd0',GN='#1b8f58',OR='#e8822e',BR='#a0703a';
function desk(){const g=c.createLinearGradient(0,0,0,850);g.addColorStop(0,'#d8b88a');g.addColorStop(1,'#c6a273');c.fillStyle=g;c.fillRect(0,0,1920,850);c.strokeStyle='rgba(110,72,34,.14)';c.lineWidth=3;for(let y=26;y<850;y+=54){c.beginPath();for(let x=0;x<=1920;x+=96)x?c.lineTo(x,y+Math.sin(x/230+y*.7)*8):c.moveTo(x,y+Math.sin(y*.7)*8);c.stroke()}}
// 紙。k=0〜1で下からすべりこむ。中は紙の左上が(0,0)
async function sheet(x,y,w,h,k,fn,{rot=0,rule=0,col=PP}={}){k=ez(k);if(k<=0)return;c.save();c.translate(x+w/2,y+h/2+(1-k)*950);c.rotate(rot);c.translate(-w/2,-h/2);c.shadowColor='rgba(60,35,10,.38)';c.shadowBlur=30;c.shadowOffsetY=12;c.fillStyle=col;c.beginPath();c.roundRect(0,0,w,h,8);c.fill();c.shadowColor='transparent';c.shadowBlur=c.shadowOffsetY=0;if(rule){c.strokeStyle='#dbe5f1';c.lineWidth=2;for(let q=rule;q<h-20;q+=rule){c.beginPath();c.moveTo(24,q);c.lineTo(w-24,q);c.stroke()}}await fn();c.restore();c.globalAlpha=1}
// 大きい1枚
const big=(k,fn,o)=>sheet(60,32,1800,790,k,fn,o);
// 赤ペン：丸・バツ・花丸・線
function pen(P,k,col=RD,w=16){if(k<=0)return;const n=P.length-1,q=n*cl(k),m=Math.floor(q),L=P.slice(0,m+1);if(q>m)L.push([P[m][0]+(P[m+1][0]-P[m][0])*(q-m),P[m][1]+(P[m+1][1]-P[m][1])*(q-m)]);line(L,col,w)}
function maru(x,y,r,k,w=16,col=RD){const P=[];for(let i=0;i<=40;i++){const t=-1.9+i/40*6.7,q=r*(1+.045*Math.sin(i/8));P.push([x+Math.cos(t)*q*1.06,y+Math.sin(t)*q*.96])}pen(P,k,col,w)}
function batsu(x,y,r,k,w=18,col=RD){pen([[x-r,y-r*.92],[x-r*.15,y-r*.08],[x+r,y+r*.95]],k*2,col,w);pen([[x+r*.95,y-r],[x+r*.05,y+r*.04],[x-r*.97,y+r*.9]],k*2-1,col,w)}
function hana(x,y,r,k,w=14){const P=[],Q=[];for(let i=0;i<=80;i++){const u=i/80,t=-1.6+u*15.6,q=r*(.1+.46*u);P.push([x+Math.cos(t)*q,y+Math.sin(t)*q])}for(let i=0;i<=120;i++){const t=-1.6+i/120*6.35,q=r*(.74+.26*Math.abs(Math.sin(t*4)));Q.push([x+Math.cos(t)*q,y+Math.sin(t)*q])}pen(P,k*2,RD,w);pen(Q,k*2-1,RD,w)}
// はんこ
function stamp(s,x,y,z,k,{col=RD,rot=-.13,fill}={}){if(k<=0)return;const q=1+(1-ez(k))*1.3;c.save();c.translate(x,y);c.rotate(rot);c.scale(q,q);c.globalAlpha=cl(k*3);c.font=z+'px N';const w=c.measureText(s).width+z*.62;c.beginPath();c.roundRect(-w/2,-z*.78,w,z*1.52,z*.18);if(fill){c.fillStyle=fill;c.fill()}c.strokeStyle=col;c.lineWidth=z*.09;c.stroke();c.fillStyle=col;c.textAlign='center';c.fillText(s,0,z*.35);c.restore();c.globalAlpha=1}
const MK='rgba(255,213,48,.72)';
const wd=(s,z)=>{c.font=z+'px N';return c.measureText(s).width};
// 字に蛍光ペン（左そろえ／中央）
function mt(s,x,y,z,k,col=INK,al='left',a=1,mc=MK){const w=wd(s,z),X=al=='center'?x-w/2:al=='right'?x-w:x;if(k>0)bar(X-10,y-z*.84,(w+20)*ez(k),z*1.08,mc,a);tx(s,x,y,z,col,al,a)}
// 折り返しの文。n=何文字目まで出すか、w=蛍光ペンを引く言葉、k=ペンの進み
function para(s,x,y,z,mw,lh,{n=1e9,w=[],k=0,col=INK}={}){c.font=z+'px N';const L=[];let l='';for(const ch of s){if(ch=='\n'){L.push(l);l='';continue}if(c.measureText(l+ch).width>mw&&!'。、・」'.includes(ch)){L.push(l);l=''}l+=ch}L.push(l);let q=0;L.forEach((l,i)=>{const Y=y+i*lh;if(k>0)w.forEach(r=>{let p=-1;while((p=l.indexOf(r,p+1))>=0)bar(x+wd(l.slice(0,p),z)-4,Y-z*.84,(wd(r,z)+8)*ez(k),z*1.08,MK)});tx(l.slice(0,Math.max(0,Math.floor(n-q))),x,Y,z,col);q+=l.length});return L.length}
const hd=(s,sub)=>{tx(s,60,96,56,INK);if(sub)tx(sub,1740,94,36,SB,'right')};
// 点数の棒（最下位だけ赤）
function pts(S,x,y,w,h,k,lab=1){const n=S.length,s=w/n;S.forEach((v,j)=>{const e=ez((k*1.6-j*.06)/.6),H=h*v/40*e,l=j==n-1;bar(x+s*j+s*.14,y-H,s*.72,H,l?RD:'#b9c5d6');if(lab)tx(String(v),x+s*j+s/2,y-H-14,Math.min(38,s*.5),l?RD:SB,'center',cl(e*3-2));tx(l?'ビリ':j+1+'位',x+s*j+s/2,y+40,Math.min(32,s*.42),l?RD:SB,'center',cl(e*3))})}
// 小さい答案。G(j)=[紙の色, こさ]
function mini(x,y,w,h,col,a=1,k=1){if(a<=0)return;box(x+4,y+6,w,h,'rgba(60,35,10,.25)',a,6);box(x,y,w,h,col,a,6);c.globalAlpha=a;bar(x+w*.14,y+h*.18,w*.5,h*.05,'#aab5c6',a);bar(x+w*.14,y+h*.3,w*.72,h*.05,'#aab5c6',a);c.globalAlpha=a;if(k>0){c.save();c.globalAlpha=a;const r=w*.26,X=x+w*.5,Y=y+h*.64;c.strokeStyle=RD;c.lineWidth=w*.085;c.lineCap='round';c.beginPath();c.moveTo(X-r,Y-r);c.lineTo(X+r,Y+r);c.moveTo(X+r,Y-r);c.lineTo(X-r,Y+r);c.stroke();c.restore()}c.globalAlpha=1}
const grid34=(x,y,G)=>{for(let j=0;j<34;j++){const[col,a]=G(j);mini(x+(j%12)*142,y+Math.floor(j/12)*196,122,170,col,a)}};
const SORT=DATA.W.map((w,i)=>i).sort((a,b)=>[1,2,0].indexOf(DATA.W[a].g)-[1,2,0].indexOf(DATA.W[b].g)); // 知らない馬15・帯広9・ほか10 の順
// マークシート（2,786問）。X=バツの番号の集まり
const COLS=74;function marks(X,p=1,pulse=0){for(let n=0;n<2786*p;n++){const x=46+(n%COLS)*23.1,y=136+Math.floor(n/COLS)*16.6;if(X.has(n))continue;c.fillStyle='#cdd6e3';c.fillRect(x,y,15,9)}X.forEach(n=>{if(n>=2786*p)return;const x=46+(n%COLS)*23.1+7.5,y=136+Math.floor(n/COLS)*16.6+4.5,r=9+pulse;c.strokeStyle=RD;c.lineWidth=5;c.beginPath();c.moveTo(x-r,y-r*.8);c.lineTo(x+r,y+r*.8);c.moveTo(x+r,y-r*.8);c.lineTo(x-r,y+r*.8);c.stroke()})}
const X34=new Set(DATA.ix),X266=(()=>{const s=new Set();let q=7;while(s.size<266){q=(q*16807)%2147483647;s.add(q%2786)}return s})();
// 大外れの答案
const MON={5:{d:'11月26日　園田 第7レース',n:11,h:'サニーサイドラガー',c:'中央からの転入初戦。\n中央では大敗が多く、1月以来10か月ぶりの\n実戦になる。',w:['大敗が多く','10か月ぶり'],x:'57倍',S:[34,33,31,30,30,28,27,26,24,20,18]},
4:{d:'11月23日　帯広 第8レース',n:10,h:'ニシオギオリジン',c:'9月に1着があるが、\n近3走は7〜10着と大きく負けている。',w:['近3走は7〜10着'],x:'77倍',S:[31,29,28,28,28,26,25,24,24,18]},
3:{d:'11月1日　佐賀 第10レース',n:10,h:'シノノメ',c:'近2走は12着・11着と大敗が続いている。\n巻き返しには上積みが要る。',w:['12着・11着','大敗'],x:'87倍',S:[35,33,32,27,27,27,25,24,22,21]},
2:{d:'11月6日　園田 第9レース',n:9,h:'シタベッド',c:'8歳で、園田に来てからは7着・8着。\n上位との差はまだある。',w:['上位との差はまだある。'],x:'119倍',S:[35,33,32,32,28,28,27,24,23]},
1:{d:'12月26日　佐賀 第5レース',n:9,h:'エコロマーズ',c:'南関東から移って初戦の前走は3.4秒差の8着。',w:['南関東から移って初戦'],x:'240倍',S:[37,33,32,31,27,25,24,20,19]}};
async function mon(r,t,a0,a1,a2,o={}){const m=MON[r];desk();await big((t-a0)/.45,async()=>{box(40,34,210,116,r==1?'#c8961e':RD,1,14);tx(r+'位',145,122,84,'#fff','center');tx(m.d,290,118,62,INK);tx(m.n+'頭',1740,116,54,SB,'right');bar(40,176,1720,4,INK);
 tx('問　いちばん勝てない馬は？',60,256,44,SB);const a=ez((t-a0-.7)/.4);tx('AIの答え',60,338,42,BL,'left',a);tx(m.h,60,432,90,INK,'left',a,960);
 tx('理由',60,532,42,BL,'left',cl((t-a1)*3));para(m.c,60,604,48,1010,70,{n:(t-a1)*26,w:m.w,k:(t-a1-1.1)/.5});
 const res=t>=a2;if(!res){tx('AIの点数（45点満点）',1400,256,40,SB,'center',a);pts(m.S,1090,720,650,420,(t-a0-.7)/1)}else{tx('正解は',1410,250,50,SB,'center');stamp('1着',1410,436,170,(t-a2)/.25,{rot:-.07});if(t>a2+.7||o.x)tx('単勝 '+m.x,1410,734,140,RD,'center',ez((t-a2-.7)/.35),660)}
 if(t>=a2)batsu(970,398,84,(t-a2)/.45,22);if(o.fn)o.fn(m)})}
// 知っている馬／知らない馬 の勝った割合
const KN=[['1位',29.4,41.2],['2〜3位',14.1,21.4],['4〜6位',6.7,12.1],['7位から下',2.6,4.3],['ビリ',.8,3.2]];
const D=[
// AIがビリにした馬が、1着
async(t,A,i,E)=>{
 if(t<A(1)){await art('col-areru-race.jpg',t/4,.5,1,.12);dark(.28);tb('12月26日',960,330,130,W,'center',i(0));tb('佐賀 第5レース',960,560,190,Y,'center',ez((t-A(0)-.7)/.4))}
 else if(t<A(2)){desk();await big((t-A(1)+.3)/.45,async()=>{hd('AIが付けた点数（45点満点）','9頭のレース');pts(MON[1].S,70,690,1660,520,(t-A(1))/1.1);stamp('ビリ',1560,250,120,(t-A(1)-1.9)/.25)})}
 else if(t<A(3)){const u=cl((t-A(2))/(A(3)-A(2)-.5));const g=c.createLinearGradient(0,0,0,850);g.addColorStop(0,'#bfe0f2');g.addColorStop(.42,'#eaf5f4');g.addColorStop(.43,'#7fb069');g.addColorStop(.52,'#6da058');g.addColorStop(.53,'#c9a06a');g.addColorStop(1,'#a97d48');c.fillStyle=g;c.fillRect(0,0,1920,850);line([[0,452],[1920,452]],'#fff',10);for(let x=0;x<2100;x+=180)line([[x-(t*400)%180,452],[x-(t*400)%180,520]],'#fff',6);
  const gx=1560+(1-u)*900;line([[gx,300],[gx,850]],RD,16);box(gx-90,230,180,84,RD,1,10);tx('ゴール',gx,290,50,'#fff','center');
  const Q=[[2,560,330,0],[1,820,345,.3],[0,350,360,.5],[2,1040,420,.15],[1,640,440,.7]];for(const[k,x,y,o] of Q)await horse(k,x-60+u*60,y,250,t+o);
  const X=60+ez(u)*1180;await horse(0,X,450,340,t*1.1);box(X+40,372,300,84,RD,1,12);tx('AIの予想 ビリ',X+190,430,44,'#fff','center',1,280);line([[X+190,456],[X+190,500]],RD,8);if(u>.9)stamp('1着！',960,170,150,(u-.9)*10*.5/.25,{fill:'rgba(255,253,246,.94)',rot:-.06})}
 else if(t<A(4)){const q=(t-A(3))*.25;c.fillStyle='#ffd02e';c.fillRect(0,0,1920,850);c.fillStyle='#ffe06e';for(let j=0;j<16;j++){c.beginPath();c.moveTo(960,430);c.arc(960,430,1200,q+j*Math.PI/8,q+j*Math.PI/8+Math.PI/16);c.fill()}const k=ez((t-A(3))/.3);tx('単勝',960,210,110,INK,'center',k);tx('240倍',960,560,Math.round(380*(1.25-.25*k)),RD,'center',k);tx('100円が 24,050円',960,760,96,INK,'center',ez((t-A(3)-.6)/.3))}
 else if(t<A(5)){desk();await big(1,async()=>{tx('問　いちばん勝てない馬は？',80,190,70,SB);tx('AIの答え',80,400,60,BL);tx('エコロマーズ',80,560,140,INK);});batsu(1150,500,170,(t-A(4)+.05)/.45,34);await zk('surprise',1330,210,520,ez((t-A(4)-.3)/.3))}
 else if(t<A(6)){desk();const n=Math.floor(34*cl((t-A(5)-.1)/2.1));for(let j=0;j<n;j++)mini(110+(j%12)*142,60+Math.floor(j/12)*255,126,224,PP,1);if(n>=34){stamp('34回',960,425,250,(t-A(5)-2.3)/.25,{fill:'rgba(255,253,246,.95)',rot:-.06})}}
 else if(t<A(7)){await art('ban-mine.jpg',(t-A(6))/6,1,1,.06);tx('34回の予想を',110,330,110,INK,'left',i(6));mt('全部、読み返す',110,520,130,(t-A(6)-1)/.5,INK,'left',i(6))}
 else{desk();await big(1,async()=>{mt('AIの弱点',90,440,250,(t-A(7)-.9)/.6,INK);tx('が、見えてきた',100,620,120,INK,'left',ez((t-A(7)-1.5)/.4))},{rule:88});await zk('study',1320,210,560,1)}},
// 採点のルール
async(t,A,i,E)=>{
 if(t<A(1)){await art('col-ai-keiba-yosou-ataru.jpg',t/7,.5,1,.06);dark(.42);tb('毎日、全国のレースを',960,350,130,W,'center',i(0));tb('AIが予想',960,590,230,Y,'center',ez((t-A(0)-1.6)/.4))}
 else if(t<A(2)){desk();await big((t-A(1)+.3)/.45,async()=>{hd('AIの採点表','見本');[['○○○○○','38点','前走は0.2秒差の2着。ここでも上位。'],['△△△△','27点','近走は5着前後。展開の助けが要る。'],['□□□□□','18点','近5走は8〜12着。上位との差が大きい。']].forEach(([n,p,s],j)=>{const y=180+j*200,a=ez((t-A(1)-.3-j*.35)/.35);box(50,y,1700,174,j==2?'#fdeceb':'#eff3f8',a,14);tx(n,90,y+110,64,INK,'left',a);tx(p,720,y+114,86,j==2?RD:INK,'right',a);if(a>.9)tx(s.slice(0,Math.max(0,Math.floor((t-A(1)-2-j*.4)*16))),780,y+106,46,INK)})})}
 else if(t<A(3)){desk();await sheet(700,90,1120,690,(t-A(2)+.2)/.5,async()=>{tx('AIの答案',560,330,190,INK,'center');tx('採点する人：こちら',560,500,80,RD,'center',ez((t-A(2)-1.5)/.4))},{rot:.03,rule:80});await zk('apology',110,210,560,i(2))}
 else if(t<A(6)){desk();await big(t<A(4)?(t-A(3)+.2)/.45:1,async()=>{box(60,60,120,120,INK,1,14);tx('問',120,150,84,'#fff','center');tx('このレースで、',220,150,84,INK);tx('いちばん勝てない馬は？',220,270,120,INK,'left',1,1500);if(t>A(4)){box(60,350,300,90,BL,i(4),12);tx('AIの答え',210,415,58,'#fff','center',i(4));if(t<A(5))mt('点数が いちばん低い馬',60,600,128,(t-A(4)-1.4)/.5,INK,'left',i(4))}
  if(t>A(5)){[['負けたら',520,GN],['勝ったら',1290,RD]].forEach(([s,x,col],j)=>{const a=ez((t-A(5)-.2-j*1.9)/.35);tx(s,x-60,630,96,INK,'right',a);if(j)batsu(x+110,600,110,(t-A(5)-.8-1.9)/.4,26);else maru(x+110,600,118,(t-A(5)-.8)/.5,24)})}})}
 else if(t<A(7)){desk();[['10月26日',330,'から'],['12月31日',1100,'まで']].forEach(([s,x,q],j)=>{const a=ez((t-A(6)-.3-j*1.1)/.35);if(a>0){box(x,190,500,440,PP,a,20);box(x,190,500,110,RD,a,20);bar(x,260,500,40,RD,a);tx('2026年',x+250,268,64,'#fff','center',a);tx(s,x+250,470,104,INK,'center',a,460);tx(q,x+250,580,60,SB,'center',a)}})}
 else{desk();for(let j=0;j<9;j++){const a=ez((t-A(7)-j*.05)/.3);c.save();c.translate(960,430+(1-a)*900);c.rotate((j-4)*.035);c.shadowColor='rgba(60,35,10,.3)';c.shadowBlur=14;c.fillStyle=PP;c.fillRect(-620,-330,1240,660);c.restore()}tx('全部で',960,290,96,SB,'center',i(7));tx(num(2786*cl((t-A(7)-.3)/1))+'問',960,570,290,INK,'center',i(7))}},
// 答え合わせ
async(t,A,i,E)=>{
 if(t<A(2)){desk();await big((t+.3)/.45,async()=>{tx(t<A(1)?'目をつぶって、1頭を選ぶと':'10回に1回くらい、勝たれる',870,130,76,INK,'center');const hot=Math.floor(t*6)*7%10;for(let j=0;j<10;j++){const x=170+(j%5)*350,y=300+Math.floor(j/5)*300;if(t<A(1)){coin(x,y,118,String(j+1),j==hot?YL:'#dfe6ef',1,INK)}else{const a=ez((t-A(1)-j*.06)/.3);maru(x,y,104,a,16,j==6?'rgba(0,0,0,0)':GN);if(j==6)batsu(x,y,104,(t-A(1)-1.2)/.4,24)}}})}
 else if(t<A(3)){desk();await big(1,async()=>{hd('でたらめに選んだ場合');marks(X266,cl((t-A(2)+.2)/1.6))});if(t>A(2)+1.6)stamp('バツ 約266回',960,460,150,(t-A(2)-1.6)/.25,{fill:'rgba(255,253,246,.95)',rot:-.04})}
 else if(t<A(5)){desk();await big(1,async()=>{hd('AIの答案','2026年10月26日〜12月31日');marks(t<A(4)?new Set():X34,1,t<A(4)?0:3+2*Math.sin(t*9))});if(t<A(4))tb('バツは、何回？',960,490,170,W,'center',i(3));else stamp('34回',960,460,260,(t-A(4))/.25,{fill:'rgba(255,253,246,.95)',rot:-.05})}
 else if(t<A(6)){desk();await big(1,async()=>{hd('82問に 1回');for(let j=0;j<82;j++){const x=100+(j%14)*123,y=200+Math.floor(j/14)*100;if(j==57)batsu(x,y,38,(t-A(5)-.5)/.35,14);else{c.strokeStyle='#8fc3a6';c.lineWidth=7;c.beginPath();c.arc(x,y,30,0,7);c.stroke()}}})}
 else if(t<A(8)){desk();await big(1,async()=>{tx('AIの答案',80,190,100,INK);tx('正解率',80,360,70,SB);const k=ez((t-A(6)-.3)/.4);tx('98.8%',80,610,260,RD,'left',k);if(t>A(6)+.9){pen([[90,670],[500,660],[960,672]],(t-A(6)-.9)/.3,RD,14);pen([[110,706],[520,696],[940,708]],(t-A(6)-1.15)/.3,RD,14)}if(t>A(7)){hana(1390,330,250,(t-A(7))/1);tx('なかなか優秀',1390,690,92,RD,'center',ez((t-A(7)-.9)/.3))}},{rule:88})}
 else{desk();await big(1,async()=>{hd('残りの34回が…');marks(X34,1,6+4*Math.sin(t*14))});dark(.35);tb('とんでもない、外れ方',960,480,150,Y,'center',ez((t-A(8)-1.2)/.35))}},
// 5位から3位
async(t,A,i,E)=>{
 if(t<A(1)){desk();for(let j=0;j<5;j++){const a=ez((t-.3-j*.18)/.35),x=130+j*340;await sheet(x,170-j*12,300,440,(t-.3-j*.18)/.35,async()=>{tx((5-j)+'位',150,120,84,j==4?'#c8961e':INK,'center');batsu(150,290,80,1,20)},{rot:(j-2)*.03})}tb('大外れ ワースト5',960,770,100,W,'center',i(0))}
 else if(t<A(4))await mon(5,t,A(1),A(2),A(3));
 else if(t<A(8))await mon(4,t,A(4),A(5),A(7),{fn:()=>{if(t>A(6)&&t<A(7)){box(1076,196,690,574,PP,1,16);tx('人気も',1420,380,80,INK,'center',i(6));stamp('10頭中 10番人気',1420,540,70,(t-A(6)-.5)/.25,{rot:-.05})}}});
 else if(t<A(11))await mon(3,t,A(8),A(9),A(10));
 else{desk();await big(1,async()=>{tx('このレースの 3連単',870,210,90,INK,'center');tx('1,693,410円',870,500,Math.round(250*(1.2-.2*ez((t-A(11)-.2)/.3))),RD,'center',i(11),1700);tx('100円で、169万円',870,680,90,SB,'center',ez((t-A(11)-.8)/.3))})}},
// 2位と1位
async(t,A,i,E)=>{
 if(t<A(4))await mon(2,t,A(0),A(1),A(3),{fn:()=>{if(t>A(2)&&t<A(3)){box(30,190,1740,590,PP,1,16);mt('ありませんでした',900,530,190,(t-A(2)-.2)/.4,RD,'center',i(2))}}});
 else if(t<A(8))await mon(1,t,A(4),t<A(6)?1e9:A(6)+.1,1e9,{fn:()=>{if(t>A(5))maru(1704,500,48,(t-A(5)-.8)/.4,10)}});
 else if(t<A(9)){c.fillStyle='#7fb069';c.fillRect(0,0,1920,850);c.strokeStyle='#c9a06a';c.lineWidth=150;c.beginPath();c.roundRect(200,150,1520,540,270);c.stroke();c.strokeStyle='#fff';c.lineWidth=6;c.beginPath();c.roundRect(278,228,1364,384,192);c.stroke();c.beginPath();c.roundRect(122,72,1676,696,348);c.stroke();line([[1180,612],[1180,768]],RD,12);tx('ゴール',1180,598,50,'#fff','center');
  // 直線の入口（左下）。先頭の馬
  const u=cl((t-A(8)-.3)/2.4),P=q=>{q=cl(q);const L=Math.PI*270;const s=q*(L*.62+120);if(s<L*.62){const th=-Math.PI*.62+ -0;const a=-Math.PI/2-.38*Math.PI-s/270;return[470+Math.cos(a)*270,420+Math.sin(a)*270]}return[470+(s-L*.62),690]};
  for(let j=8;j>=1;j--){const[x,y]=P(u*.86-.05-j*.075+.3*(1-u)*(8-j)*.1);coin(x,y,26,'','#e6edf5',1)}const[x,y]=P(u*.98);coin(x,y,40,'',RD,1);tb('エコロマーズ',Math.max(330,x)+70,y-62,64,Y,'left');tb('直線の入口で',1010,400,100,W,'center',ez((t-A(8)-1.6)/.35));tb('もう先頭',1010,520,110,Y,'center',ez((t-A(8)-2)/.35))}
 else if(t<A(10)){desk();await big(1,async()=>{tx('AIの答え　ビリ',100,230,90,SB);pen([[100,200],[420,208],[760,198]],(t-A(9)-.2)/.3,RD,12);stamp('1着',870,520,300,(t-A(9)-.1)/.25,{rot:-.07})})}
 else{const q=t*.25;c.fillStyle='#ffd02e';c.fillRect(0,0,1920,850);c.fillStyle='#ffe06e';for(let j=0;j<16;j++){c.beginPath();c.moveTo(960,430);c.arc(960,430,1200,q+j*Math.PI/8,q+j*Math.PI/8+Math.PI/16);c.fill()}tx('大外れ 第1位',960,190,100,INK,'center');tx('24,050円',960,520,300,RD,'center',i(10));tx('およそ 240倍',960,740,130,INK,'center',ez((t-A(10)-1.8)/.35))}},
// 1番人気をビリに
async(t,A,i,E)=>{const OK=[0,1,0,0,0,1,0];
 if(t<A(1)){desk();await sheet(700,90,1120,690,1,async()=>{tx('もっと',560,290,130,INK,'center');mt('恥ずかしい外れ',560,480,140,(t-.8)/.5,INK,'center')},{rot:.02,rule:80});await zk('sorry',110,210,560,i(0))}
 else if(t<A(2)){desk();await big(1,async()=>{[['みんなの答え','1番人気',GN,80],['AIの答え','ビリ',RD,930]].forEach(([s,v,col,x],j)=>{const a=ez((t-A(1)-.2-j*1.3)/.35);box(x,110,790,570,j?'#fdeceb':'#eaf6ef',a,20);tx(s,x+395,250,80,SB,'center',a);tx(v,x+395,520,j?250:170,col,'center',a)})})}
 else if(t<A(6)){desk();await big(1,async()=>{hd('1番人気を、AIがビリにしたレース',t>A(3)?'':'7回');for(let j=0;j<7;j++){const x=60+j*242,a=ez((t-A(2)-j*.1)/.3),hot=OK[j];box(x,180,226,400,hot&&t>A(5)?'#fdeceb':'#eff3f8',a,16);tx('1番人気',x+113,250,44,SB,'center',a);tx('ビリ',x+113,330,70,INK,'center',a);tx('と予想',x+113,385,38,SB,'center',a);if(hot){if(t>A(5)){batsu(x+113,485,62,(t-A(5)-.1)/.35,20)}else if(t>A(3))tx('？',x+113,515,90,SB,'center')}else maru(x+113,485,62,(t-A(3)-[0,0,.2,.4,.6,0,.8][j])/.35,16)}
   if(t>A(5))tx('2回は、1着だった',870,710,100,RD,'center',ez((t-A(5)-.5)/.3));else if(t>A(4))tx('ここまでは、いい',870,710,90,GN,'center',i(4));else if(t>A(3))tx('5回は、負けた',870,710,90,GN,'center',ez((t-A(3)-1)/.3))})}
 else if(t<A(7)){const g=c.createLinearGradient(0,0,0,850);g.addColorStop(0,'#bfe0f2');g.addColorStop(.45,'#eaf5f4');g.addColorStop(.46,'#7fb069');g.addColorStop(.56,'#6da058');g.addColorStop(.57,'#c9a06a');g.addColorStop(1,'#a97d48');c.fillStyle=g;c.fillRect(0,0,1920,850);line([[0,478],[1920,478]],'#fff',10);for(let x=0;x<2100;x+=180)line([[x-(t*420)%180,478],[x-(t*420)%180,540]],'#fff',6);const u=ez((t-A(6))/1.4);await horse(2,80,440,330,t+.3);await horse(1,560+u*880,440,330,t);tb('2着',300,420,76,W);tb('1着',760+u*880,420,90,Y);if(u>.9){line([[470,800],[1500,800]],RD,10);tb('6馬身',990,730,130,Y)}}
 else if(t<A(8)){desk();await big(1,async()=>{hd('1番人気は、ふつうでも');for(let j=0;j<10;j++){const x=170+(j%5)*350,y=270+Math.floor(j/5)*230,w=[1,4,6,9].includes(j);coin(x,y,92,w?'勝ち':'負け',w&&t>A(7)+1.6?YL:'#dfe6ef',ez((t-A(7)-j*.05)/.3),w?INK:SB)}tx('10回に4回くらい、勝つ',870,720,96,INK,'center',ez((t-A(7)-1.8)/.35))})}
 else{desk();await big(1,async()=>{tx('7回のうち 2回',100,290,130,INK);tx('ふつうなら 3回くらい',100,460,86,SB,'left',ez((t-A(8)-.9)/.35));mt('まあ、健闘',100,670,150,(t-A(8)-2.4)/.4,INK,'left',ez((t-A(8)-2)/.35));pen([[1420,150],[1180,600],[1660,600],[1420,150]],(t-A(8)-2)/.7,RD,26)},{rule:88})}},
// ビリだけ買ったら
async(t,A,i,E)=>{
 if(t<A(2)){await art('col-kaishuritsu.jpg',t/8,.5,1,.05);dark(.5);tb('AIのビリだけを',960,350,130,W,'center',t<A(1)?0:i(1));tb('買えば、もうかる？',960,590,180,Y,'center',ez((t-A(1)-1.3)/.4));if(t<A(1))tb('34回も、勝つなら…',960,480,160,W,'center',i(0))}
 else if(t<A(3)){desk();await sheet(700,90,1120,690,(t-A(2)+.25)/.4,async()=>{tx('AIのビリだけを',560,230,90,SB,'center');tx('2,786レース',560,420,160,INK,'center');tx('× 100円',560,600,130,INK,'center')},{rot:.02,rule:80});await zk('calc',110,200,570,1)}
 else if(t<A(5)){desk();await big(1,async()=>{hd('AIのビリに、毎回100円','2,786レース');tx('使ったお金',80,290,70,SB);tx(num(278600*cl((t-A(3)-.4)/1.6))+'円',1700,310,170,INK,'right');bar(60,390,1680,5,'#cbd4e1');if(t>A(4)){tx('戻ったお金',80,540,70,SB,'left',i(4));tx(num(105840*cl((t-A(4))/1.1))+'円',1700,560,170,RD,'right',i(4));tx('マイナス 172,760円',1700,710,76,RD,'right',ez((t-A(4)-1.4)/.3))}},{})}
 else if(t<A(6)){desk();coin(520,430,230,'100円','#dfe6ef',i(5),INK);tb('→',960,490,170,W,'center',ez((t-A(5)-.4)/.3));coin(1400,430,150,'38円','#e9a79f',ez((t-A(5)-.7)/.35),INK)}
 else{desk();await big(1,async()=>{hd('');marks(X34,1,4+3*Math.sin(t*10))});dark(.3);tb('大外れは、目立つ',960,370,140,W,'center',i(6));tb('でも、めったに起きない',960,590,150,Y,'center',ez((t-A(6)-1.5)/.35))}},
// 読み返す
async(t,A,i,E)=>{
 if(t<A(1)){await art('ban-search.jpg',t/6,1,1,.05);tx('34回の大外れに',90,330,100,INK,'left',i(0));mt('共通点は？',90,520,150,(t-A(0)-1.6)/.5,INK,'left',i(0))}
 else if(t<A(3)){desk();await big((t-A(1)+.3)/.45,async()=>{c.save();c.beginPath();c.rect(20,20,1760,750);c.clip();const y0=-(t-A(1))*330;DATA.W.forEach((w,j)=>{const y=150+j*104+y0;if(y<-60||y>860)return;tx(w.v+' '+w.r+'R',50,y,38,SB);para(w.c,270,y,40,1480,50,{w:w.w,k:t>A(2)-1?(840-y)/200:0});bar(40,y+44,1700,2,'#d5deea')});c.restore()})}
 else if(t<A(4)){desk();const Q=[['転入初戦',-.02,110,90],['初出走',.02,1010,90],['5か月ぶり',.015,110,450],['初めてのダート',-.02,1010,450]];for(let j=0;j<4;j++){const[s,r,x,y]=Q[j],at=[.05,1.25,2.25,3.35][j];await sheet(x,y,800,300,(t-A(3)-at)/.35,async()=>{mt(s,400,190,104,(t-A(3)-at-.3)/.35,INK,'center')},{rot:r})}}
 else if(t<A(5)){desk();await sheet(700,90,1120,690,1,async()=>{tx('AIが',560,270,120,INK,'center');mt('よく知らない馬',560,470,140,(t-A(4)-.3)/.5,INK,'center')},{rot:-.02,rule:80});await zk('question',110,190,580,1)}
 else if(t<A(6)){desk();const k=(t-A(5)-.6)/1;grid34(110,60,j=>[j<15&&k*15>j?YL:PP,1]);tb('34頭のうち 15頭',960,770,110,W,'center',ez((t-A(5)-1.2)/.35))}
 else if(t<A(7)){desk();await big(1,async()=>{hd('AIの採点　45点の内わけ','2026年11月10日から');const L=[['最近5回のレース',20,BL],['騎手・厩舎',10,'#7f93b2'],['距離',5,'#a9b6c9'],['展開',5,'#bcc7d6'],['体調',5,'#ced7e3']];let x=60;L.forEach(([n,p,col],j)=>{const w=1680*p/45,a=ez((t-A(6)-.2-j*.15)/.35);bar(x,250,w*a-6,260,col);tx(p+'点',x+w/2-3,410,j?64:110,j>1?INK:'#fff','center',a);tx(n,x+w/2-3,580,j?40:64,j?SB:BL,'center',a,w-8);x+=w});tx('いちばん重いのは、最近の成績',870,715,80,INK,'center',ez((t-A(6)-1.5)/.35))})}
 else{desk();await big(1,async()=>{hd('中央から、地方に来た馬なら');for(let j=0;j<5;j++){const a=ez((t-A(7)-j*.1)/.3),x=60+j*345;box(x,190,320,300,'#eff3f8',a,16);tx((5-j)+'走前',x+160,260,46,SB,'center',a);tx('？',x+160,420,140,SB,'center',a)}tx('走った場所も、相手も、違う',870,600,76,INK,'center',ez((t-A(7)-1)/.35));mt('参考になりにくい',870,725,96,(t-A(7)-2)/.4,RD,'center',ez((t-A(7)-1.8)/.35))})}},
// 知らない馬に、からい点
async(t,A,i,E)=>{
 if(t<A(1)){desk();grid34(110,60,j=>[j<15?YL:PP,j<15?1:.35]);tb('15頭だけなら、たまたま？',960,480,130,W,'center',i(0))}
 else if(t<A(3)){desk();await big(1,async()=>{tx(t<A(2)?'全部の馬を、2つに分ける':'AIのコメントで、分けました',870,130,76,INK,'center');[['よく知っている馬',num(23899)+'頭','最近の成績が、そのまま参考になる','#e4ecf6',BL,60],['よく知らない馬',num(6551)+'頭','転入・初出走・久しぶり・初めて','#fff3c4',OR,930]].forEach(([n,v,s,bg,col,x],j)=>{const a=ez((t-A(1)-1.6-j*.3)/.35);box(x,200,810,500,bg,a,20);tx(n,x+405,330,88,col,'center',a);tx(v,x+405,520,130,INK,'center',a);tx(s,x+405,640,46,SB,'center',a,760)})})}
 else{desk();await big(1,async()=>{hd(t>A(9)?'どの順位でも、知らない馬が上':'1着になった割合');box(980,50,44,44,BL);tx('知っている馬',1036,90,42,INK);box(1360,50,44,44,OR);tx('知らない馬',1416,90,42,INK);
  box(36,140,1130,560,'#f1f5fa',1,14);box(1186,140,580,560,'#f7f3ea',1,14);tx('目盛りを10倍に拡大',1476,186,32,SB,'center');
  KN.forEach(([n,p,q],j)=>{const at=j==0?A(3):A(j+4),a=j==0?ez((t-A(3))/.3):ez((t-at)/.3),b=j==0?(t-A(4)):t-at-.2,x=j<3?110+j*370:1236+(j-3)*280,H=j<3?10:100,w=j<3?110:92;if(a<=0)return;tx(n,x+w+6,762,48,INK,'center',a,300);const k1=ez(b/.5),k2=ez((b-(j==0?1.5:.7))/.5),h1=p*H*k1*.95,h2=q*H*k2*.95;bar(x,690-h1,w,h1,BL,a);bar(x+w+14,690-h2,w,h2,OR,a);const f=v=>v<5?v.toFixed(1)+'%':Math.floor(v+.5)+'%';tx(f(p),x+w/2,690-h1-14,44,BL,'center',cl(k1*3-2));tx(f(q),x+w*1.5+14,690-h2-14,50,OR,'center',cl(k2*3-2))});
  if(t<A(4)){tx('AIが 1位にした馬が',600,360,84,INK,'center',i(3));tx('勝った割合は？',600,490,84,INK,'center',i(3))}
  if(t>A(9)&&t<A(10))KN.forEach((_,j)=>{const x=j<3?110+j*370:1236+(j-3)*280,w=j<3?110:92,H=j<3?10:100;maru(x+w*1.5+14,690-_[2]*H*.95-32,62,(t-A(9)-.3-j*.15)/.35,10)})});
  if(t>A(10)){dark(.55);tb('知らない馬に',960,350,130,W,'center',i(10));tb('からい点',960,600,230,Y,'center',ez((t-A(10)-1.1)/.35))}}},
// 帯広
async(t,A,i,E)=>{
 if(t<A(1)){desk();await sheet(700,90,1120,690,1,async()=>{tx('弱点は',560,290,130,INK,'center');mt('もう1つ',560,500,190,(t-.5)/.5,INK,'center')},{rot:.02,rule:80});await zk('think',110,210,560,1)}
 else if(t<A(2)){desk();const k=(t-A(1)-1.2)/.7;grid34(110,60,j=>[j<15?YL:j<24&&k*9>j-15?'#a6d4f5':PP,j<15?.28:1]);tb('残り19回のうち、9回',960,770,110,W,'center',ez((t-A(1)-1.3)/.35))}
 else if(t<A(4)){await art('ban-banei.jpg',(t-A(2))/12,1,1,.1);tx('北海道 帯広',90,330,96,INK,'left',i(2));mt('ばんえい競馬',90,500,108,(t-A(2)-1.2)/.5,INK,'left',ez((t-A(2)-1)/.35));if(t>A(3))tx('そりを引いて、坂を越える',90,640,52,INK,'left',i(3))}
 else if(t<A(6)){desk();const R=(x,y,w,n,cols,s,k,a)=>{for(let j=0;j<n;j++){const X=x+(j%cols)*s,Y=y+Math.floor(j/cols)*s;if(j==n-Math.ceil(cols/2)-1)batsu(X,Y,s*.34,k,s*.13);else{c.globalAlpha=a;c.strokeStyle='#8fc3a6';c.lineWidth=s*.075;c.beginPath();c.arc(X,Y,s*.32,0,7);c.stroke();c.globalAlpha=1}}};
  await big(1,async()=>{const b=i(5);tx('帯広',400,110,80,BR,'center');tx('30レースに 1回',400,730,76,RD,'center',ez((t-A(4)-1.2)/.3));R(140,200,0,30,6,102,(t-A(4)-.8)/.35,1);if(t>A(5)){bar(810,60,4,670,'#cbd4e1',b);tx('ほかの競馬場',1290,110,80,BL,'center',b);R(890,190,0,100,15,58+.5,(t-A(5)-.8)/.35,b);tx('100レースに 1回',1290,730,76,INK,'center',ez((t-A(5)-1.1)/.3))}})}
 else{await art('ban-banei.jpg',.8+(t-A(6))/20,1,1,.1);tx('最近の着順だけでは',90,340,70,INK,'left',i(6));mt('わからない',90,510,128,(t-A(6)-1.3)/.5,INK,'left',ez((t-A(6)-1)/.35))}},
// AI対人間
async(t,A,i,E)=>{const two=(s,a=1)=>{tx(s,900,116,70,INK,'center',a);box(40,170,850,590,'#e9f0f9',1,20);box(910,170,850,590,'#fdf0e2',1,20);tx('AI',465,280,96,BL,'center');tx('人間',1335,280,96,OR,'center')};
 if(t<A(1)){desk();await sheet(700,90,1120,690,1,async()=>{tx('ビリ当て対決',560,290,140,INK,'center');tx('AI 対 人間',560,500,170,RD,'center',ez((t-.9)/.35))},{rot:-.02,rule:80});await zk('fire',110,190,580,1)}
 else if(t<A(3)){desk();await big(1,async()=>{two(t>A(2)?'同じ 2,000レースで、対決':'それぞれの「ビリ」は？',t>A(2)?i(2):1);const a=i(1);tx('点数が',465,440,70,SB,'center');tx('いちばん低い馬',465,570,104,INK,'center');tx('人気が',1335,440,70,SB,'center',a);tx('いちばん無い馬',1335,570,104,INK,'center',a)})}
 else if(t<A(6)){desk();await big(1,async()=>{two('1回戦　本当に、いちばん後ろだった回数',i(3));const b=(t-A(4))/.9,a=(t-A(4)-2.6)/.9;tx(b>0?Math.round(538*cl(b))+'回':'？',1335,540,200,b>0?INK:SB,'center');tx(a>0?Math.round(574*cl(a))+'回':'？',465,540,200,a>0?INK:SB,'center');if(t>A(5))stamp('勝ち',465,665,90,(t-A(5))/.25,{rot:-.06})})}
 else if(t<A(10)){desk();await big(1,async()=>{two('2回戦　勝たれてしまった回数',i(6));const a=t>A(7),b=t>A(8);tx(a?'22回':'？',465,540,220,a?INK:SB,'center');tx(b?'9回':'？',1335,540,220,b?INK:SB,'center');if(t<A(7)&&t>A(6)+2){box(480,610,840,120,PP,ez((t-A(6)-2.2)/.3),16);tx('少ないほうが、勝ち',900,698,80,RD,'center',ez((t-A(6)-2.2)/.3))}if(t>A(9))stamp('圧勝',1335,665,90,(t-A(9)-.3)/.25,{rot:-.06})})}
 else{desk();await big(1,async()=>{tx('「この馬だけは、無い」',900,280,120,INK,'center',i(10));mt('見抜く力は、人間が上',900,520,150,(t-A(10)-2)/.5,INK,'center',ez((t-A(10)-1.7)/.35));tx('1勝 1敗の、引き分け',900,690,76,SB,'center',ez((t-A(10)-2.8)/.35))},{rule:88})}},
// まとめ
async(t,A,i,E)=>{
 if(t>E-9){c.fillStyle=BG;c.fillRect(0,0,1920,850);endcard(t,E);return}
 if(t<A(3)){desk();await big((t+.3)/.45,async()=>{tx('まとめ',100,170,110,INK);if(t>A(1)){tx('AIのビリは',100,340,70,SB,'left',i(1));mt('82レースに1回、勝つ',100,450,110,(t-A(1)-1)/.5,INK,'left',i(1))}if(t>A(2)){tx('弱点',100,580,70,SB,'left',i(2));tx('よく知らない馬 と ばんえい',100,700,110,RD,'left',ez((t-A(2)-.6)/.35),1600)}},{rule:88})}
 else if(t<A(4)){desk();const u=cl((t-A(3)-1.6)/.6);grid34(110,60,j=>[j<15?YL:j<24?'#a6d4f5':PP,1]);if(u<1){c.save();c.globalAlpha=1-u;c.fillStyle='#4a3a28';c.fillRect(60,30,1800,620);c.restore();c.globalAlpha=1;tb('外れを、隠す',960,400,170,W,'center',1-u)}else tb('見せるから、見つかる',960,770,110,W,'center',1)}
 else if(t<A(6)){await art('ban-review.jpg',(t-A(4))/14,1,1,.06);tx('競馬全頭ログ',90,250,130,INK,'left',i(4));tx('当たりも、外れも',90,430,90,INK,'left',ez((t-A(4)-1.2)/.35));mt('全部公開',90,600,150,(t-A(4)-2.2)/.4,INK,'left',ez((t-A(4)-1.9)/.35));if(t>A(5)){box(70,660,960,120,PP,i(5)*.95,14);tx('弱点は、予想を直す材料に',100,746,72,RD,'left',i(5))}}
 else if(t<A(8)){desk();await sheet(700,90,1120,690,1,async()=>{tx('目標',560,210,80,SB,'center');mt('1円でも増やす',560,410,140,(t-A(6)-2.4)/.5,INK,'center');if(t>A(7)){tx('今日の予想も、無料',560,560,80,BL,'center',i(7));tx('リンクは説明欄',560,650,64,SB,'center',ez((t-A(7)-1.8)/.3))}},{rot:.015,rule:80});await zk('thumbsup',110,200,570,1)}
 else if(t<A(10)){desk();await big(1,async()=>{tx('あなたの',900,240,100,INK,'center');mt('忘れられない大外れは？',900,450,150,(t-A(8)-1)/.5,INK,'center');if(t>A(9))tx('コメントで、教えてください',900,660,90,RD,'center',i(9))},{rule:88})}
 else{c.fillStyle=BG;c.fillRect(0,0,1920,850);tx('馬券は20歳になってから',960,410,110,W,'center',i(10));tx('この動画は馬券をすすめるものではありません',960,560,56,G,'center',i(10))}}
];

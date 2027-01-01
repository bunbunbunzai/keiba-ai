// 17本目：G1の1番人気＝王者。見せ方は「ボクシングのタイトル戦」
const NV='#0b0e22',IK='#161a2c',GD='#f5c542',RD='#e5322d',BL='#2f6fe0',SV='#c3cbd8',PA='#f7efdc',GY='#5b6278';
const KP=[{h:'#b8672c',d:'#3b1f10',z:'#f1d2ab',g:'#e5322d',tr:'#f5c542'},{h:'#6d4b36',d:'#1f1511',z:'#d9b99c',g:'#2f6fe0',tr:'#2f6fe0'},{h:'#aab1bd',d:'#59616e',z:'#e6e9ee',g:'#26935a',tr:'#26935a'},{h:'#41414d',d:'#14141b',z:'#85828f',g:'#8a4fd0',tr:'#8a4fd0'}];
const ot=(s,x,y,z,col='#fff',a=1,st=NV,al='center',mw)=>{if(a<=0)return;c.globalAlpha=a;c.font=z+'px N';c.textAlign=al;c.lineJoin='round';c.lineWidth=z*.2;c.strokeStyle=st;c.strokeText(s,x,y,mw);c.fillStyle=col;c.fillText(s,x,y,mw);c.globalAlpha=1};
const rad=(x,y,r,r2,...S)=>{const g=c.createRadialGradient(x,y,r,x,y,r2);S.forEach(([p,q])=>g.addColorStop(p,q));return g};
// 会場。ring=1でリング、lo=暗くする
function arena(t,{ring=1,lo=0,h=228}={}){const g=c.createLinearGradient(0,0,0,850);g.addColorStop(0,`hsl(${h},55%,7%)`);g.addColorStop(.6,`hsl(${h},50%,17%)`);g.addColorStop(1,`hsl(${h},55%,9%)`);c.fillStyle=g;c.fillRect(0,0,1920,850);
 for(let r=0;r<4;r++)for(let j=0;j<34;j++){const x=(j*59+r*29)%1990-20,y=270+r*52+Math.sin(t*2.2+j*1.3+r)*4;c.fillStyle=`hsl(${h+(j*37%40)-20},24%,${12+r*3+(j*7%5)}%)`;c.beginPath();c.arc(x,y,21+r*2,0,7);c.fill();c.beginPath();c.ellipse(x,y+50,34+r*2,30,0,0,7);c.fill()}
 for(let j=0;j<6;j++){const q=(t*.9+j*.37)%1.6,x=(Math.floor(t*.9+j*.37)*733+j*311)%1900,y=260+(j*97)%170;if(q<.16){c.globalAlpha=1-q/.16;c.fillStyle=rad(x,y,2,70,[0,'#fff'],[1,'rgba(255,255,255,0)']);c.fillRect(x-70,y-70,140,140);c.globalAlpha=1}}
 c.save();c.globalCompositeOperation='lighter';for(let j=0;j<5;j++){const x=240+j*360,an=Math.sin(t*.5+j*1.4)*.2;c.save();c.translate(x,26);c.rotate(an);const q=c.createLinearGradient(0,0,0,760);q.addColorStop(0,'rgba(190,210,255,.30)');q.addColorStop(1,'rgba(190,210,255,0)');c.fillStyle=q;c.beginPath();c.moveTo(-16,0);c.lineTo(16,0);c.lineTo(190,800);c.lineTo(-190,800);c.fill();c.restore()}c.restore();
 c.fillStyle='#22263c';c.fillRect(0,0,1920,22);for(let j=0;j<5;j++){c.fillStyle='#3a4060';c.beginPath();c.roundRect(214+j*360,8,52,34,8);c.fill();c.fillStyle='#fff';c.beginPath();c.arc(240+j*360,38,13,0,7);c.fill()}
 if(ring){const f=c.createLinearGradient(0,600,0,850);f.addColorStop(0,'#b7c2d8');f.addColorStop(1,'#eef2f9');c.fillStyle=f;c.beginPath();c.moveTo(250,606);c.lineTo(1670,606);c.lineTo(2100,850);c.lineTo(-180,850);c.fill();c.strokeStyle='rgba(47,111,224,.28)';c.lineWidth=12;c.beginPath();c.ellipse(960,742,430,80,0,0,7);c.stroke();
  [[436,RD],[492,'#fff'],[548,BL]].forEach(([y,col],j)=>{line([[-60,y+(y-420)*.55+34],[250,y],[1670,y],[1980,y+(y-420)*.55+34]],col,9)});for(const[x,col]of[[250,RD],[1670,BL]]){c.fillStyle='#d5dae6';c.fillRect(x-10,392,20,216);c.fillStyle=col;c.beginPath();c.roundRect(x-28,408,56,166,14);c.fill()}}
 if(lo)dark(lo)}
// ボクサーの馬。(x,y)=顔の中心、s=顔の高さ、m=n h s x、pose=guard win down jab
function boxer(x,y,s,k,{m='n',t=0,a=1,pose='guard',belt=0,rot=0,flip=1,p=0}={}){if(a<=0)return;const q=KP[k],e=Math.sin(t*(pose=='guard'?6:3)+k)*s*.02;c.save();c.globalAlpha=a;c.translate(x,y+(pose=='down'?0:e));c.rotate(rot);c.scale(flip,1);c.lineCap=c.lineJoin='round';
 const limb=(P,w,col)=>{c.strokeStyle=col;c.lineWidth=w;c.beginPath();c.moveTo(...P[0]);c.quadraticCurveTo(...P[1],...P[2]);c.stroke()};
 const glove=(gx,gy,j)=>{c.fillStyle='#fff';c.beginPath();c.ellipse(gx,gy+s*.17,s*.13,s*.07,0,0,7);c.fill();c.fillStyle=q.g;c.beginPath();c.arc(gx,gy,s*.2,0,7);c.fill();c.beginPath();c.ellipse(gx-j*s*.14,gy+s*.02,s*.07,s*.11,j*.3,0,7);c.fill();c.fillStyle='rgba(255,255,255,.32)';c.beginPath();c.ellipse(gx+s*.05,gy-s*.09,s*.07,s*.04,-.5,0,7);c.fill()};
 // からだ
 c.fillStyle=q.h;c.beginPath();c.moveTo(-s*.24,s*.4);c.quadraticCurveTo(-s*.66,s*.5,-s*.72,s*.78);c.quadraticCurveTo(-s*.52,s*1.1,-s*.46,s*1.42);c.lineTo(s*.46,s*1.42);c.quadraticCurveTo(s*.52,s*1.1,s*.72,s*.78);c.quadraticCurveTo(s*.66,s*.5,s*.24,s*.4);c.fill();c.strokeStyle='rgba(0,0,0,.16)';c.lineWidth=s*.02;c.beginPath();c.arc(-s*.2,s*.82,s*.2,.3,2.6);c.stroke();c.beginPath();c.arc(s*.2,s*.82,s*.2,.55,2.85);c.stroke();
 c.fillStyle=q.tr;c.beginPath();c.moveTo(-s*.47,s*1.36);c.lineTo(s*.47,s*1.36);c.lineTo(s*.6,s*2);c.lineTo(s*.05,s*2);c.lineTo(0,s*1.74);c.lineTo(-s*.05,s*2);c.lineTo(-s*.6,s*2);c.fill();c.fillStyle='rgba(255,255,255,.55)';c.fillRect(-s*.47,s*1.36,s*.94,s*.07);
 if(belt){c.fillStyle='#7d1d1a';c.fillRect(-s*.49,s*1.3,s*.98,s*.17);c.fillStyle=GD;c.strokeStyle='#8a6510';c.lineWidth=s*.014;c.beginPath();c.ellipse(0,s*1.385,s*.25,s*.17,0,0,7);c.fill();c.stroke();c.fillStyle='#8a6510';c.font=s*.2+'px N';c.textAlign='center';c.fillText('G1',0,s*1.455);for(const j of[-1,1]){c.fillStyle=GD;c.beginPath();c.arc(j*s*.37,s*1.385,s*.065,0,7);c.fill()}}
 const G={guard:[[.4,.44+.02*Math.sin(t*6)],[.4,.44-.02*Math.sin(t*6)]],win:[[.78,-.62+.03*Math.sin(t*5)],[.78,-.62-.03*Math.sin(t*5)]],down:[[.95,.5],[.95,1]],jab:[[.4,.44],[.4+1.15*p,.44-.28*p]]}[pose];
 // 顔
 c.save();if(pose=='down')c.rotate(-.1);for(const j of[-1,1]){c.fillStyle=q.h;c.beginPath();c.moveTo(j*s*.34,-s*.34);c.quadraticCurveTo(j*s*.42,-s*.66,j*s*.3,-s*.78);c.quadraticCurveTo(j*s*.12,-s*.62,j*s*.12,-s*.42);c.fill();c.fillStyle=q.z;c.beginPath();c.moveTo(j*s*.3,-s*.42);c.quadraticCurveTo(j*s*.35,-s*.6,j*s*.29,-s*.68);c.quadraticCurveTo(j*s*.2,-s*.56,j*s*.2,-s*.44);c.fill()}
 c.fillStyle=q.h;c.strokeStyle='rgba(0,0,0,.22)';c.lineWidth=s*.016;c.beginPath();c.moveTo(-s*.3,-s*.44);c.bezierCurveTo(-s*.46,-s*.2,-s*.36,s*.1,-s*.27,s*.34);c.bezierCurveTo(-s*.24,s*.6,s*.24,s*.6,s*.27,s*.34);c.bezierCurveTo(s*.36,s*.1,s*.46,-s*.2,s*.3,-s*.44);c.bezierCurveTo(s*.16,-s*.56,-s*.16,-s*.56,-s*.3,-s*.44);c.fill();c.stroke();
 if(k==0){c.fillStyle='#fff8ea';c.beginPath();c.moveTo(0,-s*.34);c.quadraticCurveTo(s*.09,-s*.1,s*.05,s*.16);c.lineTo(-s*.05,s*.16);c.quadraticCurveTo(-s*.09,-s*.1,0,-s*.34);c.fill()}
 c.fillStyle=q.z;c.beginPath();c.ellipse(0,s*.34,s*.285,s*.205,0,0,7);c.fill();c.fillStyle=q.d;c.beginPath();c.moveTo(-s*.17,-s*.5);c.quadraticCurveTo(-s*.02,-s*.7,s*.18,-s*.5);c.quadraticCurveTo(s*.16,-s*.34,s*.06,-s*.24);c.quadraticCurveTo(s*.05,-s*.36,-s*.01,-s*.38);c.quadraticCurveTo(-s*.05,-s*.28,-s*.12,-s*.26);c.quadraticCurveTo(-s*.11,-s*.4,-s*.17,-s*.5);c.fill();
 const ink=k==3?'#f4f0ff':'#22160f';for(const j of[-1,1]){c.fillStyle='#22160f';c.beginPath();c.ellipse(j*s*.1,s*.28,s*.03,s*.042,j*.3,0,7);c.fill();const ex=j*s*.215,ey=-s*.08;c.strokeStyle=ink;c.fillStyle=ink;c.lineWidth=s*.035;c.beginPath();if(m=='x'){c.moveTo(ex-s*.05,ey-s*.05);c.lineTo(ex+s*.05,ey+s*.05);c.moveTo(ex+s*.05,ey-s*.05);c.lineTo(ex-s*.05,ey+s*.05);c.stroke()}else if(m=='h'){c.arc(ex,ey+s*.03,s*.062,Math.PI*1.1,Math.PI*1.9);c.stroke()}else{c.ellipse(ex,ey,s*.055,s*.07,0,0,7);c.fill();c.fillStyle=k==3?'#14141b':'#fff';c.beginPath();c.arc(ex+s*.018,ey-s*.025,s*.02,0,7);c.fill()}
  if(m!='x'){c.lineWidth=s*.038;c.beginPath();const u=m=='s'?.05:m=='h'?.01:-.045;c.moveTo(ex-s*.07,ey-s*(.13+j*u));c.lineTo(ex+s*.07,ey-s*(.13-j*u));c.stroke()}}
 c.strokeStyle='#22160f';c.lineWidth=s*.026;c.beginPath();if(m=='h'){c.moveTo(-s*.13,s*.39);c.quadraticCurveTo(0,s*.42,s*.13,s*.39);c.quadraticCurveTo(0,s*.58,-s*.13,s*.39);c.fillStyle='#a8362f';c.fill()}else if(m=='x'){c.ellipse(0,s*.43,s*.06,s*.05,0,0,7);c.fillStyle='#7a2b26';c.fill()}else{c.arc(0,s*.5,s*.09,Math.PI*1.2,Math.PI*1.8);c.stroke()}c.restore();
 // うで（顔の手前）
 [-1,1].forEach((j,n)=>{const[gx,gy]=G[n];limb([[j*s*.62,s*.72],pose=='win'?[j*s*1.02,s*.3]:pose=='down'?[j*s*.8,s*.7]:[j*s*.98,s*1.02],[j*s*gx,s*(gy+.12)]],s*.2,q.h);glove(j*s*gx,s*gy,j)});c.restore();if(pose=='down')for(let j=0;j<4;j++){const an=t*3+j*1.57;st5(x+Math.cos(an)*s*.5*flip+(rot>0?s*.1:-s*.1),y-s*.5+Math.sin(an)*s*.14,s*.07,GD,a)}}
function st5(x,y,r,col,a=1){c.globalAlpha=a;c.fillStyle=col;c.beginPath();for(let j=0;j<10;j++){const an=-Math.PI/2+j*Math.PI/5,q=j%2?r*.45:r;c.lineTo(x+Math.cos(an)*q,y+Math.sin(an)*q)}c.fill();c.globalAlpha=1}
// 手前のロープ
const front=()=>{[[700,RD],[764,'#fff'],[828,BL]].forEach(([y,col])=>{line([[0,y+10],[1920,y+10]],'rgba(0,0,0,.25)',13);line([[0,y],[1920,y]],col,15)})};
// 得点板
function board(x,y,w,h,a=1,t1){if(a<=0)return;box(x-9,y-9,w+18,h+18,GD,a,26);box(x,y,w,h,'#101428',a,19);if(t1){box(x,y,w,82,'#7d1d1a',a,19);c.globalAlpha=a;c.fillStyle='#7d1d1a';c.fillRect(x,y+50,w,32);c.globalAlpha=1;tx(t1,x+w/2,y+60,52,'#ffe9b0','center',a,w-50)}}
// 丸の戦績。1=勝ち（金）、2・3=銀、そのほか=黒
function pip(x,y,r,v,a=1){if(a<=0)return;c.globalAlpha=a;c.fillStyle=v==1?GD:v<=3?SV:'#39405c';c.beginPath();c.arc(x,y,r,0,7);c.fill();c.globalAlpha=1;tx(v==1?'勝':v<=3?String(v):'×',x,y+r*.38,r*1.06,v==1?'#5b3f06':v<=3?'#2c3448':'#8b93ad','center',a)}
// 20回の成績を1列に：w勝・p（2〜3着）・残り
function row20(n,w,p,N,y,k,{s='',hot}={}){if(k<=0)return;tx(n,112,y+20,56,hot?'#ffe9b0':'#fff','left',k,410);for(let j=0;j<N;j++)pip(570+j*48,y,21,j<w?1:j<w+p?2:9,cl(k*3-j*.09));tx(w+'勝',1520,y+25,70,GD,'left',cl(k*3-1.8));tx(s,1822,y+20,46,'#aeb6d0','right',cl(k*3-1.8),100)}
function kira(x,y,q,n=24,r=480){if(q<0||q>1.3)return;for(let j=0;j<n;j++){const an=j*2.4,d=r*(1-(1-cl(q/1.1))**3)*(.5+(j%5)/8);st5(x+Math.cos(an)*d,y+Math.sin(an)*d*.8,10+(j%4)*6,['#ffe79a','#fff','#ff9c94','#9cc8ff'][j%4],cl(1.3-q))}}
function pow(s,x,y,z,q,col=RD){if(q<=0)return;const k=ez(q/.25),n=18;c.save();c.translate(x,y);c.scale(1.5-.5*k,1.5-.5*k);c.globalAlpha=cl(q*6);for(const[m,cc]of[[1,'#fff'],[.88,GD]]){c.fillStyle=cc;c.beginPath();for(let j=0;j<n*2;j++){const an=j*Math.PI/n,r=(j%2?1:1.35)*z*1.35*m;c.lineTo(Math.cos(an)*r*1.5,Math.sin(an)*r)}c.fill()}c.globalAlpha=1;c.restore();ot(s,x,y+z*.36,z,col,cl(q*6),'#fff')}
const YR=[[2007,70.0],[2008,108.6],[2009,79.1],[2010,119.5],[2011,102.3],[2012,55.9],[2013,98.2],[2014,55.0],[2015,95.5],[2016,105.9],[2017,109.2],[2018,70.8],[2019,69.6],[2020,137.1],[2021,62.9],[2022,44.2],[2023,92.5],[2024,62.5],[2025,76.2],[2026,157.5]];
const L16=[['12/28','ホープフルS'],['2/20','フェブラリーS'],['3/27','高松宮記念'],['4/3','大阪杯'],['4/10','桜花賞'],['4/17','皐月賞'],['5/1','天皇賞（春）'],['5/8','NHKマイルC'],['5/15','ヴィクトリアM'],['5/22','オークス'],['5/29','日本ダービー'],['6/5','安田記念'],['6/26','宝塚記念'],['10/2','スプリンターズS'],['10/16','秋華賞'],['10/23','菊花賞']];
const W7=[['スプリンターズS','グランアレグリア'],['秋華賞','デアリングタクト'],['菊花賞','コントレイル'],['天皇賞（秋）','アーモンドアイ'],['エリザベス女王杯','ラッキーライラック'],['マイルCS','グランアレグリア'],['ジャパンC','アーモンドアイ']];
const D=[
// 王者、入場
async(t,A,i,E)=>{arena(t,{lo:t>A(3)?.35:0});
 if(t<A(2)){const k=ez((t-.3)/1.1),w=t>A(1);boxer(w?520:960,(w?330:420)+500*(1-k),w?250:230,0,{t,pose:w?'win':'guard',m:w?'h':'n',belt:1});front();if(!w)ot('G1の 1番人気',960,170,170,'#ffe79a',cl((t-.8)*3));else{ot('いちばん強いと',1330,250,110,'#fff');ot('えらばれた 馬',1330,390,110,'#fff');ot('＝ 王者',1330,620,220,'#ffe79a',cl((t-A(1)-2.6)*3));kira(520,330,t-A(1)-.3)}}
 else if(t<A(3)){board(310,90,1300,640,1,'タイトル戦（平地のG1）');tx('2007年 → 2026年',960,280,110,'#fff','center',i(2));const k=ez((t-A(2)-1.6)/1.4);tx(num(460*k)+'戦',960,620,320,GD,'center',cl((t-A(2)-1.4)*3))}
 else{const q=t-(E-4.5-.7);ot('王者が 勝ったのは？',960,140,120,'#ffe79a');[['1','92回'],['2','162回'],['3','276回']].forEach(([n,s],j)=>{const a=cl((t-A(3)-.8-j*.45)*3),x=340+j*620;box(x-270,210,540,470,'#f3f5fb',a,34);bar(x-270,210,540,20,[RD,GD,BL][j],a);coin(x,340,76,'',[RD,'#c48f10',BL][j],a);tx(n,x,378,106,'#fff','center',a);tx(s,x,580,150,IK,'center',a,500)});if(q>0){const r=cl(q/4.3);c.strokeStyle='rgba(255,255,255,.25)';c.lineWidth=18;c.beginPath();c.moveTo(310,770);c.lineTo(1610,770);c.stroke();if(r<1){c.strokeStyle=GD;c.beginPath();c.moveTo(310,770);c.lineTo(310+1300*(1-r),770);c.stroke()}}}
},
// 戦績
async(t,A,i)=>{arena(t);
 if(t<A(1)){boxer(420,330,250,0,{t,pose:'win',m:'h',belt:1});front();ot('正解は 2番',1270,200,130,'#fff');ot('162勝',1270,520,310,'#ffe79a',cl((t-1.4)*3));ot('460戦',1270,660,100,'#fff',cl((t-1.1)*3));kira(1270,420,t-1.6)}
 else if(t<A(2)){dark(.3);for(let j=0;j<3;j++){const on=j==0,x=400+j*560;c.save();c.globalAlpha=cl((t-A(1)-.2-j*.2)*4)*(on?1:.5);c.fillStyle='#7d1d1a';c.beginPath();c.roundRect(x-230,290,460,110,40);c.fill();c.fillStyle=on?GD:'#8a8fa5';c.beginPath();c.ellipse(x,345,120,96,0,0,7);c.fill();c.fillStyle=on?'#8a6510':'#3b4058';c.font='100px N';c.textAlign='center';c.fillText('G1',x,380);for(const q of[-1,1]){c.fillStyle=on?GD:'#8a8fa5';c.beginPath();c.arc(x+q*178,345,38,0,7);c.fill()}c.restore()}ot('3回に 1回',960,160,130,'#fff');ot('35%',960,700,270,'#ffe79a',cl((t-A(1)-.3)*3))}
 else if(t<A(3)){board(260,120,1400,560,1,'おしかった 試合');[['2着','75回',0],['3着','60回',1.6]].forEach(([n,v,d],j)=>{const a=cl((t-A(2)-d)*3),x=620+j*680;tx(n,x,330,110,SV,'center',a);tx(v,x,580,210,'#fff','center',a,620)})}
 else if(t<A(4)){board(160,90,1600,600,1,'勝った数 と 4着以下の数');tx('勝ち',560,280,90,GD,'center');tx('162',560,570,300,GD,'center');tx('4着以下',1360,280,90,'#8fa0c8','center',i(3));tx('163',1360,570,300,'#fff','center',i(3));tx('—',960,520,150,'#5b6278','center');ot('1つ ちがい',960,800,110,'#ffe79a',cl((t-A(3)-3)*3))}
 else{dark(.45);ot('だいたい 3分の1ずつ',960,180,130,'#fff');let x=130;[[162,'勝ち',GD,'#4b3306'],[135,'2・3着',SV,'#2c3448'],[163,'4着以下','#46507a','#fff']].forEach(([v,n,col,tc],j)=>{const w=1660*v/460,a=cl((t-A(4)-.2-j*.9)*3);c.globalAlpha=a;c.fillStyle=col;c.fillRect(x,290,w-10,290);c.globalAlpha=1;tx(n,x+w/2,390,74,tc,'center',a);tx(v+'回',x+w/2,520,120,tc,'center',a);tx(Math.round(v/4.6)+'%',x+w/2,690,90,'#fff','center',a);x+=w})}
},
// ふだんと、くらべる
async(t,A,i)=>{arena(t,{lo:t<A(1)?0:.35});
 if(t<A(1)){boxer(960,350,260,0,{t,pose:'guard',m:'s',belt:1});front();ot('G1だと 弱くなる？',960,150,140,'#ffe79a')}
 else{board(160,60,1600,730,1,'くらべてみる');tx('いつもの レース',560,230,80,'#9cc0ff','center');tx('G1',1360,230,90,GD,'center');tx('34,590戦',560,310,56,'#aeb6d0','center',cl((t-A(1)-3)*3));tx('460戦',1360,310,56,'#aeb6d0','center',cl((t-A(1)-3)*3));const r=(y,n,a1,b1,k)=>{tx(n,960,y-10,58,'#fff','center',k);tx(a1,560,y+28,150,'#fff','center',k,470);tx(b1,1360,y+28,150,'#ffe79a','center',cl(k*3-1),470);line([[220,y+70],[1700,y+70]],`rgba(255,255,255,${.18*k})`,3)};r(470,'勝率','33.2%','35.2%',cl((t-A(2))*1.5));r(680,'3着まで','64.7%','64.6%',cl((t-A(3))*1.5));if(t>A(4)){dark(.55*i(4));ot('ほとんど 同じ',960,500,230,'#ffe79a',i(4))}}
},
// 得意なリング
async(t,A,i)=>{arena(t,{lo:t<A(1)?0:.35});
 if(t<A(1)){boxer(520,350,250,0,{t,pose:'win',m:'h',belt:1});front();ot('レースごとの',1300,330,130,'#fff');ot('相性',1300,600,260,'#ffe79a',cl((t-.9)*3))}
 else if(t<A(4)){board(70,50,1780,760,1,'得意な G1（20戦ずつ）');row20('天皇賞（秋）',11,5,20,230,i(1),{hot:1,s:'55%'});row20('有馬記念',10,4,20,360,i(2),{s:'50%'});row20('ジャパンC',9,8,20,490,i(3),{s:'45%'});row20('チャンピオンズC',9,5,20,610,cl((t-A(3)-1.6)*2),{s:'45%'});tx('金＝勝ち　銀＝2・3着　×＝4着以下　　ホープフルS（2017年からG1）は 10戦6勝',960,760,44,'#aeb6d0','center',i(1))}
 else{board(160,80,1600,640,1,'ジャパンC　3着まで');for(let j=0;j<20;j++)pip(290+(j%10)*149,290+Math.floor(j/10)*150,60,j<9?1:j<17?2:9,cl((t-A(4)-.2-j*.06)*4));tx('20回のうち 17回',960,660,120,'#ffe79a','center',cl((t-A(4)-1.8)*3))}
},
// 苦手なリング
async(t,A,i)=>{arena(t,{h:262,lo:t<A(1)?0:.3});
 if(t<A(1)){boxer(500,470,240,0,{t,pose:'down',m:'x',rot:-1.25});front();ot('いちばん 苦手なのは',1260,260,110,'#fff');ot('宝塚記念',1260,500,230,'#ff9c94',cl((t-1.6)*3))}
 else if(t<A(3)){board(160,80,1600,640,1,'宝塚記念　20戦');const g=t>A(2);for(let j=0;j<20;j++){const v=j<4?1:j<11?2:j<13?3:9;pip(290+(j%10)*149,290+Math.floor(j/10)*150,60,v,cl((t-A(1)-.2-j*.05)*4)*(g&&v!=2?.35:1))}tx(g?'2着が 7回':'4勝 … 5回に 1回',960,660,120,g?'#fff':'#ffe79a','center',1);if(g)pow('判定負け',1500,770,76,t-A(2)-3)}
 else{board(160,36,1600,640,1,'5勝どまりの G1');const L=['桜花賞','皐月賞','安田記念','高松宮記念','エリザベス女王杯','マイルCS'],T0=[0,1.1,2.2,3.4,4.8,6.6];L.forEach((n,j)=>{const a=cl((t-A(3)-T0[j]*.8)*3),x=560+(j%2)*800,y=214+Math.floor(j/2)*172;box(x-370,y-70,740,150,'rgba(255,255,255,.1)',a,20);tx(n,x-330,y+24,64,'#fff','left',a,430);tx('5勝',x+335,y+30,84,GD,'right',a)});ot('4回に 1回',960,808,130,'#ffe79a',i(4))}
},
// 春と秋
async(t,A,i)=>{const F=(x0,w,c1,c2)=>{const g=c.createLinearGradient(0,0,0,850);g.addColorStop(0,c1);g.addColorStop(1,c2);c.fillStyle=g;c.fillRect(x0,0,w,850)};
 if(t<A(4)){F(0,960,'#ffc9dd','#e97fa8');F(960,960,'#f5a04a','#a83b1d');for(let j=0;j<26;j++){const s=j%2,x=(s?960:0)+(j*173+t*(30+j%5*9))%960,y=(j*131+t*(50+j%4*14))%880-20;c.save();c.globalAlpha=.75;c.translate(x,y);c.rotate(t*1.4+j);c.fillStyle=s?['#ffd24a','#ff7a3c','#d8361f'][j%3]:'#fff1f6';c.beginPath();c.ellipse(0,0,s?17:12,s?9:8,0,0,7);c.fill();c.restore()}c.fillStyle='#fff';c.fillRect(952,0,16,850);
  boxer(300,520,170,0,{t,pose:t>A(3)?'down':'guard',m:t>A(3)?'x':'n',a:i(1),rot:0});boxer(1620,520,170,0,{t,pose:t>A(3)?'win':'guard',m:t>A(3)?'h':'n',belt:1,a:i(2)});
  ot('春のG1',480,130,120,'#fff',1,'#a52a5c');ot('秋のG1',1440,130,120,'#fff',1,'#7a2410');tx('2月〜6月',480,210,56,'#8a1f4c','center',i(1));tx('9月〜12月',1440,210,56,'#ffe7c9','center',i(2));ot('30%',600,500,230,'#fff',cl((t-A(1)-2.2)*3),'#a52a5c');ot('40%',1310,500,230,'#ffe14d',cl((t-A(2)-2.4)*3),'#7a2410');if(t>A(3))ot('秋に 強い',1310,690,130,'#fff',i(3),'#7a2410');if(t<A(1))pow('季節でも 分ける',960,470,110,t-.3)}
 else{arena(t,{lo:.4});ot('ただし…',960,140,110,'#fff');for(let j=0;j<30;j++){const on=j==17;c.globalAlpha=cl((t-A(4)-.3-j*.03)*4);c.fillStyle=on&&t>A(4)+2.4?GD:'#39405c';c.beginPath();c.arc(285+(j%10)*150,270+Math.floor(j/10)*130,52,0,7);c.fill();c.globalAlpha=1}ot('偶然でも 30回に 1回は 出る差',960,740,110,'#ffe79a',cl((t-A(4)-2.4)*3))}
},
// 16連敗
async(t,A,i)=>{
 if(t<A(1)){arena(t,{h:262,lo:.35});boxer(960,470,260,0,{t,pose:'down',m:'x',rot:-1.3});front();ot('どん底の 時代',960,190,170,'#ff9c94')}
 else if(t<A(4)){arena(t,{h:262,lo:.5});const n=t<A(2)?1:t<A(3)?1+Math.floor(cl((t-A(2)-1)/3.4)*12):13+Math.floor(cl((t-A(3)-.6)/1.6)*3);tx('2021年12月 → 2022年10月',960,90,64,'#aeb6d0','center');L16.forEach(([d,r],j)=>{const x=250+(j%4)*475,y=180+Math.floor(j/4)*138,on=j<n;box(x-225,y-52,450,120,on?'#2a2140':'rgba(255,255,255,.06)',1,14);if(on){tx(d,x-205,y-6,34,'#aeb6d0','left');tx(r,x-205,y+46,42,'#fff','left',1,290);tx('×',x+165,y+42,104,RD,'center')}});ot(n+'連敗',960,800,150,'#ff9c94',1,NV)}
 else{arena(t);const w=t>A(4)+3.2;boxer(470,350,250,0,{t,pose:w?'win':'guard',m:w?'h':'n',belt:w?1:0});front();ot('2022年 秋の天皇賞',1290,190,96,'#fff');ot('イクイノックス',1290,420,160,'#ffe79a',cl((t-A(4)-3.2)*3),NV,'center',1150);ot('308日ぶりの 勝利',1290,620,110,'#fff',cl((t-A(4)-4)*3));kira(470,330,t-A(4)-3.4)}
},
// 7連勝
async(t,A,i)=>{arena(t,{lo:t<A(1)?0:.4,h:40});
 if(t<A(1)){boxer(500,340,260,0,{t,pose:'win',m:'h',belt:1});front();ot('いちばん 強かった年',1290,290,104,'#fff');ot('2020年',1290,560,260,'#ffe79a',cl((t-1.5)*3))}
 else if(t<A(3)){const n=t<A(2)?7*cl((t-A(1)-1)/3.6):7;box(110,40,1700,690,PA,1,16);c.strokeStyle='#7d1d1a';c.lineWidth=8;c.strokeRect(134,64,1652,642);tx('2020年 秋の タイトル戦',960,136,60,'#7d1d1a','center');W7.forEach(([r,h],j)=>{const y=215+j*72,a=cl(n-j);tx(r,230,y,48,IK,'left',a);tx(h,800,y,54,'#7d1d1a','left',a);if(a>.6)pip(1640,y-18,29,1,cl(a*2-1))});ot('7連勝',960,815,120,'#ffe79a',cl((n-6.4)*3))}
 else{dark(.2);ot('24戦 16勝',960,230,200,'#fff');for(let j=0;j<24;j++)pip(355+(j%12)*110,360+Math.floor(j/12)*116,46,j<16?1:9,cl((t-A(3)-.3-j*.04)*4));ot('3回に 2回',960,740,170,'#ffe79a',cl((t-A(3)-2.4)*3))}
},
// 最強の王者
async(t,A,i)=>{const BV=[1,1,1,3,3,2,1,2,1,2,2,2,2,4],AE=[1,1,1,3,1,9,1,2,1,1],EQ=[1,1,1,1,1];const post=(n,sub,R,t0,big)=>{box(150,40,1620,720,PA,1,16);c.strokeStyle='#7d1d1a';c.lineWidth=10;c.strokeRect(176,66,1568,668);tx('1番人気で 出た G1',960,140,54,'#8a6a4a','center');tx(n,960,290,150,'#7d1d1a','center',1,1400);const g=Math.min(150,1440/R.length);R.forEach((v,j)=>pip(960+(j-(R.length-1)/2)*g,420,g*.42,v,cl((t-t0-.4-j*.12)*4)));tx(sub,960,650,150,IK,'center',cl((t-t0-big)*3),1460)};
 arena(t,{lo:t<A(1)?0:.3});
 if(t<A(1)){for(let j=0;j<3;j++)boxer(430+j*530,400,185,0,{t:t+j,pose:'guard',belt:1});front();ot('最強の 王者は だれ？',960,170,150,'#ffe79a')}
 else if(t<A(2))post('ブエナビスタ','14回',BV,A(1),2.6);
 else if(t<A(3))post('ブエナビスタ','5勝　3着まで 13回',BV,A(1),0);
 else if(t<A(4))post('アーモンドアイ','10戦 7勝',AE,A(3),3);
 else if(t<A(5)){post('イクイノックス','5戦 5勝',EQ,A(4),3);if(t>A(4)+3)pow('無敗',1560,640,84,t-A(4)-3)}
 else{dark(.1);boxer(500,340,250,0,{t,pose:'win',m:'h',belt:1});front();ot('連敗を 止めた馬が',1300,280,104,'#fff');ot('負けない 王者に',1300,480,140,'#ffe79a',cl((t-A(5)-2.2)*3));tx('5勝：ブエナビスタ・オルフェーヴル・キタサンブラック',1300,620,40,'#dfe5f5','center',cl((t-A(5)-3)*3),1120);tx('コントレイル・クロワデュノール',1300,675,40,'#dfe5f5','center',cl((t-A(5)-3)*3),1120);kira(500,330,t-A(5)-.3)}
},
// 騎手
async(t,A,i)=>{arena(t,{lo:t<A(1)?0:.35});
 if(t<A(1)){await horse(0,470,235,560,t,1);front();ot('王者の 背中には',960,150,130,'#fff')}
 else if(t<A(3)){board(130,60,1660,720,1,'1番人気に 乗った G1');[['ルメール騎手','84戦 38勝','45%',A(1)+1.6],['武豊騎手','43戦 16勝','37%',A(2)+.5],['川田将雅騎手','40戦 11勝','28%',A(2)+4]].forEach(([n,r,p,s],j)=>{const a=cl((t-s)*3),y=300+j*190;tx((j+1)+'位',190,y,64,GD,'left',a);tx(n,340,y,78,'#fff','left',a,520);tx(r,1230,y,70,'#dfe5f5','center',a);tx(p,1740,y+8,110,j?'#fff':'#ffe79a','right',a);line([[190,y+62],[1730,y+62]],`rgba(255,255,255,${.16*a})`,3)})}
 else{dark(.15);ot('ルメール騎手の 1番人気を ぜんぶ買うと',960,170,80,'#fff');coin(480,450,190,'100円',SV,1,IK);ot('→',960,510,170,'#fff',cl((t-A(3)-3)*3));coin(1420,450,205,'101円',GD,cl((t-A(3)-3.4)*3),'#4b3306');ot('ほんの少し プラス',960,780,130,'#ffe79a',i(4))}
},
// だれに負けるのか
async(t,A,i)=>{arena(t,{lo:t<A(1)?0:t<A(3)?.35:0});
 if(t<A(1)){boxer(1240,480,230,0,{t,pose:'down',m:'x',rot:1.3});for(let j=0;j<1;j++)boxer(520,360,230,1,{t,pose:'win',m:'h',a:cl((t-1.6)*3)});front();ot('王者が 負けた 298回',960,160,140,'#ff9c94')}
 else if(t<A(3)){board(130,50,1660,750,1,'王者に 勝ったのは');[['2番人気',78,BL,A(1)],['3番人気',63,'#26935a',A(1)+2.4],['4番人気',43,'#5b6690',A(1)+4],['5番人気',29,'#5b6690',A(1)+4.3],['6番人気より下',85,'#8a4fd0',A(2)+.6]].forEach(([n,v,col,s],j)=>{const k=ez((t-s)/.7),y=185+j*122;tx(n,180,y+62,62,'#fff','left',cl(k*3),470);box(660,y,900*k*v/90,86,col,1,10);tx(v+'回',690+900*v/90,y+66,76,j==4?'#e0c6ff':'#fff','left',cl(k*3-1.6))})}
 else{const p=.5+.5*Math.sin(t*5);boxer(1330,420,220,0,{t,pose:'guard',m:'s',belt:1});boxer(560,400,240,3,{t,pose:'jab',p:cl(p*1.3)});front();ot('こわいのは 伏兵',960,170,160,'#d9b8ff',1);pow('85',1120,330,90,p>.6?(p-.6)*2:0,'#8a4fd0')}
},
// ファイトマネー
async(t,A,i)=>{
 if(t<A(4)){arena(t,{lo:t<A(1)?0:.4,h:150});if(t<A(1)){await zk('calc',300,200,440);ot('お金の 話',1200,480,230,'#ffe79a')}else if(t<A(3)){ot('王者の 単勝を 460回',960,160,110,'#fff');[['買った','46,000円','#fff',A(1)+1],['戻った','40,760円','#ffe79a',A(2)+1.4]].forEach(([n,v,col,s],j)=>{const a=cl((t-s)*3),y=240+j*270;box(260,y,1400,220,'rgba(255,255,255,.1)',a,24);tx(n,320,y+140,80,'#aeb6d0','left',a);tx(v,1600,y+162,170,col,'right',a)})}else{ot('100円あたり',960,140,100,'#fff');[['いつもの レース',78.8,'#5b7fc4',A(3)+3.4],['G1',88.6,GD,A(3)+.5]].forEach(([n,v,col,s],j)=>{const k=ez((t-s)/.9),y=230+j*240;tx(n,140,y+110,70,'#fff','left',cl(k*3));box(660,y,620*k*v/100,170,col,1,12);tx(v.toFixed(2).replace(/(\d+)\.(\d\d)/,'$1円$2銭'),1320,y+116,84,j?'#ffe79a':'#fff','left',cl(k*3-1.6),520)});line([[1280,210],[1280,690]],'#fff',5);tx('100円',1280,750,50,'#fff','center')}}
 else{c.fillStyle='#10142a';c.fillRect(0,0,1920,850);tx('年ごとの 100円あたり',960,86,64,'#fff','center');const X=j=>120+j*87,Yv=v=>740-v*3.7;const hi=t>A(6)?2026:0;YR.forEach(([y,v],j)=>{const k=ez((t-A(4)-.2-j*.06)/.5),h=(t>A(5)&&t<A(6)&&(y==2022||(y==2020&&t>A(5)+2.6)))||(t>A(6)&&y==2026),dim=t>A(5)&&!h;c.globalAlpha=dim?.38:1;c.fillStyle=v>=100?GD:'#4f6bb0';c.fillRect(X(j),740-v*3.7*k,66,v*3.7*k);c.globalAlpha=1;tx(String(y).slice(2),X(j)+33,792,38,h?'#ffe79a':'#aeb6d0','center',k);if(h||(t>A(6)&&y==2026))ot(Math.floor(v)+'円',X(j)+33-(y==2026?40:0),740-v*3.7-20,86,v>=100?'#ffe79a':'#ff9c94',1,'#10142a')});line([[100,370],[1870,370]],'#fff',4,[16,12]);tx('100円',92,382,32,'#fff','right');if(t>A(6))ot('20年で 最高',880,240,130,'#ffe79a',cl((t-A(6)-4)*3),'#10142a')}
},
// ことしも続くのか
async(t,A,i)=>{arena(t,{lo:t<A(1)?0:.45});
 if(t<A(1)){boxer(960,360,260,0,{t,pose:'guard',belt:1});front();ot('今年も 続く？',960,160,170,'#ffe79a')}
 else if(t<A(3)){const P=[[2008,109,79],[2010,120,102],[2011,102,56],[2016,106,109],[2017,109,71],[2020,137,63]],g=t>A(2);board(110,40,1700,620,1,g?'よかった年 と その次の年':'100円を こえた年');P.forEach(([y,a1,b1],j)=>{const x=265+j*278,a=cl((t-A(1)-1.2-j*.2)*3),b=cl((t-A(2)-.3-j*.15)*3);tx(y+'年',x,200,52,'#aeb6d0','center',a);tx(a1+'円',x,300,88,GD,'center',a,250);tx('↓',x,390,70,'#8b93ad','center',b);tx((y+1)+'年',x,470,52,'#aeb6d0','center',b);tx(b1+'円',x,580,88,b1>=100?GD:'#ff9c94','center',b,250)});ot('次の年の 平均は 80円',960,790,130,'#ffe79a',cl((t-A(2)-2.2)*3))}
 else if(t<A(4)){ot('どのG1も 同じ強さ だとしたら',960,190,110,'#fff');ot('2万回',960,560,300,'#ffe79a',cl((t-A(3)-4)*3));tx('くり返す 実験',960,700,90,'#dfe5f5','center',cl((t-A(3)-4)*3))}
 else{board(160,50,1600,620,1,'いちばん得意 と いちばん苦手');[['運だけの 実験','11勝','3勝',A(4)+1],['本当の 成績','11勝','4勝',A(5)+.6]].forEach(([n,a1,b1,s],j)=>{const a=cl((t-s)*3),y=310+j*230;tx(n,220,y+30,80,j?'#ffe79a':'#9cc0ff','left',a,620);tx(a1,1080,y+46,170,GD,'center',a);tx(b1,1500,y+46,170,'#ff9c94','center',cl((t-s-(j?1.2:3.4))*3))});ot('運だけで 説明が つく',960,805,130,'#ffe79a',cl((t-A(5)-3.6)*3))}
},
// 判定
async(t,A,i,E)=>{if(t>E-9.6){c.fillStyle=BG;c.fillRect(0,0,1920,850);return endcard(t,E)}
 if(t<A(1)){arena(t,{lo:.2});ot('判定',960,170,160,'#fff');for(let j=0;j<3;j++){const a=cl((t-1.6-j*.35)*4),x=360+j*600;box(x-240,260,480,390,'#f6f8fd',a,14);bar(x-240,260,480,70,[RD,'#555d78',BL][j],a);tx(['2007〜13年','2014〜20年','2021〜26年'][j],x,312,44,'#fff','center',a);tx(['35%','38%','33%'][j],x,540,170,IK,'center',a)}ot('3回に 1回',960,800,130,'#ffe79a',cl((t-3)*3))}
 else if(t<A(2)){arena(t);boxer(470,340,250,0,{t,pose:'guard',belt:1});front();ot('レースの名前 より',1270,260,100,'#aeb6d0');ot('去年の 勢い より',1270,390,100,'#aeb6d0',cl((t-A(1)-1.2)*3));ot('その馬を 見る',1270,620,180,'#ffe79a',cl((t-A(1)-2.8)*3),NV,'center',1180)}
 else if(t<A(3)){arena(t,{h:262});await zk('question',170,200,420);ot('いちばん 信じた',1230,230,120,'#fff');ot('1番人気は？',1230,440,200,'#ffe79a',1,NV,'center',1200);const a=cl((t-A(2)-3.6)*3);box(830,540,800,160,RD,a,30);tx('コメントで 教えてください',1230,645,62,'#fff','center',a,740)}
 else if(t<A(4)){await art('ban-monthly.jpg',(t-A(3))/7,.5,1,.06);dark(.45);ot('全レースの 予想と 結果',960,370,140,'#fff',1,BG);ot('外れも、そのまま',960,590,170,'#ffe14d',cl((t-A(3)-3)*3),BG)}
 else if(t<A(5)){arena(t);await zk('fire',210,210,420);ot('目標',1200,250,110,'#fff');ot('1円でも 増やす',1200,450,160,'#ffe79a',1,NV,'center',1150);tx('いまは まだ マイナス。毎週 直しています',1200,640,54,'#dfe5f5','center',cl((t-A(4)-2.6)*3),1150)}
 else{arena(t,{h:262,ring:0});await zk('bow',740,150,440);tx('馬券は 20歳に なってから',960,760,74,'#fff','center')}
}];

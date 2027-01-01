// 13本目：何レースがいちばん荒れる？ 見せ方は「天気予報の番組」
const NV='#16325c',SU='#ffb400',OR='#ff7a1a',BL='#2f7de1',PU='#6a3fb5',RD='#e0312f',GY='#66778f',PL='#e6eff9';
const hx=h=>[1,3,5].map(i=>parseInt(h.slice(i,i+2),16)),mix=(a,b,k)=>{const p=hx(a),q=hx(b);k=cl(k);return'#'+p.map((v,i)=>Math.round(v+(q[i]-v)*k).toString(16).padStart(2,'0')).join('')};
const P=[28.4,30.7,34.3,33.9,32.2,35.8,36.3,35.9,35.8,39.5,43.7,39.5],pct=v=>Math.round(v+1e-6)+'%',KD=v=>v<32?'sun':v<35?'sc':v<38?'cloud':v<43?'rain':'storm';
const COL={sun:OR,sc:'#e08a00',cloud:GY,rain:BL,storm:PU},NM={sun:'晴れ',sc:'晴れ ときどき くもり',cloud:'くもり',rain:'雨',storm:'嵐'};
const SK=[['#6fc0ff','#fff0c9'],['#3b98ee','#d6efff'],['#5a7cc6','#ffc68c'],['#232a5e','#e0795e']];
// 空。h=時刻0〜3（朝・昼・夕方・夜）、s=荒れ0〜1
function sky(h,s=0){const k=Math.min(2,Math.floor(h)),f=h-k,T=mix(mix(SK[k][0],SK[k+1][0],f),'#1d2338',s*.92),B=mix(mix(SK[k][1],SK[k+1][1],f),'#56617c',s*.95),g=c.createLinearGradient(0,0,0,850);g.addColorStop(0,T);g.addColorStop(1,B);c.fillStyle=g;c.fillRect(0,0,1920,850)}
function grass(s=0,t=0){const g=c.createLinearGradient(0,742,0,850);g.addColorStop(0,mix('#6fbf5a','#33503f',s));g.addColorStop(1,mix('#4b9a3f','#263c31',s));c.fillStyle=g;c.fillRect(0,742,1920,108);c.fillStyle=mix('#ffffff','#9aa6bb',s);c.fillRect(0,716,1920,12);for(let x=30;x<1920;x+=150)c.fillRect(x,716,12,48)}
function cloud(x,y,s,col,a=1){if(a<=0)return;c.globalAlpha=a;c.fillStyle=col;c.beginPath();[[0,0,58],[66,-38,78],[150,-20,64],[212,8,46]].forEach(([dx,dy,r])=>{c.moveTo(x+(dx+r)*s,y+dy*s);c.arc(x+dx*s,y+dy*s,r*s,0,7)});c.roundRect(x-56*s,y-6*s,312*s,64*s,32*s);c.fill();c.globalAlpha=1}
function clouds(t,n,col,{y=110,a=1,v=14,s=1.5}={}){for(let j=0;j<n;j++){const x=((j*487+t*v*(1+j%3*.3))%2500)-480;cloud(x,y+(j*71)%130,s*(.75+(j*37%50)/90),col,a)}}
function sunny(x,y,r,t,a=1){if(a<=0)return;c.save();c.globalAlpha=a;c.translate(x,y);c.rotate(t*.18);c.fillStyle=SU;for(let i=0;i<10;i++){c.rotate(Math.PI/5);c.beginPath();c.roundRect(r*1.2,-r*.08,r*.42,r*.16,r*.08);c.fill()}c.beginPath();c.arc(0,0,r,0,7);c.fill();c.restore()}
function rain(t,n,k=1,an=.22,y1=850){if(k<=0)return;c.strokeStyle=`rgba(205,226,255,${.55*k})`;c.lineWidth=4;c.lineCap='round';c.beginPath();for(let i=0;i<n;i++){const v=900+(i*53%400),y=((i*197.3+t*v)%(y1+120))-90,x=((i*311.7-y*an)%2100+2100)%2100-90,l=34+i%4*9;c.moveTo(x,y);c.lineTo(x-l*an,Math.min(y1,y+l))}c.stroke()}
function bolt(x,y,s,col='#ffe14a',a=1){if(a<=0)return;c.globalAlpha=a;c.fillStyle=col;c.beginPath();[[26,0],[-18,58],[6,58],[-14,120],[44,42],[16,42],[40,0]].forEach(([p,q],i)=>i?c.lineTo(x+p*s,y+q*s):c.moveTo(x+p*s,y+q*s));c.closePath();c.fill();c.globalAlpha=1}
// いなびかりは4秒に1回、ゆっくり消える（ちかちかさせない）
function flash(t,x=1450,y=150,s=3.4){const k=(t+3.2)%4.1;if(k<.7){c.fillStyle=`rgba(235,240,255,${.26*(1-k/.7)})`;c.fillRect(0,0,1920,850);bolt(x,y,s,'#fff3a8',1-k/.7)}}
function card(x,y,w,h,{col='rgba(255,255,255,.94)',a=1,r=28}={}){if(a<=0)return;c.save();c.shadowColor='rgba(10,24,54,.28)';c.shadowBlur=24;c.shadowOffsetY=8;box(x,y,w,h,col,a,r);c.restore()}
function ic(k,x,y,s,t=0,a=1){if(a<=0)return;c.save();c.globalAlpha=a;const q=s*.0027,cx=x-96*q;
 if(k=='sun')sunny(x,y,s*.27,t,a);else{if(k=='sc')sunny(x+s*.17,y-s*.16,s*.2,t,a);const cy=y+(k=='sc'?s*.13:k=='cloud'?s*.06:-s*.1);cloud(cx,cy,q*(k=='sc'?.9:1),k=='storm'?'#566079':k=='rain'?'#8d9fb9':k=='cloud'?'#a8b7cb':'#c0cfe0',a);
 if(k=='rain'||k=='storm'){c.globalAlpha=a;c.strokeStyle=BL;c.lineWidth=s*.045;c.lineCap='round';c.beginPath();for(const d of k=='rain'?[-.22,0,.22]:[-.28,.3]){const o=(t*1.2+d*3+9)%1*s*.07;c.moveTo(x+d*s,y+s*.17+o);c.lineTo(x+d*s-s*.05,y+s*.33+o)}c.stroke();if(k=='storm')bolt(x-s*.05,y+s*.07,s*.0034,'#ffc400',a)}}c.restore()}
// 番組名の札
function hd(s,a=1){if(a<=0)return;c.font='52px N';const w=c.measureText(s).width;card(50,34,300+w+50,96,{a,r:48});box(60,44,262,76,NV,a,38);tx('荒れ予報',191,99,50,'#fff','center',a);tx(s,348,101,52,NV,'left',a)}
// 1時間ごとの天気のような、12レースの帯。f(i)=出方0〜1
function strip(y,f,{hot=()=>0,t=0,a=1}={}){if(a<=0)return;card(40,y,1840,262,{a});for(let j=0;j<12;j++){const w=1840/12,x=40+w*(j+.5),k=ez(f(j)),h=hot(j);if(h)box(x-w/2+5,y+8,w-10,246,h==2?'#e5daf8':'#fff0c2',a,20);if(j)c.fillStyle='#d5e0ec',c.fillRect(x-w/2-1,y+22,2,218);tx(j+1+'R',x,y+56,42,NV,'center',a);if(k>0){ic(KD(P[j]),x,y+126+(1-k)*14,112,t,a*k);tx(pct(P[j]),x,y+238,50,COL[KD(P[j])],'center',a*k)}else tx('？',x,y+168,76,'#b4c3d6','center',a)}}
// 大きな予報の札
function big(x,y,w,r,v,t,{k=1,lab}={}){k=ez(k);if(k<=0)return;const d=KD(v);card(x,y+(1-k)*30,w,430,{a:k});tx(`第${r}レース`,x+w/2,y+84,64,NV,'center',k);ic(d,x+w*.26,y+225,235,t,k);tx(pct(v),x+w*.68,y+290,170,COL[d],'center',k);tx('荒れ確率',x+w*.68,y+142,44,GY,'center',k);tx(lab||NM[d],x+w/2,y+396,52,COL[d],'center',k,w-60)}
const say=(s,x,y,z,col,a,{tail=0,bg='#fff',mw=900}={})=>{if(a<=0)return;c.font=z+'px N';const w=Math.min(mw,c.measureText(s).width)+z*1.1,h=z*1.7;card(x-w/2,y-h/2,w,h,{a,r:h/2,col:bg});if(tail){c.globalAlpha=a;c.fillStyle=bg;c.beginPath();c.moveTo(x+tail*60-22,y+h/2-4);c.lineTo(x+tail*60+22,y+h/2-4);c.lineTo(x+tail*110,y+h/2+46);c.fill();c.globalAlpha=1}tx(s,x,y+z*.36,z,col,'center',a,mw)};
const out=(s,x,y,z,col='#fff',al='center',a=1,st=NV,mw)=>{if(a<=0)return;c.globalAlpha=a;c.font=z+'px N';c.textAlign=al;c.lineJoin='round';c.lineWidth=z*.2;c.strokeStyle=st;c.strokeText(s,x,y,mw);c.fillStyle=col;c.fillText(s,x,y,mw);c.globalAlpha=1};
const bob=(t,p=0,h=8)=>Math.sin(t*2.4+p)*h;
// 馬と力の棒
async function pw(x,y,h,k,v,t,a,col){const m=await img(`/tools/long/kit/sp/h${k}_${String(Math.floor(t*14+k*5)%14).padStart(2,'0')}.png`);if(a<=0)return;c.globalAlpha=a;c.drawImage(m,x-h*.67,y-h,h*1.333,h);c.globalAlpha=1;box(x-130,y+14,260,34,'rgba(20,40,70,.25)',a,17);box(x-130,y+14,260*v,34,col,a,17)}
const WV=(x,t,a)=>a*(.72*Math.sin(x*.0062+t*1.5)+.28*Math.sin(x*.0131-t*1.1+1));
function sea(t,a,s){const L=[[500,'#7fb4dd','#4d5f83',.55],[560,'#4b8fca','#39496d',.8],[620,'#2b6cab','#27365a',1]];L.slice(0,2).forEach(([y,p,q,m],j)=>wave(t*(1-.14*j)+j*2,a*m,y,mix(p,q,s)));return ()=>wave(t,a,640,mix('#225c98','#1d2b4c',s))}
function wave(t,a,y,col){c.fillStyle=col;c.beginPath();c.moveTo(0,850);for(let x=0;x<=1920;x+=16)c.lineTo(x,y-WV(x,t,a));c.lineTo(1920,850);c.fill()}
async function boat(x,t,a,y,z){const h=y-WV(x,t,a),r=-Math.atan((WV(x+40,t,a)-WV(x-40,t,a))/80);c.save();c.translate(x,h);c.rotate(r*.8);const m=await img(ART+'zk-'+z+'.png');c.drawImage(m,-110,-238,220,220);c.fillStyle='#b5532a';c.beginPath();c.moveTo(-170,-36);c.lineTo(170,-36);c.lineTo(112,42);c.lineTo(-112,42);c.fill();c.fillStyle='#e9b27c';c.fillRect(-176,-50,352,20);c.restore()}
const AMP=v=>v*.00265;
// 山。点＝クラスの札の場所
const MT=[['未勝利',31.5,250,700],['1勝クラス',37.8,590,610],['2勝クラス',36.7,900,505],['3勝クラス',41.8,1190,395],['オープン',42.2,1440,290],['GⅢ',46.2,1690,170]];
function mountain(y0){c.save();c.translate(0,y0);const g=c.createLinearGradient(0,60,0,850);g.addColorStop(0,'#5d6274');g.addColorStop(.45,'#71805f');g.addColorStop(1,'#5da04c');c.fillStyle=g;c.beginPath();c.moveTo(0,1700);c.lineTo(0,790);[[120,745],[250,700],[430,668],[590,610],[760,570],[900,505],[1060,462],[1190,395],[1330,352],[1440,290],[1570,236],[1690,170],[1810,60],[1920,-60]].forEach(p=>c.lineTo(...p));c.lineTo(1920,1700);c.fill();line([[0,770],[250,712],[590,622],[900,517],[1190,407],[1440,302],[1690,182],[1920,-46]],'rgba(255,244,214,.75)',14,[2,30]);c.restore()}
const YR=[[73.8,69.7,67,71.4,67.3,70.4,65,67.2,66,59.5,55.8,62.1],[65.1,70.4,64.1,68.3,69.7,59.5,60.2,71.5,66.1,59.9,56,61.3],[72.5,74.2,67.6,70,70.1,65.1,58.8,65,65.7,58.7,58.3,65.4]];
const KW=[78.9,79.4,75.4,83.2,78.7,72.2,80.1,83,76.8,73.6,80.5,85.4];
function heart(x,y,s,col,a=1){c.globalAlpha=a;c.fillStyle=col;c.beginPath();c.moveTo(x,y+s*.95);c.bezierCurveTo(x-s*1.5,y+s*.05,x-s*.95,y-s*1.05,x,y-s*.35);c.bezierCurveTo(x+s*.95,y-s*1.05,x+s*1.5,y+s*.05,x,y+s*.95);c.fill();c.globalAlpha=1}
function paper(x,y,w,h,a=1,rot=0){if(a<=0)return;c.save();c.translate(x+w/2,y+h/2);c.rotate(rot);c.shadowColor='rgba(0,0,0,.35)';c.shadowBlur=20;c.globalAlpha=a;c.fillStyle='#f6ecd6';c.fillRect(-w/2,-h/2,w,h);c.restore()}
function lab(t){c.fillStyle='#1c2547';c.fillRect(0,0,1920,850);c.strokeStyle='rgba(120,160,230,.16)';c.lineWidth=2;c.beginPath();for(let x=0;x<1920;x+=80){c.moveTo(x,0);c.lineTo(x,850)}for(let y=10;y<850;y+=80){c.moveTo(0,y);c.lineTo(1920,y)}c.stroke();c.fillStyle='#303b66';c.fillRect(0,742,1920,108);c.fillStyle='#465390';c.fillRect(0,742,1920,10)}
// ガラスの中の、小さな嵐
function dome(x,y,r,t,k=1){c.save();c.beginPath();c.arc(x,y,r,Math.PI,0);c.lineTo(x+r,y+r*.34);c.lineTo(x-r,y+r*.34);c.closePath();c.clip();const g=c.createLinearGradient(0,y-r,0,y+r*.34);g.addColorStop(0,'#2a3152');g.addColorStop(1,'#66739a');c.fillStyle=g;c.fillRect(x-r,y-r,2*r,r*1.4);if(k>0){c.save();c.translate(x-r,y-r);c.scale(r/960*1.02,r*1.34/850);rain(t,170,1.5*k,.3);c.restore();const f=(t+1)%2.9;if(f<.8)bolt(x-r*.1,y-r*.45,r*.0062,'#ffe14a',(1-f/.8)*k);for(let j=0;j<4;j++)cloud(x-r*.95+((j*r*.62+t*26)%(r*2.2))-r*.2,y-r*.56+(j%2)*r*.1,r*.0024,'#8d98b5',k)}c.restore();c.strokeStyle='rgba(215,235,255,.85)';c.lineWidth=9;c.beginPath();c.arc(x,y,r,Math.PI,0);c.lineTo(x+r,y+r*.34);c.lineTo(x-r,y+r*.34);c.closePath();c.stroke();c.strokeStyle='rgba(255,255,255,.5)';c.lineWidth=12;c.beginPath();c.arc(x,y,r*.86,Math.PI*1.12,Math.PI*1.34);c.stroke();box(x-r*1.16,y+r*.34,r*2.32,58,'#8a97b8',1,14);box(x-r*1.02,y+r*.34+58,r*2.04,38,'#5b6890',1,10)}
function marks(x,y,n,on,r=40,per=9,gap=100){for(let j=0;j<n;j++){const q=x+(j%per)*gap,w=y+Math.floor(j/per)*gap*1.08,k=cl(on-j);coin(q,w,r,'',k>0?'#3d496f':'#2a3459',1);if(k>0){c.strokeStyle='#ff6f66';c.lineWidth=11;c.lineCap='round';const d=r*.45*k;c.beginPath();c.moveTo(q-d,w-d);c.lineTo(q+d,w+d);c.moveTo(q+d,w-d);c.lineTo(q-d,w+d);c.stroke()}}}
const D=[
// 最終レースは、荒れる？
async(t,A,i,E)=>{
 if(t<A(4)){const s=.25+.25*cl(t/6);sky(2.75,s);clouds(t,4,'#8b6c86',{a:.7});grass(.45);
  if(t<A(1)){out('「最終レースは、荒れる。」',960,380,132,'#fff','center',cl(t*3));}
  else if(t<A(2)){out('「最終レースは、荒れる。」',960,190,104);say('最終は 荒れるぞ！',430,370,56,NV,i(1),{tail:-.6});say('大穴が 来る！',1010,330,56,RD,cl((t-A(1)-.5)*4),{tail:.1});say('ここで 取り返す！',1510,390,56,NV,cl((t-A(1)-1)*4),{tail:.6});await zk('fire',180,470,250);await zk('megaphone',880,450+bob(t),250);await zk('joy',1500,490,250)}
  else if(t<A(3)){await zk('lost',300,330,400);say('きょう、ここまで 全部 はずれ…',1160,300,64,NV,i(2),{tail:-1.4});say('最後に、大きいのを！',1230,500,76,RD,cl((t-A(2)-1.5)*3),{tail:-1.6})}
  else{out('本当に？',960,450,230,SU,'center',i(3))}}
 else if(t<A(6)){const q=t-A(4);sky(.8,0);clouds(t,5,'#ffffff',{y:60,a:.9});grass();
  if(t<A(5)){card(360,60,1200,330,{a:i(4)});box(390,90,1140,150,NV,i(4),24);tx('全頭ログ 荒れ予報',960,200,108,'#fff','center',i(4));tx('第1レース 〜 第12レース',960,335,76,NV,'center',cl((q-2)*3));strip(440,()=>0,{a:cl((q-3)*2)});}
  else{strip(440,()=>0);card(150,80,760,300,{a:i(5)});ic('sun',330,230,260,t,i(5));tx('何レース？',670,255,84,OR,'center',i(5));const k=ez((t-A(5)-1.8)*2);card(1010,80,760,300,{a:k});ic('storm',1190,230,260,t,k);tx('何レース？',1530,255,84,PU,'center',k)}}
 else{lab(t);dome(560,470,330,t);out('わざと',1400,270,120,'#fff','center',i(6));out('荒れるように 作られた',1400,420,84,SU,'center',cl((t-A(6)-.6)*3));out('レース',1400,580,140,'#fff','center',cl((t-A(6)-1)*3));tx('動画の 最後に 紹介',1400,700,50,'#aebfe6','center',cl((t-A(6)-2)*3))}
},
// 予報の見方
async(t,A,i)=>{sky(1,0);clouds(t,5,'#fff',{a:.85});grass();
 if(t<A(3)){hd('予報の 見方');card(160,180,1600,480);tx('荒れ確率',960,330,140,PU,'center',t<A(1)?cl(t*2):1);if(t>A(1)){tx('＝ 1番人気の 複勝が、はずれる 確率',960,460,80,NV,'center',i(1),1520)}if(t>A(2))tx('いちばん売れた馬が、3着までに 入らない',960,590,64,GY,'center',i(2),1500);await zk('point',60,560,250);if(t<A(1))tx('降水確率と おなじように 見ます',960,520,64,GY,'center',cl(t-1))}
 else if(t<A(5)){hd('予報の 見方');const L=[[30,'sun','晴れ',A(3)],[36,'cloud','くもり',A(3)+2],[40,'rain','雨',A(4)],[44,'storm','嵐',A(4)+2.4]];L.forEach(([v,k,n,a0],j)=>{const k0=ez((t-a0)*2.5),x=60+j*455;card(x,190,435,460,{a:k0});ic(k,x+217,330,260,t,k0);tx(n,x+217,530,74,COL[k],'center',k0);tx(['30%くらい','35%から','40%くらい','それ以上'][j],x+217,615,58,NV,'center',k0)});if(t>A(4))await zk('rain',860,655+bob(t,0,4),190,i(4))}
 else{strip(440,()=>0,{t});out('競馬場の 1日、スタート',960,290,120,'#fff','center',i(5));await zk('megaphone',60,160,240,i(5))}
},
// 朝のレース
async(t,A,i)=>{sky(.15+.5*cl(t/25),0);sunny(1640,190,105,t);clouds(t,3,'#fff',{a:.8,y:90});grass();
 if(t<A(5)){hd('朝の レース');
  if(t<A(3)){big(300,150,800,1,P[0],t,{k:(t-A(0))/.5,lab:t>A(1)?'雲ひとつない 晴れ':' '});if(t>A(2)){card(1160,190,660,380,{a:i(2)});tx('1番人気が 3着までに',1490,262,54,NV,'center',i(2));for(let j=0;j<10;j++){const k=cl((t-A(2)-.4-j*.12)*5);coin(1240+(j%5)*125,352+Math.floor(j/5)*125,50,j<7?'○':'×',j<7?SU:'#c3cfdf',k,j<7?NV:GY)}}}
  strip(580,j=>t<A(3)?(j==0?(t-A(0)-.3)*3:0):j==0?1:j==1?(t-A(3))*3:j<4?(t-A(3)-2.2-(j-2)*.6)*3:0,{t,hot:j=>j==0&&t<A(3)?1:0});
  if(t>=A(3)){const L=[[2,P[1],A(3)],[3,P[2],A(3)+2.2],[4,P[3],A(3)+2.8]];L.forEach(([r,v,a0],j)=>{const k=ez((t-a0)*2.5),x=120+j*570;card(x,160,540,390,{a:k});tx(`第${r}レース`,x+270,235,56,NV,'center',k);ic(KD(v),x+135,375,180,t,k);tx(pct(v),x+372,420,130,COL[KD(v)],'center',k);if(t>A(4))tx('だいたい 晴れ',x+270,520,48,GY,'center',i(4))})}}
 else if(t<A(6)){card(310,170,1300,440);tx('ヒント',960,270,64,GY,'center');tx('未勝利戦',960,430,170,OR,'center',i(5));tx('まだ 1回も 勝っていない馬の レース',960,550,64,NV,'center',cl((t-A(5)-2)*3));await zk('question',60,420,280)}
 else{card(60,130,1800,440,{col:'rgba(255,255,255,.86)'});tx(t<A(7)?'未勝利戦は、力の差が 大きい':'強い馬が、すなおに 上に来やすい',960,216,72,NV,'center');const V=[.97,.62,.45,.3,.18],C=[OR,BL,BL,BL,BL];for(let j=0;j<5;j++){const k=i(6),up=t>A(7)&&j==0?ez((t-A(7))*1.5):0;await pw(250+j*355,492-up*14,190+up*40,j%3,V[j]*ez((t-A(6)-1.4-j*.12)*1.5),t,k,C[j])}tx('力',90,530,0)}
},
// 昼のレース
async(t,A,i)=>{const q=cl((t-A(1))/4),r=cl((t-A(4))/2);sky(1+.5*cl(t/25),.12*q+.3*r);if(r<1)sunny(1640,190,105,t,1-q*.85);clouds(t,3+Math.round(q*5),mix('#ffffff','#9aa9bf',q*.75+r*.25),{a:.9,y:80,s:1.7});grass(.1*q+.3*r);if(t>A(5))rain(t,70,cl((t-A(5))*.7));hd(t<A(1)?'お昼の レース':t<A(4)?'午後の レース':'第10レース');
 strip(580,j=>j<4?1:j==4?(t-.3)*3:j<9?(t-A(2)-(j-5)*.35)*3:j==9?(t-A(4)-1)*3:0,{t,hot:j=>(t<A(1)&&j==4)||(t>A(2)&&t<A(4)&&j>4&&j<9)||(t>A(4)&&j==9)?1:0});
 if(t<A(2)){big(560,140,800,5,P[4],t,{k:t/.5});if(t>A(1))await zk('binoculars',1450,230,280,i(1))}
 else if(t<A(4)){[6,7,8,9].forEach((n,j)=>{const k=ez((t-A(2)-j*.35)*2.5),x=70+j*450;card(x,160,425,390,{a:k});tx(`第${n}レース`,x+212,235,54,NV,'center',k);ic('cloud',x+212,345,210,t,k);tx('36%',x+212,515,110,GY,'center',k)})}
 else{big(560,140,800,10,P[9],t,{k:(t-A(4))/.5,lab:t>A(5)?'雨が 降りはじめる':'雨'});if(t>A(5))await zk('rain',1450,230,290,i(5))}
},
// いちばん荒れるのは
async(t,A,i)=>{const s=.55+.45*cl(t/2);sky(1.7,s);clouds(t,9,'#3f4964',{a:.95,y:60,s:2,v:60});grass(s);rain(t,230,cl(t/1.5),.38);if(t>A(1)-.2)flash(t-A(1)+.9);
 if(t<A(1)){out('嵐が 来ます',960,420,190,'#fff','center',cl(t*2),'#2a1a55')}
 else if(t<A(3)){hd('第11レース');const k=(t-A(1))/.35;big(140,150,900,11,P[10],t,{k,lab:t>A(2)?'12レースで いちばん高い':'大荒れ'});const b=ez((t-A(1)-1.2)*3);if(b>0){c.save();c.translate(1480,330);c.scale(1.3-.3*b,1.3-.3*b);card(-340,-150,680,300,{col:PU,a:b,r:20});tx('警報',0,-32,84,'#ffe14a','center',b);tx('大荒れ',0,106,130,'#fff','center',b);c.restore()}strip(580,j=>j<10?1:j==10?(t-A(1)-.4)*3:0,{t,hot:j=>j==10?2:0})}
 else if(t<A(4)){hd('第11レース');card(260,200,1400,420);tx('多くの日の、',960,330,72,GY,'center');tx('メインレース',960,520,190,PU,'center',i(3));await zk('trophy',1480,460,300,i(3))}
 else if(t<A(5)){hd('1番人気が 勝つ 確率');const L=[['第1レース',37,OR,A(4)+.6],['第11レース',28,PU,A(4)+3]];card(120,170,1680,470);L.forEach(([n,v,col,a0],j)=>{const y=220+j*205,k=ez((t-a0)/1);tx(n,510,y+110,64,NV,'right',cl((t-a0+.5)*3));box(540,y+34,1000,110,PL,1,16);box(540,y+34,1000*v/40*k,110,col,1,16);tx(Math.round(v*k)+'%',1760,y+125,120,col,'right',cl((t-a0)*3))})}
 else{hd('第11レース');out('いちばん 予想される レースが',960,320,104,'#fff','center',i(5));out('いちばん 荒れる',960,530,190,'#ffe14a','center',cl((t-A(5)-1.6)*3),'#2a1a55');await zk('surprise',60,520,290,i(5))}
},
// 最終レースは
async(t,A,i)=>{const s=t<A(5)?.5:.15;sky(2.6,s);clouds(t,6,t<A(5)?'#6d6f8c':'#9c86a0',{a:.85,y:70,s:1.6});grass(.5);if(t<A(5))rain(t,70,.7);
 if(t<A(3)){hd('最終レース');big(t<A(2)?560:140,140,800,12,P[11],t,{k:t<A(1)?0:(t-A(1))/.5,lab:t>A(2)?'まだ 雨が 残る':'雨'});if(t<A(1)){card(460,150,1000,390);tx('第12レース',960,290,92,NV,'center');tx('？%',960,490,190,BL,'center')}if(t>A(2)){card(1010,140,780,430,{a:i(2)});[[10,P[9]],[11,P[10]],[12,P[11]]].forEach(([r,v],j)=>{const x=1140+j*260;tx(r+'R',x,230,58,NV,'center',i(2));ic(KD(v),x,345,190,t,i(2));tx(pct(v),x,500,84,COL[KD(v)],'center',i(2))})}strip(580,j=>j<11?1:(t-A(1)-.4)*3,{t,hot:j=>j==11?1:0})}
 else if(t<A(5)){hd('最終レースは 荒れる？');if(t<A(4)){card(300,170,1320,460);tx('「最終レースは、荒れる」',960,300,92,NV,'center');const k=ez((t-A(3)-2)*3);if(k>0){c.save();c.translate(960,480);c.rotate(-.05);c.scale(1.6-.6*k,1.6-.6*k);c.globalAlpha=k;c.strokeStyle=RD;c.lineWidth=12;c.strokeRect(-400,-90,800,180);c.globalAlpha=1;tx('半分だけ 正解',0,42,112,RD,'center',k);c.restore()}}
  else{const L=[['朝の レース',P[0],0],['最終レース',P[11],.9],['メイン',P[10],2.2]];card(120,160,1680,620);L.forEach(([n,v,d],j)=>{const y=190+j*190,k=ez((t-A(4)-d)/.8),col=COL[KD(v)];ic(KD(v),240,y+95,160,t,cl(k*2));tx(n,730,y+118,72,NV,'right',cl(k*2));box(770,y+45,760*v/46*k,100,col,1,16);tx(pct(v),1750,y+130,110,col,'right',cl(k*2))})}}
 else{hd('手元の 3年分で 確かめる');card(60,150,1800,660);const N=['1年目','2年目','3年目'];YR.forEach((L,y)=>{const a0=t<A(6)?A(5)+1.6+y*.5:0,yy=170+y*212;tx(N[y],250,yy+128,64,NV,'right');L.forEach((v,j)=>{const o=100-v,k=ez((t-a0-j*.04)/.5),h=(o-20)/26*104*k,x=300+j*125,hot=j==10&&t>A(6)+y*.5;box(x,yy+150-h,92,h,hot?PU:'#a9bdd6',1,8);tx(Math.round(o)+'%',x+46,yy+140-h,hot?44:34,hot?PU:GY,'center',k);tx(j+1+'R',x+46,yy+190,32,hot?PU:GY,'center',cl(k*2))})});}
},
// 波の高さ
async(t,A,i)=>{const V=[[A(2),15800,1],[A(3),50460,11],[A(5),32960,12]];let a=AMP(15800)*.7,cur=null,s=0;V.forEach(([a0,v,r])=>{if(t>=a0){const k=ez((t-a0)/1.6);a=a+(AMP(v)-a)*k;cur=[v,r,k]}});s=t<A(3)?0:t<A(5)?cl((t-A(3))/1.5):1-.45*cl((t-A(5))/1.5);sky(1,s*.9);clouds(t,4+Math.round(s*4),mix('#ffffff','#4b5672',s),{a:.9,y:60,s:1.6,v:20+40*s});if(s>.3)rain(t,120,s*.8,.3);const fr=sea(t,a,s);await boat(560,t,a,640,t<A(3)?'normal':t<A(5)?'surprise':'rain');fr();hd('波の高さ ＝ 3連単の配当');
 if(t<A(2)){card(900,170,940,330);if(t<A(1)){tx('3連単の 配当',1370,310,96,NV,'center');tx('1着・2着・3着を 順番どおりに 当てる',1370,430,46,GY,'center',1,880)}else{tx('低い順に ならべて',1370,240,54,NV,'center',i(1));for(let j=0;j<9;j++){const h=30+j*j*2.1,k=cl((t-A(1)-.3-j*.12)*4),x=960+j*92;box(x,470-h*k,70,h*k,j==4?OR:'#b9cadd',1,8)}if(t>A(1)+2.2){tx('真ん中',1363,322,46,OR,'center');line([[1363,336],[1363,396]],OR,6)}}}
 else{const [v,r,k]=cur,y=640-AMP(v);line([[0,y],[1920,y]],'rgba(255,255,255,.8)',5,[18,16]);card(980,t<A(3)?170:150,860,t>A(4)&&t<A(5)?330:240);const Y0=t<A(3)?170:150;tx(r==12?'最終レース':`第${r}レース`,1410,Y0+76,58,NV,'center');tx(yen(v*Math.min(1,.3+.7*k)),1410,Y0+200,120,r==1?OR:r==11?PU:BL,'center');if(t>A(4)&&t<A(5))tx('3回に1回は 10万円超',1410,Y0+296,60,RD,'center',i(4));if(r==11&&t<A(4)&&t>A(3)+3){say('第1レースの 3倍！',360,210,60,RD,cl((t-A(3)-3)*4))}}
},
// なぜメインは荒れるのか
async(t,A,i)=>{sky(1.3,.75);clouds(t,7,'#556079',{a:.9,y:60,s:1.8,v:30});grass(.7);rain(t,110,.7,.3);hd('なぜ メインは 荒れる？');
 if(t<A(1)){await zk('think',760,240,400);out('？',1280,520,260,'#ffe14a')}
 else if(t<A(2)){card(240,170,1440,300);tx('メインレース ＝ 強い馬が 集まる',960,290,84,NV,'center',i(1));tx('それなら、堅くなる はず…？',960,410,72,PU,'center',cl((t-A(1)-2.5)*3));for(let j=0;j<5;j++)await pw(230+j*365,690,190,j%3,.9+j%2*.06,t,1,SU)}
 else if(t<A(3)){card(160,170,1600,300);tx('容疑その1',390,345,62,GY,'center');tx('頭数が 多いから？',1150,350,112,NV,'center',i(2));const n=Math.min(18,Math.floor((t-A(2)-.6)*7));for(let j=0;j<n;j++)await horse(j%3,-60+(j%9)*215+Math.floor(j/9)*70,510+Math.floor(j/9)*110,170,t+j*.13)}
 else if(t<A(5)){card(120,160,1680,480);tx('16頭以上の レースだけで くらべる',960,250,66,NV,'center');tx('1番人気が 3着までに 入った 割合',960,322,48,GY,'center');[['ほかの レース',62,BL,A(4)],['第11レース',51.5,PU,A(4)+2.6]].forEach(([n,v,col,a0],j)=>{const y=350+j*140,k=ez((t-a0)/.9);tx(n,535,y+88,58,NV,'right');box(560,y+22,1000,94,PL,1,14);box(560,y+22,1000*v/70*k,94,col,1,14);if(k>0)tx(pct(v),1770,y+104,96,col,'right',cl(k*2));else tx('？',1740,y+104,90,'#b4c3d6','right')})}
 else if(t<A(6)){out('頭数だけ、ではない',960,430,160,'#fff','center',i(5));await zk('question',110,480,280,i(5))}
 else{const k=ez((t-A(6))/1.2);c.save();c.globalAlpha=k;c.fillStyle='#8fa0bd';c.beginPath();c.moveTo(500,742);c.lineTo(960,150);c.lineTo(1420,742);c.fill();c.fillStyle='#eef4fb';c.beginPath();c.moveTo(960,150);c.lineTo(830,317);c.lineTo(900,300);c.lineTo(960,340);c.lineTo(1020,300);c.lineTo(1090,317);c.fill();c.restore();out('クラス ＝ 山',960,560,170,'#ffe14a','center',cl((t-A(6)-1.4)*3))}
},
// 山に登る
async(t,A,i)=>{const at=[A(0)+.2,A(1)+1.6,A(2)+.3,A(2)+2.6,A(3)+.2,A(3)+2.4];let p=0;at.forEach((a0,j)=>{if(j&&t>a0-.9)p=j-1+ez((t-a0+.9)/.9)});const m=Math.min(4,Math.floor(p)),f=p-m,cx=MT[m][2]+(MT[m+1][2]-MT[m][2])*f,cy=MT[m][3]+(MT[m+1][3]-MT[m][3])*f,s=p/5;
 if(t<A(4)){const g=c.createLinearGradient(0,0,0,850);g.addColorStop(0,mix('#9cc4ea','#20263c',.45+.55*s));g.addColorStop(.55,mix('#bfe0fb','#55617c',.15+.6*s));g.addColorStop(1,mix('#e3f4ff','#8a9ab5',.5*s));c.fillStyle=g;c.fillRect(0,0,1920,850);if(s<.5)sunny(330,300,70,t,1-s*2);for(let j=0;j<7;j++)cloud(900+((j*263+t*22)%1250)-120,40+(j*57)%170,1.5+(j%3)*.35,mix('#a8b6cc','#434d69',s),.95);mountain(0);if(s>.55){c.save();c.beginPath();c.moveTo(900,0);c.lineTo(1920,0);c.lineTo(1920,850);c.lineTo(1300,850);c.closePath();c.clip();rain(t,190,(s-.55)*2,.35);c.restore()}if(s>.9)flash(t,1500,40,2.6);
  hd('クラスの 山');MT.forEach(([n,v,x,y],j)=>{const k=ez((t-at[j])/.5);if(k<=0){coin(x,y,16,'','#fff',.8);return}const d=KD(v),w=j==5?300:290,bx=Math.min(1600,x-w/2-(j>1?150:0)+(j==0?-60:0)),by=y-(j>3?-60:j==0?330:330)+(j>3?0:0);const X=[60,420,700,810,1180,1250][j],Y=[330,200,600,60,520,40][j];
   card(X,Y,w,190,{a:k,r:22});tx(n,X+w/2,Y+58,48,NV,'center',k,w-24);ic(d,X+72,Y+122,100,t,k);tx(pct(v),X+w-96,Y+150,78,COL[d],'center',k);line([[X+w/2,Y<y?Y+190:Y],[x,y]],'rgba(255,255,255,.9)',5,[4,12]);coin(x,y,18,'',COL[d])});
  await zk(s>.55?'rain':'normal',cx-62,cy-140+bob(t*2,0,4),130)}
 else{sky(1.3,.55);clouds(t,6,'#66728e',{a:.9,y:50,s:1.7});grass(.5);hd(t<A(5)?'上の クラスほど…':'力の 近い馬が 集まると');
  if(t<A(5)){const L=[['GⅢ',360,PU],['オープン',560,'#5a62b0'],['3勝クラス',760,'#4a78c4'],['2勝クラス',960,'#4b94c9'],['1勝クラス',1160,'#58ad9a'],['未勝利',1360,'#7cb55c']];L.forEach(([n,w,col],j)=>{const k=ez((t-A(4)-(5-j)*.16)*3),y=165+j*92;c.globalAlpha=k;c.fillStyle=col;c.beginPath();c.moveTo(640-w/2+80*.0+46,y);c.lineTo(640+w/2-46,y);c.lineTo(640+w/2,y+84);c.lineTo(640-w/2,y+84);c.fill();c.globalAlpha=1;tx(n,640,y+62,54,'#fff','center',k)});const k=cl((t-A(4)-2.4)*3);card(1290,250,570,330,{a:k});tx('上に いるのは',1575,345,54,GY,'center',k);tx('勝ってきた馬',1575,455,84,PU,'center',k);tx('だけ',1575,550,64,PU,'center',k)}
  else if(t<A(6)){card(60,150,1800,430,{col:'rgba(255,255,255,.86)'});tx('力の差が、ほとんど ない',960,235,72,NV,'center',i(5));for(let j=0;j<5;j++)await pw(250+j*355,500,195,j%3,[.93,.9,.95,.91,.92][j]*ez((t-A(5)-.3)*1.5),t,1,PU);out('どれが 勝つ？',960,700,110,'#ffe14a','center',cl((t-A(5)-2.4)*3))}
  else{out('強い馬が 集まるのに、荒れる',960,270,88,t>A(6)+2.6?'#a8b6cc':'#fff','center',i(6));if(t>A(6)+1.9)line([[330,242],[1590,242]],'#ff6f66',10);out('強い馬が 集まるから、荒れる',960,520,122,'#ffe14a','center',cl((t-A(6)-2.6)*3),'#2a1a55',1840)}}
},
// 雲の上
async(t,A,i)=>{if(t<A(2)+.4){const k=ez((t-A(0)-.6)/2.2);const g=c.createLinearGradient(0,0,0,850);g.addColorStop(0,mix('#20263c','#2f86e0',k));g.addColorStop(1,mix('#55617c','#dff2ff',k));c.fillStyle=g;c.fillRect(0,0,1920,850)}else sky(1,0);
 const k=ez((t-.6)/2.4);if(k>0)sunny(1660,150,90,t,k);
 const pk=(x,h,w,a)=>{c.globalAlpha=a;const y=850-h*k;c.fillStyle='#6d7890';c.beginPath();c.moveTo(x-w,850);c.lineTo(x,y);c.lineTo(x+w,850);c.fill();c.fillStyle='#f4f9ff';c.beginPath();c.moveTo(x,y);c.lineTo(x-w*.26,y+h*.26);c.lineTo(x-w*.1,y+h*.22);c.lineTo(x,y+h*.3);c.lineTo(x+w*.1,y+h*.22);c.lineTo(x+w*.26,y+h*.26);c.fill();c.globalAlpha=1};pk(640,470,420,1);pk(1260,600,500,1);
 for(let j=0;j<16;j++)cloud(((j*211+t*(8+j%3*5))%2300)-300,mix0(-40,690,k)+(j*47)%90+(j>8?46:0),1.5+(j%4)*.3,mix(j>8?'#7a859e':'#56617c',j>8?'#ffffff':'#e6f1fb',k),1);
 if(k<.35){c.save();c.globalAlpha=1-k/.35;rain(t,160,1-k/.35,.35);c.restore()}
 if(t<A(1))out('まだ、上が ある',960,300,130,'#fff','center',cl(t*2)*(1));
 const fl=(x,y,n,v,a)=>{if(a<=0)return;c.fillStyle='#fff';c.globalAlpha=a;c.fillRect(x-5,y-150,10,150);c.globalAlpha=1;card(x-170,y-320,340,190,{a});tx(n,x,y-252,64,NV,'center',a);tx(pct(v),x,y-152,96,COL[KD(v)],'center',a)};
 if(t>=A(1)&&t<A(4)){fl(640,388,'GⅡ',36.9,i(1));fl(1260,344,'GⅠ',36.6,cl((t-A(1)-1.8)*3))}
 if(t>=A(2)&&t<A(3)){say('静か…',1000,470,90,BL,i(2));await zk('sleep',150,330,260,i(2))}
 if(t>=A(3)&&t<A(4)){card(40,150,350,330,{a:i(3)});tx('手元の記録',215,215,46,GY,'center',i(3));tx('1,534レース',215,270,48,NV,'center',i(3));[['GⅢ','46%',PU],['GⅡ','37%',GY],['GⅠ','37%',GY]].forEach(([n,v,col],j)=>{tx(n,80,345+j*56,48,NV,'left',i(3));tx(v,350,345+j*56,52,col,'right',i(3))})}
 if(t>=A(4)&&t<A(5)){card(260,190,1400,330,{a:i(4)});tx('GⅠ・GⅡの 強い馬',960,290,64,GY,'center',i(4));tx('実力が、もう はっきり 見えている',960,420,84,NV,'center',cl((t-A(4)-1.2)*3),1340);await zk('trophy',1560,420,280,i(4))}
 if(t>=A(5)){out('いちばん 荒れるのは',960,230,88,'#fff','center',i(5));out('頂上の、少し 手前',960,400,150,'#ffe14a','center',cl((t-A(5)-1.3)*3));await zk('binoculars',830,440,250,i(5))}
},
// 人の心
async(t,A,i)=>{const e=t>A(8);sky(2.9,e?.5:.25);clouds(t,5,'#5c5275',{a:.7,y:50,s:1.6});grass(.55);
 if(t<A(1)){hd('最終レースと、人の心');out('なぜ、そう 言われてきた？',960,400,120,'#fff','center',cl(t*2));await zk('think',810,440,270)}
 else if(t<A(2)){hd('最終レースと、人の心');paper(330,180,1260,480,i(1),-.02);tx('1956年',960,330,130,'#5a3c1c','center',i(1));tx('アメリカの 研究',960,440,70,'#5a3c1c','center',i(1));tx('最終レースの 賭け方を 調べていた',960,565,62,'#8a5a2a','center',cl((t-A(1)-1.6)*3),1180);await zk('study',1480,480,270,i(1))}
 else if(t<A(4)){hd('こんな説');const q=t-A(2),mv=ez((q-3)/2);await zk('lost',90,250,320);if(t<A(3)){say('最後に、取り返したい…',640,250,60,NV,i(2),{tail:-1.2})}
  const X=[930,1490];[['1番人気','堅い',BL],['大穴','夢がある',RD]].forEach(([n,m,col],j)=>{card(X[j]-210,340,420,300);tx(n,X[j],430,76,col,'center');tx(m,X[j],495,48,GY,'center')});for(let j=0;j<14;j++){const k=ez((q-2.6-j*.13)/.6),x=j<10?X[0]-130+(j%5)*65:X[1]-130+(j%5)*65,y=640-20-Math.floor((j%10)/5)*40,tx0=X[1]-150+(j%6)*60,ty=600-Math.floor(j/6)*36;const mvj=j<8;coin(mvj?x+(tx0-x)*k:x,mvj?y+(ty-y)*k-Math.sin(k*3.14)*170:y,28,'¥',SU,1,NV)}
  if(t>A(3)){say('売れ残り → 少し お得？',930,250,58,BL,i(3),{tail:0})}}
 else if(t<A(7)){hd('1番人気の 単勝を 買い続けると');card(60,150,1800,640);tx('100円が 何円に もどったか（手元の 3年分）',960,222,48,GY,'center');KW.forEach((v,j)=>{const x=110+j*143,k=ez((t-A(4)-.8-j*.1)/.5),hot=j==11&&t>A(5),h=(v-60)*12.5*k;box(x,690-h,118,h,hot?OR:'#a9bdd6',1,10);tx(Math.round(v)+'円',x+59,672-h,hot?56:40,hot?OR:GY,'center',k);tx(j==11?'最終':j+1+'R',x+59,748,40,hot?OR:NV,'center')});if(t>A(6)){card(60,150,1800,640,{a:i(6),col:'#fff'});tx('最終レースの 1番人気、年ごとに 見ると',960,250,64,NV,'center',i(6));['79円','93円','85円'].forEach((s,j)=>{const k=cl((t-A(6)-.3-j*.6)*3),x=420+j*540;tx(['1年目','2年目','3年目'][j],x,400,60,GY,'center',k);tx(s,x,580,170,[BL,OR,NV][j],'center',k)});tx('100円には 届かない',960,725,60,RD,'center',cl((t-A(6)-3)*3))}}
 else if(t<A(8)){hd('日本の 大学の 卒業論文');paper(330,180,1260,480,1,.015);tx('後半の レースほど',960,310,72,'#5a3c1c','center');tx('本命は お得に なるか？',960,410,84,'#5a3c1c','center');tx('→ 傾向は 見える。でも、たまたま かも',960,560,64,RD,'center',cl((t-A(7)-2.4)*3),1180)}
 else{rain(t,80,.6);const z=1+.03*Math.sin(t*5);heart(1390,400,230*z,'#d8405e');c.save();c.beginPath();c.rect(0,0,1920,850);c.clip();cloud(1270,390,1.15,'#5a4260');bolt(1380,440,1.5,'#ffe14a',.55+.45*Math.abs(Math.sin(t*1.3)));c.restore();out('荒れているのは',560,300,92,'#fff','center',i(8));out('レース？',560,450,120,t>A(8)+3?'#8d93b5':'#fff','center',cl((t-A(8)-1.6)*3));out('人の 心？',560,620,150,'#ffe14a','center',cl((t-A(8)-3)*3))}
},
// わざと作られた嵐
async(t,A,i)=>{lab(t);
 if(t<A(4)){dome(540,t<A(3)?440:470,310,t,cl(t/2));hd('めずらしい レース');
  if(t<A(1)){await zk('megaphone',1150,260,380)}
  else if(t<A(2)){out('高知競馬',1390,280,110,'#fff','center',i(1));out('わざと 荒れるように',1390,440,84,'#ffe14a','center',cl((t-A(1)-1.2)*3));out('作られた レース',1390,560,84,'#ffe14a','center',cl((t-A(1)-1.8)*3))}
  else if(t<A(3)){const k=ez((t-A(2)-.6)*2.5);tx('2008年 スタート',1390,270,64,'#aebfe6','center',cl((t-A(2)-3)*3));c.save();c.translate(1390,440);c.rotate(-.03);card(-470,-120,940,250,{col:RD,a:k,r:20});tx('一発逆転',0,-20,104,'#ffe14a','center',k);tx('ファイナルレース',0,92,88,'#fff','center',k);c.restore()}
  else{out('集めるのは、最近 負けている馬',1390,230,62,'#fff','center',i(3),NV,980);const L=[['8着','6着','9着'],['7着','10着','6着'],['9着','8着','7着'],['6着','11着','8着']];for(let j=0;j<4;j++){const k=ez((t-A(3)-.6-j*.35)*2),y=275+j*112;card(960,y,860,98,{a:k,r:18});await horse(j%3,970,y-14,112,t,k);L[j].forEach((s,n)=>tx(s,1330+n*190,y+68,58,RD,'center',k))}}}
 else if(t<A(5)){hd('1番人気の 勝率');dome(330,470,210,t);[['高知の 全体',46.4,BL,A(4)+.8],['ファイナルレース',28.9,RD,A(4)+3.6]].forEach(([n,v,col,a0],j)=>{const y=170+j*250,k=ez((t-a0)/.9);card(660,y,1200,220);tx(n,720,y+72,60,NV,'left');box(720,y+104,820,84,PL,1,14);box(720,y+104,820*v/50*k,84,col,1,14);tx(pct(v*Math.min(1,k)),1820,y+182,104,col,'right',cl(k*2))})}
 else if(t<A(8)){hd('2014年3月 ファイナルレース');if(t<A(6)){dome(960,470,300,t);out('11頭立て',960,420,150,'#fff','center',i(5))}
  else{card(60,150,t<A(7)?1800:1100,520);const w=t<A(7)?1800:1100;[['1着','11番人気',RD],['2着','10番人気',RD],['3着','9番人気',RD]].forEach(([p,n,col],j)=>{const k=ez((t-A(6)-.2-j*1.7)*3),y=180+j*160;if(j)c.fillStyle='#d5e0ec',c.fillRect(100,y-12,w-80,3);tx(p,300,y+104,90,NV,'center',cl(k*2));tx(n,w*.62+30,y+110,112,col,'center',k)});if(t<A(7)&&t>A(6)+5)say('11頭のうち、人気のない 3頭が 順番に',960,755,58,NV,cl((t-A(6)-5)*3),{mw:1500});
   if(t>A(7)){card(1200,150,660,520,{a:i(7)});tx('3連単',1530,240,64,GY,'center',i(7));tx('606万円',1530,390,150,RD,'center',i(7));const k=cl((t-A(7)-2.6)*3);tx('8万票の うち、当たり',1530,490,52,GY,'center',k);tx('1票',1530,620,120,NV,'center',k)}}}
 else{hd('AIの ◎も 挑戦');const on=t<A(9)?(t-A(8)-1)*5:18;card(440,160,1040,330,{col:'#25305a'});marks(560,262,18,on,40);if(t>A(9)){out('18回で、1着 0回',960,620,130,'#fff','center',i(9));await zk('rain',110,430,300,i(9));c.save();c.beginPath();c.rect(0,130,420,612);c.clip();rain(t,160,i(9)*1.3,.2,742);c.restore()}else await zk('fire',110,430,300)}
},
// まとめ
async(t,A,i)=>{const b=t>A(4);sky(1,b?.8:0);clouds(t,5,b?'#59647f':'#fff',{a:.9,y:60,s:1.6});grass(b?.7:0);if(b)rain(t,170,1,.3);hd('今日の 荒れ予報');
 if(t<A(2)){strip(470,j=>t<A(1)?1:1,{t,hot:j=>{const q=t-A(1);return q<0?0:q<2.2?(j<4?1:0):q<4.2?(j>3&&j<9?1:0):q<6?(j==10?2:0):j==11?1:0}});const q=t-A(1),S=t<A(1)?['まとめ',NV]:q<2.2?['朝は、晴れ',OR]:q<4.2?['昼は、くもり',GY]:q<6?['メインで、嵐',PU]:['最終は、雨が 残る',BL];card(400,170,1120,250);tx(S[0],960,340,128,S[1],'center',1,1060)}
 else if(t<A(3)){card(240,190,1440,420);tx('荒れる レース',960,320,110,PU,'center');tx('＝ もうかる レース ではない',960,500,100,NV,'center',cl((t-A(2)-1.6)*3));await zk('apology',60,500,260)}
 else if(!b){[['第1レース',86,OR,'sun',A(3)+1.2],['第11レース',79,PU,'storm',A(3)+4]].forEach(([n,v,col,d,a0],j)=>{const x=110+j*870,k=ez((t-a0+.6)*3);card(x,160,830,540);ic(d,x+130,250,180,t);tx(n,x+500,275,84,NV,'center');tx('100円が',x+415,395,60,GY,'center',k);tx(v+'円',x+415,590,210,col,'center',cl((t-a0)*3))})}
 else{out('嵐の中を 歩けば、',960,300,110,'#fff','center',i(4));out('その分、ぬれる',960,480,150,'#ffe14a','center',cl((t-A(4)-1.6)*3));await zk('rain',820,500,300)}
},
// サイト
async(t,A,i,E)=>{
 if(t>E-9.6){c.fillStyle=BG;c.fillRect(0,0,1920,850);endcard(t,E);return}
 sky(.6,0);clouds(t,5,'#fff',{a:.9,y:50});grass();
 if(t<A(3)){hd('全レースの 天気予報');const L=[['第9レース','A','sun'],['第10レース','C','rain'],['第11レース','C','storm'],['第12レース','B','sc']];card(430,160,1060,540);tx('レース',620,232,46,GY,'center');tx('自信度',960,232,46,GY,'center');tx('結果',1310,232,46,GY,'center',t>A(2)?1:0);L.forEach(([n,g,d],j)=>{const y=262+j*106,k=ez((t-.8-j*.35)*3);c.fillStyle='#d5e0ec';c.fillRect(470,y-8,980,3);tx(n,620,y+66,52,NV,'center',k);tx(g,910,y+70,68,{A:OR,B:BL,C:GY}[g],'center',k);ic(d,1040,y+44,96,t,t>A(1)?cl((t-A(1)-j*.2)*3):0);if(t>A(2)){const a=cl((t-A(2)-j*.35)*4);tx(['的中','はずれ','はずれ','的中'][j],1310,y+66,54,j%3?RD:'#1f9d5c','center',a)}});await zk(t<A(2)?'megaphone':'bow',90,360,300);tx('見本',1440,690,34,GY,'right')}
 else if(t<A(4)){hd('目標');card(360,160,1200,250);tx('1円でも、増やす',960,330,140,OR,'center',i(3));card(360,440,1200,250,{a:cl((t-A(3)-2.4)*3)});tx('いまは マイナス → 毎週、直す',960,595,76,NV,'center',cl((t-A(3)-2.4)*3),1140);await zk('fire',60,440,280)}
 else if(t<A(5)){out('あなたが 好きなのは',960,260,110,'#fff','center',i(4));out('第 何 レース？',960,450,180,'#ffe14a','center',cl((t-A(4)-1)*3));card(560,530,800,120,{a:cl((t-A(4)-2.5)*3),r:60});tx('コメントで 教えてください',960,612,58,NV,'center',cl((t-A(4)-2.5)*3));await zk('question',110,460,290)}
 else{card(360,230,1200,330);tx('馬券は 20歳から',960,365,110,NV,'center');tx('無理のない 範囲で',960,490,72,GY,'center');await zk('bow',820,540,200)}
}];
function mix0(a,b,k){return a+(b-a)*k}

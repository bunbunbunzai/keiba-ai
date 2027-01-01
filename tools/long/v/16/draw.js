// 16本目：万馬券は何レースに1回？ 見せ方は「トレーディングカードの図鑑」
const DP='#1b1038',IK='#1d1733',GD='#f2c14e',PL='#fbf7ff',RD='#ff5b6b',MU='#8a7fb0';
const B=[{n:'3連単',s:1,p:'71%',r:'4レースに 3回',h:[1,2,3],c:['#7d8698','#c3cad6'],d:'順番どおり 3頭'},{n:'3連複',s:2,p:'31%',r:'3レースに 1回',h:[1,2,3],c:['#5d7f96','#b7d3e2'],d:'順番なしで 3頭'},{n:'馬単',s:3,p:'21%',r:'5レースに 1回',h:[1,2],c:['#2f8a66','#9be0bd'],d:'順番どおり 2頭'},{n:'馬連',s:4,p:'11%',r:'9レースに 1回',h:[1,2],c:['#2a6fc9','#9cc8ff'],d:'1着と2着'},{n:'ワイド',s:5,p:'6%',r:'16レースに 1回',h:[1,3],c:['#7b46c8','#d0aeff'],d:'3着までの 2頭'},{n:'枠連',s:6,p:'2.8%',r:'35レースに 1回',h:[1,2],c:['#c9683a','#ffc79a'],d:'1着と2着の 枠'},{n:'単勝',s:7,p:'0.84%',r:'119レースに 1回',h:[1],c:['#c08a17','#ffe79a'],d:'1着の 1頭'},{n:'複勝',s:8,p:'0.01%',r:'3年で 1回',h:[3],c:['#e0468d','#ffd1ec'],d:'3着までの 1頭'}];
function space(t,h=262,sp=1){const g=c.createRadialGradient(960,430,60,960,430,1150);g.addColorStop(0,`hsl(${h},58%,30%)`);g.addColorStop(.55,`hsl(${h-8},62%,16%)`);g.addColorStop(1,`hsl(${h-14},70%,7%)`);c.fillStyle=g;c.fillRect(0,0,1920,850);if(sp){c.save();c.beginPath();c.rect(0,0,1920,850);c.clip();c.translate(960,430);c.rotate(t*.05);c.globalAlpha=.07;c.fillStyle='#fff';for(let j=0;j<12;j++){c.rotate(Math.PI/6);c.beginPath();c.moveTo(0,0);c.lineTo(-110,-1300);c.lineTo(110,-1300);c.fill()}c.restore()}for(let j=0;j<70;j++){const x=(j*277.7)%1920,y=(j*173.3)%850,a=.25+.55*Math.abs(Math.sin(t*1.1+j));c.globalAlpha=a;c.fillStyle='#fff';c.beginPath();c.arc(x,y,1.2+(j%4)*.9,0,7);c.fill()}c.globalAlpha=1}
const ot=(s,x,y,z,col='#fff',a=1,st=DP,al='center',mw)=>{if(a<=0)return;c.globalAlpha=a;c.font=z+'px N';c.textAlign=al;c.lineJoin='round';c.lineWidth=z*.2;c.strokeStyle=st;c.strokeText(s,x,y,mw);c.fillStyle=col;c.fillText(s,x,y,mw);c.globalAlpha=1};
function star(x,y,r,col){c.fillStyle=col;c.beginPath();for(let j=0;j<10;j++){const an=-Math.PI/2+j*Math.PI/5,q=j%2?r*.45:r;c.lineTo(x+Math.cos(an)*q,y+Math.sin(an)*q)}c.fill()}
function stars(x,y,n,r,g=2.3,col=GD,k=99,of=8){for(let j=0;j<of;j++)star(x+(j-(of-1)/2)*r*g,y,r,j<n&&j<k?col:'rgba(255,255,255,.16)')}
// カードの枠の色。星8は虹
function rim(k,t){const g=c.createLinearGradient(0,0,500,700);if(B[k].s==8){for(let j=0;j<=6;j++)g.addColorStop(j/6,`hsl(${(j*60+t*70)%360},95%,68%)`)}else{const[a,b]=B[k].c;g.addColorStop(0,b);g.addColorStop(.35,a);g.addColorStop(.6,b);g.addColorStop(1,a)}return g}
function ura(){c.fillStyle='#2b1a5a';c.beginPath();c.roundRect(0,0,500,700,34);c.fill();c.strokeStyle=GD;c.lineWidth=12;c.beginPath();c.roundRect(20,20,460,660,24);c.stroke();c.save();c.beginPath();c.roundRect(30,30,440,640,18);c.clip();c.strokeStyle='rgba(242,193,78,.2)';c.lineWidth=4;for(let j=-9;j<16;j++){c.beginPath();c.moveTo(j*60,0);c.lineTo(j*60+700,700);c.moveTo(j*60+700,0);c.lineTo(j*60,700);c.stroke()}c.restore();c.fillStyle='#2b1a5a';c.beginPath();c.arc(250,350,130,0,7);c.fill();c.strokeStyle=GD;c.lineWidth=12;c.stroke();tx('万',250,404,150,GD,'center')}
// カード。(x,y)=左上、w=幅（高さは1.4倍）、fl=めくり具合0〜1
async function card(x,y,w,k,{t=0,a=1,fl=1,rot=0,glow=0,q=0}={}){if(a<=0)return;const sx=Math.cos(Math.PI*(1-cl(fl))),f=w/500;if(glow){c.save();c.globalAlpha=a*glow;const g=c.createRadialGradient(x+w/2,y+w*.7,w*.2,x+w/2,y+w*.7,w*1.25);g.addColorStop(0,B[k].c[1]);g.addColorStop(1,'rgba(255,255,255,0)');c.fillStyle=g;c.fillRect(x-w,y-w*.6,w*3,w*2.7);c.restore()}
 c.save();c.translate(x+w/2,y+w*.7);c.rotate(rot);c.scale(f*Math.max(.02,Math.abs(sx)),f);c.translate(-250,-350);const A0=c.globalAlpha;c.shadowColor='rgba(0,0,0,.5)';c.shadowBlur=30*f;c.shadowOffsetY=10*f;
 if(a<1)c.globalAlpha=a;if(sx<0){ura();c.restore();return}
 c.fillStyle=rim(k,t);c.beginPath();c.roundRect(0,0,500,700,34);c.fill();c.shadowBlur=0;c.shadowOffsetY=0;c.fillStyle=PL;c.beginPath();c.roundRect(22,22,456,656,20);c.fill();
 c.fillStyle=B[k].c[0];c.beginPath();c.roundRect(22,22,456,104,20);c.fill();tx(B[k].n,46,100,72,'#fff','left',a);tx('No.'+(k+1),456,92,40,'rgba(255,255,255,.85)','right',a);
 const g=c.createLinearGradient(0,140,0,400);g.addColorStop(0,B[k].c[1]);g.addColorStop(1,'#fff');c.fillStyle=g;c.globalAlpha=a;c.fillRect(40,142,420,236);c.fillStyle='#8cb56c';c.fillRect(40,338,420,40);c.save();c.beginPath();c.rect(40,142,420,236);c.clip();
 if(q)tx('？',250,330,210,B[k].c[0],'center',a);else{const H=B[k].h,m=H.length;for(let j=m-1;j>=0;j--){const hx=m==1?140:m==2?250-j*190:292-j*130,hh=m==1?190:m==2?158:132;await horse((k+j)%3,hx,354-hh,hh,t+j*.2,a)}}c.restore();
 if(!q){const H=B[k].h,m=H.length;H.forEach((r,j)=>{const hx=m==1?400:m==2?400-j*190:410-j*130;c.globalAlpha=a;c.fillStyle=[0,'#e6b422','#9aa6b5','#b9743c'][r];c.beginPath();c.arc(hx,186,34,0,7);c.fill();tx(String(r),hx,204,48,'#fff','center',a)});if(k==5)[0,1].forEach(j=>{c.fillStyle=['#2468cf','#ffd23e'][j];c.fillRect(56+j*190,152,40,40)})}
 tx(B[k].d,250,428,38,'#6c6290','center',a);tx(q?'？？？':B[k].p,250,536,q?100:118,B[k].s==8?'#e0468d':IK,'center',a);tx(q?'':B[k].r,250,598,48,B[k].c[0],'center',a,420);if(!q)stars(250,644,B[k].s,20,2.25,'#f0a81c',99,B[k].s);else stars(250,644,0,20,2.25,GD,99,8);
 // 光の筋
 c.globalAlpha=a*.28;c.save();c.beginPath();c.roundRect(22,22,456,656,20);c.clip();const z=((t*.32+k*.13)%1.6)*1000-400;c.fillStyle='#fff';c.beginPath();c.moveTo(z,0);c.lineTo(z+110,0);c.lineTo(z-190,700);c.lineTo(z-300,700);c.fill();c.restore();c.globalAlpha=A0;c.restore()}
// 図鑑の見開き。n=枚数、f(j)=下に書く字
async function album(t,n,{w=212,f,fa=()=>1,dim=0}={}){space(t,262,0);c.fillStyle='#3b2468';c.beginPath();c.roundRect(50,24,1820,804,30);c.fill();c.fillStyle='#f4eefc';c.beginPath();c.roundRect(74,46,1772,760,18);c.fill();c.fillStyle='#d9cdee';c.fillRect(955,46,10,760);for(let j=0;j<8;j++){const col=j%4,x=(f?104:128)+col*(f?432:440)+(col>1?(f?14:20):0),y=f?76+Math.floor(j/4)*380:78+Math.floor(j/4)*372;if(j<n)await card(x,y,f?198:w,j,{t});else{c.strokeStyle='#bfaedd';c.lineWidth=5;c.setLineDash([14,12]);c.beginPath();c.roundRect(x,y,w,w*1.4,16);c.stroke();c.setLineDash([]);tx('？',x+w/2,y+w*.95,120,'#cdbfe6','center')}if(f&&j<n){const a=fa(j);tx(f(j)[0],x+308,y+156,96,B[j].c[0],'center',a,202);tx(f(j)[1],x+308,y+220,46,'#6c6290','center',a,200)}}}
function kira(x,y,q,n=26,r=520){if(q<0||q>1.3)return;for(let j=0;j<n;j++){const an=j*2.4,d=r*(1-(1-cl(q/1.1))**3)*(.5+(j%5)/8);c.globalAlpha=cl(1.3-q);star(x+Math.cos(an)*d,y+Math.sin(an)*d*.8,10+(j%4)*6,['#ffe79a','#fff','#ffd1ec','#9cc8ff'][j%4])}c.globalAlpha=1}
// 1枚を見せる場面。左にカード、右に説明。R=[[字,大きさ,色,出る時刻]]
async function show(t,k,t0,R,{h=262,big=1}={}){space(t,h);const q=t-t0,fl=ez((q-.3)/.7);await card(170,70,500,k,{t,fl,glow:.55*fl,rot:-.03});kira(420,420,q-.7);R.forEach(([s,z,col,d,y])=>ot(s,1310,y,z,col,cl((t-d)*3),DP,'center',1080))}
const rate=(k,d,y=470)=>[[B[k].p,300,'#ffe79a',d,y],[B[k].r,120,'#fff',d+1,y+170]];
const coinG=(x,y,r,s,col='#e6b422',a=1,tc='#4b3306')=>coin(x,y,r,s,col,a,tc);
function gridR(x,y,w,n,on,g,col){const r=Math.ceil(n/w);for(let j=0;j<n;j++){c.fillStyle=on(j)?col:'rgba(255,255,255,.16)';c.beginPath();c.roundRect(x+(j%w)*g,y+Math.floor(j/w)*g,g*.82,g*.82,g*.14);c.fill()}}
const ERA=[[1963,5,'枠連',35.4],[1991,3,'馬連',8.97],[1999,4,'ワイド',8.97],[2002,1,'3連複',3.23],[2004,0,'3連単',1.4]];
const D=[
// 万馬券の図鑑
async(t,A,i)=>{
 if(t<A(1)){space(t);const k=ez((t-1.4)/.9);coinG(480,430,190,'100円','#c9c3d9',1,IK);ot('→',960,490,190,'#fff',cl((t-1)*3));coinG(1430,430,170+120*k,'1万円〜','#f2c14e',cl((t-1.3)*3));kira(1430,430,t-1.8);ot('万馬券',960,170,150,'#ffe79a')}
 else if(t<A(2)){space(t);for(let j=0;j<8;j++){const q=ez((t-A(1)-.2-j*.1)/.5);await card(960-150+(j-3.5)*205*q,250+Math.abs(j-3.5)**2*9*q,300,j,{t,fl:0,rot:(j-3.5)*.07*q})}ot('8種類の 万馬券',960,170,120,'#fff',cl((t-A(1)-1.2)*3))}
 else if(t<A(3)){space(t,225);await card(190,80,480,0,{t,q:1,rot:-.04});ot('いちばん 出やすい',1300,280,110,'#fff');ot('4レースに 3回',1300,520,180,'#c3cad6',cl((t-A(2)-1.4)*3),DP,'center',1120)}
 else if(t<A(4)){space(t,(t*40)%360);await card(190,80,480,7,{t,q:1,rot:-.04,glow:.7});ot('いちばん 出にくい',1300,280,110,'#fff');ot('3年で 1回',1300,530,230,'#ffd1ec',cl((t-A(3)-1.6)*3),DP,'center',1120);kira(1300,460,t-A(3)-1.8)}
 else if(t<A(5)){await album(t,0);ot('万馬券 図鑑',960,470,200,'#ffe79a',cl((t-A(4)-1.2)*3),'#3b2468')}
 else if(t<A(6)){space(t);await card(150,110,440,6,{t,q:1,rot:-.03});ot('単勝の 万馬券は？',1250,190,110,'#ffe79a');[['1','12レースに 1回'],['2','120レースに 1回'],['3','1,200レースに 1回']].forEach(([n,s],j)=>{const a=cl((t-A(5)-1.4-j*.6)*3),y=290+j*170;box(700,y,1120,136,'rgba(255,255,255,.94)',a,20);coin(790,y+68,50,'',['#2a6fc9','#e0468d','#2f8a66'][j],a);tx(n,790,y+94,70,'#fff','center',a);tx(s,1300,y+98,86,IK,'center',a)})}
 else{space(t);await card(755,40,410,6,{t,fl:0,glow:.6});ot('答えは 7枚目で',960,770,130,'#ffe79a',1)}
},
// 3連単
async(t,A,i)=>{
 if(t<A(1))await show(t,0,0,[['3連単',210,'#fff',1,330],['1着 → 2着 → 3着',110,'#c3cad6',2.4,500],['順番どおりに 当てる',84,'#fff',3.6,640]],{h:225});
 else if(t<A(2)){space(t,225,0);ot('10,334レース',960,120,100,'#fff');const k=cl((t-A(1)-1.2)/2.6),N=400;gridR(160,170,40,N,j=>((j*37)%100)<71.2&&j/N<k,40,'#c3cad6');ot('万馬券 '+num(7362*k)+'レース',960,740,150,'#ffe79a',cl((t-A(1)-1.2)*3))}
 else if(t<A(3)){await show(t,0,A(2)-3,rate(0,A(2)+.4),{h:225})}
 else if(t<A(4)){space(t,225);[['手元の 3年分','71%',0],['JRA-VAN 2020年','77%',1.2]].forEach(([n,v,d],j)=>{const x=520+j*880,a=cl((t-A(3)-d)*3);box(x-380,130,760,520,'rgba(255,255,255,.95)',a,28);tx(n,x,240,68,'#6c6290','center',a);tx(v,x,500,260,IK,'center',a)});ot('やっぱり 4レースに 3回',960,780,110,'#ffe79a',cl((t-A(3)-4)*3))}
 else if(t<A(5)){space(t,225,0);ot('3連単の 配当の 真ん中',960,130,92,'#fff');const X=v=>200+1520*v/40000;line([[200,470],[1720,470]],'#fff',10);[0,10000,20000,30000,40000].forEach(v=>{line([[X(v),450],[X(v),490]],'#fff',6);tx(v?v/10000+'万円':'0円',X(v),550,48,'#d9cdee','center')});const k=ez((t-A(4)-1)/.8);coinG(X(10000),370,64,'1万円','#c9c3d9',1,IK);if(t>A(4)+1){const x=X(23920*k);c.fillStyle='#ffe79a';c.beginPath();c.moveTo(x,448);c.lineTo(x-34,386);c.lineTo(x+34,386);c.fill();ot('2万3,920円',x,340,120,'#ffe79a')}ot('1万円は、安いほう',960,730,140,'#fff',cl((t-A(4)-5)*3))}
 else{space(t,225);await card(190,70,500,0,{t,rot:-.03});ot('レア度',1300,260,110,'#fff');stars(1300,420,1,62,2.35,GD,cl((t-A(5)-3)*3)>0?9:0);ot('ふつうの カード',1300,650,130,'#c3cad6',cl((t-A(5)-3.4)*3))}
},
// 3連複・馬単
async(t,A,i)=>{
 if(t<A(1))await show(t,1,0,[['3連複',210,'#fff',1,330],['3着までの 3頭を',100,'#b7d3e2',2,500],['順番なしで 当てる',100,'#b7d3e2',3,640]],{h:205});
 else if(t<A(2))await show(t,1,A(1)-3,rate(1,A(1)+.4),{h:205});
 else if(t<A(3))await show(t,2,A(2),[['馬単',230,'#fff',A(2)+1,330],['1着 → 2着',130,'#9be0bd',A(2)+2,520],['順番どおりに 当てる',90,'#9be0bd',A(2)+3,660]],{h:165});
 else if(t<A(4))await show(t,2,A(3)-3,rate(2,A(3)+.4),{h:165});
 else{space(t,262);for(let j=0;j<3;j++)await card(150+j*330,150,290,j,{t,rot:(j-1)*.03,a:cl((t-A(4)-.1-j*.15)*4)});ot('1日に',1500,300,110,'#fff');ot('何本も 出る',1500,460,130,'#ffe79a',1,DP,'center',720);ot('まだ レアじゃない',1500,640,90,'#c3cad6',cl((t-A(4)-2)*3),DP,'center',720)}
},
// 馬連・ワイド
async(t,A,i)=>{
 if(t<A(1))await show(t,3,0,[['馬連',230,'#fff',1,330],['1着と 2着の',110,'#9cc8ff',2,510],['組み合わせ',110,'#9cc8ff',2.4,650]],{h:215});
 else if(t<A(2))await show(t,3,A(1)-3,rate(3,A(1)+.4),{h:215});
 else if(t<A(3)){space(t,215);[['手元の 3年分','11.1%',0],['SPAIA 2021年','12.6%',1]].forEach(([n,v,d],j)=>{const x=520+j*880,a=cl((t-A(2)-d)*3);box(x-400,150,800,500,'rgba(255,255,255,.95)',a,28);tx(n,x,262,70,'#6c6290','center',a);tx(v,x,510,230,'#2a6fc9','center',a)});ot('ほぼ 同じ',960,780,110,'#ffe79a',cl((t-A(2)-4)*3))}
 else if(t<A(4)){space(t,215);ot('1つの 競馬場の 1日（12レース）',960,170,84,'#fff');for(let j=0;j<12;j++){const on=j==4||j==9,k=cl((t-A(3)-.5-j*.1)*4);box(185+(j%6)*265,250+Math.floor(j/6)*210,220,170,on&&t>A(3)+2?'#f2c14e':'rgba(255,255,255,.2)',k,18);tx((j+1)+'R',295+(j%6)*265,360+Math.floor(j/6)*210,76,on&&t>A(3)+2?IK:'#fff','center',k)}ot('1本か、2本',960,790,130,'#ffe79a',cl((t-A(3)-2.4)*3))}
 else if(t<A(5))await show(t,4,A(4),[['ワイド',220,'#fff',A(4)+1,330],['3着までに 入る',100,'#d0aeff',A(4)+2,510],['2頭を 当てる',100,'#d0aeff',A(4)+2.6,650]],{h:275});
 else await show(t,4,A(5)-3,[['当たりは 3通り',92,'#d0aeff',A(5)+.4,200],['6%',280,'#ffe79a',A(5)+2.6,500],['16レースに 1回',120,'#fff',A(5)+3.8,680]],{h:275});
},
// 枠連
async(t,A,i)=>{const WC=['#fff','#222','#e23c34','#2468cf','#ffd23e','#26935a','#f08a24','#ff9ac4'];
 if(t<A(1))await show(t,5,0,[['枠連',230,'#fff',1,330],['1着と 2着の',110,'#ffc79a',2,510],['枠の 番号',110,'#ffc79a',2.5,650]],{h:20});
 else if(t<A(2)){space(t,20);ot('1枠〜8枠',960,150,100,'#fff');for(let j=0;j<16;j++){const w=Math.floor(j/2),x=170+w*205,y=230+(j%2)*190;box(x,y,175,160,WC[w],cl((t-A(1)-.2-w*.08)*4),18);tx(String(j+1),x+88,y+112,86,[0,4,7].includes(w)?IK:'#fff','center',cl((t-A(1)-.3-w*.08)*4))}const k=cl((t-A(1)-2)*3);if(k>0){c.strokeStyle=GD;c.lineWidth=12;c.globalAlpha=k;c.strokeRect(170+2*205-14,216,203,378);c.globalAlpha=1}ot('どちらでも 当たり',960,740,120,'#ffe79a',k)}
 else if(t<A(3))await show(t,5,A(2)-3,rate(5,A(2)+.4),{h:20});
 else{const g=c.createLinearGradient(0,0,0,850);g.addColorStop(0,'#5b4630');g.addColorStop(1,'#2e2216');c.fillStyle=g;c.fillRect(0,0,1920,850);await card(200,70,500,5,{t,rot:-.04});c.globalAlpha=.25;c.fillStyle='#a5814f';c.fillRect(0,0,1920,850);c.globalAlpha=1;ot('昔の 万馬券と いえば',1310,350,96,'#f3e2c0',1,'#2e2216');ot('枠連',1310,610,250,'#ffc79a',cl((t-A(3)-2.4)*3),'#2e2216')}
},
// 昔といま
async(t,A,i)=>{
 if(t<A(1)){const g=c.createLinearGradient(0,0,0,850);g.addColorStop(0,'#5b4630');g.addColorStop(1,'#2e2216');c.fillStyle=g;c.fillRect(0,0,1920,850);ot('〜 1991年',960,180,150,'#f3e2c0',1,'#2e2216');for(let j=0;j<3;j++){const k=[6,7,5][j];await card(420+j*380,250,330,k,{t,a:cl((t-.5-j*.4)*3)})}ot('3種類だけ',960,800,90,'#ffc79a',cl((t-2)*3),'#2e2216')}
 else if(t<A(2)){const g=c.createLinearGradient(0,0,0,850);g.addColorStop(0,'#5b4630');g.addColorStop(1,'#2e2216');c.fillStyle=g;c.fillRect(0,0,1920,850);gridR(330,110,7,35,j=>j==17&&t>A(1)+1.6,92,'#f2c14e');ot('35レースに',1400,260,120,'#f3e2c0',1,'#2e2216','center',860);ot('1回',1400,470,210,'#ffe79a',cl((t-A(1)-1.6)*3),'#2e2216');box(1080,560,640,170,'#fdf6e3',cl((t-A(1)-4)*3),6);tx('事件',1400,690,150,'#8a1f1a','center',cl((t-A(1)-4)*3))}
 else if(t<A(4)){space(t,262,0);ot('新しい 馬券が 出るたびに',960,110,84,'#fff');line([[170,640],[1750,640]],'#d9cdee',10);const T0=[A(2)-9,A(2)+.3,A(2)+2.6,A(3)+.3,A(3)+3.2];for(let j=0;j<5;j++){const[y,k,n]=ERA[j],x=270+j*345,a=cl((t-T0[j])*3);if(a<=0)continue;c.fillStyle=GD;c.beginPath();c.arc(x,640,20,0,7);c.fill();await card(x-120,190+(1-ez(a))*-60,240,k,{t,a});tx(j?y+'年':'〜1991年',x,720,60,'#ffe79a','center',a);if(j==3)tx('馬単も',x,552,40,'#9be0bd','center',a)}const jn=T0.filter(q=>t>q).length-1,nm=['35レースに 1回','9レースに 1回','9レースに 1回','3レースに 1回','4レースに 3回'][jn];ot('万馬券は '+nm,960,820,84,'#fff',1,'#3b2468')}
 else if(t<A(5)){space(t,262,0);[['枠連だけの ころ',B[5].c[0],2.82,'2.8%'],['いまの 3連単',GD,71.2,'71%']].forEach(([n,col,v,l],j)=>{const k=ez((t-A(4)-.4-j*2)/1);tx(n,170,230+j*260,70,'#fff','left',cl((t-A(4)-j*2)*3));box(170,260+j*260,1400*k*v/71.2,120,col,1,10);tx(l,190+1400*v/71.2,360+j*260,100,'#fff','left',cl(k*3-1.5))});ot('25倍',960,806,170,'#ffe79a',cl((t-A(4)-4.6)*3));}
 else{space(t,262);await card(90,150,380,5,{t,rot:-.05});await card(1450,150,380,0,{t,rot:.05});ot('同じ 1万円',960,360,110,'#fff');ot('重みが ちがう',960,560,110,'#ffe79a',cl((t-A(5)-2)*3));tx('昔',280,800,90,'#ffc79a','center');tx('いま',1640,800,90,'#c3cad6','center')}
},
// 単勝
async(t,A,i)=>{
 if(t<A(1))await show(t,6,0,[['単勝',230,'#fff',1,330],['1着を 当てる',130,'#ffe79a',2,540]],{h:42});
 else if(t<A(2)){space(t,42);ot('100倍以上の 馬が',960,260,140,'#fff');ot('勝つ',960,520,260,'#ffe79a',cl((t-A(1)-2.2)*3));for(let j=0;j<5;j++)await horse(j%3,120+j*360+(j==4?40:0),640,170,t+j*.2,cl((t-A(1)-.2-j*.1)*4))}
 else if(t<A(3)){space(t,42);ot('クイズの 答え',960,200,130,'#ffe79a');for(let j=0;j<3;j++){const on=Math.floor(t*5)%3==j;box(260+j*490,330,420,330,on?'#f2c14e':'rgba(255,255,255,.9)',1,30);tx(String(j+1),470+j*490,580,240,on?'#fff':IK,'center')}}
 else if(t<A(4)){await show(t,6,A(3)-3,[['0.84%',240,'#ffe79a',A(3)+.4,330],['119レースに 1回',118,'#fff',A(3)+2.2,500]],{h:42});const a=cl((t-A(3)-4.2)*3);box(900,570,820,170,'#e0468d',a,30);tx('正解は 2番',1310,696,120,'#fff','center',a)}
 else if(t<A(5)){space(t,42,0);ot('3つの データで 確かめる',960,120,84,'#fff');[['手元 2023〜26年','0.84%','87回'],['JRA-VAN 2020年','1.0%','35回'],['うまめし 2021年','0.7%','23回']].forEach(([n,v,m],j)=>{const x=370+j*590,a=cl((t-A(4)-[0,.3,3][j])*3);box(x-270,190,540,540,'rgba(255,255,255,.95)',a,28);tx(n,x,290,56,'#6c6290','center',a,500);tx(v,x,500,170,'#c08a17','center',a,500);tx(m,x,650,90,IK,'center',a)})}
 else if(t<A(6)){space(t,42);ot('1年で 30回ほど',960,190,130,'#fff');for(let j=0;j<4;j++){const on=j==2,a=cl((t-A(5)-1.8-j*.25)*4);box(230+j*385,300,330,330,on?'#f2c14e':'rgba(255,255,255,.92)',a,26);bar(230+j*385,300,330,70,on?'#c08a17':'#8a7fb0',a);tx((j+1)+'日目',395+j*385,354,50,'#fff','center',a);tx(on?'出た':'—',395+j*385,540,on?110:90,IK,'center',a)}ot('4日に 1日',960,790,130,'#ffe79a',cl((t-A(5)-3.4)*3))}
 else{space(t,42);await card(170,70,500,6,{t,rot:-.03,glow:.5});ot('いちばん 多いのは',1310,240,96,'#fff');ot('14番人気',1310,440,200,'#ffe79a',cl((t-A(6)-1.8)*3));stars(1310,620,7,58,2.35,GD,(t-A(6)-3.4)*9)}
},
// 複勝
async(t,A,i)=>{const H=(t*30)%360;
 if(t<A(1))await show(t,7,0,[['複勝',230,'#fff',1,330],['3着までに 入る',100,'#ffd1ec',2,510],['1頭を 当てる',100,'#ffd1ec',2.6,650]],{h:320});
 else if(t<A(2)){space(t,300,0);ot('10,334レース',960,110,90,'#fff');const T1=A(1)+(A(2)-A(1))*.7,on=t>T1;for(let j=0;j<1000;j++){const q=j==613&&on;c.fillStyle=q?'#ffe79a':'rgba(255,255,255,.17)';c.fillRect(160+(j%50)*32,150+Math.floor(j/50)*23,27,18)}if(on){const x=160+13*32+13,y=150+12*23+9;star(x,y,40+8*Math.sin(t*7),'#ffe79a');kira(x,y,t-T1,20,300)}ot('たった 1回',960,790,180,'#ffd1ec',cl((t-T1-.3)*3));}
 else if(t<A(3)){space(t,300,0);ot('2026年5月24日　東京 3R',960,120,92,'#fff');for(let j=0;j<3;j++)await horse(j,1180-j*420,300,330,t+j*.2,cl((t-A(2)-.5-j*.3)*3));['1着','2着','3着'].forEach((s,j)=>tx(s,1180-j*420+230,300,56,j==2?'#ffe79a':'#d9cdee','center',cl((t-A(2)-.5-j*.3)*3)));ot('16番人気',560,770,150,'#ffe79a',cl((t-A(2)-5)*3))}
 else if(t<A(4)){space(t,H);await card(190,70,500,7,{t,rot:-.03,glow:.8});ot('複勝 100円が',1310,240,100,'#fff');ot('11,690円',1310,460,230,'#ffe79a',cl((t-A(3)-.6)*3),DP,'center',1120);ot('東京競馬の 史上最高',1310,660,96,'#ffd1ec',cl((t-A(3)-2.6)*3));kira(1310,420,t-A(3)-.8)}
 else if(t<A(5)){space(t,300,0);ot('売れた 票',560,160,90,'#d9cdee');ot('69万',560,450,250,'#fff');ot('当たった 票',1400,160,90,'#d9cdee',cl((t-A(4)-2.6)*3));ot('842',1400,460,290,'#ffe79a',cl((t-A(4)-3)*3));tx('およそ 800票に 1票',960,690,110,'#ffd1ec','center',cl((t-A(4)-4)*3))}
 else if(t<A(6)){space(t,300);ot('複勝の 歴代 1位',960,200,120,'#fff');ot('18,020円',960,500,300,'#ffe79a',cl((t-A(5)-2.6)*3));tx('2023年5月13日　京都 5R',960,690,76,'#ffd1ec','center',cl((t-A(5)-1)*3))}
 else{space(t,H);await card(170,70,500,7,{t,rot:-.03,glow:.9});ot('レア度',1310,270,120,'#fff');stars(1310,450,8,62,2.35,GD,(t-A(6)-1.2)*8);ot('最高ランク',1310,680,140,'#ffd1ec',cl((t-A(6)-2.4)*3));kira(1310,450,t-A(6)-2.4)}
},
// 図鑑、完成
async(t,A,i)=>{const F=[['26本','1日に'],['11本','1日に'],['8本','1日に'],['4本','1日に'],['2本','1日に'],['1本','1日に'],['1本','3日に'],['1本','3年に']];
 if(t<A(1)){await album(t,8);kira(960,430,t-.5,40,900);ot('図鑑 完成！',960,480,230,'#ffe79a',cl((t-.5)*3),'#3b2468')}
 else if(t<A(5)){const S=j=>j<4?A(2)+[0,1.9,3.6,5][j]:j<7?A(3)+[0,1.5,3][j-4]:A(4)+1;await album(t,8,{f:j=>[F[j][0],F[j][1],j==7?100:100],fa:j=>cl((t-S(j))*3)});if(t<A(2))ot('1日 36レース だったら',960,470,140,'#ffe79a',1,'#3b2468')}
 else{space(t,262);await card(80,110,430,0,{t,rot:-.04});await card(1410,110,430,7,{t,rot:.04,glow:.7});ot('同じ 1万円',960,290,100,'#fff');ot('7,000倍',960,500,190,'#ffe79a',cl((t-A(5)-2)*3),DP,'center',720);ot('ちがう',960,680,110,'#fff',cl((t-A(5)-3)*3))}
},
// 伝説のカード
async(t,A,i)=>{const H=(t*50)%360;
 if(t<A(1)){space(t,45);await card(755,36,410,7,{t,fl:0,glow:.9});ot('伝説の カード',960,780,140,'#ffe79a')}
 else if(t<A(3)){space(t,262,0);ot(t<A(2)?'同時に 何種類？':'7種類 同時',960,120,110,'#ffe79a');for(let j=0;j<8;j++){const on=t>A(1)+1+j*.35,z=j==7;await card(120+(j%8)*213,200+(z?30:0),196,j,{t,a:on?(z&&t>A(2)?.25:1):.12})}ot('3年で 22レース',960,640,120,'#fff',cl((t-A(2)-2)*3));ot('470レースに 1回',960,800,110,'#ffd1ec',cl((t-A(2)-5)*3))}
 else if(t<A(4)){space(t,45);ot('2026年 1月31日',960,290,130,'#fff');ot('小倉 第6レース',960,540,210,'#ffe79a',cl((t-A(3)-4.6)*3))}
 else if(t<A(5)){space(t,45,0);[['1着','18番人気',0],['2着','17番人気',1.9],['3着','10番人気',3.8]].forEach(([r,p,d],j)=>{const a=cl((t-A(4)-d)*3),y=70+j*256;box(200,y,1520,220,'rgba(255,255,255,.95)',a,26);tx(r,420,y+152,120,['#c08a17','#6f7a8a','#a5622f'][j],'center',a);tx(p,1120,y+162,150,j<2?'#e0468d':IK,'center',a)})}
 else if(t<A(6)){space(t,H);ot('3連単　100円が',960,170,110,'#fff');const k=ez((t-A(5)-.5)/2);ot(num(58367060*k)+'円',960,480,250,'#ffe79a',1,DP,'center',1800);kira(960,420,t-A(5)-2.2,40,900);ot('JRA 歴代最高',960,730,140,'#ffd1ec',cl((t-A(5)-5)*3))}
 else{space(t,262,0);for(let j=0;j<8;j++)await card(120+j*213,150,196,j,{t,a:j==7?.3:1});ot('万馬券',790,540,90,'#fff');ot('8,370円',1660,540,80,'#ffd1ec',cl((t-A(6)-1)*3),DP,'center',330);ot('8種類 ぜんぶは、3年で 0回',960,740,130,'#ffe79a',cl((t-A(6)-3.4)*3))}
},
// よく出る場所
async(t,A,i)=>{const L=[['新潟 芝1200m',50.3],['新潟 芝1000m',49.6],['中京 芝1200m',47.3],['京都 芝1200m',46.9],['小倉 芝1200m',45.7]];const g=c.createLinearGradient(0,0,0,850);g.addColorStop(0,'#8fd3f0');g.addColorStop(.42,'#dff3e4');g.addColorStop(.43,'#7dbb63');g.addColorStop(1,'#4d8f46');c.fillStyle=g;c.fillRect(0,0,1920,850);c.strokeStyle='rgba(255,255,255,.9)';c.lineWidth=9;line([[0,392],[1920,392]],'#fff',9);for(let x=(-t*160)%160;x<1920;x+=160)line([[x,392],[x,440]],'#fff',8);
 if(t<A(1)){for(let j=0;j<4;j++)await horse(j%3,1500-j*420-(t*30)%40,430,330,t+j*.2);ot('どこで よく 出る？',960,250,170,'#fff',1,'#2f6b34')}
 else{box(70,30,1780,790,'rgba(255,255,255,.95)',1,26);tx('3連複の 万馬券が 出る 割合',960,112,64,IK,'center');const T0=[A(2)+.3,A(3)+.3,A(4)+.2,A(4)+1.6,A(4)+3];if(t<A(2)){tx('10年分',960,400,200,'#2f8a66','center',i(1));tx('ぜんたいでは 3レースに 1回ほど（手元の 3年分 31%）',960,600,56,'#6c6290','center',cl((t-A(1)-2.4)*3))}else L.forEach(([n,v],j)=>{const k=ez((t-T0[j])/.8),y=150+j*130;tx((j+1)+'位',120,y+88,60,'#c08a17','left',cl(k*3));tx(n,270,y+88,66,IK,'left',cl(k*3));box(760,y+22,800*k*v/55,90,j<2?'#e0468d':'#2f8a66',1,8);tx(v+'%',790+800*v/55,y+92,70,j<2?'#e0468d':IK,'left',cl(k*3-1.5))});if(t>A(5)){dark(.5*i(5));ot('短い 距離は',960,370,130,'#fff',i(5),'#2f6b34');ot('少しの差で 入れかわる',960,580,150,'#ffe79a',cl((t-A(5)-1.5)*3),'#2f6b34')}}
},
// わな
async(t,A,i)=>{space(t,350,0);
 if(t<A(1)){await card(160,90,480,6,{t,rot:-.04});ot('レアなら',1300,330,150,'#fff');ot('もうかる？',1300,580,200,'#ffe79a',cl((t-1.6)*3))}
 else if(t<A(3)){ot('単勝 30倍以上を ぜんぶ 買う',960,170,96,'#fff');tx('2016〜2025年・213,239頭',960,260,54,'#d9cdee','center');coinG(520,520,190,'100円');ot('→',960,580,170,'#fff',i(2));coin(1400,520,210,'62.5円',RD,i(2),'#fff')}
 else if(t<A(4)){ot('100倍以上だけに しぼる',960,170,104,'#fff');tx('2002〜2004年・29,163頭',960,260,54,'#d9cdee','center');coinG(520,520,190,'100円');ot('→',960,580,170,'#fff',cl((t-A(3)-2)*3));coin(1400,520,170,'44円',RD,cl((t-A(3)-3)*3),'#fff')}
 else if(t<A(5)){for(let j=0;j<3;j++){const x=430+j*530,h=200+j*130,col=['#7d8698','#c08a17','#e0468d'][j],a=cl((t-A(4)-.2-j*.5)*3);c.globalAlpha=a;c.fillStyle=col;c.fillRect(x-170,690-h,340,h);c.fillStyle='rgba(255,255,255,.25)';c.fillRect(x-170,690-h,340,44);c.globalAlpha=1;stars(x,690-h/2+10,[1,5,8][j],17,2.2,'#fff',99,[1,5,8][j]);tx(['安い','','高い'][j],x,780,76,'#fff','center',a)}ot('レアなほど 箱が 高い',960,150,130,'#ffe79a',cl((t-A(4)-1.4)*3))}
 else{await zk('think',250,230,400);ot('ねらう もの',1250,260,120,'#c3cad6');if(t>A(5)+1.6)line([[880,216],[880+740*ez((t-A(5)-1.6)/.5),216]],RD,20);ot('たまに 出会う もの',1250,540,140,'#ffe79a',cl((t-A(5)-4)*3),DP,'center',1100)}
},
// あなたの1枚
async(t,A,i,E)=>{if(t>E-9.6){c.fillStyle=BG;c.fillRect(0,0,1920,850);return endcard(t,E)}
 if(t<A(2)){space(t,262);c.fillStyle=PL;c.beginPath();c.roundRect(200,70,500,700,34);c.fill();c.strokeStyle=GD;c.lineWidth=16;c.stroke();tx('あなたの 1枚',450,190,64,IK,'center');tx('？',450,520,300,'#cdbfe6','center');stars(450,690,0,20,2.25);ot('当てた ことの ある',1310,250,100,'#fff');ot('万馬券は？',1310,430,190,'#ffe79a');const a=i(1);box(900,560,820,170,'#e0468d',a,30);tx('券種 ＋ 配当を コメントで',1310,672,70,'#fff','center',a,780)}
 else if(t<A(3)){await art('col-kitaichi-kai.jpg',(t-A(2))/7,.5,1,.06);dark(.4);ot('全レースの 予想と 結果',960,370,140,'#fff',1,BG);ot('外れも、そのまま',960,590,170,'#ffe14d',cl((t-A(2)-3)*3),BG)}
 else if(t<A(4)){space(t,262);await zk('fire',210,210,420);ot('目標',1200,250,110,'#fff');ot('1円でも 増やす',1200,450,160,'#ffe79a',1,DP,'center',1150);tx('いまは まだ マイナス。毎週 直しています',1200,640,54,'#d9cdee','center',cl((t-A(3)-2.6)*3),1150)}
 else{space(t,262);await zk('bow',740,150,440);tx('馬券は 20歳に なってから',960,760,74,'#fff','center')}
}];

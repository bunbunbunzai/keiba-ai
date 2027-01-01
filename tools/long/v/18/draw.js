// 18本目：G1の大番狂わせベスト10。見せ方は「映画館の10本立て」（カウントダウン・フィルム・半券・たて書きの題名）
const INK='#1c1310',CR='#f3e6c8',GD='#f0c04a',RD='#d8342b',BD='#5a0f14',FL='#0c0a0c';
const ot=(s,x,y,z,col='#fff',a=1,st=INK,al='center',mw)=>{if(a<=0)return;c.globalAlpha=a;c.font=z+'px N';c.textAlign=al;c.lineJoin='round';c.lineWidth=z*.2;c.strokeStyle=st;c.strokeText(s,x,y,mw);c.fillStyle=col;c.fillText(s,x,y,mw);c.globalAlpha=1};
const lg=(y0,y1,...S)=>{const g=c.createLinearGradient(0,y0,0,y1);S.forEach((q,j)=>g.addColorStop(j/(S.length-1),q));return g};
// たて書き（ー は回す）
function tate(s,x,y,z,col='#fff',a=1,st=INK,g=1.08){if(a<=0)return;[...s].forEach((h,j)=>{c.save();c.globalAlpha=a;c.translate(x,y+j*z*g);if('ー〜'.includes(h))c.rotate(Math.PI/2);c.font=z+'px N';c.textAlign='center';c.textBaseline='middle';c.lineJoin='round';const dx='、。'.includes(h)?z*.55:0,dy='、。'.includes(h)?-z*.55:0;if(st){c.strokeStyle=st;c.lineWidth=z*.2;c.strokeText(h,dx,dy)}c.fillStyle=col;c.fillText(h,dx,dy);c.restore()})}
// フィルムの傷・ざらつき
function noise(t,k=1){const q=Math.floor(t*12);for(let j=0;j<3*k;j++){const x=((q*71+j*613)%1920);c.globalAlpha=.10;c.fillStyle='#fff';c.fillRect(x,56,2,738)}for(let j=0;j<16*k;j++){const x=(q*131+j*397)%1920,y=60+(q*57+j*211)%730;c.globalAlpha=.16;c.fillStyle=j%2?'#fff':'#000';c.fillRect(x,y,3+j%3*2,3)}c.globalAlpha=1}
// 上下のフィルムの穴
function holes(t){c.fillStyle=FL;c.fillRect(0,0,1920,54);c.fillRect(0,796,1920,54);c.fillStyle='#e9dcc0';for(let x=(-t*60)%80-80;x<1920;x+=80){c.beginPath();c.roundRect(x+18,13,40,28,7);c.fill();c.beginPath();c.roundRect(x+18,809,40,28,7);c.fill()}}
// カウントダウン（古い映画のはじまり）
function leader(n,q,t){const g=c.createRadialGradient(960,425,80,960,425,1100);g.addColorStop(0,'#d9cdb2');g.addColorStop(1,'#8f8266');c.fillStyle=g;c.fillRect(0,0,1920,850);c.save();c.beginPath();c.rect(0,54,1920,742);c.clip();c.globalAlpha=.34;c.fillStyle='#4a3f2c';c.beginPath();c.moveTo(960,425);c.arc(960,425,1200,-Math.PI/2,-Math.PI/2+Math.PI*2*cl(q));c.fill();c.restore();c.globalAlpha=1;line([[960,54],[960,796]],'#3a3022',5);line([[0,425],[1920,425]],'#3a3022',5);c.strokeStyle='#f7f0dd';c.lineWidth=14;for(const r of[300,345]){c.beginPath();c.arc(960,425,r,0,7);c.stroke()}tx(String(n),960,425+158,440,INK,'center');noise(t,2);holes(t)}
// 半券
function kippu(x,y,w,od,sub,a=1,rot=-.05){if(a<=0)return;const h=w*.5;c.save();c.globalAlpha=a;c.translate(x,y);c.rotate(rot);c.shadowColor='rgba(0,0,0,.45)';c.shadowBlur=26;c.shadowOffsetY=10;c.fillStyle='#fdf3d9';c.beginPath();c.moveTo(-w/2,-h/2);c.lineTo(w/2,-h/2);for(let j=0;j<7;j++){const yy=-h/2+(j+.5)*h/7;c.arc(w/2,yy,h/22,-Math.PI/2,Math.PI/2,true)}c.lineTo(w/2,h/2);c.lineTo(-w/2,h/2);for(let j=6;j>=0;j--){const yy=-h/2+(j+.5)*h/7;c.arc(-w/2,yy,h/22,Math.PI/2,-Math.PI/2,true)}c.fill();c.shadowBlur=0;c.shadowOffsetY=0;c.strokeStyle=RD;c.lineWidth=w*.008;c.strokeRect(-w*.45,-h*.42,w*.9,h*.84);c.restore();c.save();c.translate(x,y);c.rotate(rot);tx('単勝',-w*.41,-h*.17,w*.085,RD,'left',a);tx(sub,w*.41,-h*.18,w*.068,'#6b5a44','right',a,w*.56);tx(od+'倍',0,h*.27,w*.245,INK,'center',a,w*.84);c.restore()}
const mix=(a,b,k)=>a+(b-a)*k;
// 題名カード。q=その作品が始まってからの秒、n=順位
const P=[null,['最低人気の名馬','2014年 フェブラリーS','コパノリッキー','272.1','16番人気／16頭','#7a2415','#e59a3c'],['たった一票','2024年 ヴィクトリアマイル','テンハッピーローズ','208.6','14番人気／15頭','#6d1f45','#ea8fb0'],['三冠馬の誤算','2012年 天皇賞（春）','ビートブラック','159.6','14番人気／18頭','#14284b','#6f93c9'],['最後のダービー','2019年 日本ダービー','ロジャーバローズ','93.1','12番人気／18頭','#123f2b','#7fbf7a'],['数センチの奇跡','2022年 ホープフルS','ドゥラエレーデ','90.6','14番人気／18頭','#2a2c52','#b7b9e6'],['逃げる二頭','2009年 エリザベス女王杯','クィーンスプマンテ','77.1','11番人気／18頭','#5a2b12','#f0a24e'],['雨の973万円','2007年 NHKマイルC','ピンクカメオ','76.0','17番人気／18頭','#22323c','#87a3b0'],['砂の女王','2015年 チャンピオンズC','サンビスタ','66.4','12番人気／16頭','#5b4222','#d9b06a'],['赤い糸','2021年 エリザベス女王杯','アカイイト','64.9','10番人気／17頭','#5d1016','#e98a7c'],['恋の歌','2007年 ヴィクトリアマイル','コイウタ','60.3','12番人気／18頭','#4b1f5a','#d8a3e4']];
function card(n,q,t,tk=0){const[ti,ra,na,od,su,c1,c2]=P[n];if(q<1.05)return leader(n,q/1.05,t);c.fillStyle=lg(0,850,c1,c2);c.fillRect(0,0,1920,850);for(let j=0;j<9;j++){c.save();c.translate(420,900);c.rotate(-1.25+j*.3);c.globalAlpha=.10;c.fillStyle='#fff';c.fillRect(-50,-1700,100,1700);c.restore()}c.globalAlpha=1;noise(t);holes(t);const a=cl((q-1.05)*4);tate(ti,1690,150,ti.length>6?88:104,CR,a,c1);ot(n+'位',190,236,180,n==1?'#ffe14d':GD,a,INK,'left');tx(ra,200,326,64,'#fff','left',a,1150);ot(na,200,486,na.length>8?124:146,'#fff',cl((q-1.4)*4),INK,'left',1300);if(tk>0)kippu(1130,658,540,od,su,ez(tk),-.04+.12*(1-ez(tk)));else tx('単勝 ？倍',200,660,70,'rgba(255,255,255,.6)','left',cl((q-1.8)*4))}
// 走る場面。H=[[馬の絵,横の位置,高さ,名札,色]]
async function race(t,{s1='#8fc4e8',s2='#e9f3f4',g1='#7dbb63',g2='#4d8f46',H=[],rain=0,dirt=0,v=1}){c.fillStyle=lg(54,430,s1,s2);c.fillRect(0,54,1920,380);c.fillStyle='rgba(40,70,50,.35)';for(let j=0;j<14;j++){const x=((j*190-t*40*v)%2660+2660)%2660-300;c.beginPath();c.ellipse(x,430,170,70+j%4*22,0,Math.PI,0);c.fill()}c.fillStyle=lg(430,796,dirt?'#b78d58':g1,dirt?'#8d6637':g2);c.fillRect(0,430,1920,366);c.fillStyle='rgba(255,255,255,.09)';for(let j=0;j<8;j++){const x=((j*300-t*620*v)%2400+2400)%2400-250;c.beginPath();c.moveTo(x+70,430);c.lineTo(x+170,430);c.lineTo(x+90,796);c.lineTo(x-60,796);c.fill()}line([[0,420],[1920,420]],'#fff',9);for(let x=(-t*420*v)%150;x<1920;x+=150)line([[x,420],[x,470]],'#fff',7);
 for(const[k,x,h,s,col,y=650]of H){c.globalAlpha=.25;c.fillStyle='#000';c.beginPath();c.ellipse(x+h*.72,y+4,h*.62,h*.06,0,0,7);c.fill();c.globalAlpha=1;await horse(k,x,y-h,h,t+k*.17);if(s){c.font='46px N';const w=c.measureText(s).width+44;box(x+h*.72-w/2,y-h-76,w,66,col||INK,1,12);tx(s,x+h*.72,y-h-28,46,'#fff','center')}}
 if(rain){c.strokeStyle='rgba(225,238,250,.5)';c.lineWidth=3;for(let j=0;j<110;j++){const x=(j*83+t*260)%2000-20,y=54+(j*137+t*1500)%742;c.beginPath();c.moveTo(x,y);c.lineTo(x-14,y+46);c.stroke()}}noise(t);holes(t);tx('絵はイメージです',1890,786,28,'rgba(255,255,255,.85)','right')}
// 客席のある映画館
function hall(t,k=1,f){c.fillStyle='#120609';c.fillRect(0,0,1920,850);const sx=160,sw=1600,sy=60,sh=600;c.fillStyle=lg(sy,sy+sh,'#fbf4e2','#e7dabd');c.fillRect(sx,sy,sw,sh);if(f){c.save();c.beginPath();c.rect(sx,sy,sw,sh);c.clip();f();c.restore()}c.save();c.globalCompositeOperation='lighter';c.globalAlpha=.05+.02*Math.sin(t*9);c.fillStyle='#fff';c.beginPath();c.moveTo(960,850);c.lineTo(sx,sy);c.lineTo(sx+sw,sy);c.fill();c.restore();
 const cw=(s,w)=>{for(let j=0;j<Math.ceil(w/46);j++){const x=s<0?j*46:1920-(j+1)*46;c.fillStyle=j%2?'#8d141b':'#6d0d13';c.fillRect(x,0,47,720)}};const w=mix(960,168,ez(k));cw(-1,w);cw(1,w);c.fillStyle='#7c1118';for(let j=0;j<12;j++){c.beginPath();c.arc(80+j*160,30,86,0,Math.PI);c.fill()}c.fillStyle=GD;c.fillRect(0,0,1920,18);
 for(let r=0;r<2;r++)for(let j=0;j<13;j++){const x=j*160-20+r*80,y=730+r*62+Math.sin(t*1.3+j*2+r)*3;c.fillStyle=r?'#0a0406':'#1b0a0e';c.beginPath();c.arc(x,y,40,0,7);c.fill();c.beginPath();c.roundRect(x-66,y+30,132,130,26);c.fill();if((j+r)%4==1){for(const s of[-1,1]){c.beginPath();c.ellipse(x+s*22,y-40,10,24,s*.25,0,7);c.fill()}}}}
function kira(x,y,q,n=24,r=480){if(q<0||q>1.3)return;for(let j=0;j<n;j++){const an=j*2.4,d=r*(1-(1-cl(q/1.1))**3)*(.5+(j%5)/8),R=10+(j%4)*6,X=x+Math.cos(an)*d,Y0=y+Math.sin(an)*d*.8;c.globalAlpha=cl(1.3-q);c.fillStyle=['#ffe79a','#fff','#ff9c94','#9cc8ff'][j%4];c.beginPath();for(let m=0;m<10;m++){const b=-Math.PI/2+m*Math.PI/5,s=m%2?R*.45:R;c.lineTo(X+Math.cos(b)*s,Y0+Math.sin(b)*s)}c.fill()}c.globalAlpha=1}
// 3着までの人気と3連単
function tri(t,t0,L,pay,bg){c.fillStyle=lg(0,850,bg,'#1a1014');c.fillRect(0,0,1920,850);noise(t);holes(t);L.forEach((p,j)=>{const a=cl((t-t0-.1-j*1.1)*3),x=400+j*560;box(x-240,130,480,300,'rgba(255,255,255,.94)',a,24);tx((j+1)+'着',x,215,64,['#b98a12','#6f7a8a','#a5622f'][j],'center',a);tx(p+'番人気',x,366,110,p>=10?RD:INK,'center',a,440)});ot('3連単 100円が',960,540,76,'#fff',cl((t-t0-3.6)*3));ot(pay,960,735,180,'#ffe14d',cl((t-t0-4)*3))}
const plate=(s,x,y,z,col='#fff',bg='rgba(12,10,12,.72)',a=1)=>{if(a<=0)return;c.font=z+'px N';const w=c.measureText(s).width+z*.9;box(x-w/2,y-z*1.02,w,z*1.46,bg,a,z*.2);tx(s,x,y+z*.06,z,col,'center',a)};
const D=[
// 開演
async(t,A,i)=>{
 if(t<A(1)){hall(t,cl((t-.2)/1.2));ot('単勝',960,290,120,'#fff',cl((t-1)*3));ot('272倍',960,560,290,'#ffe14d',cl((t-1.2)*3),RD)}
 else if(t<A(2)){hall(t,1);for(let j=0;j<16;j++){const on=j==15&&t>A(1)+2.2,x=262+(j%8)*199,y=282+Math.floor(j/8)*160;c.fillStyle=on?RD:'#c9bb98';c.beginPath();c.arc(x,y,66,0,7);c.fill();tx(String(j+1),x,y+26,72,on?'#fff':'#5b4a33','center')}tx('人気の順番',960,186,50,'#5b4a33','center');if(t>A(1)+3)ot('16番人気が 勝った',960,630,120,'#ffe14d',cl((t-A(1)-3)*3),RD)}
 else if(t<A(3)){hall(t,1,()=>{c.fillStyle=lg(60,660,BD,'#2a0709');c.fillRect(160,60,1600,600)});ot('G1 大番狂わせ 映画祭',960,290,138,'#ffe14d',cl((t-A(2)-.4)*3));ot('ベスト10 一挙上映',960,500,124,'#fff',cl((t-A(2)-1.6)*3))}
 else if(t<A(4)){hall(t,1);tx('2007年 → 2026年',960,220,104,INK,'center',i(3));tx('G1 460レース',960,400,150,RD,'center',cl((t-A(3)-1.8)*3));tx('単勝の 高い順',960,580,104,INK,'center',cl((t-A(3)-4)*3))}
 else{hall(t,1);tx('10番人気以下の 勝利は？',960,208,88,RD,'center');[['1','2回'],['2','22回'],['3','72回']].forEach(([n,s],j)=>{const a=cl((t-A(4)-1.6-j*.4)*3),x=440+j*520;box(x-225,246,450,290,'#fffaf0',a,24);c.strokeStyle='#5b4a33';c.lineWidth=6;c.globalAlpha=a;c.strokeRect(x-225,246,450,290);c.globalAlpha=1;coin(x-130,312,46,'',['#2f6fb0','#c48f10','#2f8a5b'][j],a);tx(n,x-130,335,62,'#fff','center',a);tx(s,x,484,130,INK,'center',a,420)});if(t>A(5))ot('答えは 上映の あとで',960,625,84,'#ffe14d',i(5),RD)}
},
// 10位・9位
async(t,A,i)=>{
 if(t<A(2))card(10,t,t,cl((t-A(1)-.3)*2));
 else if(t<A(3)){await race(t,{s1:'#e7a8d0',s2:'#fbe6ef',H:[[0,760,330,'コイウタ','#8a3a9a']]});for(let j=0;j<9;j++){const q=(t*.5+j*.31)%1;c.globalAlpha=1-q;tx(j%2?'♪':'♫',300+j*170,420-q*330,90,'#8a3a9a','center',1-q)}c.globalAlpha=1;plate('歌手・前川清さんの 馬',960,780,76,'#ffe14d')}
 else if(t<A(4))tri(t,A(3),[12,9,8],'228万3,960円','#4b1f5a');
 else if(t<A(6))card(9,t-A(4)+.5,t,cl((t-A(5)-.3)*2));
 else{c.fillStyle=lg(0,850,'#5d1016','#2a0709');c.fillRect(0,0,1920,850);noise(t);holes(t);const k=ez((t-A(6)-.8)/2.2);c.strokeStyle='#ff4a3d';c.lineWidth=12;c.lineCap='round';c.beginPath();const P0=[];for(let j=0;j<=60*k;j++){const u=j/60,x=560+u*800,y=420+Math.sin(u*Math.PI*3)*110*(1-u*.2);P0.push([x,y])}P0.forEach((p,j)=>j?c.lineTo(...p):c.moveTo(...p));c.stroke();await horse(1,150,230,330,t);tx('アカイイト',370,660,74,'#fff','center');await zk('joy',1400,250,300);tx('幸英明騎手',1540,660,74,'#fff','center');if(t<A(7)){ot('20戦目の はじめまして',960,180,104,'#ffe14d',cl((t-A(6)-1.6)*3))}else ot('赤い糸の 出会い',960,190,140,'#ffe14d',i(7))}
},
// 8位・7位
async(t,A,i)=>{
 if(t<A(2))card(8,t,t,cl((t-A(1)-.3)*2));
 else if(t<A(3)){await race(t,{dirt:1,s1:'#c9b28a',s2:'#f1e4c6',H:[[0,980,350,'サンビスタ（牝6）','#c2447a',700],[1,420,300,'牡馬たち','#5b4a33',640],[2,120,280,'',0,690]]});plate('牝馬の 優勝は はじめて',960,190,96,'#ffe14d')}
 else if(t<A(5))card(7,t-A(3)+.5,t,cl((t-A(4)-.3)*2));
 else if(t<A(6))tri(t,A(5)-.6,[17,1,18],'973万9,870円','#22323c');
 else{c.fillStyle=lg(0,850,'#22323c','#0f1519');c.fillRect(0,0,1920,850);noise(t);holes(t);[['5月6日','7位','ピンクカメオ','76.0倍',0],['5月13日','10位','コイウタ','60.3倍',1.4]].forEach(([d,n,h,o,s],j)=>{const x=510+j*900,a=cl((t-A(6)-s)*3);box(x-360,170,720,470,'#fffaf0',a,20);bar(x-360,170,720,96,RD,a);tx('2007年 '+d,x,238,60,'#fff','center',a);tx(n,x,360,90,'#b98a12','center',a);tx(h,x,480,100,INK,'center',a,680);tx('単勝 '+o,x,590,76,RD,'center',a)});ot('2週つづけて 大荒れ',960,770,110,'#ffe14d',cl((t-A(6)-2.4)*3))}
},
// 6位
async(t,A,i)=>{
 if(t<A(2))card(6,t,t,cl((t-A(1)-.3)*2));
 else if(t<A(3)){await race(t,{s1:'#f2b069',s2:'#fbe7c4',H:[[0,1180,330,'クィーンスプマンテ',RD,690],[1,760,310,'テイエムプリキュア','#2f6fb0',640]]});plate('2頭だけの 逃げ',520,190,96,'#ffe14d')}
 else if(t<A(4)){const k=ez((t-A(3))/3.4);await race(t,{s1:'#f2b069',s2:'#fbe7c4',v:1.3,H:[[0,1330,300,'',0,690],[1,1120,290,'',0,640],[2,mix(-420,520,k),350,'ブエナビスタ','#555d78',720]]});plate('最後の 600m',960,140,58);const a=cl((t-A(3)-2.2)*3);plate('逃げた馬 36.8秒',1440,250,68,'#fff','rgba(12,10,12,.72)',a);plate('ブエナビスタ 32.9秒',500,250,68,'#ffe14d','rgba(12,10,12,.72)',cl((t-A(3)-2.8)*3))}
 else{c.fillStyle=lg(0,850,'#5a2b12','#1a0d08');c.fillRect(0,0,1920,850);noise(t);holes(t);ot('届かない',960,200,140,'#fff');[['1着','クィーンスプマンテ','11番人気'],['2着','テイエムプリキュア','12番人気'],['3着','ブエナビスタ','1番人気']].forEach(([r,n,p],j)=>{const a=cl((t-A(4)-1-j*.7)*3),y=270+j*170;box(200,y,1520,146,'rgba(255,255,255,.94)',a,18);tx(r,300,y+102,80,['#b98a12','#6f7a8a','#a5622f'][j],'center',a);tx(n,420,y+104,88,INK,'left',a,800);tx(p,1670,y+102,76,j<2?RD:'#6b5a44','right',a)})}
},
// 5位
async(t,A,i)=>{
 if(t<A(2))card(5,t,t,cl((t-A(1)-.3)*2));
 else if(t<A(3)){const u=t-A(2);await race(t,{s1:'#8a8fc4',s2:'#e5e3f2',H:[[1,860,330,'トップナイフ','#2f6fb0',640],[0,862+Math.sin(t*2)*16,360,'',0,730]]});plate('ドゥラエレーデ',520,720,64,'#ffe14d');line([[1452,430],[1452,796]],'#fff',8);if(u>3)ot('ハナ差',500,330,210,'#ffe14d',cl((u-3)*3));plate('タイムは どちらも 2分1秒5',1440,180,56,'#fff','rgba(12,10,12,.72)',cl((u-4.4)*3))}
 else tri(t,A(3)-3,[14,7,6],'246万6,010円','#2a2c52')
},
// 4位
async(t,A,i)=>{
 if(t<A(2))card(4,t,t,cl((t-A(1)-.3)*2));
 else if(t<A(3)){c.fillStyle=lg(0,850,'#123f2b','#0a1a12');c.fillRect(0,0,1920,850);noise(t);holes(t);[['1番人気','サートゥルナーリア','1.6倍','4着',0],['12番人気','ロジャーバローズ','93.1倍','1着',3.4]].forEach(([p,n,o,r,s],j)=>{const y=120+j*330,a=cl((t-A(2)-.2-j*.5)*3);box(170,y,1580,280,'rgba(255,255,255,.94)',a,24);tx(p,220,y+84,60,'#6b5a44','left',a);tx(n,220,y+210,104,INK,'left',a,800);tx(o,1440,y+210,110,RD,'right',a);tx(r,1710,y+210,110,j?'#b98a12':'#6f7a8a','right',cl((t-A(2)-3.2-j*.8)*3))})}
 else if(t<A(4)){await race(t,{H:[[0,980,360,'ロジャーバローズ','#23744a',700],[1,830,330,'',0,640],[2,120,290,'',0,660]]});ot('クビ差',560,290,200,'#ffe14d',cl((t-A(3)-2)*3))}
 else{c.fillStyle=lg(0,850,'#f2c27e','#a8553a');c.fillRect(0,0,1920,850);c.fillStyle='rgba(255,246,214,.8)';c.beginPath();c.arc(1420,470,190,0,7);c.fill();c.fillStyle='#4d3022';c.fillRect(0,640,1920,210);c.save();c.filter='brightness(.25)';await horse(0,mix(600,760,cl((t-A(4))/6)),310,360,t*.55);c.restore();noise(t);holes(t);ot('ダービーが 最後の一戦',960,210,130,'#fff',1,'#4d3022')}
},
// 3位
async(t,A,i)=>{
 if(t<A(2))card(3,t,t,cl((t-A(1)-.3)*2));
 else if(t<A(3)){c.fillStyle=lg(0,850,'#14284b','#0a1326');c.fillRect(0,0,1920,850);noise(t);holes(t);await horse(1,230,250,420,t);c.fillStyle=GD;for(let j=0;j<3;j++){const x=420+j*130,a=cl((t-A(2)-3-j*.25)*4);c.globalAlpha=a;c.beginPath();c.moveTo(x-46,230);c.lineTo(x-54,150);c.lineTo(x-24,182);c.lineTo(x,132);c.lineTo(x+24,182);c.lineTo(x+54,150);c.lineTo(x+46,230);c.fill();c.globalAlpha=1}tx('オルフェーヴル',520,750,80,'#fff','center');ot('1番人気',1380,260,100,'#fff');ot('1.3倍',1380,500,230,'#ffe14d',cl((t-A(2)-.8)*3));ot('前の年の 三冠馬',1380,670,90,'#fff',cl((t-A(2)-3)*3))}
 else if(t<A(4)){const k=ez((t-A(3))/3.4);await race(t,{s1:'#7ea6d8',s2:'#e4edf7',H:[[0,mix(900,1330,k),340,'ビートブラック',RD,690],[2,mix(380,60,k),270,'',0,640],[1,mix(220,-90,k),280,'',0,690]]});plate('大きな リード',620,210,110,'#ffe14d','rgba(12,10,12,.72)',cl((t-A(3)-1.4)*3))}
 else if(t<A(5)){await race(t,{s1:'#7ea6d8',s2:'#e4edf7',H:[[0,1180,350,'1着',RD,700],[2,240,300,'2着','#6f7a8a',680]]});ot('4馬身差',960,240,200,'#ffe14d',cl((t-A(4)-1.8)*3));c.strokeStyle='#ffe14d';c.lineWidth=10;line([[680,600],[1180,600]],'#ffe14d',10);line([[700,580],[680,600],[700,620]],'#ffe14d',10);line([[1160,580],[1180,600],[1160,620]],'#ffe14d',10)}
 else{c.fillStyle=lg(0,850,'#14284b','#0a1326');c.fillRect(0,0,1920,850);noise(t);holes(t);ot('オルフェーヴル',960,210,120,'#fff');for(let j=0;j<18;j++){const on=j==10,a=cl((t-A(5)-.3-j*.05)*4);box(165+(j%9)*180,270+Math.floor(j/9)*160,160,140,on&&t>A(5)+1.3?RD:'rgba(255,255,255,.14)',a,16);tx(String(j+1),245+(j%9)*180,365+Math.floor(j/9)*160,76,'#fff','center',a*(on?1:.55))}ot('11着',960,760,170,'#ff9c94',cl((t-A(5)-1.3)*3))}
},
// 2位
async(t,A,i)=>{const dk=()=>{c.fillStyle=lg(0,850,'#6d1f45','#230a17');c.fillRect(0,0,1920,850);noise(t);holes(t)};
 if(t<A(2))card(2,t,t,cl((t-A(1)-.3)*2));
 else if(t<A(3)){dk();ot('津村明秀騎手',960,220,120,'#fff');const k=cl((t-A(2)-1.2)/2.4);for(let j=0;j<21;j++){const on=j/21<k,x=250+(j%11)*142,y=330+Math.floor(j/11)*150;c.fillStyle=j==20&&k>=1?GD:on?'#f0a9c4':'rgba(255,255,255,.16)';c.beginPath();c.arc(x,y,54,0,7);c.fill();tx(String(j+1),x,y+22,60,on||j==20?'#4a1230':'#fff','center',on?1:.4)}ot('21年目の G1 初勝利',960,700,140,'#ffe14d',cl((t-A(2)-3.4)*3))}
 else if(t<A(4)){dk();ot('WIN5',960,210,160,'#fff');for(let j=0;j<5;j++){const a=cl((t-A(3)-1.2-j*.35)*4),x=330+j*315;box(x-130,280,260,220,'#fffaf0',a,20);tx((j+1)+'つめ',x,350,50,'#6b5a44','center',a);tx('◎',x,470,110,RD,'center',a)}ot('的中 たった 1票',960,690,160,'#ffe14d',cl((t-A(3)-4.6)*3))}
 else{dk();kira(960,430,t-A(4)-1.4,40,900);ot('1票で',960,240,130,'#fff');ot('4億4,605万円',960,510,250,'#ffe14d',cl((t-A(4)-1.2)*3),RD,'center',1760);tx('正確には 446,057,430円',960,690,64,'#f7cfe0','center',cl((t-A(4)-2.4)*3))}
},
// 1位
async(t,A,i)=>{const dk=()=>{c.fillStyle=lg(0,850,'#7a2415','#250a06');c.fillRect(0,0,1920,850);noise(t);holes(t)};
 if(t<A(2))card(1,t,t,cl((t-A(1)-.3)*2));
 else if(t<A(3)){dk();[['2走前','10着',.2],['前走','9着',1.5]].forEach(([n,v,s],j)=>{const a=cl((t-A(2)-s)*3),x=430+j*480;box(x-210,130,420,300,'rgba(255,255,255,.94)',a,22);tx(n,x,215,60,'#6b5a44','center',a);tx(v,x,370,140,'#6f7a8a','center',a)});const q=t-A(2)-3.4;if(q>0){const w=Math.abs(Math.cos(Math.min(q,1.5)*9.42));c.save();c.translate(1470,300);c.scale(Math.max(.05,w),1);coin(0,0,165,q>1.4?'当':'？',GD,1,'#4b3306');c.restore();tx('2分の1の 抽選',1470,530,64,'#fff','center',cl(q*3))}ot('ぎりぎりの 出走',960,720,130,'#ffe14d',cl((t-A(2)-5)*3))}
 else if(t<A(4)){await race(t,{dirt:1,s1:'#f0c58a',s2:'#fbeed4',H:[[0,1060,370,'コパノリッキー',RD,710],[1,780,330,'2番人気','#5b4a33',650],[2,400,310,'1番人気','#5b4a33',690]]});ot('追いつけない',700,220,150,'#ffe14d',cl((t-A(3)-3)*3))}
 else if(t<A(5)){dk();kira(960,430,t-A(4)-.6,44,950);ot('最低人気',960,300,150,'#fff');ot('→ G1馬',960,600,270,'#ffe14d',cl((t-A(4)-1.4)*3),RD)}
 else if(t<A(6)){dk();[['2014年','16番人気','1着',0],['2015年','1番人気','1着',2.2]].forEach(([y0,p,r,s],j)=>{const a=cl((t-A(5)-s)*3),x=520+j*880;box(x-370,130,740,430,'rgba(255,255,255,.94)',a,24);tx(y0,x,220,70,'#6b5a44','center',a);tx(p,x,370,130,j?'#2f6fb0':RD,'center',a,690);tx(r,x,520,120,'#b98a12','center',a)});ot('連覇',960,750,160,'#ffe14d',cl((t-A(5)-3.6)*3))}
 else{dk();kira(960,430,t-A(6)-1.6,44,950);ot('G1級',960,240,130,'#fff');ot('11勝',960,600,340,'#ffe14d',cl((t-A(6)-1.2)*3),RD)}
},
// クイズの答え
async(t,A,i)=>{hall(t,1);
 if(t<A(1)){tx('460レースで',960,200,90,INK,'center');const k=cl((t-2.2)/1.6);tx(Math.round(22*ez(k))+'回',960,500,300,RD,'center');for(let j=0;j<0;j++);}
 else if(t<A(2)){ot('正解は 2番',960,250,150,'#ffe14d',1,RD);tx('だいたい 1年に 1回',960,480,130,INK,'center',cl((t-A(1)-1.4)*3))}
 else{tx('そのとき 1番人気は',960,190,80,INK,'center');for(let j=0;j<22;j++){const v=j<17?0:1;c.globalAlpha=cl((t-A(2)-.8-j*.05)*4);c.fillStyle=v?'#c9bb98':RD;c.beginPath();c.arc(290+(j%11)*134,290+Math.floor(j/11)*128,54,0,7);c.fill();c.globalAlpha=1;tx(v?(j<20?'3':'2'):'×',290+(j%11)*134,312+Math.floor(j/11)*128,62,v?INK:'#fff','center',cl((t-A(2)-.8-j*.05)*4))}ot('17回は 4着以下',960,610,120,'#ffe14d',cl((t-A(2)-3.4)*3),RD)}
},
// 共通点
async(t,A,i)=>{
 if(t<A(1)){hall(t,1);ot('22頭の 共通点は？',960,400,160,'#ffe14d',1,RD)}
 else if(t<A(2)){await race(t,{H:[[0,1240,300,'1番手','#b98a12',650],[1,960,290,'2番手','#b98a12',730],[2,420,270,'',0,640],[0,180,270,'',0,720],[1,-60,260,'',0,660]]});ot('走る 位置',700,250,200,'#ffe14d')}
 else if(t<A(4)){hall(t,1);tx('最初の角を 1〜2番手で 回った 割合',960,186,62,INK,'center');[['10番人気以下の 勝ち馬',40.9,'41%',RD,A(2)+3.4],['ほかの 勝ち馬',14.6,'15%','#7b6b50',A(3)]].forEach(([n,v,l,col,s],j)=>{const k=ez((t-s)/.9),y=230+j*210;tx(n,230,y+40,58,INK,'left',cl((t-s+.6)*3));box(230,y+60,1150*k*v/45,110,col,1,10);tx(l,260+1150*v/45,y+152,110,col,'left',cl(k*3-1.6))})}
 else if(t<A(5)){hall(t,1);tx('10番人気以下の 馬が 勝つ確率',960,196,68,INK,'center');[['ふつう','0.4%','#7b6b50',A(4)+2],['前の 2頭','1.7%',RD,A(4)+5]].forEach(([n,v,col,s],j)=>{const a=cl((t-s)*3),x=560+j*800;tx(n,x,320,80,INK,'center',a);tx(v,x,540,200,col,'center',a,640)});tx('→',960,500,130,'#7b6b50','center',cl((t-A(4)-5)*3))}
 else{await race(t,{s1:'#f2b069',s2:'#fbe7c4',v:1.3,H:[[0,1120,380,'',0,710],[2,160,270,'',0,640]]});ot('勝つ確率 4倍',760,250,170,'#ffe14d');ot('大番狂わせは 前で 起きる',900,770,110,'#fff',cl((t-A(5)-1.8)*3))}
},
// 買えるのか
async(t,A,i)=>{hall(t,1);
 if(t<A(1)){await zk('think',260,150,400);ot('ねらえば もうかる？',1200,400,110,'#ffe14d',1,RD,'center',1000)}
 else if(t<A(2)){tx('10番人気以下を ぜんぶ（3,617頭）',960,180,72,INK,'center');coin(520,420,170,'100円','#b9b2a0',1,INK);tx('→',960,470,150,INK,'center',cl((t-A(1)-3.4)*3));coin(1400,420,130,'45円',RD,cl((t-A(1)-3.8)*3),'#fff')}
 else if(t<A(3)){tx('前の2頭に 入る馬だけ（516頭）',960,180,72,INK,'center');coin(520,420,170,'100円','#b9b2a0',1,INK);tx('→',960,470,150,INK,'center',cl((t-A(2)-3)*3));coin(1400,420,200,'163円',GD,cl((t-A(2)-3.4)*3),'#4b3306');tx('当たりは 20年で 9回だけ',960,640,52,'#6b5a44','center',cl((t-A(2)-4)*3))}
 else if(t<A(4)){for(let j=0;j<8;j++){box(250+j*182,250,160,220,'#fffaf0',1,14);tx('？',330+j*182,410,130,'#c9bb98','center')}tx('だれが 前に 行く？',960,190,90,INK,'center');ot('走るまで 分からない',960,620,110,'#ffe14d',cl((t-A(3)-2)*3),RD)}
 else{await zk('binoculars',260,150,400);ot('展開の 予想',1200,330,150,'#ffe14d',1,RD);ot('むずかしくて、おもしろい',1200,520,80,'#fff',cl((t-A(4)-1.4)*3),INK,'center',1000)}
},
// 番外編
async(t,A,i)=>{const bw=()=>{c.fillStyle='#0a0a0a';c.fillRect(0,0,1920,850);const g=c.createRadialGradient(960,425,120,960,425,900);g.addColorStop(0,'#c9c6bd');g.addColorStop(1,'#4b4944');c.fillStyle=g;c.fillRect(250,54,1420,742)};
 if(t<A(1)){bw();noise(t,3);holes(t);ot('番外編',960,350,190,'#fff',1,'#222');ot('歴代 1位',960,590,160,'#fff',cl((t-1.6)*3),'#222')}
 else if(t<A(2)){bw();c.save();c.beginPath();c.rect(250,54,1420,742);c.clip();c.fillStyle='#77746b';c.fillRect(250,560,1420,240);c.filter='grayscale(1) contrast(.9)';await horse(1,760,300,380,t);c.restore();noise(t,3);holes(t);ot('1989年',960,200,120,'#fff',1,'#222');ot('サンドピアリス',960,760,120,'#fff',cl((t-A(1)-3)*3),'#222')}
 else if(t<A(3)){bw();noise(t,3);holes(t);kippu(960,440,1060,'430.6','20番人気／20頭',ez((t-A(2)-.2)*2),-.04)}
 else{bw();noise(t,3);holes(t);ot('37年 やぶられない',960,330,140,'#fff',1,'#222');ot('大記録',960,620,250,'#fff',cl((t-A(3)-1.6)*3),'#222')}
},
// 閉幕
async(t,A,i,E)=>{if(t>E-9.6){c.fillStyle=BG;c.fillRect(0,0,1920,850);return endcard(t,E)}
 if(t<A(1)){hall(t,1);await zk('question',230,150,390);ot('忘れられない',1220,230,110,'#fff');ot('大番狂わせは？',1220,410,140,'#ffe14d',1,RD,'center',1000);const a=cl((t-3.8)*3);box(840,470,760,130,RD,a,26);tx('コメントで 教えてください',1220,556,56,'#fff','center',a,700)}
 else if(t<A(2)){await art('col-jishindo.jpg',(t-A(1))/8,.5,1,.06);dark(.45);ot('逃げそうな馬 → 結果まで',960,370,130,'#fff',1,BG);ot('外れも、そのまま',960,590,170,'#ffe14d',cl((t-A(1)-5)*3),BG)}
 else if(t<A(3)){hall(t,1);await zk('fire',240,150,390);ot('目標',1200,210,100,'#fff');ot('1円でも 増やす',1200,390,130,'#ffe14d',1,RD,'center',1000);tx('いまは まだ マイナス。毎週 直しています',1200,560,46,INK,'center',cl((t-A(2)-2.6)*3),980)}
 else{hall(t,1-.0*t);await zk('bow',780,110,380);tx('馬券は 20歳に なってから',960,600,74,INK,'center')}
}];

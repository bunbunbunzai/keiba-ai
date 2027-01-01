// 14本目：AIの「勝率60%以上」を裁判にかける。見せ方は「法廷」
const WD='#4a2c1b',WL='#7a4e31',CR='#efe0c0',GD='#d9a441',RD='#c8322b',IK='#231815',GN='#2f7a55',NB='#27476f',PA='#fffaf0',BR='#8b7766';
function court(t,d=0){const g=c.createLinearGradient(0,0,0,850);g.addColorStop(0,'#e7d3a8');g.addColorStop(1,'#cfae78');c.fillStyle=g;c.fillRect(0,0,1920,850);
 for(const x of[40,470,1330,1760]){c.fillStyle='#dcc28f';c.fillRect(x,0,120,520);c.fillStyle='rgba(90,56,35,.14)';for(let k=0;k<4;k++)c.fillRect(x+16+k*27,20,9,470);c.fillStyle='#c9a86d';c.fillRect(x-14,0,148,34);c.fillRect(x-14,486,148,34)}
 c.fillStyle=WL;c.fillRect(0,520,1920,330);c.fillStyle=WD;c.fillRect(0,520,1920,14);c.fillRect(0,836,1920,14);c.strokeStyle='rgba(40,22,12,.45)';c.lineWidth=5;for(let x=20;x<1920;x+=236){c.strokeRect(x,566,204,240)}if(d)dark2(d)}
function dark2(a,h=850){c.fillStyle=`rgba(20,10,6,${a})`;c.fillRect(0,0,1920,h)}
// 机の上（資料を見せる場面）
function desk(t){const g=c.createLinearGradient(0,0,1920,850);g.addColorStop(0,'#6d452b');g.addColorStop(1,'#4d2f1d');c.fillStyle=g;c.fillRect(0,0,1920,850);c.strokeStyle='rgba(255,220,170,.06)';c.lineWidth=5;for(let j=0;j<12;j++){c.beginPath();c.moveTo(0,40+j*74);c.bezierCurveTo(600,20+j*74+(j%3)*14,1200,70+j*74-(j%2)*20,1920,44+j*74);c.stroke()}}
function sheet(x,y,w,h,{a=1,rot=0,col=PA}={}){if(a<=0)return;c.save();c.globalAlpha=a;c.translate(x+w/2,y+h/2);c.rotate(rot);c.shadowColor='rgba(0,0,0,.45)';c.shadowBlur=26;c.shadowOffsetY=10;c.fillStyle=col;c.fillRect(-w/2,-h/2,w,h);c.restore()}
const plate=(s,x,y,z=44,col=IK,bg=PA,a=1)=>{if(a<=0)return;c.font=z+'px N';const w=c.measureText(s).width+z*1.1;box(x-w/2-5,y-z*.86-5,w+10,z*1.72+10,GD,a,10);box(x-w/2,y-z*.86,w,z*1.72,bg,a,7);tx(s,x,y+z*.36,z,col,'center',a)};
const tag=(s,col=RD)=>{c.font='50px N';const w=c.measureText(s).width+60;box(50,34,w,90,col,1,8);c.strokeStyle='rgba(255,255,255,.8)';c.lineWidth=4;c.strokeRect(60,44,w-20,70);tx(s,50+w/2,97,50,'#fff','center')};
// 人（絵の頭＋法服）。y=頭の上、h=頭の高さ
async function man(n,x,y,h,col,lab,t=0,a=1){if(a<=0)return;const b=Math.sin(t*2.2+x)*4;c.globalAlpha=a;c.fillStyle=col;c.beginPath();c.moveTo(x-h*.24,y+h*.82);c.quadraticCurveTo(x-h*.62,y+h*.92,x-h*.68,y+h*1.62);c.lineTo(x+h*.68,y+h*1.62);c.quadraticCurveTo(x+h*.62,y+h*.92,x+h*.24,y+h*.82);c.fill();c.fillStyle='#fff';c.beginPath();c.moveTo(x-h*.13,y+h*.9);c.lineTo(x+h*.13,y+h*.9);c.lineTo(x,y+h*1.22);c.fill();c.globalAlpha=1;await zk(n,x-h*.52,y+b,h,a);if(lab)plate(lab,x,y+h*1.5,Math.max(36,h*.17),IK,PA,a)}
// 被告のAI。m=顔
function robo(x,y,s,m='n',t=0,a=1){if(a<=0)return;c.save();c.globalAlpha=a;const j=m=='s'?Math.sin(t*18)*s*.008:0;x+=j;line([[x,y-s*.6],[x,y-s*.82]],'#6a7a90',s*.05);c.fillStyle=m=='x'?'#ff6b5e':'#ffd24a';c.beginPath();c.arc(x,y-s*.87,s*.075,0,7);c.fill();c.fillStyle='#9fb0c4';c.beginPath();c.roundRect(x-s*.42,y+s*.44,s*.84,s*.62,s*.1);c.fill();c.fillStyle='#d5dfea';c.beginPath();c.roundRect(x-s*.72,y-s*.6,s*1.44,s*1.1,s*.2);c.fill();c.fillStyle='#12243a';c.beginPath();c.roundRect(x-s*.58,y-s*.46,s*1.16,s*.82,s*.12);c.fill();
 c.strokeStyle=c.fillStyle=m=='x'?'#ff8f84':'#7ff0c8';c.lineWidth=s*.055;c.lineCap='round';const bl=(t%3.4)<.12&&m!='h';for(const q of[-1,1]){const ex=x+q*s*.25,ey=y-s*.12;c.beginPath();if(m=='h'){c.arc(ex,ey+s*.05,s*.1,Math.PI*1.1,Math.PI*1.9);c.stroke()}else if(m=='x'){c.moveTo(ex-s*.08,ey-s*.08);c.lineTo(ex+s*.08,ey+s*.08);c.moveTo(ex+s*.08,ey-s*.08);c.lineTo(ex-s*.08,ey+s*.08);c.stroke()}else if(bl){c.moveTo(ex-s*.09,ey);c.lineTo(ex+s*.09,ey);c.stroke()}else{c.arc(ex,ey,s*.085,0,7);c.fill()}}
 c.beginPath();if(m=='h'){c.arc(x,y+s*.08,s*.13,Math.PI*.1,Math.PI*.9)}else if(m=='n'){c.moveTo(x-s*.1,y+s*.17);c.lineTo(x+s*.1,y+s*.17)}else{c.moveTo(x-s*.15,y+s*.2);c.quadraticCurveTo(x-s*.07,y+s*.1,x,y+s*.19);c.quadraticCurveTo(x+s*.07,y+s*.27,x+s*.15,y+s*.16)}c.stroke();
 if(m=='s'){c.fillStyle='#8fd0ff';for(let k=0;k<2;k++){const yy=y-s*.5+((t*.5+k*.5)%1)*s*.5,xx=x+(k?-1:1)*s*.66;c.beginPath();c.arc(xx,yy,s*.05,0,7);c.moveTo(xx-s*.045,yy-s*.02);c.lineTo(xx,yy-s*.13);c.lineTo(xx+s*.045,yy-s*.02);c.fill()}}c.restore();tx('AI',x,y+s*.84,Math.round(s*.3),'#12243a','center',a)}
// 被告の席
function stand(x,y,w,lab){c.fillStyle='#8a5a38';c.fillRect(x-w/2,y,w,34);c.fillStyle='#6d4329';c.fillRect(x-w/2+14,y+34,w-28,850-y-34);c.fillStyle='#8a5a38';for(let k=0;k<5;k++)c.fillRect(x-w/2+40+k*(w-104)/4,y+46,24,850-y);if(lab)plate(lab,x,y+118,50)}
// 木づち。a=角度（0で台に当たる）
function gavel(x,y,s,a){box(x-s*.75,y,s*1.5,s*.22,'#5a3823',1,s*.06);box(x-s*.6,y+s*.2,s*1.2,s*.12,'#3f2616',1,s*.04);c.save();c.translate(x+s*1.5,y-s*.1);c.rotate(-a);c.fillStyle='#a06a3f';c.beginPath();c.roundRect(-s*1.25,-s*.27,s*1.7,s*.16,s*.06);c.fill();c.fillStyle='#8a5530';c.beginPath();c.roundRect(-s*1.78,-s*.56,s*.56,s*.74,s*.08);c.fill();c.fillStyle=GD;c.fillRect(-s*1.78,-s*.34,s*.56,s*.07);c.fillRect(-s*1.78,-s*.1,s*.56,s*.07);c.restore()}
// たたく動き。t0に当たる
const hit=(t,t0)=>{const q=t-t0;return q<-.35?.62:q<0?.62*(1-((q+.35)/.35)**3):q<.5?.1*Math.sin(Math.min(1,q/.5)*Math.PI):0};
function ring(x,y,q,s=1){if(q<0||q>.6)return;c.strokeStyle=`rgba(255,240,200,${1-q/.6})`;c.lineWidth=12*s;c.lineCap='round';for(let k=0;k<7;k++){const an=Math.PI*(1.08+k*.14),r0=(150+q*260)*s;c.beginPath();c.moveTo(x+Math.cos(an)*r0,y+Math.sin(an)*r0*.7);c.lineTo(x+Math.cos(an)*(r0+80*s),y+Math.sin(an)*(r0+80*s)*.7);c.stroke()}}
function burst(x,y,r,s,z,col=RD,a=1,rot=-.06){if(a<=0)return;const k=1.5-.5*ez(a);c.save();c.globalAlpha=cl(a*2);c.translate(x,y);c.rotate(rot);c.scale(k,k);const P=(q)=>{c.beginPath();for(let j=0;j<44;j++){const an=j*Math.PI/22,rr=(j%2?.8:1+.1*((j*7)%5)/5)*r+q;c.lineTo(Math.cos(an)*rr*1.62,Math.sin(an)*rr*.74)}c.closePath()};c.fillStyle='#fff';P(18);c.fill();c.fillStyle=col;P(0);c.fill();tx(s,0,z*.36,z,'#fff','center',1,r*2.5);c.restore()}
// 「無罪」「有罪」の紙
function banner(x,y,h,s,col=IK,a=1){if(a<=0)return;const k=ez(a),w=h*.44,hh=h*k;c.save();c.shadowColor='rgba(0,0,0,.4)';c.shadowBlur=22;c.shadowOffsetY=8;c.fillStyle='#fffdf6';c.fillRect(x-w/2,y,w,hh);c.restore();box(x-w/2-16,y-14,w+32,22,GD,1,10);box(x-w/2-16,y+hh-8,w+32,22,GD,1,10);c.save();c.beginPath();c.rect(x-w/2,y,w,hh);c.clip();[...s].forEach((m,j)=>tx(m,x,y+h*(.44+j*.43),Math.round(h*.37),col,'center'));c.restore()}
const ot=(s,x,y,z,col='#fff',a=1,st=IK,al='center',mw)=>{if(a<=0)return;c.globalAlpha=a;c.font=z+'px N';c.textAlign=al;c.lineJoin='round';c.lineWidth=z*.2;c.strokeStyle=st;c.strokeText(s,x,y,mw);c.fillStyle=col;c.fillText(s,x,y,mw);c.globalAlpha=1};
function say(s,x,y,z,a=1,{col=IK,bg='#fff',tail=0,mw=1500}={}){if(a<=0)return;c.font=z+'px N';const w=Math.min(mw,c.measureText(s).width)+z*1.2,h=z*1.8;c.save();c.shadowColor='rgba(0,0,0,.35)';c.shadowBlur=18;box(x-w/2,y-h/2,w,h,bg,a,h*.42);c.restore();if(tail){c.globalAlpha=a;c.fillStyle=bg;c.beginPath();c.moveTo(x+tail*70-24,y+h/2-4);c.lineTo(x+tail*70+24,y+h/2-4);c.lineTo(x+tail*130,y+h/2+52);c.fill();c.globalAlpha=1}tx(s,x,y+z*.36,z,col,'center',a,mw)}
function stamp(s,x,y,z,a,col=RD,rot=-.07){if(a<=0)return;const k=1.7-.7*ez(a);c.save();c.globalAlpha=cl(a*2);c.translate(x,y);c.rotate(rot);c.scale(k,k);c.font=z+'px N';const w=c.measureText(s).width+z*.7;c.strokeStyle=col;c.lineWidth=z*.1;c.strokeRect(-w/2,-z*.78,w,z*1.56);c.fillStyle=col;c.textAlign='center';c.fillText(s,0,z*.36);c.restore()}
// 203頭のマス。1=勝ち、0=負け（時間の順）
function grid(x,y,g,n,k,{r=.4,dim=0}={}){for(let j=0;j<Math.min(203,Math.floor(n));j++){const q=DATA.seq[j]=='1',px=x+(j%29+.5)*g,py=y+(Math.floor(j/29)+.5)*g;c.globalAlpha=q&&dim?1-dim*.72:1;c.fillStyle=k<=0?'#b9a88c':mixc('#b9a88c',q?GD:RD,cl(k*3-j/203*2));c.beginPath();c.arc(px,py,g*r,0,7);c.fill();c.globalAlpha=1}}
function mixc(a,b,k){const f=h=>[1,3,5].map(i=>parseInt(h.slice(i,i+2),16)),p=f(a),q=f(b);return`rgb(${p.map((v,i)=>Math.round(v+(q[i]-v)*k)).join()})`}
// 証拠の札
function card(x,y,w,h,v,r,pc,res,a,{col=RD,sub}={}){if(a<=0)return;const k=ez(a);sheet(x,y+(1-k)*40,w,h,{a:k,rot:(x%3-1)*.006});tx(v,x+w/2,y+74,60,IK,'center',k);tx(r,x+w/2,y+136,46,BR,'center',k);c.fillStyle='#e6d8bd';c.fillRect(x+40,y+160,w-80,4);tx('勝率',x+w*.2,y+262,42,BR,'center',k);tx(pc,x+w*.62,y+282,118,NB,'center',k);if(sub)tx(sub,x+w/2,y+346,44,BR,'center',k);stamp(res,x+w/2,y+h-88,88,cl(a-.8),col)}
function tenbin(x,y,w,an,L,R,a=1){c.save();c.globalAlpha=a;c.strokeStyle=GD;c.lineCap='round';c.lineWidth=20;c.beginPath();c.moveTo(x,y);c.lineTo(x,y+440);c.stroke();c.fillStyle=GD;c.beginPath();c.arc(x,y,26,0,7);c.fill();box(x-170,y+430,340,34,'#b98630',a,14);const dx=Math.cos(an)*w,dy=Math.sin(an)*w;c.globalAlpha=a;c.lineWidth=16;c.beginPath();c.moveTo(x-dx,y-dy);c.lineTo(x+dx,y+dy);c.stroke();c.restore();[[x-dx,y-dy,L],[x+dx,y+dy,R]].forEach(([q,p,T])=>{c.save();c.globalAlpha=a;c.strokeStyle='#e9c77e';c.lineWidth=6;c.beginPath();c.moveTo(q,p);c.lineTo(q-190,p+250);c.moveTo(q,p);c.lineTo(q+190,p+250);c.stroke();c.fillStyle=GD;c.beginPath();c.moveTo(q-215,p+250);c.quadraticCurveTo(q,p+360,q+215,p+250);c.fill();c.restore();sheet(q-165,p+70,330,178,{a});tx(T[0],q,p+124,42,BR,'center',a);tx(T[1],q,p+222,86,T[2],'center',a)})}
const OC=document.createElement('canvas').getContext('2d');
async function sil(n,x,y,h,col,a=1){const m=await img(ART+'zk-'+n+'.png');OC.canvas.width=OC.canvas.height=300;OC.globalCompositeOperation='source-over';OC.drawImage(m,0,0,300,300);OC.globalCompositeOperation='source-in';OC.fillStyle=col;OC.fillRect(0,0,300,300);c.globalAlpha=a;c.drawImage(OC.canvas,x,y,h,h);c.globalAlpha=1}
const AIR=(x,y,s,m,t)=>{robo(x,y,s,m,t);stand(x,y+s*.72,s*1.9,'被告 AI')};
const hbar=(n,v,col,y,k,{max=100,x=560,w=1000,lab=v+'%',z=62,mk}={})=>{if(k<=0)return;tx(n,x-40,y+78,z,IK,'right',cl(k*3+.4));box(x,y+12,w,92,'#eadcc0',1,10);box(x,y+12,w*v/max*ez(k),92,col,1,10);if(mk){const q=x+w*mk/max;c.fillStyle=IK;c.fillRect(q-4,y-4,8,124)}tx(lab,x+w+40,y+94,96,col,'left',cl(k*3-1))};
const D=[
// 開廷
async(t,A,i)=>{court(t);
 if(t<A(1)){dark2(.45);await man('normal',960,70,230,'#1d1a1a','裁判長',t);box(0,560,1920,290,'#5a3823',1,0);c.fillStyle='#8a5a38';c.fillRect(0,540,1920,30);gavel(560,700,150,hit(t,.9));ring(560,690,t-.9);ot('開廷',1290,770,210,'#ffe9b0',cl((t-.9)*4))}
 else if(t<A(3)){await man('fire',330,190,220,'#7c1f1c','検察',t);await man('study',1590,190,220,'#1f3d6b','弁護',t);AIR(960,430,250,t<A(2)?'n':'s',t);if(t>A(2)){sheet(300,26,1320,124,{a:i(2)});tx('「勝率60%以上」と 言い切って、57回 負けた',960,110,56,RD,'center',i(2),1260)}}
 else if(t<A(4)){dark2(.5);sheet(330,110,1260,610,{rot:-.012});tx('いちばん ひどい 1戦',960,215,60,BR,'center');tx('勝率',580,400,70,BR,'center');tx('87%',580,600,200,NB,'center');tx('→',900,580,120,IK,'center');stamp('3着',1270,500,180,(t-A(3)-2)*3)}
 else if(t<A(5)){dark2(.45);banner(520,110,620,'有罪',RD,(t-A(4))*2);banner(1400,110,620,'無罪',IK,(t-A(4)-1)*2);robo(960,420,300,'s',t);ot('？',720,520,170,'#ffe9b0',i(4));ot('？',1200,520,170,'#ffe9b0',cl((t-A(4)-1)*2))}
 else{dark2(.35);ot('あなたも、裁判員',960,210,150,'#ffe9b0',i(5));const L=['normal','think','binoculars','question','calc','thumbsup'];for(let j=0;j<6;j++)await man(L[j],230+j*292,330,170,['#3b4a63','#5b3f5e','#39614d','#6a4a2c','#2f4f6b','#6b3434'][j],'',t,cl((t-A(5)-.2-j*.12)*4));c.fillStyle='#8a5a38';c.fillRect(0,600,1920,34);c.fillStyle='#6d4329';c.fillRect(0,634,1920,216);plate('裁判員の 席',960,735,62)}
},
// 起訴状
async(t,A,i)=>{desk(t);
 if(t<A(2)){sheet(360,60,1200,740,{rot:-.008});tx('起訴状',960,200,120,IK,'center');c.fillStyle=IK;c.fillRect(480,236,960,6);if(t>A(1)){tx('2026年 11月10日 〜 12月31日',960,370,72,IK,'center',i(1));tx('全国の 2,533レース',960,490,86,NB,'center',cl((t-A(1)-2.6)*3))}tx('被告：このチャンネルの AI',960,660,58,BR,'center',cl(t-.6));stamp('受理',1420,690,64,(t-1.2)*3)}
 else if(t<A(4)){sheet(70,40,1780,780);const k=t<A(3)?0:(t-A(3))/1.6;tx(t<A(3)?'AIが 勝率60%以上とした馬':'その 結果',960,130,62,IK,'center');grid(119,160,58,(t-A(2)-.2)*110,k);if(t<A(3))tx('203頭',960,730,140,NB,'center',cl((t-A(2)-2)*3));else{tx('勝ち 146頭',600,725,120,'#b57f1c','center',cl((t-A(3)-.6)*3));tx('負け 57頭',1380,725,120,RD,'center',cl((t-A(3)-3)*3))}}
 else{sheet(140,90,1640,660);tx('203頭の 内わけ',960,190,62,BR,'center');[['中央競馬',1,RD,A(4)+.6],['地方競馬',202,NB,A(4)+3]].forEach(([n,v,col,a0],j)=>{const y=250+j*190,k=ez((t-a0)/.9);tx(n,520,y+104,76,IK,'right');box(570,y+36,Math.max(10,900*v/202*k),100,col,k>0?1:0,8);tx(v+'頭',570+900*v/202*k+30,y+112,92,col,'left',cl(k*3-1))});if(t>A(5)){tx('力の近い馬が そろうと、言い切れない',960,690,62,RD,'center',i(5))}}
},
// 証拠1
async(t,A,i)=>{desk(t);tag('証拠 第1号');
 if(t<A(1)){sheet(660,130,600,620,{rot:.02});box(672,138,576,120,RD,1,0);tx('12月',960,228,88,'#fff','center');tx('5',960,620,380,IK,'center');await zk('fire',1380,470,300);say('忘れもしない、この日',1450,380,48,cl((t-1.4)*3),{tail:.2})}
 else{const L=[['高知','第4レース','69%','3着',''],['高知','第7レース','87%','3着','単勝 1.0倍'],['佐賀','第11レース','82%','2着','5連勝中']];L.forEach(([v,r,p,s,u],j)=>{const a0=A(1+j);card(70+j*610,150,560,540,v,r,p,s,(t-a0)*(t<A(4)?1:9)/(j==1?2:1.6),{sub:u})});if(t>A(4)){dark2(.5*i(4));ot('3頭とも、負け',960,470,210,'#ffe9b0',cl((t-A(4)-2)*3),RD)}}
},
// 証拠2・3
async(t,A,i)=>{desk(t);
 if(t<A(3)){tag('証拠 第2号');tx('12月15日 水沢競馬場',1180,104,64,'#ffe9b0','center');[['第8レース','76%',0],['第10レース','63%',1.7],['第12レース','74%',3.4]].forEach(([r,p,d],j)=>{card(70+j*610,160,560,540,'水沢',r,p,'2着',t<A(1)?(t-.4-j*.3)>0?Math.min(.79,(t-.4-j*.3)):0:.8+(t-A(1)-d-.5)*.9)});if(t>A(2)){dark2(.5*i(2));ot('2着・2着・2着',960,470,210,'#ffe9b0',cl((t-A(2)-.3)*3),RD)}}
 else if(t<A(5)){tag('証拠 第3号');sheet(80,150,1760,640);tx('12月2日 園田 第10レース',960,250,70,IK,'center');const on=t>A(4);for(let j=0;j<11;j++){const last=j==10,x=1540-j*146,k=cl((t-A(3)-.4-j*.06)*4);await horse(j%3,x,on&&last?400:360,last?190:170,t+j*.17,k*(on&&!last?.35:1));tx(j+1+'着',x+120,590,40,on&&last?RD:BR,'center',k*(on&&!last?.4:1))}if(on){tx('勝率 64%',520,730,96,NB,'center',i(4));tx('→',960,728,90,IK,'center',i(4));stamp('最下位',1400,690,110,(t-A(4)-2.6)*3)}}
 else{court(t,.25);await man('fire',470,230,330,'#7c1f1c','検察',t);say('これで、自信が あったと？',1180,230,76,i(5),{tail:-1.9});robo(1390,560,250,'x',t);stand(1390,740,475)}
},
// 異議あり
async(t,A,i)=>{
 if(t<A(1)){court(t,.3);await man('fire',300,300,230,'#7c1f1c','検察',t);await man(t>2.4?'megaphone':'study',1490,210,360,'#1f3d6b','弁護',t);burst(760,350,330,'異議あり！',170,RD,(t-2.3)*3)}
 else if(t<A(3)){desk(t);tag('弁護側',NB);sheet(160,150,1600,620);tx('勝率60% の 意味',960,260,84,IK,'center');for(let j=0;j<10;j++){const w=j<6,k=cl((t-A(2)-(w?.9+j*.16:2.9+(j-6)*.2))*5),x=300+j*147,y=430;coin(x,y,62,'',k>0?(w?GD:RD):'#e2d3b5',1);if(k>0)tx(w?'勝':'負',x,y+22,64,'#fff','center',k)}tx('6回 勝つ',300+2.5*147,620,92,'#b57f1c','center',cl((t-A(2)-1.6)*3));tx('4回 負ける',300+7.5*147,620,92,RD,'center',cl((t-A(2)-3.4)*3))}
 else if(t<A(4)){court(t,.55);ot('ある程度は、負けるのが',960,360,120,'#fff',i(3));ot('正しい',960,590,230,'#ffe9b0',cl((t-A(3)-1.4)*3),NB)}
 else{desk(t);tag('弁護側',NB);sheet(160,150,1600,600);tx('もし、203回 ぜんぶ 勝っていたら',960,270,76,IK,'center');tx('「60%」ではなく「100%」だった',960,420,84,NB,'center',cl((t-A(4)-1.8)*3),1480);stamp('うその 数字',960,590,120,(t-A(4)-3.2)*3)}
},
// 弁護側の証拠
async(t,A,i)=>{desk(t);tag('弁護側の 証拠',NB);
 if(t<A(1)){sheet(160,150,1600,620);tx('203頭の 勝率を、足し算',960,260,76,IK,'center');const L=['92%','87%','83%','82%','78%','77%','76%','75%','74%','73%','71%','70%'];L.forEach((s,j)=>{const k=cl((t-.4-j*.14)*4);tx(s,350+(j%6)*245,420+Math.floor(j/6)*130,72,NB,'center',k);if(j<11)tx('＋',350+(j%6)*245+122,416+Math.floor(j/6)*130,54,BR,'center',k)});tx('… 203頭分',960,700,64,BR,'center',cl((t-2.4)*3))}
 else if(t<A(3)){dark2(.25);const k=t<A(2)?-.02:-.02+.13*ez((t-A(2)-.6)/1);tenbin(960,170,520,k,['AIの 約束','138勝',NB],['じっさい',t<A(2)+.6?'？勝':'146勝',RD]);if(t>A(2)+2.6)stamp('＋8勝',960,720,90,(t-A(2)-2.6)*3,'#ffe9b0',0)}
 else if(t<A(5)){sheet(80,150,1760,640);tx('AIの 勝率',300,232,50,BR,'center');tx('じっさいに 勝った 割合',1060,232,50,BR,'center');[['60%台',68.3,A(3)+2,'68%',64.4],['70%台',79.2,A(4)+.4,'79%',73.7],['80%以上',81.8,A(4)+2.4,'82%',84.4]].forEach(([n,v,a0,l,m],j)=>hbar(n,v,j==0?'#b57f1c':j==1?GN:NB,280+j*150,(t-a0)/.9,{lab:l,x:520,w:960,mk:t>a0?m:0}));if(t>A(4)+3.4)tx('黒い線は、AIが言った 勝率の 平均',1000,765,42,BR,'center')}
 else{court(t,.3);AIR(480,400,300,'h',t);ot('大げさ どころか',1230,330,110,'#fff',i(5));ot('少し、ひかえめ',1230,530,160,'#ffe9b0',cl((t-A(5)-1.5)*3),NB)}
},
// 負け方
async(t,A,i)=>{desk(t);tag('57回の 負け方',IK);
 if(t<A(1)){sheet(160,150,1600,640);for(let j=0;j<57;j++){const k=cl((t-.2-j*.025)*5);coin(260+(j%19)*78,290+Math.floor(j/19)*110,34,'',RD,k)}tx('負け 57回',960,710,110,RD,'center',cl((t-1)*3))}
 else if(t<A(3)){sheet(100,150,1720,640);[['2着',36,'#b57f1c',A(1)+.2],['3着',13,GN,A(1)+2],['4着から 下',8,BR,A(2)]].forEach(([n,v,col,a0],j)=>{const y=170+j*152;tx(n,500,y+104,70,IK,'right');const k=t<a0?0:(t-a0)/1;for(let q=0;q<v;q++){const s=cl(k*1.4*v/10-q/10)*1;if(s>0){coin(560+(q%18)*56,y+56+Math.floor(q/18)*56+(v<=18?24:0),24,'',col,s)}}tx(v+'回',1760,y+112,92,col,'right',cl(k*3-1))});if(t>A(2)+1){tx('49回は、3着までに 入っていた',960,730,76,RD,'center',cl((t-A(2)-1)*3))}}
 else if(t<A(4)){const g=c.createLinearGradient(0,130,0,620);sheet(80,140,1760,650);c.save();c.beginPath();c.rect(110,170,1700,370);c.clip();c.fillStyle='#7db36a';c.fillRect(110,170,1700,370);c.fillStyle='rgba(255,255,255,.14)';for(let x=-((t*420)%240);x<1900;x+=240)c.fillRect(110+x,170,120,370);c.fillStyle='#fff';c.fillRect(1462,170,12,370);await horse(1,960,170,300,t);await horse(2,905,262,300,t+.3);c.restore();plate('ゴール',1468,215,40,'#fff',RD);tx('ハナ差 4回',430,660,76,RD,'center',cl((t-A(3)-2.4)*3));tx('アタマ差 1回',960,660,76,IK,'center',cl((t-A(3)-.9)*3));tx('クビ差 4回',1490,660,76,IK,'center',cl((t-A(3)-.9)*3));tx('2着 36回のうち、9回が この差',960,752,50,BR,'center',cl((t-A(3)-.9)*3))}
 else{sheet(160,150,1600,640);tx('負けた馬の 共通点は？',960,255,76,IK,'center');['相手が 強くなる馬','休み明けの 馬','逃げ馬'].forEach((s,j)=>{const k=cl((t-A(4)-1.8-j*.9)*3),y=390+j*125;tx(s,420,y,76,IK,'left',k);if(t>A(5)){const q=cl((t-A(5)-j*.3)*3);tx('差が ない',1330,y,68,RD,'center',q)}});await zk(t>A(5)?'lost':'binoculars',1510,530,240)}
},
// 共犯者
async(t,A,i)=>{court(t,t<A(2)?.55:.35);
 if(t<A(2)){for(let j=0;j<5;j++)await sil(['normal','joy','think','megaphone','point'][j],330+j*260,300+Math.abs(j-2)*26,270,'#0f0805',cl((t-.3-j*.1)*3));c.fillStyle='#8a5a38';c.fillRect(0,640,1920,34);c.fillStyle='#6d4329';c.fillRect(0,674,1920,176);if(t<A(1))ot('新しい 証人',960,210,150,'#ffe9b0',cl(t*2));else ot('共犯者が いた',960,210,170,'#ffe9b0',i(1),RD)}
 else if(t<A(6)){sheet(80,60,1760,730);tx('203頭の 勝率（平均）',960,150,60,BR,'center');const k1=(t-A(2)-.4)/1,k2=(t-A(3)-1.8)/1,k3=(t-A(4)-.3)/1;hbar('AI ひとり',41,'#6a7a90',190,k1,{x:640,w:860});if(t>A(3))hbar('＋ みんなの 人気',68,NB,345,k2,{x:640,w:860,z:58});if(t>A(4))hbar('本当の 結果',72,RD,500,k3,{x:640,w:860});if(t>A(5)){tx('みんなの 知恵で、正しい数字に 近づいた',960,740,62,GN,'center',i(5))}else if(t>A(3)&&t<A(4))tx('みんなの 人気 ＝ オッズ',960,740,62,BR,'center',cl((t-A(3)-.6)*3))}
 else{const L=['normal','joy','think','megaphone','point'],k=cl((t-A(6)-1.2)*2);for(let j=0;j<5;j++){const x=330+j*260,y=300+Math.abs(j-2)*26;if(k<1)await sil(L[j],x,y,270,'#0f0805');await zk(L[j],x,y,270,k)}c.fillStyle='#8a5a38';c.fillRect(0,640,1920,34);c.fillStyle='#6d4329';c.fillRect(0,674,1920,176);ot('共犯者は、みんな',960,210,160,'#ffe9b0',cl((t-A(6)-1.2)*3),RD);tx('負けた馬は、人気が分かる 44頭のうち 42頭が 1番人気',960,770,56,'#ffe9b0','center',cl((t-A(6)-2.4)*3))}
},
// 検察の反撃
async(t,A,i)=>{
 if(t<A(2)){court(t,t<A(1)?.25:.62);if(t<A(1)){await man('fire',470,230,330,'#7c1f1c','検察',t);say('では、もうかったのですか？',1180,230,76,cl((t-2)*3),{tail:-1.9,col:RD});robo(1390,560,250,t>2.6?'s':'n',t);stand(1390,740,475)}else{robo(960,430,330,'s',t);stand(960,680,620,'被告 AI');ot('……',1400,330,170,'#fff',cl((t-A(1)-.3)*2))}}
 else if(t<A(4)){desk(t);tag('203頭の 単勝',RD);sheet(120,150,1680,300);tx('買った お金',480,240,54,BR,'center');tx('20,300円',480,370,130,IK,'center',cl((t-A(2)-2)*3));tx('→',960,350,120,IK,'center',cl((t-A(2)-3)*3));tx('戻った お金',1440,240,54,BR,'center');tx(yen(17720*ez((t-A(2)-3.4)/1.4)),1440,370,130,NB,'center',cl((t-A(2)-3.4)*3));sheet(120,490,1680,290,{a:cl((t-A(3))*3)});tx('7割 当てたのに',500,668,88,IK,'center',i(3));stamp('−2,580円',1310,635,136,(t-A(3)-1.4)*3)}
 else if(t<A(6)){desk(t);tag('当たった 146回',RD);sheet(120,150,1680,640);if(t<A(5)){tx('当たったときの 平均の 配当',960,270,64,BR,'center');coin(520,520,170,'100円',GD,1,IK);tx('→',820,555,130,IK,'center',cl((t-A(4)-1)*3));tx('121円',1290,590,260,RD,'center',cl((t-A(4)-1.6)*3))}else{tx('34回は、100円が 100円のまま',960,260,72,RD,'center',i(5));for(let j=0;j<34;j++){const k=cl((t-A(5)-.5-j*.06)*4);coin(300+(j%12)*120,380+Math.floor(j/12)*125,48,'100',GD,k,IK)}}}
 else{desk(t);tag('もうける ために 必要な 数',RD);sheet(120,150,1680,640);hbar('必要',82,RD,260,(t-A(6)-.6)/1,{x:480,w:1000,lab:'82%'});hbar('じっさい',72,NB,420,(t-A(6)-2)/1,{x:480,w:1000});tx('10回に 8回以上、当てないと いけない',960,710,76,RD,'center',cl((t-A(6)-3)*3))}
},
// 複勝なら
async(t,A,i)=>{
 if(t<A(1)){court(t,.3);await man('calc',560,200,360,'#1f3d6b','弁護',t);say('ふ、複勝なら…！',1230,300,96,cl((t-1)*3),{tail:-1.8,col:NB})}
 else if(t<A(2)){desk(t);tag('3着までに 入った 数',NB);sheet(70,150,1780,650);for(let j=0;j<203;j++){const k=cl((t-A(1)-.2-j*.008)*5);coin(119+(j%29+.5)*58,215+Math.floor(j/29)*58,22,'',j<195?GN:RD,k)}tx('195頭',640,750,120,GN,'center',cl((t-A(1)-2)*3));tx('96%',1300,750,120,IK,'center',cl((t-A(1)-4)*3))}
 else if(t<A(4)){desk(t);tag('203頭の 複勝',NB);sheet(160,160,1600,620);tx('20,300円',960,330,130,IK,'center');tx('↓',960,460,100,BR,'center');if(t<A(3)){tx('？',960,690,220,NB,'center',.6+.4*Math.sin(t*5))}else{const k=cl((t-A(3))*2);tx('20,280円',960,690,230,RD,'center',k)}}
 else if(t<A(5)){court(t,.6);ot('203回 買って',960,260,110,'#fff',i(4));ot('−20円',960,570,330,'#ffe9b0',cl((t-A(4)-1.3)*3),RD);robo(290,500,210,'n',t);robo(1630,500,210,'n',t+1)}
 else if(t<A(6)){desk(t);tag('当たった 195頭の 配当',NB);sheet(120,150,1680,640);hbar('100円',152,BR,230,(t-A(5)-.3)/1,{max:170,x:560,w:900,lab:'152頭'});hbar('110円',23,'#b57f1c',390,(t-A(5)-1.2)/.8,{max:170,x:560,w:900,lab:'23頭'});hbar('120円から 上',20,GN,550,(t-A(5)-1.8)/.8,{max:170,x:560,w:900,lab:'20頭',z:56})}
 else{court(t,.5);ot('もうからない。',960,300,150,'#fff',i(6));ot('でも、減らない。',960,500,150,'#ffe9b0',cl((t-A(6)-1.5)*3));await zk('think',840,540,270)}
},
// 判決
async(t,A,i)=>{
 if(t<A(1)){court(t,.45);await man('normal',960,60,230,'#1d1a1a','裁判長',t);box(0,560,1920,290,'#5a3823',1,0);c.fillStyle='#8a5a38';c.fillRect(0,540,1920,30);gavel(560,700,150,hit(t,1.5));ring(560,690,t-1.5);ot('判決',1290,770,210,'#ffe9b0',cl((t-1.5)*4))}
 else if(t<A(3)){court(t,.35);const g=t>A(2);await zk('joy',g?290:770,470,300);banner(g?640:1120,70,660,'無罪',IK,(t-A(1)-2.6)*2);tx('',0,0,10);if(!g){ot('「勝率で うそを ついた」',490,230,76,'#fff',i(1),IK,'center',860);ot('この 罪は…',490,370,76,'#fff',cl((t-A(1)-1.3)*3))}else{ot('勝率は',250,270,100,'#fff');await zk('apology',960,470,300,i(2));banner(1310,70,660,'有罪',RD,(t-A(2)-2.8)*2);ot('もうけは',1672,270,98,'#fff',cl((t-A(2)-1)*3))}}
 else if(t<A(4)){court(t,.4);sheet(450,80,1260,640,{rot:-.006});tx('命令',1080,210,110,IK,'center');c.fillStyle=IK;c.fillRect(600,246,960,6);tx('予想の しかたを、',1080,400,96,IK,'center',i(3));tx('直し 続けること',1080,550,130,RD,'center',cl((t-A(3)-1.6)*3));stamp('確定',1540,640,70,(t-A(3)-3)*3);robo(215,520,210,'n',t)}
 else{desk(t);tag('あとの 話',IK);card(160,150,720,580,'12月5日','高知','87%','3着',(t-A(4)+1)*2);const k=(t-A(4)-2);tx('→',960,470,120,'#ffe9b0','center',cl(k*2));const w=t>A(5);card(1040,150,720,580,'12月20日','高知（同じ馬）','60%','1着',w?.8+(t-A(5))*1.1:Math.min(.79,Math.max(0,k)),{col:GN});if(w&&t>A(5)+1.2){robo(960,690,106,'x',t)}}
},
// まとめ
async(t,A,i,E)=>{if(t>E-9.6){c.fillStyle=BG;c.fillRect(0,0,1920,850);endcard(t,E);return}
 if(t<A(1)){desk(t);tag('裁判の 記録',NB);const L=['はずれ','的中','はずれ','はずれ','的中','はずれ'];for(let j=0;j<6;j++){const k=cl((t-.2-j*.18)*3);sheet(130+(j%3)*570,160+Math.floor(j/3)*320,520,280,{a:k,rot:(j%2-.5)*.03});tx('予想の 記録',390+(j%3)*570,240+Math.floor(j/3)*320,46,BR,'center',k);stamp(L[j],390+(j%3)*570,350+Math.floor(j/3)*320,76,k*(t-.6-j*.18)*3,L[j]=='的中'?GN:RD)}}
 else if(t<A(2)){court(t,.4);ot('目標は、1円でも 増やすこと',960,290,120,'#ffe9b0',i(1));ot('いまは マイナス → 毎週、直す',960,500,92,'#fff',cl((t-A(1)-2.6)*3));robo(960,690,160,'n',t)}
 else if(t<A(4)){desk(t);tag('おぼえて おきたいこと',NB);sheet(160,150,1600,620);tx('勝率60% の 馬',960,250,76,IK,'center');for(let j=0;j<10;j++){const w=j<6;coin(300+j*147,410,60,'',w?GD:RD,1);tx(w?'勝':'負',300+j*147,432,62,'#fff','center')}tx('10回に 4回は、負ける',960,600,104,RD,'center',cl((t-A(2)-2.6)*3));if(t>A(3))tx('1つの レースに、全部を 賭けない',960,720,76,NB,'center',i(3))}
 else if(t<A(6)){court(t,.45);banner(420,90,620,'有罪',RD,(t-A(4)-.8)*2);banner(1500,90,620,'無罪',IK,(t-A(4)-1.8)*2);ot('あなたの',960,250,120,'#fff',i(4));ot('判決は？',960,440,170,'#ffe9b0',i(4));robo(960,620,125,'s',t);if(t>A(5))say('コメントで 教えてください',960,792,54,i(5))}
 else{court(t,.45);sheet(330,170,1260,380);tx('馬券は 20歳から',960,330,110,IK,'center');tx('無理のない 範囲で',960,460,72,BR,'center');await zk('bow',835,570,250)}
}];

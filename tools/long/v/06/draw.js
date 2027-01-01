// 6本目：好きな馬番だけを買い続けたら。EA=2002〜04年、EB=2014〜18年、EC=2023〜26年、Z=3つの合計（どれも100円あたりの戻り、1番から順）
const EA=[70,78,69,64,67,78,67,74,74,72,73,67,71,74,72,76,74,93],EB=[76.5,78,76.5,83.5,72,80.5,77.5,80.5,80,82.6,81.5,81.6,81.8,82.7,74.1,79.2,69,81],EC=[71.9,78.4,61.5,71.7,71.7,74.7,67.2,74.3,67,75.1,72.3,72.9,68,73.8,67,76.8,60.3,65.8],Z=[73.4,78.1,70.3,74.8,70.5,78.2,71.7,77,74.8,77.6,76.7,75.2,75.3,78,71.8,77.8,68,80.1];
const ALL=[...Z.keys()],EV='#4f9dff',OD='#ff6b5e',BC=['#ffd800','#7fdc9a','#ff9f43','#6fb6ff','#ff8fb0'],bc=k=>BC[(k*2+(k>>2))%5],SORT=ALL.slice().sort((a,b)=>Z[b]-Z[a]);
// 抽選の玉。s=中の字
function ball(k,x,y,r,a=1,col,s){if(a<=0||r<=0)return;c.globalAlpha=a;c.fillStyle=col||bc(k);c.beginPath();c.arc(x,y,r,0,7);c.fill();c.fillStyle='#fff';c.beginPath();c.arc(x,y,r*.7,0,7);c.fill();c.globalAlpha=1;tx(s==null?k+1:s,x,y+r*.32,Math.round(r*.9),BG,'center',a,r*1.3)}
// 数直線。lo〜hi円、avg=平均
const AX=(v,lo,hi)=>160+(v-lo)/(hi-lo)*1600,Y0=742;
function axis(lo,hi,st,avg,a=1,lab='平均'){line([[110,Y0],[1810,Y0]],G,5);for(let v=lo;v<=hi;v+=st){line([[AX(v,lo,hi),Y0],[AX(v,lo,hi),Y0+14]],G,4);tx(v+'円',AX(v,lo,hi),Y0+58,40,G,'center')}if(avg&&a>0){const x=AX(avg,lo,hi);c.globalAlpha=a;line([[x,190],[x,Y0]],W,4,[14,12]);c.globalAlpha=1;tx(`${lab} ${Math.round(avg)}円`,x,172,44,W,'center',a)}}
// 重ならないように積む。返り値=[x,y]の配列
function swarm(V,lo,hi,r,order=ALL){const P=[];order.forEach(k=>{const x=AX(V[k],lo,hi);let L=0;while(order.some(j=>P[j]&&P[j][2]==L&&Math.abs(P[j][0]-x)<r*2))L++;P[k]=[x,Y0-r-4-L*r*2,L]});return P}
const mix=(p,q,k)=>[p[0]+(q[0]-p[0])*k,p[1]+(q[1]-p[1])*k],R1=36,SA=swarm(EA,60,95,R1),SB=swarm(EB,60,95,R1),SC3=swarm(EC,60,95,R1),RZ=44,SZ=swarm(Z,66,82,RZ);
const big=(k,x,y,r,a,l,v,col=Y)=>{ball(k,x,y,r,a);tx(l,x+r+50,y-r*.15,64,W,'left',a);tx(v,x+r+50,y+r*.95,150,col,'left',a)};
// 5〜7章：発表。L=[[馬番,時刻,ひとこと]]、done=前の章までに出た番号
function open(t,L,done){head('100円が、何円で戻ったか','3つの時代の合計');axis(66,82,2,75);ALL.forEach(k=>{const e=L.find(z=>z[0]==k+1),a=done>k?1:e?ez((t-e[1]-.5)/.5):0;if(a>0)ball(k,SZ[k][0],-60+(SZ[k][1]+60)*a,RZ,1)});const q=L.filter(z=>t>=z[1]).at(-1);if(q){const k=q[0]-1,a=ez((t-q[1])/.3),v=ez((t-(q[3]??q[1]+.9))/.3);box(70,190,800,270,'rgba(23,35,58,.95)',a,24);ball(k,210,325,112,a);tx(q[2]||q[0]+'番',350,290,q[2]&&q[2].length>6?60:72,W,'left',a,500);tx(Math.round(Z[k])+'円',350,425,140,Y,'left',v)}}
const pair=(l,e,o,x,y,w,a)=>{tx(l,x,y,50,W,'left',a);[[e,EV,'偶数'],[o,OD,'奇数']].forEach(([v,col,n],k)=>{const yy=y+16+k*68;bar(x+150,yy,w,60,CARD,a);bar(x+150,yy,w*v/100*a,60,col);tx(n,x+10,yy+47,46,col,'left',a);tx(v.toFixed(1)+'円',x+150+w*v/100*a+20,yy+48,50,W,'left',a)})};
const D=[
async(t,A,i)=>{
 if(t<A(1)){ALL.forEach(k=>{const s=t*.9+k*1.7;ball(k,140+k*97+30*Math.sin(s),560+210*Math.sin(s*1.3+k),56,.55)});dark(.25);tb('あなたの好きな番号は？',960,330,140,W,'center',i(0))}
 else if(t<A(2)){[['誕生日',6],['ラッキーナンバー',2],['なんとなく好き',17]].forEach(([n,k],j)=>{const a=ez((t-A(1)-j*1.1)/.4);box(90+j*590,180+40*(1-a),560,540,CARD,a,24);ball(k,370+j*590,410+40*(1-a),150,a);tx(n,370+j*590,660+40*(1-a),64,W,'center',a,520)})}
 else if(t<A(3)){await run3d(t,200);dark(.4);tb('その番号だけを',960,360,130,W,'center',i(2));tb('ずっと買い続けたら？',960,570,160,Y,'center',ez((t-A(2)-1.4)/.4))}
 else if(t<A(4)){tx('1番から18番まで、全部',960,210,100,W,'center',i(3));ALL.forEach(k=>ball(k,200+(k%9)*190,420+(k>8?200:0),84,ez((t-A(3)-.2-k*.08)/.3)))}
 else if(t<A(5)){head('調べた、3つの時代');const X=y=>120+(y-2002)*66;line([[120,560],[1800,560]],G,6);for(let y=2002;y<=2026;y+=4)tx(y+'年',X(y)+30,640,40,G,'center');[[2002,2005,'3年',0],[2014,2019,'5年',.5],[2023.85,2026.85,'3年',1]].forEach(([p,q,l,d],k)=>{const a=ez((t-A(4)-d)/.4);bar(X(p),500,(X(q)-X(p))*a,120,BC[k]);tx(l,(X(p)+X(q))/2,585,70,BG,'center',a)});tx('およそ 37,000レース',960,330,150,Y,'center',ez((t-A(4)-1.5)/.4))}
 else if(t<A(7)){head('成績の良かった順');const u=t>A(6);ALL.forEach(k=>{const hi=k<6||k>11,a=hi?1:.3;ball(k,100+k*101,450,46,a,k<6?Y:k>11?R:MID,'？')});[[0,'上から6つ',Y,A(5)+1.6],[12,'下から6つ',R,A(5)+2.8]].forEach(([s,l,col,at])=>{const a=ez((t-at)/.4);c.strokeStyle=col;c.lineWidth=7;c.globalAlpha=a;c.beginPath();c.roundRect(44+s*101,370,614,160,24);c.stroke();c.globalAlpha=1;tx(l,352+s*101,345,70,col,'center',a)});if(u)tx('はっきりした、共通点',960,720,140,W,'center',i(6))}
 else{const h=Math.floor(t*7)%18;ball(h,500,420,260,1);tx('あなたの番号は',820,360,100,W,'left',i(7));tx('何位？',820,590,210,Y,'left',ez((t-A(7)-.6)/.4))}},
async(t,A,i)=>{
 if(t<A(1)){box(560,330,800,460,'#8a5a34',1,30);box(600,370,720,380,'#a06b40',1,20);box(760,320,400,60,BG,1,30);tx('抽選',960,600,150,W,'center');ALL.slice(0,7).forEach(k=>{const u=(t*.55+k*.29)%1;ball([3,10,6,0,15,8,12][k],960+(k-3)*190*u,350-420*u*(1.55-u)*1.25+(u>.9?0:0),58,u<.06?u/.06:1)})}
 else if(t<A(2)){for(let k=0;k<6;k++){const a=ez((t-A(1)-.5-k*.3)/.4),x=60+k*305;await horse(k%3,x,470,210,t+k*.2);ball([11,4,15,0,7,2][k],x+170,120+230*a,64,a)}tx('強い馬も、弱い馬も',960,800,80,W,'center',i(1))}
 else if(t<A(3)){head('抽選で決まるなら');ALL.forEach(k=>{const a=ez((t-A(2)-k*.04)/.4);bar(74+k*100,640-330*a,72,330*a,MID);ball(k,110+k*100,720,40,1)});tx('本当なら、どれも同じはず',960,250,100,Y,'center',ez((t-A(2)-1.4)/.4))}
 else if(t<A(4)){head('毎レース、同じ番号を100円ずつ');for(let k=0;k<18;k++){const a=ez((t-A(3)-.3-k*.16)/.25);ticket(90+(k%6)*296,170+Math.floor(k/6)*215,270,190,'単勝 7番',0,a)}}
 else if(t<A(5)){coin(520,430,210,'100円','#dfe5ee',1);tx('→',960,500,170,G,'center',i(4));const a=ez((t-A(4)-2.2)/.4);coin(1400,430,185,'75円',Y,a);tx('全部の番号の平均',1400,720,64,G,'center',a)}
 else{head('100円が、何円で戻ったか');const X=v=>150+(v-60)*38.6;line([[110,560],[1810,560]],G,6);for(const v of[60,70,80,90,100]){line([[X(v),560],[X(v),580]],G,4);tx(v+'円',X(v),640,50,v==100?W:G,'center')}
  if(t>A(6)&&t<A(7)){bar(X(75),260,X(100)-X(75),300,'#1f4a3a',i(6));bar(110,260,X(75)-110,300,'#4a2630',i(6));tx('良いほう',(X(75)+X(100))/2,440,90,GR,'center',i(6));tx('悪いほう',(110+X(75))/2,440,90,R,'center',ez((t-A(6)-1.6)/.4))}
  line([[X(75),230],[X(75),560]],W,6,[14,12]);tx('平均 75円',X(75),210,64,Y,'center',1);
  if(t>A(7)){const a=i(7);line([[X(100),330],[X(100),560]],R,8);tx('100円',X(100)-10,300,80,R,'right',a);tx('超えた番号は 0',X(100)-20,760,90,R,'right',t<A(8)?a:0)}
  if(t>A(8))ALL.forEach(k=>{const a=ez((t-A(8)-k*.05)/.4);ball(k,X(Z[k]),-50+(510+50-(k%4)*58)*a,28,1,null,'？')})}},
async(t,A,i)=>{
 if(t<A(2)||t>=A(4)&&t<A(5)){head('2002〜2004年','100円が、何円で戻ったか');axis(60,95,5,71.5,i(0));const f=t<A(1)?-1:t<A(2)?3:17;ALL.slice().sort((a,b)=>SA[a][2]-SA[b][2]).forEach((k,j)=>{const a=ez((t-.7-j*.06)/.4);if(a>0)ball(k,SA[k][0],-60+(SA[k][1]+60)*a,k==f?R1*1.25:R1,f<0||k==f?1:.3)});if(f>=0){const a=ez((t-A(f==3?1:4)-1)/.4),l=f==3;tx(l?'いちばん悪い':'いちばん良い',l?100:1800,l?270:420,64,W,l?'left':'right',a);tx((f+1)+'番 '+EA[f]+'円',l?100:1800,l?410:570,130,l?R:Y,l?'left':'right',a)}}
 else if(t<A(3)){ball(3,560,420,260,1,'#6b2b33');tx('4',560,0,1,W);tx('縁起が',940,380,150,W,'left',i(2));tx('悪い？',940,590,190,R,'left',ez((t-A(2)-.6)/.4))}
 else if(t<A(4)){await zk('think',120,190,560);tx('なるほど',1270,400,140,W,'center',i(3));tx('やっぱり？',1270,610,170,Y,'center',ez((t-A(3)-.7)/.4))}
 else if(t<A(6)){[[3,'避ける','×',R,0],[17,'買う','○',Y,1.4]].forEach(([k,l,m,col,d],j)=>{const a=ez((t-A(5)-d)/.4);box(110+j*870,170,830,560,CARD,a,30);ball(k,340+j*870,450,170,a);tx(m,720+j*870,470,260,col,'center',a);tx(l,720+j*870,640,90,W,'center',a)})}
 else{await run3d(t,500);dark(.5);tb('次の時代で',960,370,140,W,'center',i(6));tb('確かめてみる',960,590,170,Y,'center',ez((t-A(6)-.8)/.4))}},
async(t,A,i)=>{
 if(t<A(8)){const two=t>=A(5),k1=ez((t-A(0)-1)/1.4),k2=ez((t-A(5)-1.2)/1.5),hide=t<A(2)||two&&t<A(6),hot=hide?[]:t<A(4)?[3]:t<A(5)?[17]:t<A(7)?[1]:[3,17],av=two?79.2+(71.3-79.2)*k2:71.5+(79.2-71.5)*k1;head(two?'2023年11月〜2026年10月':'2014〜2018年','100円が、何円で戻ったか');axis(60,95,5,av,1);
  ALL.forEach(k=>{const p=two?mix(SB[k],SC3[k],k2):mix(SA[k],SB[k],k1),h=hot.includes(k);ball(k,p[0],p[1],h?R1*1.25:R1,hot.length&&!h?.28:1,null,hide&&(two?t>A(5)+.8:t>A(0)+.6)?'？':null)});
  const arc=(k,from,to,col,at,l)=>{const a=ez((t-at)/.8);if(a<=0)return;const p=from[k],q=to[k],x=p[0]+(q[0]-p[0])*a,P=[];for(let u=0;u<=a;u+=.05)P.push([p[0]+(q[0]-p[0])*u,300-90*Math.sin(Math.PI*u)+40]);line(P,col,10,[22,16]);tx(l,(p[0]+q[0])/2+(k==3?-170:60),250,80,col,'center',ez((t-at-.5)/.4))};
  if(t>A(3)&&t<A(4))arc(3,SA,SB,Y,A(3)+.2,'最下位 → 1位');if(t>A(4)&&t<A(5))arc(17,SA,SB,R,A(4)+.2,'1位 → 7位');
  if(t>A(2)&&t<A(3))tx('4番！',1740,560,170,Y,'right',i(2));if(t>A(3)&&t<A(4))tx('84円',1800,600,110,Y,'right',ez((t-A(3)-2)/.4));
  if(t>A(6)&&t<A(7)){tx('1位　2番',1800,420,110,Y,'right',i(6));tx('78円',1800,550,110,W,'right',ez((t-A(6)-.8)/.4))}
  if(t>A(7)){tx('4番　10位',1800,420,100,W,'right',i(7));tx('18番　16位',1800,550,100,R,'right',ez((t-A(7)-1.5)/.4))}}
 else{head('それぞれの時代の1位');[['2002〜2004年',17,'93円'],['2014〜2018年',3,'84円'],['2023〜2026年',1,'78円']].forEach(([l,k,v],j)=>{const a=ez((t-A(8)-j*.5)/.4);box(90+j*590,160,560,500,CARD,a,24);tx(l,370+j*590,240,60,G,'center',a);ball(k,370+j*590,400,125,a);tx(v,370+j*590,625,90,Y,'center',a)});if(t>A(9))tx('良い番号は、入れ替わる',960,790,110,R,'center',i(9))}},
async(t,A,i)=>{
 if(t<A(2)){await zk(t<A(1)?'question':'surprise',110,190,560);tx(t<A(1)?'なぜ':'理由は',1280,t<A(1)?380:300,140,W,'center',i(t<A(1)?0:1));tx(t<A(1)?'入れ替わる？':'大穴',1280,620,t<A(1)?170:260,Y,'center',ez((t-A(t<A(1)?0:1)-.5)/.4))}
 else if(t<A(4)||t>=A(5)&&t<A(8)){const N=87,px=k=>95+(k%N)*20.1,py=k=>185+Math.floor(k/N)*21,n=Math.min(DATA.n,Math.floor((t-A(2)-.4)/2.6*DATA.n)),top=DATA.w.filter(w=>w[1]>2e4);head('芝のレースの 16番','最近3年、1,983回');
  c.fillStyle='#2f4060';for(let k=0;k<n;k++)c.fillRect(px(k),py(k),14,14);c.fillStyle='#fff';DATA.w.forEach(([k])=>{if(k<n)c.fillRect(px(k)-1,py(k)-1,16,16)});
  const q=t>A(5),off=t>A(7);if(q){dark(.45,690);top.forEach(([k,v],j)=>{const a=ez((t-A(5)-.8-j*.4)/.4),r=54*a;c.globalAlpha=off?.35:1;c.fillStyle=Y;c.beginPath();c.arc(px(k)+7,py(k)+7,r,0,7);c.fill();c.globalAlpha=1;if(t>A(6)){const s=j?1:-1;tb((v/100).toFixed(1)+'倍',Math.min(1660,px(k)+(s<0?-20:60)),py(k)+(s<0?-70:140),110,off?G:Y,'center',ez((t-A(6)-(s<0?1.6:0))/.4))}if(off){line([[px(k)-45,py(k)-45],[px(k)+59,py(k)+59]],R,12);line([[px(k)+59,py(k)-45],[px(k)-45,py(k)+59]],R,12)}})}
  if(t>A(3))tx(off?'100円 → 77.6円':'100円 → 102.7円',960,800,110,off?R:Y,'center',off?i(7):q?1:ez((t-A(3)-1.6)/.4))}
 else if(t<A(5)){head('100円が、何円で戻ったか（最近3年）');const T=[78.2,83.2,54.7,81.8,74.5,72.7,70.5,78.1,58.6,66.1,55.3,80.5,52.7,67,66.4,102.7,60.3,65.8],U=[65.1,73.2,68.9,60.8,68.6,76.8,63.6,70.2,75.5,83.7,87.9,66.2,80.8,79.3,67.5,53.7];T.concat(U).forEach((v,k)=>{const d=k>17,h=v*4.6*ez((t-A(4)-k*.02)/.5),x=110+k*50+(d?26:0);bar(x,720-h,40,h,v>100?Y:d?'#8a6a48':'#3f8f63');tx(d?k-17:k+1,x+20,760,26,G,'center')});line([[90,260],[1840,260]],W,4,[14,12]);tx('100円',1840,244,44,W,'right');tx('芝',560,815,50,'#62c28c','center');tx('ダート',1430,815,50,'#c79a6b','center');tx('プラスは、1つだけ',1010,190,84,Y,'left',ez((t-A(4)-2)/.4))}
 else if(t<A(9)){await run3d(t,330);dark(.5);tb('たった2頭で',960,370,140,W,'center',i(8));tb('良い番号が、生まれる',960,590,160,Y,'center',ez((t-A(8)-1)/.4))}
 else{head('だから、3つの時代をまとめる');[['10,364',0],['16,657',1],['10,334',2]].forEach(([v,k])=>{const a=ez((t-A(9)-.3-k*.35)/.4);coin(330+k*630,370,170,v,BC[k],a)});tx('＋',645,410,120,W,'center');tx('＋',1275,410,120,W,'center');tx('およそ 37,000レース',960,730,140,Y,'center',ez((t-A(9)-1.7)/.4))}},
async(t,A,i)=>{
 if(t<A(7)){open(t,[1,2,3,4,5,6].map(n=>[n,A(n)]),0);if(t<A(1))tx('発表します',470,360,120,Y,'center',i(0))}
 else{head('100円が、何円で戻ったか','3つの時代の合計');axis(66,82,2,75);const hi=t<A(8);ALL.slice(0,6).forEach(k=>ball(k,SZ[k][0],SZ[k][1],RZ,1));if(hi){[[1,5,'高い',Y],[2,4,'低い',R]].forEach(([p,q,l,col],j)=>{const a=ez((t-A(7)-j*1.6)/.4),x=(SZ[p][0]+SZ[q][0])/2;c.strokeStyle=col;c.lineWidth=8;c.globalAlpha=a;c.beginPath();c.roundRect(x-84,Y0-196,168,196,24);c.stroke();c.globalAlpha=1;tx(l,x,Y0-225,80,col,'center',a)})}else{tx('内側だから良い',960,330,120,W,'center',i(8));tx('とは言えない',960,480,120,Y,'center',ez((t-A(8)-1)/.4))}}},
async(t,A,i)=>{
 if(t<A(4)||t>=A(5))open(t,[[7,A(0),'ラッキーセブン',A(1)],[8,A(3),'末広がりの8番'],[9,A(5)],[10,A(6)],[11,A(7)],[12,A(8)]],6);
 if(t>A(2)&&t<A(3)){box(70,190,800,270,CARD,1,24);ball(6,210,325,112);tx('7番〜12番の中で',350,290,58,W,'left',i(2));tx('いちばん低い',350,410,84,R,'left',i(2))}
 if(t>A(4)&&t<A(5)){head('1着になった割合だけなら','3つの時代の合計');[[3,'1位　7.7%',0],[7,'2位　7.6%',1.6]].forEach(([k,l,d],j)=>{const a=ez((t-A(4)-.4-d)/.4);ball(k,480,340+j*270,115,a);tx(l,680,390+j*270,150,j?W:Y,'left',a)})}},
async(t,A,i)=>{
 if(t<A(5)||t>=A(6)&&t<A(8)){open(t,[[13,A(0),'不吉と言われる13番',A(1)],[14,A(2)],[15,A(3)],[16,A(4)],[17,A(6)],[18,A(7)]],12)}
 else if(t<A(6)){head('1レースに走れる頭数');[['芝','18頭まで',GR],['ダート','16頭まで','#c79a6b']].forEach(([n,v,col],j)=>{const a=ez((t-A(5)-.3-j*.8)/.4);box(150+j*840,220,780,420,CARD,a,30);tx(n,540+j*840,360,110,col,'center',a);tx(v,540+j*840,560,140,W,'center',a)})}
 else{head('走った回数');[[0,37179],[17,2989]].forEach(([k,v],j)=>{const a=ez((t-A(8)-.2-j*1.2)/.7),y=230+j*270;ball(k,190,y+90,90,1);bar(320,y+20,1380*v/37179*a,140,j?R:MID);tx(num(v)+'回',j?320+1380*v/37179+40:360,y+120,100,j?R:BG,'left',a)});tx('およそ 12分の1',960,800,100,Y,'center',ez((t-A(8)-3)/.4))}},
async(t,A,i)=>{
 if(t<A(8)){head('成績の良い順','100円が、何円で戻ったか');const up=t>A(3),dn=t>A(6),foc=t<A(1)?0:t<A(4)?1:t<A(7)?2:3;
  SORT.forEach((k,r)=>{const u=ez((t-A(0)-.9-r*.07)/.8),p=mix(SZ[k],[100+r*101,420],u),on=foc==0||foc==3||(foc==1?r<6:r>11),n=foc==1&&r<6?ez((t-A(1)-.2-r*.75)/.3):foc==2&&r>11?ez((t-A(5)-.1-(17-r)*.85)/.3):foc==2&&r<6?1:0,col=r<6&&up||r>11&&dn?(k%2?EV:OD):null,sh=foc==0?1:foc==3?1:foc==1?(r<6?n:0):r<6?1:r>11?n:0;ball(k,p[0],p[1]-(on&&sh&&foc?12:0),46,on?1:r<6&&foc==2?.55:.25,col,foc&&!(sh>0)&&(r<6||r>11)?'？':null);if(u>=1)tx(Math.round(Z[k])+'円',p[0],510,38,on?W:G,'center',foc&&!(sh>0)?0:on?1:.4)});
  if(foc==0)tx('← 良い',60,620,60,Y,'left',ez((t-A(0)-2)/.4)),tx('悪い →',1860,620,60,R,'right',ez((t-A(0)-2)/.4));
  if(t>A(2)&&t<A(3)){tx('お気づきでしょうか',960,720,130,W,'center',i(2))}
  if(up&&t<A(4))tx('全部、偶数',400,710,130,EV,'center',i(3));if(t>A(4)){tx('偶数',352,640,90,EV,'center')}if(t>A(4)&&t<A(5))tx('下から6つは？',1560,690,90,W,'center',i(4));if(dn)t<A(7)?tx('全部、奇数',1520,710,130,OD,'center',i(6)):tx('奇数',1564,640,90,OD,'center');
  if(t>A(7)){tx('偶然なら、およそ 2,400回に1回',960,780,104,Y,'center',ez((t-A(7)-1.4)/.4))}}
 else{head('100円が、何円で戻ったか','3つの時代の合計');[['偶数',77,EV,'2 4 6 8 10 …'],['奇数',73,OD,'1 3 5 7 9 …']].forEach(([n,v,col,s],j)=>{const a=ez((t-A(8)-.2-j*2)/.4);box(100+j*880,190,840,520,CARD,a,30);tx(n,520+j*880,320,110,col,'center',a);tx(v+'円',520+j*880,540,230,W,'center',a);tx(s,520+j*880,655,60,G,'center',a)})}},
async(t,A,i)=>{
 if(t<A(1)){await zk('question',110,190,560);tx('これも',1270,390,140,W,'center',i(0));tx('たまたま？',1270,610,180,Y,'center',ez((t-A(0)-.6)/.4))}
 else if(t<A(7)){const S=[['2002〜2004年','さっきの時代 1','73','70',A(2)+.6],['2014〜2018年','さっきの時代 2','81','77',A(2)+1.2],['2023〜2026年','さっきの時代 3','74.5','68.2',A(2)+1.8],['2001〜2025年','芝とダート全部','75.6','68.5',A(4)+.4],['5年分','2015年に公開','76','67',A(5)+.3],['2016〜2025年','33,290レース','76.7','68.4',A(6)+.3]];tx('偶数',1010,110,64,EV,'center');tx('奇数',1420,110,64,OD,'center');S.forEach(([l,s,e,o,at],k)=>{const a=ez((t-at)/.4),y=140+k*112;box(80,y,1760,100,CARD,1,14);tx(k+1,130,y+68,48,G,'center');if(a<=0)return;tx(l,180,y+68,54,W,'left',a);tx(s,560,y+66,38,G,'left',a,260);const w=t>(k<3?A(3):at+1.2);box(860,y+8,300,84,EV,w?1:0,12);tx(e+'円',1010,y+70,60,w?BG:W,'center',a);tx(o+'円',1420,y+70,60,w?G:W,'center',a);tx('偶数の勝ち',1690,y+67,48,Y,'center',w?ez((t-(k<3?A(3)+k*.2:at+1.2))/.3):0)});}
 else if(t<A(8)){tx('偶数の',960,210,100,EV,'center',i(7));tx('6勝 0敗',960,500,260,Y,'center',i(7));for(let k=0;k<6;k++){const a=ez((t-A(7)-.3-k*.12)/.3);c.strokeStyle=EV;c.lineWidth=16;c.globalAlpha=a;c.beginPath();c.arc(510+k*180,680,58,0,7);c.stroke();c.globalAlpha=1}}
 else{head('20年以上、変わらない');[['いちばん良い番号','18番 → 4番 → 2番','入れ替わる',R],['偶数と奇数の差','偶数が上 → 偶数が上 → 偶数が上','変わらない',Y]].forEach(([n,v,r,col],j)=>{const a=ez((t-A(8)-.2-j*2)/.4);box(100,180+j*310,1720,280,CARD,a,24);tx(n,150,265+j*310,54,G,'left',a);tx(v,150,385+j*310,j?66:96,W,'left',a,1100);tx(r,1540,360+j*310,90,col,'center',a)})}},
async(t,A,i)=>{
 if(t<A(1)){await zk('think',110,190,560);tx('なぜ',1270,390,150,W,'center',i(0));tx('偶数？',1270,620,210,EV,'center',ez((t-A(0)-.5)/.4))}
 else if(t<A(7)){const gx=k=>165+k*106,In=k=>k==15?A(5)+.9:k%2?A(4)+.5+(k>>1)*.25:k<8?A(3)+(k>>1)*(A(4)-A(3)-.4)/4:A(4)-.5+((k-8)>>1)*.15;head('ゲートに入る順番（上から見た図）');
  for(let k=0;k<=16;k++)bar(gx(k)-57,330,8,300,G);ALL.slice(0,16).forEach(k=>{const a=ez((t-In(k))/.7),col=k%2?EV:OD,w=cl((Math.min(t,A(7))-In(k)-.5)/(A(7)-A(3)));bar(gx(k)-46,330,92,10,W);ball(k,gx(k),760-(760-480)*a,42,t>A(2)||t>A(1)?1:0,col);if(w>0)bar(gx(k)-26,318-140*w,52,140*w,col)});
  if(t>A(3))tx('棒は、待っている時間',1820,168,40,G,'right',ez((t-A(3)-1)/.4));if(t>A(2)&&t<A(3))tx('奇数が、先',960,290,120,OD,'center',i(2));
  if(t>A(6)){box(420,660,1080,150,'rgba(13,22,38,.94)',i(6),24);tx('奇数は、長く待つ',960,765,110,OD,'center',i(6))}}
 else if(t<A(9)){head('スタートで出遅れた割合');[['奇数',17.6,OD,0],['偶数',15.6,EV,2.1]].forEach(([n,v,col,d],j)=>{const a=ez((t-A(7)-1.8-d)/.5),y=200+j*290;tx(n,100,y+150,110,col,'left');bar(360,y+30,1100,170,CARD);bar(360,y+30,1100*v/20*a,170,col);tx(v.toFixed(1)+'%',1500,y+155,112,W,'left',a)});if(t>A(8))tx('待たされるほど、遅れやすい？',960,815,84,Y,'center',i(8))}
 else{await run3d(t,20);dark(.55);tb('番号は、くじ引き',960,360,140,W,'center',i(9));tb('待つ時間は、平等じゃない',960,590,140,Y,'center',ez((t-A(9)-1.6)/.4))}},
async(t,A,i)=>{
 if(t<A(1)){tx('ただし、クセがある',960,470,170,Y,'center',i(0))}
 else if(t<A(6)){head('100円が、何円で戻ったか','2016〜2025年の公開集計');pair('1番人気',79.1,78.9,90,195,1200,ez((t-A(1)-.5)/.5));if(t>A(3))pair('2〜7番人気',81.5,77.1,90,417,1200,ez((t-A(3)-.3)/.5));if(t>A(5))pair('8番人気より下',72.2,59.3,90,639,1200,ez((t-A(5)-.1)/.5));else if(t>A(4))tx('8番人気より下では？',90,660,64,W,'left',i(4));[['差なし',G,A(2),302],['4.4円の差',Y,A(3)+1.6,524],['12.9円の差',R,A(5)+1.8,746]].forEach(([l,col,at,y])=>tx(l,1835,y,68,col,'right',ez((t-at)/.4)))}
 else if(t<A(7)){await run3d(t,620);dark(.5);tb('人気のない馬ほど',960,370,130,W,'center',i(6));tb('番号で差がつく',960,590,170,Y,'center',ez((t-A(6)-1.1)/.4))}
 else{head('スタートで遅れると');const u=cl((t-A(7)-.4)/4.5);for(const[y,l,x1,d]of[[230,'ふつうにスタート',1500,0],[520,'出遅れ',1050,.16]]){tx(l,100,y+10,60,d?R:W,'left');line([[100,y+240],[1820,y+240]],LINE,4);const v=cl((u-d)/(1-d));await horse(d?1:0,90+(x1-90)*v,y+40,200,v>0&&u<1?t:null)}tx('取り返せない？',1820,838,84,R,'right',ez((t-A(7)-3)/.4))}},
async(t,A,i,E)=>{
 if(t<A(2)){SORT.forEach((k,r)=>ball(k,100+r*101,250,46,ez((t-r*.04)/.3),k%2?EV:OD));tx('良い番号は、時代で変わる',960,500,110,W,'center',i(1));tx('でも、偶数は少しマシ',960,690,140,EV,'center',ez((t-A(1)-2.4)/.4));if(t<A(1))tx('まとめ',960,590,200,W,'center',i(0))}
 else if(t<A(4)){head('偶数を全部買っても');coin(520,400,190,'100円','#dfe5ee',1);tx('→',960,470,170,G,'center',1);coin(1400,400,170,'77円',EV,ez((t-A(2)-2)/.4),W);if(t>A(3))tx('番号だけで、プラスは無い',960,760,120,R,'center',i(3))}
 else if(t<A(6)){await art('ban-horses.jpg',(t-A(4))/14,.5);dark(.6);tb('競馬全頭ログ',960,300,170,Y,'center',i(4));tb('番号ではなく、馬を見る',960,500,120,W,'center',ez((t-A(4)-2.2)/.4));tb('全部の馬を採点・全部公開',960,690,96,W,'center',i(5))}
 else if(t<A(8)){await zk('thumbsup',60,190,560);tx('目標',1270,300,70,G,'center',i(6));tx('1円でも増やす',1270,490,140,Y,'center',ez((t-A(6)-1.6)/.4));tx('リンクは説明欄',1270,670,80,W,'center',i(7))}
 else if(t<A(10)){tx('あなたの好きな番号は',960,190,90,W,'center',i(8));[['偶数',EV,1],['奇数',OD,6]].forEach(([n,col,k],j)=>{const a=ez((t-A(8)-1.2-j*1.1)/.4);box(150+j*840,260,780,380,col,a,30);ball(k,360+j*840,450,110,a,'#fff');tx(n,690+j*840,500,150,BG,'center',a)});tx('番号と理由を、コメントで',960,780,90,Y,'center',i(9))}
 else if(t<E-9){tx('馬券は20歳になってから',960,430,120,W,'center',i(10));tx('この動画は馬券をすすめるものではありません',960,590,60,G,'center',i(10))}
 else endcard(t,E)}
];

// 11本目：何頭立てがいちばん荒れる？ 見せ方は「クイズ番組」（全5問、考える時間つき）
const INK='#1b2140',SUN='#ffd23c',RD='#ff4f4f',BL='#2f86ff',GN='#1fb573',PU='#9457ff',PP='#fffaf0',GY='#8b92a8',LC=[RD,BL,GN,PU],AB='ABCD';
const wd=(s,z)=>{c.font=z+'px N';return c.measureText(s).width},fit=(s,z,mw)=>{const w=wd(s,z);return mw&&w>mw?Math.floor(z*mw/w):z};
const HUE=[['#ffd447','#ffe07a'],['#58cdb4','#7cdcc8'],['#ff93ae','#ffb0c4'],['#63baff','#8bcbff'],['#ffa641','#ffbb6c'],['#ad93ff','#c2aeff'],['#2b3363','#353f78'],['#3a2259','#472c6b']];
function sun(t,h=0){const[a,b]=HUE[h];c.fillStyle=a;c.fillRect(0,0,1920,850);c.save();c.beginPath();c.rect(0,0,1920,850);c.clip();c.translate(960,470);c.rotate(t*.05);c.fillStyle=b;for(let j=0;j<14;j++){c.rotate(Math.PI/7);c.beginPath();c.moveTo(0,0);c.lineTo(1500,-165);c.lineTo(1500,165);c.fill()}c.restore()}
function card(x,y,w,h,f=PP,{a=1,r=28,sh=12,lw=8}={}){if(a<=0)return;box(x-lw+sh,y-lw+sh,w+lw*2,h+lw*2,INK,a*.55,r+lw);box(x-lw,y-lw,w+lw*2,h+lw*2,INK,a,r+lw);box(x,y,w,h,f,a,r)}
// ふちどりの字。k=0〜1で、少し大きいところから出る
function ot(s,x,y,z,col='#fff',{al='center',k=1,st=INK,lw=.2,mw}={}){if(k<=0)return;z=fit(s,z,mw)*(1.35-.35*ez(k));c.save();c.globalAlpha=cl(k*3);c.font=z+'px N';c.textAlign=al;c.lineJoin='round';c.lineWidth=z*lw;c.strokeStyle=st;c.strokeText(s,x,y);c.fillStyle=col;c.fillText(s,x,y);c.restore()}
function badge(s,x,y,r,col,a=1){if(a<=0)return;c.globalAlpha=a;c.fillStyle=INK;c.beginPath();c.arc(x,y,r+7,0,7);c.fill();c.fillStyle=col;c.beginPath();c.arc(x,y,r,0,7);c.fill();c.globalAlpha=1;tx(s,x,y+r*.43,r*1.2,W,'center',a)}
function maru(x,y,r,k,w=34){if(k<=0)return;for(const[lw,col]of[[w+16,'#fff'],[w,'#ff2f3f']]){c.strokeStyle=col;c.lineWidth=lw;c.lineCap='round';c.beginPath();c.arc(x,y,r,-1.9,-1.9+6.283*ez(k));c.stroke()}}
function batu(x,y,r,k,w=34,col='#2f6bff'){if(k<=0)return;for(const[lw,cc]of[[w+16,'#fff'],[w,col]]){const q=cl(k*2),p=cl(k*2-1);line([[x-r,y-r],[x-r+2*r*q,y-r+2*r*q]],cc,lw);if(p>0)line([[x+r,y-r],[x+r-2*r*p,y-r+2*r*p]],cc,lw)}}
const rnd=j=>{const v=Math.sin(j*127.1+3.7)*43758.5;return v-Math.floor(v)};
function paper(t,n=60){if(t<0)return;for(let j=0;j<n;j++){const x=rnd(j)*1920+Math.sin(t*2+j)*30,y=-60+((rnd(j+99)*900+t*(260+rnd(j+50)*240))%960);if(y>836)continue;c.save();c.translate(x,y);c.rotate(t*3+j);c.fillStyle=['#ff4f4f','#2f86ff','#1fb573','#9457ff','#fff'][j%5];c.fillRect(-11,-7,22,14);c.restore()}}
// 馬の顔
const HC=['#a9653a','#5f4030','#bcc2cd','#d08a47'];
function face(x,y,r,j=0,a=1){if(a<=0||r<=0)return;c.save();c.globalAlpha=a;c.translate(x,y);c.scale(r/50,r/50);c.lineWidth=5;c.strokeStyle=INK;c.lineJoin='round';const col=HC[j%4];
 for(const s of[-1,1]){c.fillStyle=col;c.beginPath();c.moveTo(s*12,-38);c.lineTo(s*30,-64);c.lineTo(s*35,-28);c.closePath();c.fill();c.stroke()}
 c.fillStyle=col;c.beginPath();c.moveTo(-35,-30);c.quadraticCurveTo(0,-58,35,-30);c.quadraticCurveTo(38,6,25,38);c.quadraticCurveTo(0,64,-25,38);c.quadraticCurveTo(-38,6,-35,-30);c.fill();c.stroke();
 c.fillStyle='#fff';c.beginPath();c.moveTo(0,-30);c.lineTo(8,12);c.lineTo(-8,12);c.fill();c.fillStyle='#ffd9c2';c.beginPath();c.ellipse(0,34,25,16,0,0,7);c.fill();c.stroke();
 c.fillStyle=INK;for(const s of[-1,1]){c.beginPath();c.arc(s*9,33,3.6,0,7);c.fill();c.beginPath();c.arc(s*20,-9,5.5,0,7);c.fill()}
 c.fillStyle='#2c2530';c.beginPath();c.moveTo(-15,-47);c.quadraticCurveTo(0,-14,15,-47);c.quadraticCurveTo(0,-62,-15,-47);c.fill();c.restore()}
// n頭をならべる。cols列、p=何頭目まで出たか
function herd(n,x,y,w,cols,r,t=0,p=99){const s=w/cols;for(let j=0;j<n;j++){const k=cl((p-j)*2);face(x+s*(j%cols+.5),y+Math.floor(j/cols)*r*2.55-Math.abs(Math.sin(t*5+j*.8))*r*.12,r*ez(k),j*7%4,k)}}
// 発走のゲート。op=0〜1で開く、off=取り消した枠
function gate(x,y,w,h,n,op=0,off=-1){const s=w/n;box(x-26,y-84,w+52,84,INK,1,16);box(x-18,y-76,w+36,68,GN,1,12);
 for(let j=0;j<n;j++){const X=x+s*j,r=Math.min(s*.37,30);c.fillStyle='#4a3a2e';c.fillRect(X,y,s,h);if(op>.1&&j!=off)face(X+s/2,y+h*.56,Math.min(s*.5,h*.3)*cl(op*1.5),j*7%4);
  c.fillStyle=j==off?'#9aa':'#fff';c.beginPath();c.arc(X+s/2,y-42,r,0,7);c.fill();tx(j+1+'',X+s/2,y-42+r*.42,r*1.15,INK,'center');
  const d=s/2*(1-(j==off?0:op)*.9);for(const q of[0,1]){const dx=q?X+s-d:X;c.fillStyle=j==off?'#c3c8d2':'#f4f7fb';c.fillRect(dx,y+12,d,h-34);c.fillStyle=j==off?'#8b92a8':GN;c.fillRect(dx,y+h*.4,d,h*.13)}}
 for(let j=0;j<=n;j++){c.fillStyle=INK;c.fillRect(x+s*j-5,y,10,h)}bar(x-26,y+h-6,w+52,12,INK)}
// 横棒1本
function row(x,y,w,h,lab,v,max,val,k,col=BL,lw=470,vw=250){if(k<=0)return;const a=cl(k*3),W0=w-lw-vw,bw=W0*v/max*ez(k);tx(lab,x+lw-30,y+h*.76,h*.74,INK,'right',a,lw-40);box(x+lw,y,W0,h,'#efe5cf',a,14);if(bw>14){box(x+lw,y,bw,h,INK,1,14);box(x+lw+6,y+6,bw-12,h-12,col,1,9)}tx(val,x+w-6,y+h*.83,h*.98,INK,'right',cl(k*3-1),vw-16)}
function ttl(s,y=60,col=INK,k=1,z=68){const w=wd(s,z)+110;card(960-w/2*ez(k),y,w*ez(k),z*1.5,col,{r:20,sh:8,lw:6,a:cl(k*4)});tx(s,960,y+z*1.1,z,'#fff','center',cl(k*3-1))}
function timer(t,E,x,y,r=90){const q=t-(E-4.8);if(q<0)return;const k=ez(q/.25),L=4-q;c.save();c.translate(x,y);c.scale(k,k);c.fillStyle=INK;c.beginPath();c.arc(0,0,r+14,0,7);c.fill();c.fillStyle='#fff';c.beginPath();c.arc(0,0,r,0,7);c.fill();c.fillStyle=SUN;c.beginPath();c.moveTo(0,0);c.arc(0,0,r,-1.5708,-1.5708+6.283*cl(L/4));c.fill();c.fillStyle='#fff';c.beginPath();c.arc(0,0,r*.66,0,7);c.fill();tx(L>3?'？':String(Math.max(1,Math.ceil(L))),0,r*.36,r,INK,'center');c.restore()}
// 選択肢。o=[字,出る秒]
function opts(t,E,o,{z=112,big}={}){const n=o.length,th=t>E-4.8;o.forEach(([s,a],j)=>{const k=ez((t-a)/.3);if(k<=0)return;const w=n==4?850:n==3?560:850,h=n==4?215:420,x=n==4?80+910*(j%2):n==3?80+600*j:80+910*j,y=(n==4?318+255*Math.floor(j/2):330)+(1-k)*60+(th?Math.sin(t*4+j*1.6)*5:0);card(x,y,w,h,PP,{a:cl(k*2)});
  if(big){j?batu(x+w/2,y+h/2,110,k,56):maru(x+w/2,y+h/2,125,k,56)}else if(n==4){badge(AB[j],x+105,y+h/2,64,LC[j],k);tx(s,x+200+(w-220)/2,y+h/2+z*.36,fit(s,z,w-240),INK,'center',k)}else{badge(AB[j],x+w/2,y+100,62,LC[j],k);tx(s,x+w/2,y+315,fit(s,z,w-60),INK,'center',k)}})}
function qcard(s,no,k=1){card(80,60,1760,186,PP,{a:cl(k*3)});tx(s,960,188,fit(s,92,1660),INK,'center',cl(k*3-.6));card(50,22,250,84,RD,{r:20,sh:6,lw:6,a:cl(k*3)});tx(no,175,86,58,W,'center',cl(k*3))}
function intro(t,h,no,sub){sun(t,h);for(let j=0;j<12;j++){const a=j*Math.PI/6+t*.4,r=330+Math.sin(t*6+j)*14;c.fillStyle='#fff';c.beginPath();c.arc(960+Math.cos(a)*r*1.9,430+Math.sin(a)*r,15,0,7);c.fill()}ot(no,960,sub?460:540,sub?280:330,SUN,{k:(t-.15)/.35});if(sub)ot(sub,960,670,110,W,{k:(t-1.2)/.3,mw:1500})}
function seikai(t,h,l,s,j){sun(t,h);ot('正解',960,190,150,'#fff',{k:(t-.1)/.3,st:RD});card(260,270,1400,420,PP,{a:cl(t*5)});if(j!=null){badge(l,490,480,128,LC[j],cl(t*5-.5));tx(s,1175,532,fit(s,170,850),INK,'center',cl(t*5-.5));maru(490,480,196,(t-.7)/.5,30)}else batu(960,480,140,(t-.5)/.5,64);paper(t-.5)}
const H66={15:1,16:1,17:3,18:5,19:14,20:19,21:23,22:43,23:49,24:66,25:80,26:89,27:107,28:96,29:90,30:88,31:70,32:42,33:40,34:30,35:21,36:7,37:10,38:4,40:1,44:1};
const ST=[[8,1320],[9,1790],[10,2390],[11,3100],[12,4040],[14,5860],[16,7210],[17,8000],[18,9460]],OWN=[48,55,53,51,56,44,54,60,47,57,55];
function tk(x,y,w,h,col='#fff',s,a=1){if(a<=0)return;c.globalAlpha=a;c.fillStyle=INK;c.beginPath();c.roundRect(x,y,w,h,6);c.fill();c.fillStyle=col;c.beginPath();c.roundRect(x+3,y+3,w-6,h-6,4);c.fill();c.globalAlpha=1;if(s)tx(s,x+w/2,y+h*.68,h*.5,INK,'center',a,w-10)}
function podium(y,k,ng){[[2,630,290],[1,960,390],[3,1290,210]].forEach(([n,x,h],j)=>{const q=ez((k-j*.15)*1.6);if(q<=0)return;const H=h*q,bad=ng&&n==3;card(x-155,y-H,310,H,bad?'#c9cdd8':n==1?SUN:'#fff',{r:10,sh:8});tx(n+'着',x,y-H+125,96,INK,'center',cl(q*2-1));face(x,y-H-92,70,n);if(bad)batu(x,y-H-84,72,(k-1.1)*1.5,30,'#2f6bff');else maru(x,y-H-86,98,(k-.9-j*.15)*1.8,22)})}
const five=(t,y,z,f)=>{for(let j=0;j<5;j++){const x=440+260*j;f(j,x,y)}};
const D=[
// 9頭で105万円、18頭で1,130円
async(t,A,i,E)=>{
 if(t<A(3)){sun(t,0);const P=(x,n,m,col,k)=>{card(x,60,860,730,PP,{a:cl(k*3)});if(k<=0){ot('？',x+430,540,360,'#fff');return}ot(n+'頭立て',x+430,196,130,SUN,{k});gate(x+60,330,740,190,n,cl((k-.9)*1.6));tx('3連単',x+430,618,58,INK,'center',cl(k*2-1.6));ot(m,x+430,752,138,col,{k:(k-1.7)/.9,st:'#fff',lw:.1,mw:800})};P(70,9,'1,053,590円',RD,(t-.1)/.8);P(990,18,'1,130円',BL,(t-A(1))/.8);
  if(t>A(2)){const k=(t-A(2)-.1)/.3;c.save();c.translate(960,425);c.rotate(-.09);card(-520,-120,1040,240,RD,{a:cl(k*3)});tx('どちらも、本当の話',0,44,118,W,'center',cl(k*3),980);c.restore()}}
 else if(t<A(4)){sun(t,1);[['頭数が 少ない','堅い',5,GN,80,0],['頭数が 多い','荒れる',16,RD,990,1.9]].forEach(([a,b,n,col,x,d],j)=>{const k=(t-A(3)-d)/.35;if(k<=0)return;card(x,70,850,710,PP,{a:cl(k*3)});tx(a,x+425,190,92,INK,'center',cl(k*3));j?herd(n,x+50,310,750,8,42,t):herd(n,x+125,360,600,5,54,t);ot(b,x+425,700,220,col,{k:(k-2.2)/1,st:'#fff',lw:.1})})}
 else if(t<A(5)){sun(t,2);ot('どこまで、本当？',1230,480,150,SUN,{k:(t-A(4)-.2)/.35,mw:1180});await zk('question',90,170,560,1)}
 else if(t<A(7)){sun(t,3);ot('頭数クイズ 全5問',960,240,170,SUN,{k:(t-A(5)-1.8)/.35});const L=t>A(6);five(t,0,0,(j,x)=>{const k=ez((t-A(5)-2.6-j*.16)/.3),hot=L&&j==4,s=hot?1.16+.03*Math.sin(t*6):1;if(k<=0)return;c.save();c.translate(x,500);c.scale(k*s,k*s);card(-105,-130,210,260,hot?RD:L?'#e9e2d2':PP);tx(j+1+'',0,60,170,hot?'#fff':INK,'center',L&&!hot?.35:1);c.restore()});if(L)ot('データに、だまされない人だけ 正解できる',960,774,80,'#fff',{k:(t-A(6)-.9)/.35})}
 else{sun(t,4);card(200,110,1520,620,PP);tx('あなたの正解',960,270,110,INK,'center');five(t,0,0,(j,x)=>{c.setLineDash([16,14]);c.strokeStyle=GY;c.lineWidth=8;c.beginPath();c.arc(x,480,90,0,7);c.stroke();c.setLineDash([]);tx('第'+(j+1)+'問',x,660,50,GY,'center')});maru(440,480,90,(t-A(7)-1)/.5,24)}},
// 第1問
async(t,A,i,E)=>{if(t<A(1)){intro(t,0,'第1問','まずは、小手しらべ');return}sun(t,0);qcard('1番人気が、いちばん勝てるのは 何頭立て？','第1問',(t-A(1))/.35);if(t<A(2)){ot('？',960,660,380,'#fff',{k:(t-A(1)-1)/.4});return}
 opts(t,E,[['9頭以下',A(2)],['10〜12頭',A(2)+2.1],['13〜15頭',A(3)],['16頭以上',A(3)+2.7]]);timer(t,E,960,552)},
// 正解1
async(t,A,i,E)=>{
 if(t<A(1))seikai(t,0,'A','9頭以下',0);
 else if(t<A(2)){sun(t,1);ot('中央競馬 10年分',960,210,110,'#fff',{k:(t-A(1))/.3});card(260,290,1400,360,PP);tx(num(33305*cl((t-A(1)-.8)/1.1)),880,560,260,INK,'center');tx('レース',1490,556,90,INK,'center',1);}
 else if(t<A(5)){sun(t,1);card(70,60,1780,730,PP);tx('1番人気が、勝った割合（中央）',960,160,70,INK,'center');const T=[A(2),A(3),A(3)+3.1,A(4)];[['9頭以下',41.2,'41%',GN],['10〜12頭',35.6,'36%',BL],['13〜15頭',32.7,'33%',BL],['16頭以上',30.5,'30.5%',RD]].forEach(([n,v,s,col],j)=>row(110,212+142*j,1700,108,n,v,46,s,(t-T[j]-.2)/.7,col,450,310))}
 else if(t<A(6)){sun(t,4);ot('地方競馬は？',960,210,130,'#fff',{k:(t-A(5))/.3});card(260,290,1400,360,PP);tx(num(40692*cl((t-A(5)-.3)/.8)),880,560,260,INK,'center');tx('レース',1490,556,90,INK,'center',1)}
 else if(t<A(7)){sun(t,4);card(70,60,1780,730,PP);tx('1番人気が、勝った割合（地方）',960,160,70,INK,'center');const T=[A(6),A(6)+2.2,A(6)+2.7,A(6)+3.3];[['5〜7頭',51.7,'52%',GN],['8〜10頭',46,'46%',BL],['11〜12頭',42.2,'42%',BL],['13頭以上',37.5,'38%',RD]].forEach(([n,v,s,col],j)=>row(110,212+142*j,1700,108,n,v,58,s,(t-T[j]-.2)/.7,col))}
 else{sun(t,1);herd(18,60,210,1100,6,62,t,(t-A(7))*7);ot('言い伝えは、',1480,330,110,'#fff',{k:(t-A(7)-2.7)/.3,mw:780});ot('本当',1480,620,290,SUN,{k:(t-A(7)-3.6)/.35})}},
// 第2問
async(t,A,i,E)=>{const M=(x,n,m,col,k)=>{if(k<=0)return;card(x,70,860,710,PP,{a:cl(k*3)});ot(n+'頭立て',x+430,210,130,SUN,{k});herd(n,x+50,340,760,n>9?9:8,n>9?40:44,t);ot(m,x+430,700,180,col,{k:(k-1.5)/.9,st:'#fff',lw:.1})};
 if(t<A(1)){intro(t,2,'第2問','今度は、配当');return}sun(t,2);
 if(t<A(2)){card(90,70,1740,710,PP);tx('3連複の配当を、小さい順にならべると…',960,180,76,INK,'center');for(let j=0;j<11;j++){const k=ez((t-A(1)-.5-j*.17)/.3),h=70+j*j*3.4+j*6,x=200+j*140,hot=j==5&&t>A(1)+3.1;if(k>0){card(x,690-h*k,104,h*k,hot?RD:'#cfd8ea',{r:10,sh:5,lw:5});if(hot){ot('真ん中',x+52,690-h-64,86,RD,{k:(t-A(1)-3.1)/.3,st:'#fff',lw:.14});c.fillStyle=RD;c.beginPath();c.moveTo(x+28,690-h-46);c.lineTo(x+76,690-h-46);c.lineTo(x+52,690-h-16);c.fill()}}}}
 else if(t<A(4)){M(70,8,'1,320円',BL,(t-A(2))/.6);if(t>A(3))M(990,18,'？円',RD,(t-A(3))/.6)}
 else{qcard('18頭立ての3連複、真ん中の金額は？（8頭立ては 1,320円）','第2問',1);opts(t,E,[['2,500円',A(4)],['5,000円',A(4)+2.3],['9,500円',A(4)+4.5]],{z:124});timer(t,E,960,770,64)}},
// 正解2
async(t,A,i,E)=>{const G=(x,ti,n,lit,col,k,cols,s)=>{if(k<=0)return;card(x,70,860,710,PP,{a:cl(k*3)});ot(ti,x+430,200,110,SUN,{k});const w=(760-(cols-1)*12)/cols,h=cols>5?76:170;for(let j=0;j<n;j++)tk(x+50+(w+12)*(j%cols),(cols>5?270:300)+(h+16)*Math.floor(j/cols),w,h,j==lit&&k>2?col:'#e9edf5',cols>5?'':'10万円〜',j==lit&&k>2||cols>5?1:.25);ot(s,x+430,710,130,col,{k:(k-2.2)/.8,st:'#fff',lw:.1})};
 if(t<A(1))seikai(t,2,'C','9,460円',2);
 else if(t<A(2)){sun(t,3);ot('11年分の記録',960,210,120,'#fff',{k:(t-A(1))/.3});card(260,290,1400,360,PP);tx(num(34215*cl((t-A(1)-.8)/1.1)),880,560,260,INK,'center');tx('レース',1490,556,90,INK,'center',1)}
 else if(t<A(5)){sun(t,3);card(60,50,1800,750,PP);tx('3連複の、真ん中の金額',120,150,68,INK,'left');const T=[A(2)-.3,A(2)+.1,A(2)+2,A(2)+2.3,A(2)+2.7,A(2)+5,A(2)+5.4,A(3)+.2,A(3)+.8],hi=t>A(4);let top=null;ST.forEach(([n,v],j)=>{const k=ez((t-T[j])/.4);if(k<=0)return;const h=v/9460*500*k,x=120+194*j,on=!hi||j==0||j==8;card(x,725-h,150,h,hi&&on?RD:on?[GN,BL,PU][j%3]:'#d9dde8',{r:10,sh:6,lw:5});tx(n+'頭',x+75,782,46,INK,'center',on?1:.35);tx(num(v),x+75,725-h-22,46,INK,'center',(on?1:.35)*cl(k*3-2));top=[x+75,725-h-96]});if(!hi&&top)face(top[0],top[1]-Math.abs(Math.sin(t*7))*26,40,0);if(hi){ot('7倍',700,420,260,RD,{k:(t-A(4)-1.9)/.35,st:'#fff',lw:.12});}}
 else if(t<A(6)){sun(t,2);ot('3連単なら？',960,330,170,'#fff',{k:(t-A(5))/.3});ot('10万円を こえる確率',960,590,140,SUN,{k:(t-A(5)-1.1)/.35})}
 else if(t<A(8)){sun(t,2);G(70,'8頭立て',39,22,RD,(t-A(6)-.3)/1.1,13,'39回に 1回');if(t>A(7))G(990,'18頭立て',3,1,RD,(t-A(7))/.7,3,'3回に 1回')}
 else{sun(t,0);ot('いちばん荒れるのは',960,170,110,'#fff',{k:(t-A(8))/.3});ot('18頭立て',960,410,230,RD,{k:(t-A(8)-1.3)/.35,st:'#fff',lw:.12});gate(150,600,1620,170,18,cl((t-A(8)-1.6)/.4));paper(t-A(8)-1.6)}},
// 例外
async(t,A,i,E)=>{const L=[['1着','2番人気','2.5倍',A(3)],['2着','8番人気','340.7倍',A(3)+.2],['3着','6番人気','50.7倍',A(4)],['9着','1番人気','2.2倍',A(2)]];
 if(t<A(1)){sun(t,6);ot('ところが…',1230,500,220,SUN,{k:(t-.2)/.35,mw:1150});await zk('surprise',80,150,600,1)}
 else if(t<A(2)){sun(t,3);ttl('2024年2月3日 京都 第2レース',50,INK,(t-A(1))/.4);gate(260,380,1400,230,9,cl((t-A(1)-4.6)/.4));ot('9頭立て',960,770,140,SUN,{k:(t-A(1)-4.3)/.3})}
 else if(t<A(5)){sun(t,3);card(160,50,1600,750,PP);L.forEach(([a,b,o,T],j)=>{const k=(t-T-.1)/.35,y=j<3?80+150*j:610,bad=j==3;if(j==3){tx('⋮',300,590,70,GY,'center')}if(k<=0){tx(a,300,y+110,88,GY,'center',.5);return}box(200,y+6,1520,136,bad?'#ffd9d9':j==1||j==2?'#fff0b8':'#eef2fa',cl(k*2),18);tx(a,300,y+108,92,bad?RD:INK,'center',cl(k*2));tx(b,690,y+108,88,INK,'center',cl(k*2));tx('単勝 '+o,1680,y+108,88,bad||j==0?INK:RD,'right',cl(k*2));if(bad&&t>A(2)+4.2)ot('最下位',1060,y+112,92,RD,{k:(t-A(2)-4.2)/.3,st:'#fff',lw:.14})})}
 else if(t<A(6)){sun(t,0);ot('3連単',960,250,150,'#fff',{k:(t-A(5))/.3});ot('1,053,590円',960,570,300,RD,{k:(t-A(5)-.9)/.4,st:'#fff',lw:.12,mw:1760});paper(t-A(5)-.9,90)}
 else if(t<A(7)){sun(t,1);ttl('2023年 ジャパンカップ',50,INK,(t-A(6))/.4,84);gate(120,380,1680,230,18,cl((t-A(6)-4)/.4));ot('18頭立て',960,770,140,SUN,{k:(t-A(6)-3.6)/.3})}
 else if(t<A(9)){sun(t,1);const q=t>A(8);[['1着','イクイノックス','1番人気',SUN,0],['2着','リバティアイランド','2番人気','#dfe5ef',2.3],['3着','スターズオンアース','5番人気','#f0b27a',4.6]].forEach(([a,n,p,col,d],j)=>{const k=(t-A(7)-d)/.35,y=(q?50:110)+(q?150:220)*j,h=q?126:180;if(k<=0)return;card(200,y,1520,h,PP,{a:cl(k*3)});box(200,y,250,h,col,cl(k*3),28);tx(a,325,y+h*.68,h*.48,INK,'center',cl(k*3));tx(n,500,y+h*.68,q?80:108,INK,'left',cl(k*3));if(q)tx(p,1690,y+h*.68,70,[RD,RD,RD][j],'right',ez((t-A(8)-.5-j*.6)/.3))});if(q){ot('3連単 1,130円',960,740,210,BL,{k:(t-A(8)-3)/.35,st:'#fff',lw:.12})}}
 else{sun(t,3);card(140,200,640,400,PP);tx('頭数',460,450,200,INK,'center');ot('＜',960,500,260,SUN,{k:(t-A(9)-.6)/.3});card(1140,200,640,400,SUN,{a:i(9)});tx('強い馬',1460,450,180,INK,'center',i(9));ot('そんな日も、ある',960,760,110,'#fff',{k:(t-A(9)-3)/.3})}},
// 第3問
async(t,A,i,E)=>{if(t<A(1)){intro(t,4,'第3問','ここから、むずかしい');return}sun(t,4);
 if(t<A(2)){const n=Math.floor(160*cl((t-A(1)-.3)/3));for(let j=0;j<n;j++)tk(70+112*(j%16),40+78*Math.floor(j/16),104,68,['#fff','#ffe9a8','#d7ecff','#ffdbe3'][j*7%4],'100円');if(t>A(1)+1.6){const k=(t-A(1)-1.6)/.3;card(210,290,1500,270,INK,{a:cl(k*3)});tx('全部の組み合わせを、100円ずつ',960,470,92,W,'center',cl(k*3))}}
 else if(t<A(3)){qcard('3連複を全部買うと、100円あたりの戻りが多いのは？','第3問',(t-A(2))/.35);coin(520,540,170,'100円',SUN,1,INK);ot('→',920,610,200,'#fff');coin(1340,540,200,'？円','#fff',cl((t-A(2)-.9)*3),INK)}
 else{qcard('3連複を全部買うと、100円あたりの戻りが多いのは？','第3問',1);opts(t,E,[['8頭立て',A(3)],['12頭立て',A(3)+1.9],['18頭立て',A(3)+3.8],['ほとんど同じ',A(4)]]);timer(t,E,960,552)}},
// 正解3
async(t,A,i,E)=>{
 if(t<A(1))seikai(t,4,'D','ほとんど同じ',3);
 else if(t<A(3)){sun(t,3);const P=(x,n,m,cols,r,k)=>{if(k<=0)return;card(x,60,860,730,PP,{a:cl(k*3)});ot(n+'頭立て',x+430,170,100,SUN,{k});const p=m*cl((k-.8)/2.2),s=Math.min(760/cols,26);for(let j=0;j<p;j++){c.fillStyle=j%2?BL:RD;c.beginPath();c.arc(x+430-s*(cols-1)/2+s*(j%cols),230+(cols>20?17.2:38)*Math.floor(j/cols)+(cols>20?0:30),r,0,7);c.fill()}ot(num(Math.min(m,Math.ceil(p)))+'通り',x+430,752,120,INK,{k:cl(k-.5),st:'#fff',lw:.1})};P(70,8,56,8,11,(t-A(1))/.7);if(t>A(2))P(990,18,816,34,7,(t-A(2))/.7)}
 else if(t<A(4)){sun(t,3);const k=ez((t-A(3))/.5),s=Math.sin((t-A(3))*2)*.05*Math.exp(-(t-A(3))*.5);c.save();c.translate(960,520);card(-26,0,52,230,'#c98a3a',{r:10,sh:6});c.rotate(s);card(-760,-26,1520,44,'#e0a04a',{r:14,sh:6});for(const[x,a,b,col]of[[-500,'配当','大きい',RD],[500,'当てるのは','むずかしい',BL]]){card(x-270,-330*k,540,290,PP);tx(a,x,-330*k+120,90,INK,'center');tx(b,x,-330*k+230,fit(b,106,500),col,'center')}c.restore();ttl('だから、つり合う',60,INK,(t-A(3)-2)/.35,70)}
 else if(t<A(6)){sun(t,1);card(70,50,1780,750,PP);tx('3連複を全部買うと、100円が…',960,150,70,INK,'center');const y=v=>720-v*4.9;line([[150,y(100)],[1770,y(100)]],RD,6,[22,16]);tx('100円',140,y(100)+62,50,RD,'left');[[8,53.9,'54円',A(4)+1.8,BL],[12,58.4,'58円',A(4)+4.6,BL],[18,50,'50円',A(5)+.3,RD]].forEach(([n,v,s,T,col],j)=>{const k=ez((t-T)/.5),x=480+460*j;tx(n+'頭立て',x+110,780,54,INK,'center');if(k<=0)return;const h=(720-y(v))*k;card(x,720-h,220,h,col,{r:12,sh:8});ot(s,x+110,720-h+(h>120?110:0),86,'#fff',{k})})}
 else if(t<A(7)){sun(t,1);card(70,50,1780,750,PP);tx('手元の3年分で、計算し直すと',960,150,70,INK,'center');const y=v=>715-v*6.6;bar(140,y(60),1660,y(40)-y(60),'#ffe9a8');tx('60円',150,y(60)+44,40,'#a8811a');tx('40円',150,y(40)-12,40,'#a8811a');OWN.forEach((v,j)=>{const k=ez((t-A(6)-.5-j*.14)/.4),x=300+136*j,h=(715-y(v))*k;tx(j+8+'頭',x+46,775,42,INK,'center');if(k>0){card(x,715-h,92,h,BL,{r:8,sh:5,lw:5});tx(v,x+46,715-h-18,48,INK,'center',cl(k*3-2))}})}
 else if(t<A(8)){sun(t,2);card(70,120,1780,600,PP);tx('1番人気の複勝を買うと、100円が…',960,240,76,INK,'center');row(110,320,1700,140,'9頭以下',86,100,'86円',(t-A(7)-2.4)/.6,BL,480,320);row(110,520,1700,140,'16頭以上',84,100,'84円',(t-A(7)-5)/.6,BL,480,320)}
 else{sun(t,0);card(90,180,760,420,RD,{a:cl((t-A(8))*5)});tx('荒れる',470,460,220,W,'center',cl((t-A(8))*5));ot('≠',960,500,260,'#fff',{k:(t-A(8)-1)/.3});card(1070,180,760,420,GN,{a:cl((t-A(8)-1.2)*5)});tx('得',1450,480,280,W,'center',cl((t-A(8)-1.2)*5));ot('ここが、いちばん大事',960,760,110,INK,{k:(t-A(8)-3)/.35,st:'#fff',lw:.14})}},
// 第4問
async(t,A,i,E)=>{if(t<A(1)){intro(t,5,'第4問','ルールの問題');return}sun(t,5);
 if(t<A(2)){[[70,7,0],[990,8,1.5]].forEach(([x,n,d])=>{const k=(t-A(1)-d)/.35;if(k<=0)return;card(x,60,860,560,PP,{a:cl(k*3)});ot(n+'頭立て',x+430,190,120,SUN,{k});gate(x+60,340,740,230,n,cl((k-1)*1.2))});ot('ちがいは、たったの 1頭',960,770,110,'#fff',{k:(t-A(1)-3)/.35})}
 else if(t<A(3)){ot('1つだけ、',960,300,170,'#fff',{k:(t-A(2))/.3});ot('当たりの決まりが変わる 馬券は？',960,560,120,SUN,{k:(t-A(2)-1.3)/.35,mw:1760})}
 else{qcard('7頭立てと8頭立てで、当たりの決まりが変わるのは？','第4問',1);opts(t,E,[['単勝',A(3)],['複勝',A(3)+1.6],['馬連',A(3)+3.1],['3連単',A(3)+4.6]],{z:130});timer(t,E,960,552)}},
// 正解4
async(t,A,i,E)=>{
 if(t<A(1))seikai(t,5,'B','複勝',1);
 else if(t<A(3)){const g=t>A(2);sun(t,g?2:1);ttl(g?'5〜7頭なら、2着まで':'8頭以上なら、3着まで',50,INK,(t-A(g?2:1))/.35,84);podium(800,(t-A(g?2:1)-.5)/.7,g)}
 else if(t<A(4)){const g=t>A(3)+3;sun(t,g?6:0);if(!g){await zk('joy',140,150,600,1);ot('3着！',1300,390,200,'#fff',{k:(t-A(3))/.3});ot('やった！',1300,650,220,SUN,{k:(t-A(3)-1)/.3})}else{await zk('sorry',140,150,600,1);ot('7頭立てだと',1300,370,130,'#fff',{k:(t-A(3)-3)/.3});ot('はずれ',1300,650,260,'#8fb4ff',{k:(t-A(3)-3.3)/.3})}}
 else if(t<A(6)){sun(t,5);card(70,90,1780,660,PP);tx('1番人気の複勝が、当たる確率',960,210,80,INK,'center');row(110,290,1700,170,'8頭立て',80.1,100,'80%',(t-A(4)-2.6)/.7,GN,480,360);row(110,520,1700,170,'7頭立て',71.1,100,'71%',(t-A(5)-.4)/.7,RD,480,360)}
 else if(t<A(7)){sun(t,3);card(160,110,760,600,PP);tx('4頭以下',540,250,110,INK,'center');herd(4,220,470,640,4,72,t);ot('→',1010,470,180,'#fff');card(1100,200,660,420,'#e3e6ee',{a:cl((t-A(6)-1)*4)});tx('複勝',1430,440,210,GY,'center',cl((t-A(6)-1)*4));batu(1430,410,190,(t-A(6)-1.6)/.5,40,RD);ot('売られない',1430,760,120,RD,{k:(t-A(6)-2)/.3,st:'#fff',lw:.12})}
 else{sun(t,4);const g=t>A(8),q=t>A(7)+2.6;ttl(g?'走るのは、7頭':'8頭で、売り始めた',46,INK,1,76);if(!g){gate(260,330,1400,290,8,0,q?4:-1);if(q){c.save();c.translate(260+1400/8*4.5,470);c.rotate(-.12);card(-130,-62,260,124,RD,{a:cl((t-A(7)-2.6)*5)});tx('取消',0,38,100,W,'center');c.restore()}ot('複勝は、どうなる？',960,780,120,'#fff',{k:(t-A(7)-4)/.3})}else{herd(7,160,300,1600,7,80,t);ot('3着まで、当たり',960,600,170,SUN,{k:(t-A(8)-1.6)/.35});ot('3年で 16回',960,780,110,'#fff',{k:(t-A(8)-4)/.3})}}},
// 第5問
async(t,A,i,E)=>{if(t<A(1)){intro(t,2,'最後の問題');return}sun(t,2);
 if(t<A(2)){ttl('3連複の、決まった5点',46,INK,(t-A(1))/.4,76);[['1番人気',90,RD,500],['4・5番人気',710,BL,500],['4〜7番人気',1330,GN,500]].forEach(([s,x,col,w],j)=>{const k=(t-A(1)-1-j*.5)/.3;if(k<=0)return;card(x,290,w,300,col,{a:cl(k*3)});tx(s,x+w/2,475,fit(s,104,w-50),W,'center',cl(k*3));if(j)ot('−',x-60,486,130,'#fff')});ot('これを、ずっと買い続ける',960,750,92,'#fff',{k:(t-A(1)-3)/.3})}
 else if(t<A(3)){ot('17頭立てだけ',960,190,150,SUN,{k:(t-A(2)-.4)/.3});gate(150,360,1620,200,17,cl((t-A(2)-1)/.4));ot('プラス！',960,770,200,RD,{k:(t-A(2)-2.2)/.35,st:'#fff',lw:.12})}
 else if(t<A(4)){coin(470,400,210,'100円','#fff',1,INK);ot('→',900,470,200,'#fff');coin(1380,400,260,'105円',SUN,cl((t-A(3)-1)*4),INK);ot('573レースの結果',960,780,110,'#fff',{k:(t-A(3)-2.8)/.3})}
 else{qcard('17頭立てを見つけたら、この買い方で買うべき？','第5問',(t-A(4))/.35);opts(t,E,[['',A(5)],['',A(5)+.9]],{big:1});timer(t,E,960,540,84)}},
// 正解5 のろい
async(t,A,i,E)=>{const B=(t,hot)=>{card(70,50,1780,750,PP);tx('1番人気が、勝つ確率',960,150,70,INK,'center');const T=[A(5)+1.6,A(6)+.4,A(5)+4.2,A(5)+6.8];[[5,55.2,'55%'],[6,31.8,'32%'],[7,41.2,'41%'],[8,42.9,'43%']].forEach(([n,v,s],j)=>{const k=ez((t-T[j])/.5),x=300+360*j,h=v*8.6*k,bad=j==1;tx(n+'頭立て',x+110,782,56,INK,'center');if(k>0){card(x,715-h,220,h,bad?PU:BL,{r:12,sh:8});ot(s,x+110,715-h-24,92,bad?PU:INK,{k,st:'#fff',lw:.1})}else if(bad&&t>A(5)+1)ot('？',x+110,640,170,GY,{st:'#fff',lw:.1})})};
 const hist=(t0,sel)=>{card(60,50,1800,750,PP);const X=n=>170+(n-15)*54,tot=cl((t-t0)/2.2);for(let n=15;n<=44;n++){const v=H66[n]||0,h=v*4.6*ez(tot*1.5-(Math.abs(n-28)/40)),hot=sel&&n<=21;if(h>0){bar(X(n),700-h,46,h,hot?RD:sel?'#cfd6e6':BL)}}bar(150,700,1620,8,INK);tx('66回のうち、何%勝てたか（1,000回の結果）',960,135,58,INK,'center');[[15,'23%'],[28,'42%'],[44,'67%']].forEach(([n,s])=>tx(s,X(n)+23,770,54,INK,'center'))};
 if(t<A(1))seikai(t,2,'✕','');
 else if(t<A(2)){sun(t,1);await zk('letter',110,150,580,1);card(820,190,980,430,PP,{a:cl((t-A(1))*4)});tx('調べた本人の言葉',1310,320,66,GY,'center',cl((t-A(1)-.3)*4));tx('レースの数が少ない',1310,440,88,INK,'center',cl((t-A(1)-.8)*4));tx('信頼性は、低い',1310,565,104,RD,'center',cl((t-A(1)-2.3)*4))}
 else if(t<A(4)){sun(t,1);const L=t>A(3);ttl(L?'たくさん試せば、たまたま当たる':'試した買い方 48通り',40,INK,1,70);for(let j=0;j<48;j++){const k=ez((t-A(2)-.2-j*.03)/.2),hot=(j==38||j==44)&&t>A(2)+3.2,x=170+134*(j%12),y=200+146*Math.floor(j/12);if(k>0){card(x,y,110,118,hot?SUN:'#dfe4ee',{r:12,sh:5,lw:5,a:k});tx(hot?'＋':'−',x+55,y+84,78,hot?RD:GY,'center',k)}}}
 else if(t<A(5)){sun(t,5);await zk('study',100,150,600,1);ot('私たちの記録にも…',1290,330,110,'#fff',{k:(t-A(4))/.3,mw:1060});ot('あやしい数字',1290,580,170,SUN,{k:(t-A(4)-1.8)/.35,mw:1060})}
 else if(t<A(7)){sun(t,t>A(6)?5:1);B(t)}
 else if(t<A(8)){sun(t,7);herd(6,120,300,1680,6,96,t*.4);c.fillStyle='rgba(58,34,89,.45)';c.fillRect(0,0,1920,850);ot('6頭立ての のろい？',960,660,190,'#d9b8ff',{k:(t-A(7)-.5)/.5,st:'#170a2b'})}
 else if(t<A(9)){sun(t,3);ot('6頭立ては、3年間で',960,230,120,'#fff',{k:(t-A(8)-.5)/.3});card(310,310,1300,380,PP);tx(num(66*cl((t-A(8)-2.4)/.6)),820,600,300,RD,'center');tx('レースだけ',1330,590,96,INK,'center')}
 else if(t<A(11)){sun(t,4);const g=t>A(10),r0=A(9)+2.6,n=66*cl((t-r0)/2.6);card(60,50,520,750,PP);face(320,300,150,0);tx('勝つ確率',320,580,76,INK,'center');ot('42%',320,740,150,RD,{st:'#fff',lw:.1});card(640,50,1220,560,PP);for(let j=0;j<n;j++){const w=rnd(j*3+Math.floor(g?(t-A(10))*9:0)*71)<.42,x=715+107*(j%11),y=110+88*Math.floor(j/11);c.fillStyle=w?SUN:'#e3e7f0';c.beginPath();c.arc(x,y,39,0,7);c.fill();tx(w?'勝':'負',x,y+17,46,w?INK:'#a9b0c0','center')}ot(g?'× '+num(1000*cl((t-A(10)-1)/2))+'回':'66回、走らせる',1250,765,g?170:130,'#fff',{k:g?1:(t-A(9)-2.4)/.3})}
 else if(t<A(12)){sun(t,3);hist(A(11));ot('悪い回 23%',190+120,420,76,RD,{k:(t-A(11)-1.6)/.3,st:'#fff',lw:.14,al:'center'});ot('良い回 67%',1590,420,76,GN,{k:(t-A(11)-4.4)/.3,st:'#fff',lw:.14})}
 else if(t<A(13)){sun(t,3);hist(-9,1);ot('32%以下',400,330,110,RD,{k:(t-A(12)-.2)/.3,st:'#fff',lw:.14});ot('15回に 1回',365,500,104,RD,{k:(t-A(12)-2)/.3,st:'#fff',lw:.14})}
 else{sun(t,0);ot('のろいの正体は',960,220,120,'#fff',{k:(t-A(13))/.3});ot('ただの、たまたま',960,480,210,RD,{k:(t-A(13)-1.4)/.35,st:'#fff',lw:.12});ot('数が少ないデータは、うそをつく',960,750,104,INK,{k:(t-A(13)-3.4)/.35,st:'#fff',lw:.16})}},
// AIは何頭立てが得意？
async(t,A,i,E)=>{
 if(t<A(1)){sun(t,3);await zk('think',90,150,600,1);ot('サイトのAIは',1280,330,130,'#fff',{k:(t-.3)/.3});ot('何頭立てが得意？',1280,590,150,SUN,{k:(t-1.9)/.35,mw:1080})}
 else if(t<A(4)){sun(t,3);card(70,60,1780,730,PP);tx('AIの本命が、勝った割合',960,160,70,INK,'center');const T=[A(1)+2.2,A(2),A(2)+3.2,A(3)];[['9頭以下',44.2,'44%',GN],['10〜12頭',35.7,'36%',BL],['13〜15頭',31.5,'31%',BL],['16頭以上',26.3,'26%',RD]].forEach(([n,v,s,col],j)=>row(110,212+142*j,1700,108,n,v,50,s,(t-T[j]-.2)/.7,col))}
 else if(t<A(5)){sun(t,5);herd(18,760,230,1100,6,66,t,(t-A(4))*9);await zk('lost',80,150,600,1);ot('どの馬？',1310,790,120,SUN,{k:(t-A(4)-2)/.3})}
 else{sun(t,1);card(150,120,1620,590,PP);tx('私たちの宿題',960,250,84,GY,'center');tx('16頭以上で、本命が勝つ割合',960,390,80,INK,'center');ot('26%',560,620,200,RD,{st:'#fff',lw:.1});ot('→',960,610,160,INK,{st:'#fff',lw:.1,k:(t-A(5)-1)/.3});ot('もっと上へ',1400,615,130,GN,{k:(t-A(5)-1.6)/.35,st:'#fff',lw:.1})}},
// まとめ
async(t,A,i,E)=>{
 if(t<A(1)){sun(t,0);ot('まとめ',960,540,320,SUN,{k:(t-.1)/.35})}
 else if(t<A(5)){sun(t,0);card(90,50,1740,750,PP);[['いちばん荒れる','18頭立て',A(1),RD],['1番人気を信じやすい','9頭以下',A(1)+3.3,GN],['得かどうか','頭数では、変わらない',A(2)+.3,BL],['7頭立ての複勝','2着まで',A(3)+.5,PU],['少ないデータの うまい話','うたがう',A(4)+.5,RD]].forEach(([a,b,T,col],j)=>{const k=(t-T)/.35,y=80+142*j;if(k<=0)return;box(130,y,1660,118,'#f3ecdb',cl(k*3),20);badge(j+1+'',200,y+59,40,col,cl(k*3));tx(a,275,y+82,62,INK,'left',cl(k*3),760);tx(b,1755,y+84,72,col,'right',cl(k*3-1),700)})}
 else if(t<A(6)){sun(t,3);ot('競馬全頭ログ',960,210,160,SUN,{k:(t-A(5))/.3});gate(150,430,1620,200,18,cl((t-A(5)-1.8)/.4));ot('全部の馬を、AIが採点',960,780,110,'#fff',{k:(t-A(5)-3)/.3})}
 else if(t<A(7)){sun(t,4);ot('当たりも外れも、全部公開',960,310,120,'#fff',{k:(t-A(6))/.3});ot('目標は、1円でも増やすこと',960,580,140,SUN,{k:(t-A(6)-2)/.35,mw:1780})}
 else if(t<A(8)){sun(t,1);ot('今日の予想は、無料',960,330,170,SUN,{k:(t-A(7))/.3});ot('リンクは、説明欄',960,620,140,'#fff',{k:(t-A(7)-2)/.35})}
 else if(t-E+9.6<=0){sun(t,2);card(200,80,1520,600,PP);tx('あなたは、何問 正解？',960,240,110,INK,'center');five(t,0,0,(j,x)=>{c.setLineDash([16,14]);c.strokeStyle=GY;c.lineWidth=8;c.beginPath();c.arc(x,430,90,0,7);c.stroke();c.setLineDash([]);tx('第'+(j+1)+'問',x,620,50,GY,'center');maru(x,430,90,(t-A(8)-.8-j*.3)/.3,24)});if(t>A(9))ot('コメントで、教えてください',960,812,92,SUN,{k:(t-A(9))/.3})}
 else{c.fillStyle=BG;c.fillRect(0,0,1920,850)}if(t-E+9.6>0)endcard(t,E)}
];

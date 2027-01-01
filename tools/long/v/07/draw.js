// 7本目：8種類の馬券を全部・全通り。見せ方は「水そう」（入れたお金の何％が残るか）
// 名前・色・戻った割合・公式の払戻率・18頭の点数・人気どおりの1点の戻り
const K=[['単勝','#ff8f5a',71.3,80,18,78.9],['複勝','#ffc84a',71.8,80,18,85.2],['枠連','#9bd65a',61.5,77.5,36,85.5],['馬連','#3ccf9d',59.8,77.5,153,83.2],['ワイド','#45c4f0',60.2,77.5,153,81.2],['馬単','#7f9dff',60.2,75,306,77.8],['3連複','#ff7fb4',51.6,75,816,78.1],['3連単','#c98bff',57.7,72.5,4896,70.4]];
const YR=[['2024年',[70.7,73.1,61.8,58.3,61.4,58.7,53.1,54.3]],['2025年',[71.7,71,61.8,61.9,60.2,61.6,50.6,54.1]],['2026年',[73.6,71.8,61.6,60.5,59.5,62.1,51.2,65.3]]];
const p1=v=>v.toFixed(1)+'%';
// 馬券の札（上半分が色、横に切りこみ）
function tk(k,x,y,w,h,a,sub,o={}){if(a<=0)return;const[n,col]=K[k],r=h*.07,m=y+h*.5,q=o.dim||1;c.save();c.globalAlpha=a*q;c.beginPath();c.moveTo(x+12,y);c.lineTo(x+w-12,y);c.quadraticCurveTo(x+w,y,x+w,y+12);c.lineTo(x+w,m-r);c.arc(x+w,m,r,-Math.PI/2,Math.PI/2,true);c.lineTo(x+w,y+h-12);c.quadraticCurveTo(x+w,y+h,x+w-12,y+h);c.lineTo(x+12,y+h);c.quadraticCurveTo(x,y+h,x,y+h-12);c.lineTo(x,m+r);c.arc(x,m,r,Math.PI/2,-Math.PI/2,true);c.lineTo(x,y+12);c.quadraticCurveTo(x,y,x+12,y);c.closePath();c.fillStyle='#f4f1e8';c.fill();c.clip();c.fillStyle=col;c.fillRect(x,y,w,h*.5);c.restore();
 const z=Math.round(o.z||Math.min(h*.34,w*.3)),s=Math.round(o.s||h*.2);tx(n,x+w/2,y+h*.25+z*.36,z,BG,'center',a*q,w*.9);if(sub)tx(sub,x+w/2,y+h*.75+s*.36,s,BG,'center',a*q,w*.9)}
// 水そう。v=水の高さ（100でいっぱい）。返り値=水面のy
function tank(k,x,y,w,h,v,t,o={}){const a=o.a??1,wy=y+h-(h-12)*v/100;if(a<=0)return wy;box(x,y,w,h,'#1b2942',a,14);c.save();c.globalAlpha=a*(o.dim||1);c.beginPath();c.roundRect(x,y,w,h,14);c.clip();c.fillStyle=o.col||K[k][1];c.beginPath();c.moveTo(x,y+h);for(let q=0;q<=w+8;q+=8)c.lineTo(x+q,wy+Math.sin(q/34+t*3+k)*5);c.lineTo(x+w,y+h);c.closePath();c.fill();c.fillStyle='rgba(255,255,255,.25)';if(y+h-wy>70)c.fillRect(x+w*.09,wy+22,w*.06,y+h-wy-50);c.restore();
 c.globalAlpha=a;c.strokeStyle='#a9bad6';c.lineWidth=5;c.beginPath();c.moveTo(x-12,y);c.lineTo(x,y);c.lineTo(x,y+h-14);c.quadraticCurveTo(x,y+h,x+14,y+h);c.lineTo(x+w-14,y+h);c.quadraticCurveTo(x+w,y+h,x+w,y+h-14);c.lineTo(x+w,y);c.lineTo(x+w+12,y);c.stroke();c.globalAlpha=1;
 const z=o.nz||46;if(k!=null&&!o.noname)tx(K[k][0],x+w/2,y+h+z*1.25,z,o.hot?R:W,'center',a*(o.dim||1),w*1.2);if(o.val)tx(o.val,x+w/2,o.iv?wy+(o.vz||48)*1.35:wy-24,o.vz||48,o.iv?BG:o.vc||W,'center',a*(o.va??1),w*(o.iv?.92:1.25));return wy}
// 布（めくる前の目かくし）。k=0〜1で上へ
function cloth(x,y,w,h,k,s='？'){if(k>=1)return;const X=x-24,w2=w+48,yy=y-24-(h+220)*ez(k),a=1-cl(k*1.6-.6),g=c.createLinearGradient(X,0,X+w2,0);for(let j=0;j<=8;j++)g.addColorStop(j/8,j%2?'#6a4bb8':'#46308a');c.save();c.beginPath();c.rect(0,150,1920,700);c.clip();c.globalAlpha=a;c.fillStyle=g;c.beginPath();c.moveTo(X,yy);c.lineTo(X+w2,yy);c.lineTo(X+w2,yy+h+24);for(let j=0;j<4;j++)c.quadraticCurveTo(X+w2-w2/4*(j+.5),yy+h+50,X+w2-w2/4*(j+1),yy+h+24);c.closePath();c.fill();const z=Math.min(w*.7,h*.45);tx(s,x+w/2,yy+h*.5+z*.4,z,W,'center',a);c.restore()}
// 番号の丸
const no=(s,x,y,r,a=1,col='#dfe5ee')=>{if(a<=0)return;c.globalAlpha=a;c.fillStyle=col;c.beginPath();c.arc(x,y,r,0,7);c.fill();c.globalAlpha=1;tx(s,x,y+r*.42,r*1.2,BG,'center',a)};
// パタパタと数字が回る板
function flap(s,x,y,z,u){if(u<0)return;const w=z*.78;[...s].forEach((ch,j)=>{const X=x+j*w,dg=/\d/.test(ch),on=u>j*.07+.25;if(ch==','){tx(',',X+w*.3,y,z,Y,'center',cl(u*4));return}box(X,y-z*.96,w-5,z*1.2,'#0a111d',cl(u*4),7);tx(dg&&!on?String(Math.floor(u*22+j*7)%10):ch,X+(w-5)/2,y,z,dg?Y:W,'center',cl(u*4));bar(X,y-z*.38,w-5,2,'#243552')})}
const HT=['1着の馬','3着までの馬','1着と2着の枠','1着と2着','3着までの2頭','1着→2着','3着までの3頭','1着→2着→3着'];
const R1=[1,0,2,4,5,3,7,6],R2=[2,1,3,4,0,6,5,7]; // 順位：全通り／人気どおりの1点
const eight=(f)=>{for(let k=0;k<8;k++)f(k,110+k*216,180)};
const D=[
// いちばん損する馬券は？
async(t,A,i)=>{const pos=k=>[110+(k%4)*436,120+Math.floor(k/4)*356],at=k=>k<5?A(1)+.1+k*.95:A(2)+.1+(k-5)*1.1;
 if(t<A(1)){await art('ban-g-takamatsu.jpg',t/6,.5);dark(.5);tb('馬券は 8種類',960,500,230,W,'center',i(0))}
 else if(t<A(5)){for(let k=0;k<8;k++){const[x,y]=pos(k),a=ez((t-at(k))/.35);tk(k,x,y+40*(1-a),392,312,a,HT[k],{z:104,s:50,dim:t>A(3)?.35:1})}if(t>A(3)){tb('全部の組み合わせを買ったら',960,370,112,W,'center',i(3));tb('いちばん損するのは？',960,600,170,Y,'center',i(4))}}
 else if(t<A(6)){await run3d(t);dark(.55);tb('8種類 × 10,334レース × 全通り',960,330,96,W,'center',i(5));tb('32億7,327万円',960,590,220,Y,'center',ez((t-A(5)-.8)/.5))}
 else if(t<A(7)){tk(1,200,150,640,560,i(6),'当たりやすい',{z:170,s:84});tk(7,1080,150,640,560,ez((t-A(6)-1.8)/.4),'夢が大きい',{z:170,s:84});tx('それとも',960,790,60,G,'center',ez((t-A(6)-1.5)/.4))}
 else{const hot=Math.floor((t-A(7))*3)%8;for(let k=0;k<8;k++){const[x,y]=pos(k);tk(k,x,y+(k==hot&&t<A(8)?-14:0),392,312,1,HT[k],{z:104,s:50,dim:t>A(8)?.28:k==hot?1:.5})}if(t>A(8))tb('答えは、少し意外な馬券',960,500,150,Y,'center',i(8));else tb('どれを選ぶ？',960,485,150,W,'center',i(7))}},
// 8種類を1分で
async(t,A,i)=>{
 if(t<A(1)){await art('ban-g-yasuda.jpg',t/6,.5);dark(.5);tb('8種類を、1分で',960,500,200,W,'center',i(0));return}
 if(t<A(9)){const P=[['1着','5',1190],['2着','2',690],['3着','9',190]];box(60,60,1800,360,CARD,1,24);for(let k=0;k<3;k++){const[r,n,x]=P[k];await horse(k,x,110,280,t+k*.2,1);tx(r,x-20,350,64,k?W:Y,'center');no(n,x+340,130,46,1,['#ffd800','#dfe5ee','#dfe5ee'][k])}line([[1600,70],[1600,410]],R,10);tx('ゴール',1725,255,52,W,'center')}
 const T=(k,x,w,a,sub)=>tk(k,x,480,w,300,a,sub,{z:120,s:50});
 if(t<A(2)){tx('この結果なら、当たりは？',960,660,110,W,'center',ez((t-A(1)-2)/.5))}
 else if(t<A(3)){T(0,80,380,i(2),'1着の馬');no('5',580,630,72,ez((t-A(2)-.6)/.3));const a=ez((t-A(2)-2.6)/.4);T(1,800,380,a,'3着までの馬');['5','2','9'].forEach((n,j)=>no(n,1300+j*190,600,72,ez((t-A(2)-3.2-j*.25)/.3)));tx('どれか1頭でOK',1490,770,56,G,'center',a)}
 else if(t<A(9)){const m=[3,4,5,6,7,8].filter(n=>t>=A(n)).at(-1),a=i(m),b=ez((t-A(m)-.8)/.35);const C=(L,x=760,s='-',y=630)=>L.forEach((n,j)=>{no(n,x+j*250,y,80,b);if(j)tx(s,x+j*250-125,y+32,90,W,'center',b)});
  if(m==3){T(3,120,440,a,'1着と2着');C(['2','5']);tx('順番は自由',1500,655,84,GR,'center',b)}
  if(m==4){T(2,120,440,a,'1着と2着の枠');[['枠1','#fff'],['枠3','#ff5a4f']].forEach(([n,col],j)=>{box(680+j*290,550,210,160,col,b,18);tx(n,785+j*290,655,84,BG,'center',b)});tx('-',930,662,90,W,'center',b);tx('18頭立てのとき',1500,655,76,G,'center',b)}
  if(m==5){T(4,120,440,a,'3着までの2頭');[['2','5'],['5','9'],['2','9']].forEach((q,j)=>{const e=ez((t-A(5)-.8-j*.35)/.3),x=720+j*390;no(q[0],x,600,66,e);tx('-',x+92,630,80,W,'center',e);no(q[1],x+184,600,66,e)});tx('3つとも当たり',1200,770,60,GR,'center',ez((t-A(5)-2)/.4))}
  if(m==6){T(5,120,440,a,'1着→2着');C(['5','2'],760,'→');tx('順番どおり',1500,655,84,R,'center',b)}
  if(m==7){T(6,120,440,a,'3着までの3頭');C(['2','5','9'],720);tx('順番は自由',1600,655,76,GR,'center',b)}
  if(m==8){T(7,120,440,a,'1着→2着→3着');C(['5','2','9'],720,'→');tx('順番どおり',1600,655,76,R,'center',b)}}
 else{head('でたらめに1点だけ買うと','18頭立てのとき');[[1,6],[0,18],[2,36],[4,51],[3,153],[5,306],[6,816],[7,4896]].forEach(([k,n],j)=>{const a=ez((t-A(9)-.2-j*.22)/.35),h=(70+j*62)*a,x=100+j*218;box(x,760-h,196,h,K[k][1],a,12);tx(K[k][0],x+98,815,50,W,'center',a);tx(num(n)+'回に',x+98,706-h,44,j==7?Y:W,'center',a,200);tx('1回',x+98,750-h,40,j==7?Y:W,'center',a)})}},
// 6,396通り
async(t,A,i)=>{
 if(t<A(1)){await zk('calc',90,190,540,1);tx('全部の組み合わせを',1250,400,110,W,'center',i(0));tx('100円ずつ',1250,600,190,Y,'center',ez((t-A(0)-1)/.5))}
 else if(t<A(7)){const fin=[18,36,72,225,378,684,1500,6396],T0=[A(1),A(1)+1.4,A(1)+4.2,A(2),A(2)+.7,A(3),A(4),A(5)],Du=[.4,.4,.4,.6,.6,.9,1.3,2.6];let p=0;for(let j=0;j<8;j++)if(t>=T0[j]){const b=j?fin[j-1]:0;p=b+(fin[j]-b)*cl((t-T0[j])/Du[j])}p=Math.floor(p);
  head('18頭立て、1レースの全部の組み合わせ','1マス＝100円');for(let n=0,k=0;n<6396;n++){while(n>=fin[k])k++;const x=99+Math.floor(n/52)*14,y=160+(n%52)*10.6;c.fillStyle=n<p?K[k][1]:'#1b2942';c.fillRect(x,y,12,8.8)}
  const L=[0,1,2,3,4,5,6,7];L.forEach(k=>{const a=ez((t-T0[k])/.3),x=99+k*216;bar(x,728,200,12,K[k][1],a);tx(K[k][0],x+100,782,40,W,'center',a,200);tx(num(K[k][4])+'点',x+100,832,44,K[k][1],'center',a,200)});
  if(t>A(6)){dark(.72);tb('6,396点',960,390,230,W,'center',i(6));tb('1レースで 639,600円',960,620,130,Y,'center',ez((t-A(6)-2.2)/.5))}}
 else{await run3d(t,300);dark(.55);tb('2023年11月 〜 2026年10月',960,320,110,W,'center',i(7));tb('10,334レース',960,590,230,Y,'center',i(8))}},
// 公式の払戻率
async(t,A,i)=>{
 if(t<A(4)){const g=ez((t-A(1)-.8)/1.3),v=t<A(1)?100*cl((t-A(0)-.3)/1.4):100-24*g;head(t<A(1)?'結果の前に':'馬券を買うと');tank(null,360,210,460,560,v,t,{col:Y,noname:1});if(t<A(1))tx('みんなが買ったお金',1330,500,84,W,'center',i(0));else{c.globalAlpha=1;box(826,300,330,34,'#a9bad6',i(1),8);box(1130,300,34,120,'#a9bad6',i(1),8);if(g>0)box(1136,420,22,300*cl((t-A(1)-.5)*2),Y,t<A(1)+2.6?1:0,8);box(1010,600,300,190,'#1b2942',i(1),14);if(g>0)box(1016,785-120*g,288,120*g,Y,.75,10);tx('先に引かれる',1160,580,50,'#ffb3ac','center',i(1));if(t>A(2)){tx('残りが',590,510,84,BG,'center',i(2));tx('払い戻し',590,630,92,BG,'center',i(2))}if(t>A(3)){tx('割合は',1620,400,80,W,'center',i(3));tx('種類ごとに違う',1620,510,72,Y,'center',i(3),520)}}}
 else{const off=t>A(8),at=k=>k<2?A(4):k<5?A(5):k<7?A(6):A(7);head('払い戻しに回る割合','JRAの公表値');eight((k,x)=>{const e=ez((t-at(k)-.3)/.9),v=100-(100-K[k][3])*e;tank(k,x,210,180,490,v,t,{val:K[k][3]+'%',va:e,vz:54,dim:t>A(7)&&k<7&&t<A(9)?.45:1,hot:k==7&&t>A(7)&&t<A(9)})});
  if(off&&t<A(9)){tb('いちばん損するのは 3連単 のはず',960,470,112,Y,'center',i(8))}if(t>A(9)){eight((k,x)=>cloth(x,210,180,490,1-cl((t-A(9)-k*.08)/.5)));if(t>A(9)+1.3)tb('本当の結果は？',960,500,190,W,'center',ez((t-A(9)-1.3)/.4))}}},
// 発表1
async(t,A,i)=>{head('結果発表①','10,334レース・全通り');const g0=ez((t-A(1)-2.5)/1.6),g1=ez((t-A(4)+.5)/1.4),v0=100-28.7*g0,v1=100-28.2*g1;
 tank(0,190,210,330,500,v0,t,{val:p1(71.3),va:i(2),vz:84,nz:64,vc:Y,iv:t>A(5)});cloth(190,210,330,500,cl((t-A(0)-.2)/.9));
 tank(1,1080,210,330,500,v1,t,{val:p1(71.8),va:i(4),vz:84,nz:64,vc:Y,iv:t>A(5)});cloth(1080,210,330,500,cl((t-A(3)-.1)/.9));
 if(t>A(1)&&t<A(5)){tx('使った',560,330,48,G,'left',i(1));tx('1,418万円',560,410,72,W,'left',i(1));tx('戻った',560,540,48,G,'left',ez((t-A(1)-2.4)/.4));tx('1,011万円',560,620,72,Y,'left',ez((t-A(1)-2.4)/.4))}
 if(t>A(4)&&t<A(5)){tx('使った',1450,330,48,G,'left',i(4));tx('1,418万円',1450,410,72,W,'left',i(4));tx('戻った',1450,540,48,G,'left',i(4));tx('1,018万円',1450,620,72,Y,'left',i(4))}
 if(t>A(5)){const y=210+500-488*.8;line([[150,y],[1450,y]],W,5,[16,12]);tx('公式 80%',1480,y+18,62,W,'left',i(5));[[560,'−8.7'],[1450,'−8.2']].forEach(([x,s])=>{tx(s,x,520,110,R,'left',i(5));tx('ポイント',x,590,52,R,'left',i(5))})}
 if(t>A(6)&&t<A(7)){dark(.72);tb('人気のない馬まで',960,380,130,W,'center',i(6));tb('全部買っているから',960,580,160,Y,'center',ez((t-A(6)-1)/.4))}
 if(t>A(7)){dark(.72);[['1位','複勝',1],['2位','単勝',0]].forEach(([r,n,k],j)=>{const a=ez((t-A(7)-.8-j*.5)/.4);tx(r,520+j*880,230,90,W,'center',a);tk(k,300+j*880,280,440,400,a,p1(K[k][2]),{z:150,s:96})})}},
// 発表2
async(t,A,i)=>{const O=[2,4,5,3],X=j=>140+j*440;head('結果発表②','2頭を当てる馬券');
 O.forEach((k,j)=>{const n=j+1,g=ez((t-A(n)-.7)/1),v=100-(100-K[k][2])*g,d=t>A(7)&&![4,5].includes(k)?.3:1;tank(k,X(j),210,300,500,v,t,{val:p1(K[k][2]),va:ez((t-A(n)-1)/.4),vz:80,nz:60,vc:Y,dim:d,iv:t>A(5)});cloth(X(j),210,300,500,cl((t-A(n)+.15)/.8))});
 if(t>A(5)&&t<A(7)){const y=210+500-488*.6;line([[100,y],[1820,y]],R,6,[18,12]);if(t<A(6)){tb('60%',1790,y-26,80,R,'right',i(5))}else tb('ほとんど 横並び',960,345,120,W,'center',i(6))}
 if(t>A(7)){tb('＝',X(1)+370,520,140,W,'center',i(7));tb('当てやすさは違うのに、同じ',960,300,100,Y,'center',ez((t-A(7)-1.5)/.5))}},
// 発表3
async(t,A,i)=>{
 if(t<A(6)){head('結果発表③','残りの2つ');const g7=ez((t-A(2)+.3)/1.4),g6=ez((t-A(5)+.3)/1.8),wob=t>A(4)&&t<A(5)?Math.sin(t*26)*5:0;
  tank(7,230,210,380,500,100-42.3*g7,t,{val:p1(57.7),va:i(2),vz:96,nz:64,vc:Y,dim:t>A(4)?.5:1});cloth(230,210,380,500,cl((t-A(2)+.8)/.8));
  tank(6,1230,210,380,500,100-48.4*g6,t,{val:p1(51.6),va:ez((t-A(5)-.5)/.4),vz:110,nz:64,vc:R});cloth(1230+wob,210,380,500,cl((t-A(5)+.8)/.8));
  if(t>A(1)&&t<A(4)){tx('使ったお金',680,360,50,G,'left',i(1));tx('24億円',680,460,110,W,'left',i(1))}if(t>A(3)&&t<A(4))tx('思ったほど 低くない',680,620,50,GR,'left',i(3))}
 else if(t<A(7)){head('全通り買って、戻った割合','8種類の順位');const L=R1.map(k=>[K[k][0],K[k][2],k==6?R:k==7?K[7][1]:MID]);hbars({L,max:80,f:p1,a:j=>cl((t-A(6)-j*.1)/.6),x:300,lw:260,y:160,h:660,w:980,z:54});R1.forEach((k,j)=>tx(j+1+'位',120,160+82.5*j+56,54,j==7?R:G,'left'))}
 else if(t<A(8)){await zk('think',70,190,540);tx('たまたま、かも？',1270,420,130,W,'center',i(7));tx('1年ずつ 分けると',1270,620,110,Y,'center',ez((t-A(7)-1.6)/.4))}
 else{head('1年ごとの、戻った割合','赤＝最下位');YR.forEach(([n,V],j)=>{const a=ez((t-A(8)-j*1.15)/.4),x=80+j*606;box(x,160,570,660,CARD,a,20);tx(n,x+285,230,60,W,'center',a);V.forEach((v,k)=>{const y=260+k*68,l=k==6,g=ez((t-A(8)-j*1.15-.2)/.7);tx(K[k][0],x+30,y+46,40,l?R:W,'left',a,120);bar(x+160,y+8,280*v/80*g,48,l?R:'#4a5f85',a);tx(p1(v),x+180+280*v/80,y+48,40,l?R:W,'left',a)})});if(t>A(9)){dark(.66);tb('3年とも、最下位は',960,370,110,W,'center',i(9));tb('3連複',960,640,260,R,'center',ez((t-A(9)-.9)/.4))}}},
// 大穴
async(t,A,i)=>{
 if(t<A(2)){head('公式の数字と、本当の結果');[['公式の割合',75,72.5,0],['戻った割合',51.6,57.7,1]].forEach(([n,a6,a7,l],j)=>{const e=i(l),x=120+j*880;box(x,170,800,630,CARD,e,24);tx(n,x+400,260,66,W,'center',e);[[6,a6],[7,a7]].forEach(([k,v],m)=>{const hi=j?m==1:m==0,h=390*v/80*ez((t-A(l)-.3)/.7);bar(x+130+m*310,720-h,230,h,K[k][1],e*(hi?1:.45));tx(K[k][0],x+245+m*310,780,54,W,'center',e);tx(v+'%',x+245+m*310,700-h,62,hi?Y:G,'center',e)})});if(t>A(1)+1.4)tb('逆転',960,500,130,R,'center',ez((t-A(1)-1.4)/.3))}
 else if(t<A(3)){for(let k=0;k<3;k++)await horse(k,60+k*610,230,430,t+k*.3,1);dark(.4);tb('馬の人気で 分けてみる',960,500,160,Y,'center',i(2))}
 else if(t<A(9)){head('組み合わせに入った馬の人気','戻った割合');const y0=720,s=6.6;[[0,'9番人気まで だけ',[[6,68.8,4,0],[7,69.8,4,2.3]]],[1,'10番人気以下 入り',[[7,54.6,7,0],[6,47,7,2.8]]]].forEach(([j,n,B])=>{const on=j?t>A(6):1,x=170+j*880;tx(n,x+330,800,60,on?W:'#3a4a66','center',j?Math.max(.4,i(6)):i(3));B.forEach(([k,v,l,dl],m)=>{const e=ez((t-A(l)-dl)/.6),h=v*s*e;bar(x+60+m*290,y0-h,240,h,K[k][1],e);tx(K[k][0],x+180+m*290,y0-h+92,56,BG,'center',e);tx(p1(v).replace('47.0','47'),x+180+m*290,y0-h+180,74,BG,'center',e)})});if(t<A(4))for(let q=0;q<18;q++){const a=ez((t-A(3)-.2-q*.06)/.3);no(String(q+1),330+(q%9)*157,350+Math.floor(q/9)*170,62,a*(q<9?1:.25),q<9?Y:'#8fa3c4')}if(t>A(6)&&t<A(7))for(let q=9;q<18;q++)no(String(q+1),1110+((q-9)%5)*150,330+Math.floor((q-9)/5)*160,60,ez((t-A(6)-.3-(q-9)*.06)/.3),'#b98be8');line([[120,y0],[1800,y0]],G,3);if(t>A(5)&&t<A(6))tb('ほぼ同じ',500,y0-110,110,W,'center',i(5));if(t>A(8)){line([[1010,y0-50*s],[1800,y0-50*s]],R,6,[16,12]);tb('半分',1810,y0-50*s-22,64,R,'right',i(8));tb('半分も戻らない',1390,270,110,R,'center',i(8))}}
 else{head('全通りで買った馬券を、100枚にすると');for(let n=0;n<100;n++){const big=n<79,a=ez((t-A(9)-n*.016)/.25),x=100+(n%20)*87,y=170+Math.floor(n/20)*104;box(x,y,78,92,big?'#5d3a86':Y,a,9);tx(big?'穴':'',x+39,y+62,42,'#e3ccff','center',a)}tx('大穴入り 79枚',100,790,90,'#d9b8ff','left',ez((t-A(9)-1.8)/.4));tx('それ以外 21枚',1820,790,70,Y,'right',ez((t-A(9)-2.2)/.4))}},
// 3連単の秘密
async(t,A,i)=>{
 if(t<A(1)){await art('ban-g-victoria.jpg',t/6,.5);dark(.52);tb('3連単の 秘密',960,510,210,Y,'center',i(0))}
 else if(t<A(4)){head('同じ3頭を、当てるなら');tk(6,120,230,400,460,i(1),'2-5-9',{z:120,s:90});tx('1点＝100円',320,770,62,W,'center',i(1));[['2→5→9'],['2→9→5'],['5→2→9'],['5→9→2'],['9→2→5'],['9→5→2']].forEach(([s],j)=>tk(7,720+(j%3)*380,190+Math.floor(j/3)*270,350,240,ez((t-A(2)-.6-j*.18)/.3),s,{z:72,s:62}));tx('6点＝600円',1270,790,62,W,'center',ez((t-A(2)-1.7)/.4));if(t>A(3)){dark(.7);tb('払い戻しが 6倍 で、やっと同じ',960,500,120,Y,'center',i(3))}}
 else{head('3連単の払い戻しは、3連複の何倍？','勝った馬の人気ごと');const y0=740,s=58,V=[['1番人気',3.7,A(4)+1.6],['2〜3番人気',4.8,A(5)+1.2],['4〜6番人気',5.8,A(6)+1.2],['7番人気以下',9.1,A(8)],['全部の合計',6.7,A(9)+2.6]];V.forEach(([n,v,a],j)=>{const e=ez((t-a)/.6),h=v*s*e,x=110+j*350,on=j==3?t>A(7):j==4?t>A(9):t>a-1.4;if(j==4)line([[x-22,170],[x-22,800]],LINE,4);tx(n,x+140,805,48,W,'center',on?1:.3,320);bar(x+20,y0-h,240,h,v>6?j==4?K[7][1]:Y:MID,e);tx(v+'倍',x+140,y0-h+128,80,BG,'center',e)});line([[90,y0],[1830,y0]],G,3);line([[90,y0-6*s],[1830,y0-6*s]],R,5,[16,12]);tx('6倍で同じ',100,y0-6*s-20,50,R);if(t>A(10)){dark(.66);tb('6倍を超えたぶん',960,370,120,W,'center',i(10));tb('3連単のほうが 多く戻った',960,580,140,Y,'center',ez((t-A(10)-1.4)/.4))}}},
// いっせいに跳ねた日
async(t,A,i)=>{
 if(t<A(3)){await art('ban-g-turf-winter.jpg',t/12,.5);dark(.52);if(t<A(1))tb('大荒れの、いちばん極端な日',960,500,130,W,'center',i(0));else if(t<A(2)){tb('2026年1月31日',960,370,120,W,'center',i(1));tb('小倉 第6レース',960,590,190,Y,'center',ez((t-A(1)-1.6)/.4))}else[['1着','18番人気'],['2着','17番人気'],['3着','10番人気']].forEach(([a,b],j)=>{const e=ez((t-A(2)-j*1.2)/.4);tb(a,560,270+j*210,110,W,'right',e);tb(b,640,275+j*210,150,Y,'left',e)})}
 else if(t<A(7)){head('小倉 第6レースの払い戻し','100円あたり');const C=['2番','12番 ほか','枠 1-6','2-12','2-12 ほか','2→12','2-12-15','2→12→15'],V=['38,820円','8,370円','11,540円','615,560円','160,770円','1,749,330円','3,554,740円','58,367,060円'],T0=[A(3)+.3,A(3)+.9,A(3)+1.5,A(3)+2.6,A(4)-.9,A(4)-.4,A(4)+.9,A(5)+.8];V.forEach((s,k)=>{const y=152+k*84,u=t-T0[k];box(90,y,1740,76,k==7&&u>0?'#31244f':CARD,1,10);box(110,y+9,190,58,K[k][1],1,8);tx(K[k][0],205,y+54,44,BG,'center',1,180);tx(C[k],350,y+55,48,W,'left',cl(u*3));flap(s,1800-s.length*49,y+58,62,u)});
  if(t>A(6)){dark(.74);tb('639,600円',960,290,130,W,'center',i(6));tb('↓',960,410,80,G,'center',i(6));tb('64,671,540円',960,620,230,Y,'center',ez((t-A(6)-3)/.5))}}
 else{head('323日を、1日ずつ見ると','黄色＝8種類の合計がプラス');[...DATA.win].forEach((w,n)=>{const a=cl((t-A(7)-n*.006)/.2);box(100+(n%36)*48,165+Math.floor(n/36)*52,42,46,w=='1'?Y:'#2b3a55',a,8)});tx('プラスの日',330,790,64,G,'left',i(8));tx('323日中 34日',700,795,120,Y,'left',i(8));if(t>A(9)){dark(.68);tb('10日に1日くらい',960,500,190,W,'center',i(9))}}},
// 人気どおりの1点
async(t,A,i)=>{
 if(t<A(2)){await art('ban-strategy.jpg',t/12,.5);dark(.55);if(t<A(1))tb('全部買うのを、やめると？',960,500,140,W,'center',i(0));else{tb('人気どおりの',960,370,130,W,'center',i(1));tb('1点だけ',960,620,240,Y,'center',ez((t-A(1)-1)/.4))}}
 else if(t<A(3)){head('買うのは、毎レース1点ずつ');[[0,'1番人気',0],[3,'1番-2番人気',2.2],[7,'1番→2番→3番',4]].forEach(([k,s,d],j)=>tk(k,100+j*590,200,540,520,ez((t-A(2)-d)/.4),s,{z:160,s:76}))}
 else if(t<A(8)){const X0=620,X1=1300,y=r=>205+r*82,p=ez((t-A(3)-1)/1.8),F=t>A(7)?[7]:t>A(6)?[7]:t>A(5)?[6]:t>A(4)?[2,1]:null;tx('全通り',X0-40,150,56,G,'right');tx('人気どおりの1点',X1+40,150,56,G,'left',i(3));for(let k=0;k<8;k++){const a=F&&!F.includes(k)?.2:1,r0=R1.indexOf(k),r1=R2.indexOf(k),P=[];for(let q=0;q<=40*p;q++){const u=q/40,e=u*u*(3-2*u);P.push([X0+(X1-X0)*u,y(r0)+(y(r1)-y(r0))*e])}c.globalAlpha=a;line(P,K[k][1],F&&a==1?18:10);c.globalAlpha=a;no('',X0,y(r0),16,a,K[k][1]);tx(`${K[k][0]}  ${p1(K[k][2])}`,X0-40,y(r0)+18,50,a==1?W:W,'right',a);if(p>.97){no('',X1,y(r1),16,a,K[k][1]);tx(`${r1+1}位 ${K[k][0]}  ${p1(K[k][5])}`,X1+40,y(r1)+18,F&&a==1?58:50,F&&a==1?Y:W,'left',a*ez((t-A(3)-2.7)/.4))}}c.globalAlpha=1;if(t>A(7))tb('70.4%',960,560,200,R,'center',i(7))}
 else{head('人気どおりの3連単は、何回に1回？','10,334レースで247回');for(let n=0;n<42;n++){const hit=n==23,a=ez((t-A(8)-n*.03)/.25);tk(7,105+(n%14)*123,170+Math.floor(n/14)*180,112,160,a,hit?'的中':'',{z:30,s:38,dim:hit&&t>A(9)-.5||t<A(9)-.5?1:.25})}tx('42レースに 1回',960,810,110,Y,'center',i(9))}},
// 合計
async(t,A,i)=>{
 if(t<A(4)){head('8種類の合計','3年間');const g=ez((t-A(2)-.4)/1.8);tank(null,130,200,380,570,t<A(1)?100*cl((t-A(0))/1.5):100-42.6*g,t,{col:Y,noname:1,val:'57.4%',va:ez((t-A(2)-1.8)/.4),vz:96});tx('使った',640,225,54,G,'left',i(1));tx('32億7,327万4,000円',1810,335,112,W,'right',i(1));tx('戻った',640,425,54,G,'left',i(2));tx('18億7,881万2,880円',1810,535,112,Y,'right',i(2));line([[630,580],[1820,580]],G,4);tx('差し引き',640,655,54,G,'left',i(3));tx('−13億9,446万円',1810,775,140,R,'right',i(3))}
 else if(t<A(5)){for(let k=0;k<8;k++){const x=110+(k%4)*436,y=110+Math.floor(k/4)*356,a=ez((t-A(4)-.2-k*.12)/.3);tk(k,x,y,392,312,1,'的中',{z:104,s:92})}dark(.62);tb('毎回、8種類とも的中',960,390,140,W,'center',i(4));tb('それでも、これだけ減った',960,600,130,R,'center',ez((t-A(4)-1.8)/.4))}
 else if(t<A(6)){head('どの種類でも、全部買えば減っていく','戻った割合');eight((k,x)=>tank(k,x,210,180,490,100-(100-K[k][2])*ez((t-A(5)-.2)/1.2),t,{val:p1(K[k][2]),vz:54,va:ez((t-A(5)-1)/.4)}))}
 else{head('「全通り」から「人気どおりの1点」へ','戻った割合');const X=v=>420+(v-45)*31;[50,60,70,80,90].forEach(v=>{line([[X(v),165],[X(v),775]],LINE,3);tx(v+'%',X(v),825,40,G,'center')});K.forEach(([n,col,a,,,b],k)=>{const y=205+k*76,p=ez((t-A(6)-.3-k*.12)/.9),x0=X(a),x1=X(a+(b-a)*p);tx(n,110,y+18,52,W);line([[x0,y],[x1,y]],col,16);no('',x0,y,16,1,'#8fa3c4');no('',x1,y,24,1,col);tx(p1(b),x1+44,y+18,48,col,'left',cl(p*4-3))})}},
// まとめ
async(t,A,i,E)=>{
 if(t<A(3)){head('まとめ');[[6,'全部買うと','戻りは 51.6%',1],[7,'人気どおりの1点だと','戻りは 70.4%',2]].forEach(([k,n,s,a],j)=>{const x=100+j*880,e=i(a);box(x,170,840,640,CARD,1,26);tx(n,x+420,265,68,W,'center',1);tx('いちばん損するのは',x+420,345,50,G,'center',1);if(e<=0)tx('？',x+420,640,240,G,'center',.5);tk(k,x+150,385,540,390,e,s,{z:150,s:76})})}
 else if(t<A(4)){head('馬券の種類よりも');const out=[1,3,4,6,7];for(let k=0;k<8;k++){const x=90+(k%4)*440,y=170+Math.floor(k/4)*310,l=out.includes(k),a=ez((t-A(3)-1.6-k*.08)/.3);await horse(k%3,x,y,290,l&&a>.5?4/18.6:t+k*.2,l?1-.8*a:1);if(l)tx('×',x+190,y+220,200,R,'center',a)}tb('どの馬を 外すか',960,500,190,Y,'center',ez((t-A(3)-2.4)/.4))}
 else if(t<A(6)){await art('ban-results.jpg',(t-A(4))/12,.5);dark(.58);tb('競馬全頭ログ',960,330,190,Y,'center',i(4));tb('毎日、全部の馬をAIが採点',960,530,100,W,'center',i(5));tb('買う馬と、外す馬を分ける',960,690,100,W,'center',ez((t-A(5)-2)/.4))}
 else if(t<A(8)){await zk(t<A(7)?'study':'megaphone',60,200,540);if(t<A(7)){tx('まだ プラスではない',1270,320,84,G,'center',i(6));tx('目標',1270,450,64,G,'center',ez((t-A(6)-1.6)/.4));tx('1円でも増やす',1270,620,146,Y,'center',ez((t-A(6)-1.6)/.4))}else{tx('当たりも外れも、全部公開',1270,400,92,W,'center',i(7));tx('リンクは 説明欄',1270,600,140,Y,'center',ez((t-A(7)-1.6)/.4))}}
 else if(t<A(10)){for(let k=0;k<8;k++)tk(k,110+(k%4)*436,60+Math.floor(k/4)*252,392,232,1,p1(K[k][2]),{z:88,s:66});tx('最初に選んだのは、どれ？',960,660,110,W,'center',i(8));tx('コメントで教えてください',960,790,80,Y,'center',i(9))}
 else if(t<E-9){tx('馬券は20歳になってから',960,430,120,W,'center',i(10));tx('この動画は馬券をすすめるものではありません',960,590,60,G,'center',i(10))}
 else endcard(t,E)}
];

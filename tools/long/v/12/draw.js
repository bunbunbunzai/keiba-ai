// 12本目：負けたら倍を3年。見せ方は「ドット絵のゲーム」。低い解像度（480×213）に描いて4倍にのばす
const off=(w,h)=>{const o=document.createElement('canvas');o.width=w;o.height=h;return o};
const LW=480,LH=213,lo=off(LW,LH),g=lo.getContext('2d'),NK='#0a0c1e',YE='#ffe14a',RE='#ff6b5e',GE='#7dffa0',BU='#8fd0ff',GR2='#8f97b8';
const rc=(x,y,w,h,col)=>{g.fillStyle=col;g.fillRect(Math.round(x),Math.round(y),Math.round(w),Math.round(h))};
const flush=()=>{c.imageSmoothingEnabled=false;c.drawImage(lo,0,0,LW*4,LH*4);c.imageSmoothingEnabled=true};
// ドットの字
const TC=new Map();
function pt(s,x,y,z,col='#fff',al='left',{q,a=1,mw}={}){if(a<=0||!s)return;q=q||(z>=150?5:z>=96?4:z>=60?3:2);const k=s+'|'+z+col+q;let m=TC.get(k);if(!m){const f=z/q,o=off(4,4),b=o.getContext('2d');b.font=f+'px N';const w=Math.ceil(b.measureText(s).width)+4;o.width=w;o.height=Math.ceil(f*1.45);const e=o.getContext('2d',{willReadFrequently:true});e.font=f+'px N';e.fillStyle=col;e.fillText(s,2,f*1.08);const d=e.getImageData(0,0,w,o.height);for(let i=3;i<d.data.length;i+=4)d.data[i]=d.data[i]>105?255:0;e.putImageData(d,0,0);m={o,w,f};if(TC.size>1500)TC.clear();TC.set(k,m)}
 let W=m.w*q;const r=mw&&W>mw?mw/W:1;W*=r;const X=Math.round((al=='center'?x-W/2:al=='right'?x-W:x)/q)*q;c.imageSmoothingEnabled=false;c.globalAlpha=a;c.drawImage(m.o,X,Math.round((y-m.f*1.08*q)/q)*q,W,m.o.height*q);c.globalAlpha=1;c.imageSmoothingEnabled=true}
// 影つき
function ps(s,x,y,z,col,al='center',o={}){pt(s,x+z*.06,y+z*.06,z,'#05060f',al,o);pt(s,x,y,z,col,al,o)}
function win(x,y,w,h,{a=1,col=NK,bd='#fff'}={}){if(a<=0||w<40||h<40)return;c.globalAlpha=a;const B=(x,y,w,h,f)=>{c.fillStyle=f;c.fillRect(x,y,w,h)};B(x+6,y,w-12,h,bd);B(x,y+6,w,h-12,bd);B(x+6,y+6,w-12,h-12,col);B(x+15,y+12,w-30,h-24,bd);B(x+12,y+15,w-24,h-30,bd);B(x+18,y+18,w-36,h-36,col);c.globalAlpha=1}
// 1文字ずつ出るメッセージ。L=[字, 出る秒, 色?]
function msg(t,L,{y,h}={}){h=h||50+84*L.length;y=y||832-h;win(60,y,1800,h);let end=0;L.forEach(([s,a,col],j)=>{const n=Math.floor((t-a)*24);if(n>0)pt(s.slice(0,n),120,y+92+84*j,66,col||'#fff','left',{mw:1680});if(n>=s.length)end=j+1});if(end==L.length&&Math.floor(t*2)%2)pt('▼',1800,y+h-26,44,'#fff','center')}
function hud(m,bet,lose,{red}={}){win(36,28,660,262,{bd:red?RE:'#fff'});[['お金',num(m)+'円'],['賭け金',num(bet)+'円'],['連敗',String(lose)]].forEach(([a,b],j)=>{pt(a,84,112+68*j,54,j==0&&red?RE:BU);pt(b,650,112+68*j,54,j==0&&red?RE:j==2&&lose>6?RE:'#fff','right')})}
// 絵をドットにする
const PX=new Map();
async function pic(u,h){const k=u+h;let o=PX.get(k);if(!o){const I=await img(u),w=Math.round(h*I.width/I.height);o=off(w,h);const q=o.getContext('2d',{willReadFrequently:true});q.imageSmoothingQuality='high';q.drawImage(I,0,0,w,h);const d=q.getImageData(0,0,w,h);for(let i=3;i<d.data.length;i+=4)d.data[i]=d.data[i]>120?255:0;q.putImageData(d,0,0);PX.set(k,o)}return o}
async function hero(n,x,y,h,{flip,a=1}={}){const o=await pic(ART+'zk-'+n+'.png',h);g.globalAlpha=a;if(flip){g.save();g.translate(Math.round(x+o.width),Math.round(y));g.scale(-1,1);g.drawImage(o,0,0);g.restore()}else g.drawImage(o,Math.round(x),Math.round(y));g.globalAlpha=1}
// 野原
function field(t,{night,snow,v=14}={}){const sp=t*v,wr=(x,w)=>((x%w)+w)%w;rc(0,0,LW,LH,night?'#161c44':'#74c7ff');
 if(night)for(let j=0;j<46;j++)rc((j*97)%LW,(j*53)%96,1,1,j%3?'#8f97d0':'#fff');else for(let j=0;j<5;j++){const x=wr(j*120-sp*.25,LW+80)-60,y=18+(j*37)%44;rc(x,y,34,8,'#fff');rc(x+7,y-5,18,6,'#fff')}
 for(let j=0;j<7;j++){const x=wr(j*92-sp*.4,LW+160)-130;for(let k=0;k<20;k++)rc(x+k*3,118-k*2,126-k*6,2,night?'#27356e':snow&&k>12?'#fff':'#5f9fd6')}
 rc(0,118,LW,95,night?'#1c5a40':snow?'#e9f2fb':'#4cb451');for(let j=0;j<60;j++)rc(wr(j*41-sp,LW+10)-5,122+(j*29)%88,3,1,night?'#2a7a55':snow?'#c9d9ec':'#379640');
 for(let j=0;j<5;j++){const x=wr(j*107-sp,LW+60)-40;rc(x+8,112,5,14,'#7a4a2a');rc(x,90,21,24,night?'#175238':snow?'#dfeaf6':'#2c8a46');rc(x+3,85,15,6,night?'#175238':snow?'#fff':'#2c8a46')}
 rc(0,150,LW,24,night?'#7b6a52':'#e0bd7e');for(let j=0;j<26;j++)rc(wr(j*37-sp,LW+6)-3,152+(j*11)%20,2,1,night?'#5d5040':'#c29a5a')}
function brick(a='#3a2d5c',b='#211839'){rc(0,0,LW,LH,b);for(let y=0;y<11;y++)for(let x=-1;x<16;x++)rc(x*32+(y%2?16:0),y*16,30,14,a);rc(0,160,LW,53,'#150f28');for(let j=0;j<16;j++)rc(j*32,160,30,3,'#4a3b70')}
// はずれ馬券のおばけ。x,y=足もとのまん中、s=高さ
function ghost(x,y,s,t,c2){const w=s*1.15,b=Math.sin(t*4)*s*.04,X=x-w/2,Y=y-s+b,C=c2?['#ffd0d0','#e08a8a','#8a1f3a']:['#f3e7c4','#cdbb8c','#6a4cb4'],n=7,q=w/n;
 rc(X-2,Y-2,w+4,s,C[2]);for(let j=0;j<n;j+=2)rc(X+j*q-1,Y+s-3,q+2,s*.13+1,C[2]);rc(X,Y,w,s-3,C[0]);for(let j=0;j<n;j+=2)rc(X+j*q,Y+s-4,q,s*.13,C[0]);rc(X+w*.87,Y,w*.13,s-3,C[1]);
 for(const e of[.2,.56]){rc(X+w*e,Y+s*.46,s*.2,s*.2,'#fff');rc(X+w*e+s*.07,Y+s*.51,s*.1,s*.13,'#1b1530');rc(X+w*e-1,Y+s*.41,s*.23,Math.max(1,s*.05),C[2])}rc(X+w*.3,Y+s*.75,w*.38,s*.1,'#8a1f3a');for(let j=0;j<4;j++)rc(X+w*.32+j*w*.09,Y+s*.75,w*.045,s*.05,'#fff');return{x:x*4,y:(Y+s*.3)*4,z:s*.95}}
const gtx=(m,s='ハズレ')=>pt(s,m.x,m.y,Math.max(24,m.z),'#d22f3f','center',{q:4});
// 手数料大王
function boss(x,y,s,t){const Y=y-s+Math.sin(t*2)*2;for(let k=0;k<s*.72;k+=2)rc(x-s*.34-k*.44,Y+s*.28+k,s*.68+k*.88,2,k%8<4?'#5a0f2a':'#6c1634');rc(x-s*.3,Y+s*.16,s*.6,s*.66,'#b3202e');rc(x-s*.3,Y+s*.16,s*.07,s*.66,'#dd4a52');
 for(const q of[-1,1])for(let k=0;k<s*.2;k+=2)rc(x+q*(s*.3+k*.5)-(s*.05-k*.1),Y+s*.2-k,Math.max(2,s*.1-k*.4),2,'#f0e6c8');rc(x-s*.24,Y+s*.05,s*.48,s*.11,YE);for(let j=0;j<5;j++)rc(x-s*.24+j*s*.11,Y-s*.03,s*.045,s*.09,YE);rc(x-s*.03,Y+s*.07,s*.06,s*.06,'#ff4f6f');
 for(const q of[-.19,.05]){rc(x+s*q,Y+s*.33,s*.14,s*.09,'#fff');rc(x+s*q+s*.05,Y+s*.35,s*.05,s*.06,'#1b1530')}rc(x-s*.18,Y+s*.53,s*.36,s*.12,'#2a0a14');for(let j=0;j<6;j++)rc(x-s*.17+j*s*.06,Y+s*.53,s*.03,s*.04,'#fff')}
const mini=(P,pal)=>{const o=off(P[0].length,P.length),q=o.getContext('2d');P.forEach((r,y)=>[...r].forEach((k,x)=>{if(pal[k]){q.fillStyle=pal[k];q.fillRect(x,y,1,1)}}));return o};
const HS=['.kk.....','kggk.k..','kggkkwk.','kgwwwwwk','kgwkwwwk','kgwwwwkk','.kwwkk..','.kkkk...'],TS=['..kkk...','.kaaak..','kaabaak.','kabbbak.','kaabaak.','kaaaaak.','kaaaaak.','kkkkkkk.'],CS=['..yyyy..','.yyooyy.','yyoyyoyy','yyoyyyyy','yyoyyyyy','yyoyyoyy','.yyooyy.','..yyyy..'];
const MH=mini(HS,{k:'#0d2b20',g:'#25a065',w:'#fff6cf'}),MT=mini(TS,{k:'#1c1f33',a:'#59607e',b:'#31364f'}),MC=mini(CS,{y:'#ffd23c',o:'#b07a10'});
const spr=(o,x,y,k=1,a=1)=>{g.globalAlpha=a;g.imageSmoothingEnabled=false;g.drawImage(o,Math.round(x),Math.round(y),o.width*k,o.height*k);g.globalAlpha=1};
const RK=(()=>{const a=[...Array(1000).keys()];let s=7;for(let i=999;i>0;i--){s=(s*16807)%2147483647;const j=s%(i+1);[a[i],a[j]]=[a[j],a[i]]}return a})();
// 1,000人。alive=残りの人数
function crowd(t,alive,{hop=1,top=46}={}){rc(0,0,LW,LH,'#12162e');for(let j=0;j<1000;j++){const x=15+9*(j%50),y=top+8*Math.floor(j/50),on=RK[j]<alive;if(on)spr(MH,x,y-(hop&&Math.sin(t*6+j)>.6?1:0));else spr(MT,x,y,1,.75)}}
function chead(a,b,col='#fff'){win(36,10,1848,150);pt(a,96,112,72,BU);pt(b,1824,118,92,col,'right')}
// お金のグラフ。p=何日目まで
function graph(p,{x=90,y=70,w=1740,h=520,lab=1,tip}={}){win(x,y,w,h);const P=DATA.path,X=i=>x+190+(w-270)*i/69,Yy=v=>y+h-60-(v-200000)/1100000*(h-130);[[400000,'40万'],[700000,'70万'],[1000000,'100万'],[1200000,'120万']].forEach(([v,s])=>{bar(x+180,Yy(v),w-240,3,v==1000000?'#55608c':'#272e52');pt(s,x+168,Yy(v)+16,42,GR2,'right')});let e;for(let i=0;i<=Math.min(69,p);i++){const v=P[i][1],a=i?P[i-1][1]:1e6,col=v<9e5?RE:YE;bar(X(i)-12,Yy(v)-5,26,10,col);bar(X(i)-14,Math.min(Yy(v),Yy(a)),6,Math.abs(Yy(v)-Yy(a)),col);e=[X(i),Yy(v)]}return e}
const coins=(n,x,y,cols,k=1)=>{for(let j=0;j<n;j++)spr(MC,x+(j%cols)*9*k,y-Math.floor(j/cols)*5*k,k)};
// 選ぶ画面
function menu(t,L,sel,{x=560,y=110,w=800,z=84}={}){win(x,y,w,70+118*L.length);L.forEach((s,j)=>{const[a,m,col]=Array.isArray(s)?s:[s];pt(a,x+140,y+128+118*j,z,col||'#fff');if(m=='○'){c.strokeStyle=GE;c.lineWidth=13;c.beginPath();c.arc(x+w-98,y+98+118*j,32,0,7);c.stroke()}else if(m)pt(m,x+w-60,y+128+118*j,z,RE,'right')});if(sel!=null&&Math.floor(t*3)%3)pt('▶',x+56,y+124+118*sel,70,YE)}
const LG3=[['11R',100,'5着'],['12R',200,'6着'],['1R',400,'6着'],['2R',800,'7着'],['3R',1600,'13着'],['4R',3200,'2着'],['5R',6400,'4着'],['6R',12800,'3着'],['7R',25600,'2着'],['8R',51200,'4着'],['9R',102400,'8着'],['10R',204800,'6着'],['11R',409600,'9着']];
const MON=LG3.map((x,j)=>1212420-100*(2**(j+1)-1));
const D=[
// 負けたら、2倍賭ける
async(t,A,i,E)=>{
 if(t<A(2)){field(t,{night:1});await hero(t>A(1)?'cheer':'point',36,86,72);const n=Math.min(4,Math.floor((t-.3)/.55)),q=t>A(1);for(let j=0;j<=n;j++)if(2**j<=16)coins(2**j,190+j*56,160,4);flush();if(!q){['100円','200円','400円','800円','1,600円'].forEach((s,j)=>{if(j<=n)ps(s,800+j*224,720,58,'#fff')});ps('負けたら、次は 2倍',1200,190,120,YE)}else{ps('1回 勝てば…',1230,200,110,'#fff','center',{a:i(1)});ps('ぜんぶ 取り返せる！',1230,380,120,YE,'center',{a:cl((t-A(1)-1.6)*4)})}}
 else if(t<A(3)){brick();await hero('joy',58,70,86);flush();win(640,120,1180,500);pt('必勝法？',1230,270,110,'#fff','center');pt('倍賭け',1230,520,230,YE,'center',{a:cl((t-A(2)-2.2)*4)})}
 else if(t<A(4)){field(t);await hero('question',60,70,84);flush();ps('本物の競馬で、やったら？',1200,420,110,'#fff','center',{mw:1260})}
 else if(t<A(5)){const k=(t-A(4))/2.6;crowd(t,Math.min(1000,Math.floor(1000*cl(k))),{});flush();chead('挑戦する人',num(Math.min(1000,1000*cl(k)))+'人',YE)}
 else if(t<A(6)){crowd(t,1000);flush();c.fillStyle='rgba(8,10,26,.72)';c.fillRect(0,0,1920,850);win(260,190,1400,440);pt('3年後、生き残りは？',960,340,104,'#fff','center');pt('？人',960,560,190,YE,'center')}
 else{field(t);await hero('normal',78,88-Math.abs(Math.sin(t*8))*5,76);flush();ps('倍賭けクエスト',960,230,200,YE);win(840,360,760,210);if(Math.floor(t*2.4)%2)pt('▶',920,494,68,YE);pt('冒険に でかける',1260,496,76,'#fff','center')}},
// ルール
async(t,A,i,E)=>{
 if(t<A(1)){field(t,{v:0});await hero('normal',200,66,80);flush();hud(1000000,100,0);msg(t,[['勇者が あらわれた。',.3],['100万円を もっている。',1.5,YE]])}
 else if(t<A(2)){field(t,{v:0});await hero('thumbsup',170,66,80);for(let k=0;k<30;k++)rc(k<24?300-Math.min(3,k):284,42+k*3,k<24?1+2*Math.min(3,k):39,3,k<24?(k%2?'#f2f6ff':'#c3d0f2'):YE);rc(297,132,7,14,'#8a5a2a');for(let j=0;j<4;j++)if(Math.floor(t*3+j)%4==0)rc([284,316,290,312][j],[50,64,90,112][j],4,4,'#fff');flush();msg(t,[['勇者は 武器を 手に入れた！',A(1)+.1],['1番人気の 単勝',A(1)+1.3,YE]])}
 else if(t<A(4)){const w=t>A(3)+1.9,n=w?-1:Math.min(5,Math.floor((t-A(2)-.4)/1.35)),T=[100,200,400,800,1600,3200];field(t,{v:0});await hero(w?'joy':'fire',60,72,72);let m;if(!w&&n>=0)m=ghost(330,146,30*1.24**n,t);if(w){for(let j=0;j<18;j++)spr(MC,250+(j*37)%190,(t*60+j*31)%150)}flush();if(m)gtx(m);if(w){win(820,150,880,250);pt('勝った！',1260,300,120,YE,'center')}msg(t,w?[['賭け金は、100円に もどった。',A(3)+2]]:n>=0?[['賭け金 '+num(T[n])+'円。',A(2)+.4+n*1.35],['はずれ！ 次は、2倍の '+num(T[n]*2)+'円。',A(2)+.8+n*1.35,RE]]:[['',0],['',0]])}
 else if(t<A(5)){field(t,{v:0});flush();win(120,120,1680,540);pt('1日に 12レース、ぜんぶ 賭ける',960,260,84,YE,'center');for(let j=0;j<12;j++){const k=t>A(4)+1.4+j*.22,x=230+250*(j%6),y=340+150*Math.floor(j/6);win(x-10,y,230,120,{bd:k?YE:'#4a527a'});pt(j+1+'R',x+105,y+84,70,k?'#fff':'#4a527a','center')}await 0}
 else{field(t);await hero('normal',204,114-Math.abs(Math.sin(t*8))*5,62);flush();win(300,50,1320,360);pt('2023年11月4日',960,190,110,'#fff','center');pt('東京競馬場から、出発',960,340,90,YE,'center')}},
// 順調な8か月
async(t,A,i,E)=>{const mo=(d)=>{let k=0;DATA.path.forEach((p,j)=>{if(p[0]<=d)k=j});return k};
 if(t<A(2)){const a=mo(231130),b=mo(231231),e=mo(240531),p=t<A(1)?a*cl((t-.5)/2.5):a+(b-a)*cl((t-A(1)-.2)/1.4)+(e-b)*cl((t-A(1)-2.8)/2.6);field(t,{snow:p>a&&p<b+14});flush();const q=graph(p);if(q){lo.getContext('2d').clearRect(0,0,LW,LH);const o=await pic(ART+'zk-joy.png',34);c.imageSmoothingEnabled=false;c.drawImage(o,q[0]-60,q[1]-150-Math.abs(Math.sin(t*7))*14,o.width*4,136);c.imageSmoothingEnabled=true}win(360,616,1200,206);pt(t<A(1)?'1か月':p<b+1?'年末':'5月の終わり',430,748,72,BU);pt(num(DATA.path[Math.floor(p)][1])+'円',1500,752,92,YE,'right')}
 else if(t<A(4)){const w=t>A(3)+3.4,n=Math.min(10,Math.floor((t-A(2)-.3)/.32));field(t,{v:0});await hero(w?'joy':'fire',50,92,72);let m;if(!w)m=ghost(345,166,24*1.17**Math.max(0,n),t);else for(let j=0;j<24;j++)spr(MC,230+(j*37)%230,(t*70+j*31)%160);flush();if(m)gtx(m);hud(w?1113170:1102830-100*(2**Math.max(0,n)-1),w?100:100*2**Math.max(0,n),w?0:Math.max(0,n));if(w)ps('取り返した！',1330,420,150,YE);else if(n>9)ps('10連敗',1380,200,130,RE);msg(t,w?[['102,400円 → 215,040円！',A(3)+3.5,YE]]:t>A(3)?[['11回目の 賭け金は、102,400円。',A(3)+.2]]:[['はずれ。また、はずれ。また、はずれ…',A(2)+.2]])}
 else if(t<A(7)){const w=t>A(5)+2.6,big=t>A(6);field(t,{v:0});await hero(w?'joy':'fire',50,92,72);let m;if(!w)m=ghost(345,166,24*1.17**8,t);else for(let j=0;j<30;j++)spr(MC,(j*37)%470,(t*80+j*31)%165);flush();if(m)gtx(m);if(big){win(300,90,1320,540);pt('お金',960,210,80,BU,'center');pt('1,212,420円',960,410,180,YE,'center');pt('8か月で +21万円',960,560,84,GE,'center')}else{hud(w?1212420:1145860,w?100:25600,w?0:8);ps('6月29日 福島10R',1310,110,84,'#fff')}msg(t,big?[['勇者は つよくなった。',A(6)+.3]]:w?[['25,600円 → 92,160円！',A(5)+2.7,YE]]:[['8連敗のあと、25,600円を 賭けた。',A(4)+1.5]])}
 else{field(t,{night:1,v:4});await hero('joy',190,70,90);flush();win(820,70,960,200);pt('この方法なら、いける！',1300,200,82,'#fff','center',{mw:880});if(t>A(7)+2.2){c.fillStyle='rgba(20,0,10,'+.55*cl((t-A(7)-2.2)/1.5)+')';c.fillRect(0,0,1920,850);ps('…そう思った、次のレースから',960,720,100,RE,'center',{a:cl((t-A(7)-2.2)*2)})}}},
// 1日半の出来事
async(t,A,i,E)=>{const T=[A(0)+2.2,A(1)+1,A(2)+1.4,A(2)+2.4,A(2)+3.5,A(3)+.1,A(3)+1.1,A(3)+2.1,A(3)+3.3,A(4)+2.2,A(4)+5.4,A(5)+2.3,A(6)+3.4];let n=0;T.forEach((a,j)=>{if(t>a)n=j+1});
 if(t<A(8)){const shk=T.some(a=>t>a&&t<a+.18)?3:0;brick(n>8?'#4a1f34':'#3a2d5c',n>8?'#2a0f1f':'#211839');await hero(n>10?'lost':n>6?'apology':'fire',26+shk,112,56);const m=ghost(252,174,22*1.149**n,t,n>8);flush();gtx(m);hud(n?MON[n-1]:1212420,n<13?LG3[n][1]:819200,n,{red:n>10});
  win(1330,28,554,792);const s=Math.max(0,n-9);pt('1番人気の着順',1607,104,52,BU,'center');for(let j=s;j<n;j++){const y=180+70*(j-s);pt(LG3[j][0],1480,y,50,'#fff','right');pt(num(LG3[j][1]),1706,y,50,j>8?RE:'#fff','right');pt(LG3[j][2],1850,y,50,GR2,'right')}
  if(t>A(7)){win(350,560,960,260,{bd:RE});pt('13連敗',830,680,110,RE,'center');pt('次は 819,200円',830,784,76,'#fff','center',{a:cl((t-A(7)-1.5)*4)})}}
 else if(t<A(9)){brick('#4a1f34','#2a0f1f');await hero('lost',40,86,76);flush();win(560,90,1280,480,{bd:RE});pt('次の賭け金',640,240,76,BU);pt('819,200円',1780,250,120,'#fff','right');pt('お金',640,440,76,BU);pt('393,320円',1780,450,120,RE,'right');msg(t,[['お金が たりない！',A(8)+.4,RE]])}
 else{const k=cl((t-A(9))/1.2);rc(0,0,LW,LH,'#05060f');flush();const q=graph(69,{y:40,h:500});ps('GAME OVER',960,710,190,RE,'center',{a:cl((t-A(9)-2.4)*2)})}},
// お金が足りていたら
async(t,A,i,E)=>{
 if(t<A(1)){field(t,{night:1,v:0});await hero('think',70,72,90);flush();ps('もし、お金が',1230,330,120,'#fff');ps('足りていたら？',1230,520,150,YE)}
 else if(t<A(3)){const q=t>A(2);brick();await hero('fire',40,104,62);const m=ghost(330,186,q?160:146,t,1);flush();gtx(m);win(36,28,760,262);pt(q?'7月6日 福島1R':'6月30日 福島12R',84,120,60,BU);pt(q?'賭け金':'結果',84,230,60,BU);pt(q?'1,638,400円':'5着',750,232,72,q?YE:RE,'right');if(!q)ps('14連敗',560,420,130,RE,'center',{a:cl((t-A(1)-2)*4)})}
 else if(t<A(4)){brick('#4a3f7c','#2b2350');await hero('joy',180,60,100);for(let j=0;j<40;j++)spr(MC,(j*37)%470,(t*90+j*31)%190);flush();ps('ついに、勝った！',960,760,170,YE)}
 else if(t<A(7)){brick();flush();win(120,40,1680,560);const L=[['配当','1.6倍','#fff',A(4)+.6],['戻ってきた','2,621,440円',GE,A(4)+2.6],['使った','3,276,700円',RE,A(5)+2]];L.forEach(([a,b,col,T],j)=>{const y=190+140*j;pt(a,210,y,80,BU,'left',{a:cl((t-T+.5)*4)});pt(b,1720,y,100,col,'right',{a:cl((t-T)*4)})});if(t>A(6)){bar(200,505,1520,6,'#fff');}msg(t,t>A(6)?[['勝ったのに、655,260円の 赤字！',A(6)+.2,RE]]:[['15回ぶんの お金を、計算しよう。',A(4)+.3]],{y:660})}
 else if(t<A(8)){field(t,{v:0});flush();win(150,90,780,420,{bd:GE});pt('2.0倍 以上',540,250,96,'#fff','center');pt('取り返せる',540,430,110,GE,'center');win(990,90,780,420,{bd:RE,a:cl((t-A(7)-2)*4)});pt('2.0倍 未満',1380,250,96,'#fff','center',{a:cl((t-A(7)-2)*4)});pt('勝っても赤字',1380,430,110,RE,'center',{a:cl((t-A(7)-2.4)*4),mw:700});await 0;msg(t,[['配当が 2倍に とどかないと、意味がない。',A(7)+2.6]])}
 else{field(t,{v:0});flush();win(160,60,1600,720);pt('1番人気が 勝ったレース',960,190,80,BU,'center');const n=37;for(let j=0;j<100;j++){const on=j<n*cl((t-A(8)-1.6)/1.4),x=335+50*(j%25),y=270+74*Math.floor(j/25);bar(x,y,40,58,on?RE:'#3f6fd0')}pt('37%',640,735,160,RE,'center',{a:cl((t-A(8)-2)*4)});pt('は、2倍つかない',1180,725,84,'#fff','center',{a:cl((t-A(8)-2.6)*4)})}},
// 1,000人の挑戦
async(t,A,i,E)=>{const Z=DATA.alive,at=(a,b,s,e)=>Z[Math.round(a+(b-a)*cl((t-s)/e))];
 if(t<A(1)){field(t,{night:1,v:0});await hero('sorry',80,76,86);flush();ps('運が 悪かっただけ？',1230,440,120,'#fff','center',{mw:1180})}
 else if(t<A(2)){const k=cl((t-A(1)-.4)/2);crowd(t,Math.floor(1000*k));flush();chead('倍賭けの勇者',num(1000*k)+'人',YE)}
 else if(t<A(3)){field(t,{v:0});flush();['東京','京都','福島'].forEach((s,j)=>{const on=Math.floor(t*9)%3==j&&t<A(2)+2.4||t>=A(2)+2.4&&j==1;win(220+520*j,180,440,300,{bd:on?YE:'#4a527a'});pt(s,440+520*j,375,150,on?YE:'#7f88b0','center')});msg(t,[['今日は どこへ 行く？ くじで 決めよう。',A(2)+.2]])}
 else{const d=[[0,1,A(3)+.8,.8,'2日目'],[1,45,A(4)+.2,1.8,'半年後'],[45,103,A(5)+.1,1,'1年後'],[103,216,A(6)+.1,1,'2年後'],[216,322,A(7)+.1,2,'3年後']];let j=0;d.forEach((x,n)=>{if(t>=x[2])j=n});const q=d[j],n=t<d[0][2]?1000:at(q[0],q[1],q[2],q[3]),last=j==4&&t>q[2]+2,fin=j==4&&t>q[2]+3.3;crowd(t,n);if(last)for(let j=0;j<1000;j++)if(RK[j]<4){const x=15+9*(j%50),y=46+8*Math.floor(j/50);if(Math.floor(t*4)%2)rc(x-2,y-2,12,12,YE);spr(MH,x,y)}flush();chead(q[4],'残り '+num(n)+'人',j==4?RE:YE);if(fin){c.fillStyle='rgba(8,10,26,.6)';c.fillRect(0,164,1920,686);win(420,300,1080,360);pt('1,000人 → 4人',960,525,140,YE,'center',{mw:980})}}},
// 生き残った4人
async(t,A,i,E)=>{const V=[283,304,340,654],H=['normal','newspaper','cheer','trophy'];const four=async()=>{for(let j=0;j<4;j++)await hero(H[j],36+j*110,84-Math.abs(Math.sin(t*4+j))*3,66)};
 if(t<A(2)){field(t,{v:0});await four();flush();V.forEach((v,j)=>{const T=j==0?A(1)+.8:j==3?A(1)+3.4:A(1)+1.8+j*.4,on=t>T;win(110+440*j,70,390,190,{bd:on&&j==3?YE:'#fff'});pt(on?v+'万円':'？',305+440*j,192,on?84:100,j==3&&on?YE:'#fff','center')});msg(t,[t<A(1)?['4人の お金を 見てみよう。',.3]:['100万円から、ここまで 増えた！',A(1)+.4,YE]])}
 else if(t<A(5)){brick();flush();win(180,40,1560,520);pt('体験談',960,150,84,BU,'center');if(t>A(3)){pt('「100万円が、3年で',960,290,96,'#fff','center',{a:cl((t-A(3))*3)});pt('654万円に！',960,420,130,YE,'center',{a:cl((t-A(3)-1.4)*3)});pt('これが、倍賭けの力です」',960,520,72,'#fff','center',{a:cl((t-A(3)-3)*3)})}else pt('…',960,360,160,GR2,'center');lo.getContext('2d').clearRect(0,0,LW,LH);await hero('trophy',236,146,62);c.imageSmoothingEnabled=false;c.drawImage(lo,0,0,LW*4,LH*4);c.imageSmoothingEnabled=true;if(t>A(4))ps('うそは、ひとつもない',490,760,76,GE,'center',{a:i(4)})}
 else if(t<A(6)){crowd(t,4);flush();chead('何も 書かない人','996人',GR2)}
 else if(t<A(7)){crowd(t,4);for(let j=0;j<1000;j++)if(RK[j]<4){const x=15+9*(j%50),y=46+8*Math.floor(j/50);rc(x-3,y-3,14,14,YE);spr(MH,x,y)}flush();c.fillStyle='rgba(8,10,26,.55)';c.fillRect(0,0,1920,850);win(200,250,1520,360);pt('必勝法の話は',960,390,100,'#fff','center');pt('生き残った人からしか 聞こえない',960,540,92,YE,'center',{mw:1420})}
 else if(t<A(8)){crowd(t,634,{hop:1});flush();chead('途中で 120万円を こえた人','634人',GE)}
 else{field(t,{night:1,v:3});await hero('joy',60,70,90);flush();ps('うまくいく時期がある',1230,290,100,'#fff','center',{mw:1160});ps('だから、やめられない',1230,500,112,RE,'center',{a:cl((t-A(8)-1.9)*3),mw:1160})}},
// お金持ちなら
async(t,A,i,E)=>{
 if(t<A(1)){brick('#5a4a1e','#33290f');for(let j=0;j<5;j++)coins(20,190+j*56,164,5);await hero('calc',40,80,80);flush();ps('お金持ちの勇者なら？',1180,230,120,YE,'center',{mw:1200})}
 else if(t<A(3)){brick('#5a4a1e','#33290f');flush();win(100,50,1720,720);pt('3年後に 残った人',960,170,80,BU,'center');[['100万円',4,A(1)-9,'4人'],['1,000万円',121,A(1)+2.6,'121人'],['1億円',550,A(2)+1.1,'550人']].forEach(([s,n,T,v],j)=>{const k=cl((t-T)/.8),y=250+170*j;pt(s,520,y+92,80,'#fff','right');bar(570,y+20,900,90,'#2b3260');for(let q=0;q<50*n/1000*k;q++)bar(570+18*q,y+20,15,90,j==2?YE:j?GE:RE);pt(v,1770,y+96,84,k>0?'#fff':'#2b3260','right')})}
 else if(t<A(6)){brick();flush();const q=t>A(5);win(100,40,1720,750);pt('倍、倍、倍…',200,150,76,BU);const L=[[5,3200],[10,102400],[15,3276800],[20,104857600]],T=[A(3)+.6,A(4)+1.4,A(4)+4.2,A(5)+2.2];L.forEach(([n,v],j)=>{const k=t>T[j],y=290+130*j;pt(n+'連敗',470,y,84,k?'#fff':'#39406a','right');pt('→',600,y,80,k?'#fff':'#39406a','center');pt(k?yen(v):'？',1740,y,j==3?124:96,k?[GE,YE,'#ffb04a',RE][j]:'#39406a','right')})}
 else if(t<A(7)){field(t,{v:0});flush();win(160,60,1600,480);pt('3年で いちばん長い連敗',960,190,84,BU,'center');pt('19連敗',960,420,210,RE,'center',{a:cl((t-A(6)-2.6)*3)});msg(t,[['真ん中の人の記録。最高は 25連敗。',A(6)+3.2]])}
 else{brick('#4a1f34','#2a0f1f');coins(1,120,128,1,2);for(let j=0;j<9;j++)coins(30,250+j*22,160-(j%3)*2,2);flush();ps('守りたいお金',520,300,76,'#fff');ps('100円',520,420,120,GE);ps('賭けるお金',1330,110,76,'#fff','center',{a:cl((t-A(7)-1.8)*3)});ps('何千万円',1330,250,150,RE,'center',{a:cl((t-A(7)-1.8)*3)});ps('倍賭けの 正体',960,800,110,YE,'center',{a:cl((t-A(7)-4)*3)})}},
// ラスボス
async(t,A,i,E)=>{
 if(t<A(2)){const k=t>A(1);brick('#3d1230','#1c0716');if(k)boss(240,196,170*ez((t-A(1))/.8),t);else{for(const x of[205,255]){rc(x,80,18,10,'#ff3b4f');rc(x+7,83,5,5,'#fff')}}flush();if(k&&t>A(1)+.9)pt('20%',960,672,96,'#fff','center',{q:4});msg(t,[k?['ラスボス「手数料」が あらわれた！',A(1)+.4,RE]:['おくに、だれか いる…',.5]],{y:704,h:134})}
 else if(t<A(3)){brick('#3d1230','#1c0716');boss(400,190,120,t);flush();pt('20%',1600,676,72,'#fff','center',{q:4});win(70,60,1180,480);pt('みんなの 馬券のお金',660,170,72,BU,'center');const k=cl((t-A(2)-1.8)/1);bar(150,230,1020,150,'#3f6fd0');bar(150+816,230,204,150,k>0?RE:'#3f6fd0');c.fillStyle=NK;pt('80% 配当へ',560,330,76,'#fff','center',{a:k});pt('20%',1068,330,72,'#fff','center',{a:k});pt('先に 引かれる →',1160,480,64,RE,'right',{a:k})}
 else if(t<A(5)){const q=t>A(4);brick('#3d1230','#1c0716');boss(400,190,120,t);flush();win(70,60,1180,660);if(!q){pt('1番人気を 買い続けると',660,180,72,BU,'center');coin(330,420,150,'100円',YE,1,NK);pt('→',650,460,130,'#fff','center');coin(960,420,150,'79円','#dfe5f2',cl((t-A(3)-2.4)*3),NK)}else{pt('賭けた お金',150,180,68,BU);pt('減る お金',1180,180,68,RE,'right');[['100円','21円',A(4)],['1万円','2,100円',A(4)+1.2],['100万円','21万円',A(4)+2]].forEach(([a,b,T],j)=>{pt(a,150,330+150*j,100,'#fff','left',{a:cl((t-T)*4)});pt(b,1180,330+150*j,100,RE,'right',{a:cl((t-T-.5)*4)})})}}
 else if(t<A(8)){brick();flush();win(100,40,1720,720);pt('3年間の くらべっこ（1,000人の平均）',960,140,66,BU,'center');const R=(y,a,v,s,col,T,w)=>{const k=cl((t-T)/.8);pt(a,200,y,76,'#fff');bar(200,y+36,1500*v/320*k,92,col);pt(s,1700,y,84,col,'right',{a:k})};R(260,'倍賭けで 賭けたお金',310,'310万円',RE,A(5)+1.6);R(470,'ずっと100円で 賭けたお金',39,'39万円',GE,A(6)+1.4);if(t>A(7)){pt('ずっと100円の人は、全員 生き残り',200,690,66,'#fff','left',{a:i(7),mw:1000});pt('−8万円',1700,700,100,YE,'right',{a:cl((t-A(7)-2)*3)})}}
 else{const k=1+.35*Math.min(3,Math.floor((t-A(8))/.8));brick('#3d1230','#1c0716');await hero('surprise',60,122,76);boss(374,204,96*k,t);flush();ps('賭け金を 大きくするほど',610,190,92,'#fff','center',{mw:1120});ps('ラスボスは 強くなる',610,360,108,RE,'center',{a:cl((t-A(8)-2)*3),mw:1120})}},
// 複勝
async(t,A,i,E)=>{const sh=(x,y)=>{for(let k=0;k<34;k++)rc(x+(k<20?0:(k-20)),y+k,34-(k<20?0:(k-20)*2),1,k<2||k>31?'#fff':'#3f8be0');rc(x+14,y+5,6,20,YE);rc(x+8,y+11,18,6,YE)};
 if(t<A(1)){field(t,{v:0});await hero('think',150,68,78);sh(300,92);flush();msg(t,[['勇者は 武器を 変えた。',.3],['1番人気の 複勝',1.6,YE]])}
 else if(t<A(2)){field(t,{v:0});flush();win(160,50,1600,500);pt('1番人気が 3着までに 入る確率',960,180,76,BU,'center');for(let j=0;j<50;j++)bar(260+28*j,250,23,90,j<33*cl((t-A(1)-1)/1)?GE:'#2b3260');pt('66%',960,500,140,GE,'center',{a:cl((t-A(1)-1.6)*3)});msg(t,[['連敗が ぐっと 減った！',A(1)+4,YE]])}
 else if(t<A(3)){crowd(t,1000);flush();chead('3年後','残り 1,000人',GE);if(t>A(2)+1.6){win(520,330,880,240,{bd:GE});pt('全員 生き残り',960,485,110,GE,'center')}}
 else if(t<A(4)){crowd(t,1000,{hop:0});flush();c.fillStyle='rgba(8,10,26,.5)';c.fillRect(0,0,1920,850);win(300,180,1320,480,{bd:RE});pt('お金が 増えた人',960,330,90,'#fff','center');pt('0人',960,590,230,RE,'center',{a:cl((t-A(3)-2)*3)})}
 else{brick();flush();win(140,50,1640,520);pt('100円、200円と 負けて、400円で 勝つと',960,170,66,BU,'center',{mw:1500});[['1.1倍','440円',A(4)+.4],['1.3倍','520円',A(4)+1.6]].forEach(([a,b,T],j)=>{const y=310+110*j;pt(a,260,y,92,'#fff','left',{a:cl((t-T)*4)});pt('戻り '+b,1010,y,84,'#fff','center',{a:cl((t-T)*4)});pt('使った 700円',1700,y,70,RE,'right',{a:cl((t-T-.3)*4)})});msg(t,[['倍にしても、取り返せない！',A(4)+2.8,RE]])}},
// 変えられるのは
async(t,A,i,E)=>{
 if(t<A(1)){brick();await hero('think',30,92,76);flush();menu(t,[['倍にする',t>1?'×':''],['ずっと同じ金額',t>1.8?'×':''],['複勝にする',t>2.6?'×':''],['馬を 選ぶ','']],Math.min(2,Math.floor(t/.9)),{x:600,w:1180})}
 else if(t<A(2)){brick();await hero('point',30,92,76);flush();menu(t,[['倍にする','×',GR2],['ずっと同じ金額','×',GR2],['複勝にする','×',GR2],['馬を 選ぶ',t>A(1)+1.2?'○':'',YE]],3,{x:600,w:1180})}
 else if(t<A(3)){field(t);for(let j=0;j<9;j++){const x=40+j*46,on=j==6&&t>A(2)+1.6;spr(MH,x,on?112:120,on?4:3,on?1:.55);if(on){rc(x+8,92,16,3,YE);rc(x+14,84,4,8,YE)}}flush();ps('みんなが 見落とした、強い馬',960,230,104,YE,'center',{mw:1760})}
 else if(t<A(4)){field(t,{night:1});await hero('binoculars',60,70,92);flush();win(720,130,1120,430);pt('競馬全頭ログの AI',1280,270,84,BU,'center');pt('毎日、全部の馬を 採点',1280,440,92,YE,'center',{mw:1020})}
 else{field(t,{v:0});await hero('study',60,84,82);flush();win(700,40,1140,620);pt('いまの 成績',1270,160,72,BU,'center');pt('まだ、マイナス',1270,290,116,RE,'center');pt('毎週 すること',1270,430,72,BU,'center',{a:cl((t-A(4)-2)*3)});pt('予想の 直し',1270,560,116,GE,'center',{a:cl((t-A(4)-2.2)*3)});msg(t,[['冒険は、まだ つづく。',A(4)+3.6]])}},
// まとめ
async(t,A,i,E)=>{
 if(t<A(1)){field(t,{night:1});flush();ps('まとめ',960,500,300,YE)}
 else if(t<A(4)){brick();flush();win(90,40,1740,760);[['倍賭けを 3年つづけた 1,000人','4人',A(1),RE],['お金が 多くても','終わりが のびるだけ',A(2),YE],['取り返すために 増やす','危ない合図',A(3),RE]].forEach(([a,b,T,col],j)=>{const k=cl((t-T-.2)*4),y=130+230*j;pt(a,170,y+20,66,'#fff','left',{a:k});pt(b,1750,y+124,108,col,'right',{a:cl((t-T-1.4)*4)});if(j<2)bar(150,y+172,1620,4,'#39406a')})}
 else if(t<A(5)){field(t);for(let j=0;j<12;j++)spr(MH,26+j*37,118-(Math.sin(t*6+j)>0?2:0),3);flush();ps('競馬全頭ログ',960,210,170,YE);ps('賭け方ではなく、馬を見る',960,380,96,'#fff','center',{a:cl((t-A(4)-2)*3)})}
 else if(t<A(6)){field(t,{v:0});await hero('fire',60,74,88);flush();win(700,110,1140,470);pt('当たりも外れも 公開中',1270,250,80,'#fff','center',{mw:1040});pt('目標',1270,370,72,BU,'center');pt('1円でも 増やす',1270,510,116,YE,'center',{a:cl((t-A(5)-2)*3)})}
 else if(t<A(7)){field(t);await hero('megaphone',60,74,88);flush();win(700,130,1140,420);pt('今日の予想は 無料',1270,290,96,YE,'center',{mw:1040});pt('リンクは 説明欄',1270,460,92,'#fff','center',{a:cl((t-A(6)-2)*3)})}
 else if(t-E+9.6<=0){brick();await hero(t>A(9)?'bow':'question',40,84,84);flush();win(640,90,1200,480);pt('あなたが 聞いた',1240,230,92,'#fff','center');pt('必勝法は？',1240,400,160,YE,'center');if(t>A(8))pt('コメントで、教えてください',1240,520,66,GE,'center',{a:i(8)});if(t>A(9))msg(t,[['馬券は 20歳から。無理のない 範囲で。',A(9)+.1]])}
 else{c.fillStyle=BG;c.fillRect(0,0,1920,850)}if(t-E+9.6>0)endcard(t,E)}
];

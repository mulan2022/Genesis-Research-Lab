/* Original 448 x 236 pixel campus. All working lights reflect the live process feed. */
const Art=(()=>{
const W=448,H=236,Q='#1b193c',P='#342858',vio='#8c75bb',mint='#67f0d0',pink='#ff9b9d',gold='#ffc979'
let c,seed=527
const rnd=n=>{seed=seed*16807%2147483647;return Math.floor(n*seed/2147483647)}
const rect=(x,y,w,h,f)=>{c.fillStyle=f;c.fillRect(Math.floor(x),Math.floor(y),w,h)}
const r=rect
function line(x,y,a,b,col){let n=Math.max(Math.abs(a-x),Math.abs(b-y),1);for(let i=0;i<=n;i++)r(Math.round(x+(a-x)*i/n),Math.round(y+(b-y)*i/n),1,1,col)}
function ell(x,y,a,b,f){for(let j=-b;j<=b;j++){let d=Math.round(a*Math.sqrt(1-j*j/b/b));r(x-d,y+j,d*2+1,1,f)}}
function glow(x,y,size,color){let g=c.createRadialGradient(x,y,1,x,y,size);g.addColorStop(0,color);g.addColorStop(1,color.slice(0,7)+'00');r(x-size,y-size,size*2,size*2,g)}
function box(x,y,w,h,fill,edge=Q,top){r(x,y,w,h,edge);r(x+1,y+1,w-2,h-2,fill);if(top)r(x+1,y+1,w-2,1,top)}
function star(x,y,col){r(x-1,y,3,1,col);r(x,y-1,1,3,col)}
function leaf(x,y,d,a,color){for(let i=0;i<7;i++){let q=i/6;r(x+q*d,y+q*a,2,Math.round(Math.sin(q*3.14)*3)+1,color)}}
function plant(x,y,k=1,pot='#aa657a'){
 c.save();c.translate(x,y);c.scale(k,k)
 for(let i=0;i<7;i++){let u=rnd(13)-6,v=-8-rnd(14);line(0,-5,u,v,'#31616a');leaf(u,v,(i%2?1:-1)*(3+rnd(6)),-rnd(9),['#37878a','#45ac94','#77d29a','#287176'][i%4])}
 box(-6,-7,12,8,pot,Q,'#efa17c');r(-5,-4,2,4,'#d77c73');box(-7,-9,14,4,pot,Q,'#ffce94');c.restore()
}
const looks={
 phd:['#35223c','#60344b','#985369','#ffd1a2','#e59182','#159991','#67ebcb'],
 phdb:['#432840','#923b59','#d86885','#ffd6af','#ed9984','#ac4768','#ff94ad'],
 mentor:['#887b9f','#b4acc5','#ede5ea','#f5bd95','#d88a7e','#51639b','#dad9f9'],
 review:['#443775','#7759ab','#ba96ef','#ffccad','#ea8c97','#8c5ab3','#ebbcf3'],
 strategy:['#6c3348','#b45051','#f7905d','#ffcf9a','#ed8d76','#bd6547','#ffbb64'],
 user:['#2f456b','#296b88','#5ebacf','#ffc6a2','#d68376','#4085bd','#78dbfa'],
 memory:['#335463','#358f88','#7ad8af','#f9cda3','#ce8974','#457f7f','#a3f1d3']}
function face(x,y,key,size=2,blink=false,flip=false){
 c.save();c.translate(x,y);c.scale(flip?-size:size,size)
 let [a,b,h,s,t,j,l]=looks[key]
 // Coordinates relative to the collar.
 r(-6,0,12,7,Q);r(-7,2,14,6,Q);r(-5,0,10,6,j);r(-6,2,12,4,j);r(-4,1,5,1,l);r(3,2,2,4,l);r(-1,1,2,2,Q)
 if(key==='mentor'){r(-2,0,5,2,'#faf2e6');r(0,1,1,4,'#db6557')}
 r(-5,-13,10,14,Q);r(-7,-11,14,10,Q);r(-8,-9,16,6,Q);r(-3,-14,6,1,Q)
 r(-6,-11,11,9,a);r(-4,-12,8,5,b);r(-7,-9,14,6,b);r(-2,-13,5,3,h);r(-5,-11,6,2,h)
 r(-4,-8,10,7,t);r(-3,-7,9,6,s);r(-2,-1,6,1,s)
 if(key==='review'){r(-7,-6,2,8,a);r(6,-6,2,7,a);r(-6,-7,1,6,h);r(-4,-9,10,2,b);r(3,-9,1,2,t)}
 else{r(-5,-9,11,2,b);r(-5,-7,3,2,b);r(-2,-8,2,2,b);r(3,-9,3,1,h);r(3,-8,3,1,b);r(-4,-10,4,1,h)}
 if(key==='strategy'){r(-6,-15,5,3,Q);r(-5,-16,3,5,Q);r(-5,-15,3,3,h);r(-4,-12,4,1,'#ffcc82')}
 if(key==='mentor'){r(-4,-5,10,1,Q);r(-3,-6,4,4,Q);r(3,-6,4,4,Q);r(-2,-5,2,2,'#b1d2ed');r(4,-5,2,2,'#b1d2ed');r(0,-2,3,1,h);r(-1,-1,5,1,b);r(0,0,3,1,h)}
 else{
 r(-1,blink?-4:-5,1,blink?1:2,Q);r(4,blink?-4:-5,1,blink?1:2,Q);r(-3,-3,2,1,'#f28a81');r(5,-3,1,1,'#f28a81');r(1,-2,2,1,'#ae565e')}
 if(key==='phd'){r(-6,-12,1,5,Q);r(-6,-13,3,1,Q);r(-4,-14,7,1,Q);r(-8,-8,4,6,Q);r(-7,-7,2,4,l);r(-7,-7,1,3,'#c4ffe1');r(-5,-3,2,1,Q);r(-4,-2,2,1,Q)}
 if(key==='phdb'){for(let i of [-8,5]){r(i,-13,5,5,Q);r(i+1,-12,3,3,b);r(i+1,-12,2,1,h)}r(-6,-9,3,1,'#ffdc86');r(-5,-10,1,3,'#ffdc86');r(-6,-6,1,6,b)}
 if(key==='review'){r(-6,-9,3,1,'#ffd794');r(-5,-10,1,3,'#ffda93')}
 if(key==='user'){r(-7,-10,14,2,l);r(5,-9,4,1,j)}
 c.restore()
}
function bot(x,y,s=1,accent=mint){
 c.save();c.translate(x,y);c.scale(s,s)
 r(-1,-11,1,4,Q);r(-2,-12,3,3,accent);r(-6,-7,12,9,Q);r(-7,-5,14,6,Q);r(-5,-6,10,7,'#edefef');r(-6,-5,12,5,'#9396cc');r(-4,-5,8,5,Q);r(-3,-4,2,2,accent);r(1,-4,2,2,accent);r(-4,2,8,4,Q);r(-3,2,6,3,'#c0cbe2');r(-1,3,2,1,accent);r(-6,2,2,3,accent);r(4,2,2,3,accent);c.restore()
}
function avatar(el,key){
 let old=c;c=el.getContext('2d');el.width=44;el.height=44
 if(key==='fellow')bot(22,28,2);else face(21,31,key,2)
 c=old
}
function outside(){
 let bg=c.createLinearGradient(0,1,0,97)
 ;['#3d4094','#8b6ed3','#de83c0','#ffab9c','#ffd596'].forEach((v,i)=>bg.addColorStop(i/4,v))
 r(74,0,300,104,bg)
 for(let i=0;i<68;i++)r(74+rnd(300),rnd(51),1,1,'#ffe9cf')
 for(let x of [99,202,258,325,354])star(x,6+rnd(29),'#fff2cb')
 ell(252,59,16,16,'#ffedb0');glow(252,59,45,'#ffd98a55')
 for(let i=0;i<24;i++){
 let x=90+rnd(260),y=22+rnd(47)
 r(x-17,y,34+rnd(20),1,'#ffc6cb');r(x-9,y-1,17+rnd(10),1,'#ffc6cb')
 if(i%2)r(x-3,y-3,12,2,'#ffc6cb')
 }
 for(let l=0;l<2;l++)for(let x=74;x<374;x++){
 let y=74+l*7+Math.round(5*Math.sin(x/13)+6*Math.sin(x/29)+3*Math.sin(x/6))+rnd(3)
 r(x,y,1,102-y,l?'#7969ab':'#ae74b4')}
 for(let i=0;i<3;i++){
 let x=75
 while(x<374){let w=7+rnd(16),h=10+rnd(25)+i*3,y=102-h+i*5
 let color=['#9e71ad','#665a99','#46477e'][i]
 r(x,y,w,h,color);r(x,y,2,h,'#fc9a9e66');r(x+1,y-2,w-4,2,color)
 if(rnd(2))r(x+3,y-6,1,6,color)
 for(let j=3;j<w-1;j+=4)for(let z=y+3;z<100;z+=5)if(rnd(3))r(x+j,z,2,2,rnd(3)?'#ffa78c':'#ffe59e')
 x+=w+rnd(6)}
 }
 for(let [x,y] of [[125,41],[134,37],[306,47],[314,43]]){line(x,y,x+2,y+1,'#694d94');line(x+2,y+1,x+5,y-1,'#694d94')}
}
function shelf(x,y,w){
 box(x,y,w,93,'#493667',Q,'#a27993')
 for(let j=0;j<4;j++){
 let v=y+j*22+3;box(x+3,v,w-6,21,'#2a2149','#39254c')
 let u=x+6
 while(u<x+w-11){
 let k=3+rnd(4),h=9+rnd(10),col=['#428595','#b98091','#64529b','#bc756a','#458f93','#caa276','#545c9c'][rnd(7)]
 if(rnd(9)===2&&u<x+w-21){for(let i=0;i<3;i++)box(u,v+15-i*4,15+rnd(3),4,col,Q,'#e8bd9b');u+=19;continue}
 r(u,v+19-h,k-1,h,col);r(u+1,v+21-h,k-2,1,'#eab889');r(u+1,v+16,k-2,1,'#422956');u+=k}
 r(x+2,v+20,w-4,1,'#bd8085')}
}
function lamp(x,y){
 r(x-1,0,2,y,Q);r(x-3,y-3,6,3,Q)
 for(let j=0;j<7;j++){r(x-5-j,y+j,11+2*j,1,Q);r(x-4-j,y+j,9+2*j,1,j<2?'#ab6571':'#df8055')}
 r(x-12,y+7,25,2,Q);r(x-10,y+8,21,2,'#ffeb9c')
 glow(x,y+11,30,'#ffb15055')
}
function poster(x,y){
 box(x,y,57,43,'#b797aa',Q,'#d39388');box(x+2,y+2,53,39,'#e1c8bb','#976a8b')
 for(let i=0;i<4;i++)r(x+6,y+6+i*3,8+rnd(10),1,'#776395')
 for(let [i,j,k,l] of [[8,29,18,21],[18,21,31,32],[31,32,41,14],[41,14,50,19],[18,21,41,14]])line(x+i,y+j,x+k,y+l,'#5a5889')
 for(let [u,v,f] of [[8,29,'#b46f81'],[18,21,'#53659b'],[31,32,'#357a83'],[41,14,'#c06779'],[49,19,'#686390']])ell(x+u,y+v,3,3,f)
 r(x+29,y+4,9,6,'#ffe88a');r(x+44,y+30,8,8,'#ea9393')
}
function screen(x,y,w,h,type=0){
 r(x-2,y-8,4,8,Q);r(x-7,y-2,14,2,'#8885af')
 x-=Math.floor(w/2);y-=h+4
 box(x,y,w,h,'#464372','#171834','#9282b1');r(x+2,y+2,w-4,h-5,'#18284b');r(x+2,y+2,w-4,2,'#354c75');r(x+w-5,y+2,2,1,mint)
 if(type===0){
 for(let i=0;i<(h-10)/3;i++){r(x+4,y+6+i*3,1,1,'#7864ac');let u=x+7+rnd(4);for(let j=0;j<3;j++){let k=Math.min(2+rnd(9),x+w-4-u);if(k>0)r(u,y+6+i*3,k,1,[mint,'#ac9beb','#ef8ebe','#ffcf8b'][rnd(4)]);u+=k+1}}
 }else if(type===1){
 for(let i=0;i<w-8;i++){let d=Math.round(Math.sin(i/4)*3+Math.cos(i/6)*2);r(x+4+i,y+Math.floor(h/2)+d,1,2,mint);r(x+4+i,y+Math.floor(h/2)-d,1,1,'#e384ce')}
 }else{
 for(let i=0;i<w-9;i+=4){let v=3+rnd(h-12);r(x+i+5,y+h-5-v,2,v,i%8?'#958bf2':mint)}
 }
 glow(x+w/2,y+h/2,w*.7,'#54cfff1f')
}
function desk(x,y,w){
 ell(x+Math.floor(w/2),y+29,Math.floor(w*.56),6,'#241f4c88')
 for(let u of [x+5,x+w-12]){box(u,y+6,8,25,'#473053');r(u+2,y+8,1,20,'#80516b')}
 box(x+10,y+5,w-21,11,'#573254');box(x,y,w,9,'#7b405c',Q,'#ffc282')
 r(x+1,y+2,w-2,3,'#cd7a69');r(x+1,y+5,w-2,1,'#995469')
 for(let i=0;i<w/6;i++)r(x+2+rnd(w-12),y+2+rnd(3),2+rnd(8),1,'#ffb97388')
 box(x+w-30,y+8,26,22,'#65415e');for(let j=0;j<2;j++){box(x+w-28,y+9+j*10,22,10,'#8c5165',Q,'#b66c6c');r(x+w-20,y+12+j*10,7,2,'#f7ad72')}
}
function mug(x,y,col){r(x+6,y-6,4,5,Q);r(x+6,y-5,3,3,col);box(x,y-8,8,9,col,Q,'#fff4cc');r(x+2,y-6,1,5,'#fff2c1')}
function chair(x,y,key,flip){
 box(x-18,y-34,34,40,'#48466f',Q,'#7d729d')
 r(x-12,y+9,22,12,Q);r(x-8,y+20,6,3,'#a188ad');r(x+3,y+20,6,3,'#a188ad')
 face(x,y-9,key,2,false,flip)
}
function seat(x,y,w,px,key,flip,kind){
 chair(px,y,key,flip);desk(x,y,w)
 let d=flip?-1:1
 screen(px+d*35,y+1,35,25,kind)
 box(px-13,y-1,26,5,'#7976a7',Q,'#ded2cd')
 for(let i=0;i<6;i++)r(px-11+i*4,y+1,2,1,Q)
 for(let u of [px-10,px+5]){box(u,y-5,7,6,'#ffce9b',Q,'#fff2c3')}
 mug(px-d*24-4,y+1,flip?'#69b9bb':'#fdc076')
}
function rack(x,y,w){
 box(x,y,w,46,'#473b69',Q,'#a39ac1')
 for(let j=0;j<4;j++){let v=y+4+j*10;box(x+3,v,w-6,9,'#29294e',Q,'#65567d')
 for(let i=0;i<5;i++)r(x+6+i*3,v+3,1,4,'#544674')
 r(x+w-12,v+3,3,2,mint);r(x+w-8,v+3,2,2,gold)}
}
function floor(){
 for(let i=0;i<12;i++){
 let y=106+i*12
 r(0,y,W,12,['#5d4776','#604877','#58456e'][i%3]);r(0,y,W,1,'#473762')
 for(let x=-rnd(68);x<W;x+=70){r(x,y,1,12,'#463658');r(x+1,y+1,69,1,'#745485')
 for(let j=0;j<8;j++)r(x+rnd(55),y+3+rnd(9),5+rnd(10),1,rnd(2)?'#674f7d':'#553f69')}
 }
}
function room(){
 seed=395
 r(0,0,W,H,'#4c3d78');floor()
 outside()
 r(0,0,81,107,'#57417a');r(367,0,81,107,'#58477e')
 for(let x of [79,142,203,279,339,366]){r(x-2,0,5,102,Q);r(x+1,1,1,99,'#896098')}
 r(79,20,290,4,Q);r(80,23,286,1,'#a978af')
 r(73,97,306,9,Q);r(75,98,300,3,'#db829a')
 r(0,0,W,5,Q);r(0,4,W,2,'#745080')
 shelf(5,11,67);poster(382,23)
 // Hanging vines, a wall clock, and the shelves beneath the west window.
 for(let i=0;i<7;i++){
 let x=373+rnd(64),n=rnd(10)+1
 line(x,4,x,5+n*3,Q)
 for(let j=0;j<n;j++)r(x+(j%2?0:-3),5+j*3,4,3,j%2?'#288583':'#51b192')
 }
 box(377,86,71,4,'#ab647c');plant(427,87,1)
 for(let i=0;i<6;i++)r(384+i*4,73+rnd(3),3,12,['#dd7d88','#85b7ce','#d8a065'][i%3])
 lamp(106,24);lamp(316,18)
 plant(130,97,.8);plant(327,97,.8)
 box(151,99,145,25,'#5b3d65',Q,'#df8795')
 for(let i=0;i<5;i++){box(154+i*28,102,27,19,'#825374',Q,'#ab667e');r(163+i*28,105,8,2,'#e49578')}
 // Telescope on a tripod
 for(let i of [-12,0,12])line(242,79,242+i,98,Q)
 line(243,79,255,98,Q)
 for(let i=-2;i<4;i++)line(231,85+i,261,69+i,Q)
 for(let i=-1;i<3;i++)line(232,85+i,260,70+i,'#bdabc8')
 for(let i=0;i<3;i++)line(257+i,67,261+i,75,Q)
 ell(242,81,3,3,'#e8987b')
 for(let j=0;j<4;j++)box(160+rnd(4),94-j*4,19,5,['#ba727b','#5ba3b5','#ca7a68','#bc9cd9'][j],Q,'#f1ccae')
 plant(199,98,.8)
 seat(10,122,120,64,'mentor',false,2)
 seat(316,122,122,384,'review',true,0)
 plant(16,122,1)
 rack(271,96,33)
 plant(290,96,.8)
 box(58,174,220,57,'#574d84','#342f5c','#b77999')
 box(62,178,212,49,'#66578e','#a7799c')
 for(let j=0;j<29;j++){r(65+7*j,224,3,1,'#df8996');r(65+7*j,179,3,1,'#df8996')}
 seat(79,190,108,130,'phd',false,0)
 seat(187,190,107,244,'phdb',true,1)
 plant(89,190,.85)
 seat(294,191,135,367,'strategy',true,1)
 plant(416,191,1.08)
 rack(7,161,40);plant(24,161,1.6)
 plant(281,214,1.54)
 for(let i=0;i<4;i++)box(302+rnd(3),186-i*4,15,5,['#ae7a93','#52969e','#dc8383','#826daa'][i],Q,'#eeb78c')
 // Sleeping cat
 ell(55,218,18,4,'#36284c');ell(56,211,14,7,Q);ell(56,211,13,6,'#da7951')
 r(43,203,13,10,Q);r(43,201,3,5,Q);r(53,201,3,5,Q);r(44,204,11,8,'#ffae63')
 r(46,208,2,1,Q);r(52,208,2,1,Q);r(49,209,2,1,Q);r(47,211,7,3,'#ffe3b4')
 r(57,213,13,3,'#ffbc68');r(67,209,4,5,'#ffbc68');r(59,213,4,3,'#ffe7b6')
 for(let i=0;i<2;i++)plant(435+i*13,237,1.6)
 plant(2,237,1.7)
}
let bg
function prepare(){
 bg=document.createElement('canvas');bg.width=W;bg.height=H;c=bg.getContext('2d');room()
}
function paint(el,active,t,clones){
 if(!bg)prepare()
 c=el.getContext('2d');c.drawImage(bg,0,0)
 for(let [id,x,y,flip] of [['mentor',64,122,false],['phd',130,190,false],['phdb',244,190,true],['review',384,122,true],['strategy',367,191,true]]){
 if(active.has(id)){
 c.save();c.beginPath();c.rect(x-18,y-40,36,34);c.clip();face(x,y-9,id,2,Math.floor(t/165)%29===0,flip);c.restore()
 for(let i=0;i<2;i++){let u=x-10+i*15,d=Math.round(Math.sin(t/175+i*3));box(u,y-5+d,7,6,'#ffce9b',Q,'#fff2c3')}
 let u=x+(flip?-35:35)
 glow(u,y-16,33,'#50ffdf30')
 r(u-12,y-7,Math.floor(t/320)%11+3,1,mint)
 if(Math.floor(t/330)%2)r(u-8,y-10,2,2,'#ffc274')
 for(let i=0;i<3;i++)r(x-24+i*4,y-34+Math.round(Math.sin(t/230+i)),2,2,mint)
 }}
 for(let i=0;i<Math.min(3,clones);i++){let x=189+i*25;let y=112+Math.round(Math.sin(t/400+i)*2);ell(x,121,8,2,'#272346');bot(x,y,1,i===1?gold:mint)}
 for(let j=0;j<5;j++)if(Math.floor(t/900+j)%3)r(297,101+j%4*10,2,2,'#e9ffff')
 for(let j=0;j<4;j++)if((Math.floor(t/700)+j)%4===0)star(166+j*48,28+j%2*10,'#fff6bf')
}
function start(poll){
 if(typeof Journal!=='undefined')return poll()
 document.getElementById('status').textContent='请刷新实验室页面'
}
return {paint,avatar,start}
})()

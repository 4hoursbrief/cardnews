// 예시: "양파를 썰면 왜 눈물이 날까?" (장면 6개)
const BG=[[52,34,84],[110,70,130],[226,168,160]];
const FX='dust';
const GAS=glow([190,240,90],96);
function onion(x,y,s){g.save();g.translate(x,y);g.scale(s,s);
 path('M0 -250C20 -190 60 -170 130 -130C250 -60 270 90 200 180C130 265 -130 265 -200 180C-270 90 -250 -60 -130 -130C-60 -170 -20 -190 0 -250Z','#c9632f','#8c3d17',9);
 [-135,-70,0,70,135].forEach(k=>path(`M${k*.12} -215C${k*.9} -120 ${k*1.55} 40 ${k*.75} 228`,'','rgba(255,214,160,.55)',6));
 path('M-10 -245C-26 -290 -4 -310 8 -330M2 -246C24 -280 34 -296 52 -300','','#8c5a2c',10);g.restore()}
function knife(x,y,rot){g.save();g.translate(x,y);g.rotate(rot);path('M-300 -46L150 -46C200 -46 235 -10 250 34L-300 34Z','#e8eef6','#8a97a8',7);rr(-480,-44,190,66,22,'#6b4330','#402416',7);g.restore()}
function tear(x,y,s,a=1){if(a<=0||s<=0)return;g.save();g.globalAlpha*=a;g.translate(x,y);g.scale(s,s);path('M0 -46C14 -18 30 0 30 18C30 36 16 48 0 48C-16 48 -30 36 -30 18C-30 0 -14 -18 0 -46Z','#8fd3ff','#4fa6e0',5);g.restore()}
function eye(x,y,red){g.save();g.translate(x,y);
 g.beginPath();g.moveTo(-110,0);g.quadraticCurveTo(0,-128,110,0);g.quadraticCurveTo(0,96,-110,0);g.closePath();g.fillStyle='#fff';g.fill();
 circle(0,0,50,'#7a4a2a');circle(0,0,24,'#1c1010');circle(16,-18,12,'#fff');path('M-110 0Q0 -128 110 0','','#3a2320',13);
 if(red>0)ring(0,0,70,`rgba(220,60,60,${red})`,8);g.restore()}
const P=Array.from({length:18},(_,i)=>[-250+(i%6)*100+rnd()*30,-160+((i/6)|0)*150+rnd()*30,rnd()*6]);
const SCENES=[
 (u,p,t)=>{rr(130,1365,820,70,30,'#b9854f','#8a5f33',7);onion(520,1150,.98);const k=(u%.8)/.8;knife(590,720+Math.sin(k*Math.PI)*250,.06);
  for(let i=0;i<9;i++){const q=((t*.5+i*.111)%1);dot(GAS,520+Math.sin(i*2.3+t*2)*150*q,1000-q*330,60+q*40,span(q,0,1,.25)*ramp(u,.6,1.2))}
  tear(330,1000+((t*1.3)%1)*240,1.1,ramp(u,1,1.5))},
 (u,p,t)=>lens(out(u/.6),1,()=>{rr(-260,-190,520,390,70,'rgba(255,240,248,.16)','#ffd9ef',11);path('M0 -180L0 190','','#ffd9ef',11);
  const d=io(ramp(u,.5,1.2));g.save();g.globalAlpha*=1-ramp(u,1.6,2.0);knife(60,lerp(-620,170,d),Math.PI/2*.96);g.restore()}),
 (u,p,t)=>lens(1,1,()=>{const mix=io(p*1.3);P.forEach(([x,y,s],i)=>{const side=i%6<3?-1:1;circle(lerp(x,x*.3,mix)+Math.sin(t*2+s)*8,y+Math.cos(t*1.7+s)*8,30,side<0?'#ffb15c':'#7fc8ff')})}),
 (u,p,t)=>lens(1,1,()=>{for(let i=0;i<14;i++){const q=((u*.34+i*.071)%1),x=((i*83)%340)-170+Math.sin(t*1.6+i)*40,y=200-q*560;dot(GAS,x,y,80,.85*ramp(u,0,.4));circle(x,y,24,'#b9ee58',1-ramp(q,.75,1))}}),
 (u,p,t)=>{eye(385,1010,ramp(u,.3,.8));eye(695,1010,ramp(u,.3,.8));[300,780].forEach((x,i)=>{for(let k=0;k<3;k++){const q=((t*1.15+k/3+i*.17)%1);tear(x,1085+q*300,(1-q*.3)*1.1,ramp(u,.6,1)*(1-ramp(q,.7,1)))}})},
 (u,p,t)=>{rr(130,1365,820,70,30,'#b9854f','#8a5f33',7);onion(330,1190,.66);dot(glow([170,225,255],200),330,1180,260,ramp(u,0,.6)*.7);
  for(let i=0;i<14;i++){const q=((t*.4+i*.071)%1);g.save();g.globalAlpha*=span(q,0,1,.2);g.translate(180+(i*61)%310,900+q*400);g.rotate(t+i);g.drawImage(FLAKE,-20,-20,40,40);g.restore()}
  knife(lerp(900,880,p),1230,-.5)}];
const SFX=[[0,.3,'chop'],[0,1.1,'chop'],[1,1.1,'chop'],[3,.2,'air',1.6],[4,.8,'drop'],[4,1.3,'drop'],[5,.6,'bell',91]];

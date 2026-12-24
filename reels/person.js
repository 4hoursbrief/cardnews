// 마스코트 D: 단발머리 (직접 그림). popo(g,x,y,s,o) — mood smile|happy|wow|cold|think|blow, wave, scarf, paper
(()=>{
const TAU=6.283185,INK='#4a3426',SKIN='#fbd9bd',HAIR='#4b2f26',KNIT='#f2b23c';
function draw(c,o){
 const mood=o.mood||'smile',t=o.t||0,blink=(t%3.1)>2.98&&mood!=='wow';
 c.lineJoin=c.lineCap='round';
 const sh=(d,fill,lw=7,shade)=>{const p=typeof d==='string'?new Path2D(d):d;c.fillStyle=fill;c.fill(p);if(shade){c.save();c.clip(p);c.fillStyle='rgba(150,80,20,.18)';c.beginPath();c.ellipse(shade[0],shade[1],shade[2],shade[3],0,0,TAU);c.fill();c.restore()}if(lw){c.lineWidth=lw;c.strokeStyle=INK;c.stroke(p)}};
 const el=(x,y,rx,ry)=>{const p=new Path2D();p.ellipse(x,y,rx,ry,0,0,TAU);return p};
 const ln=(d,lw=7,col=INK)=>{c.lineWidth=lw;c.strokeStyle=col;c.stroke(new Path2D(d))};
 const dot=(x,y,rx,ry,col,a=1)=>{const k=c.globalAlpha;c.globalAlpha=k*a;c.fillStyle=col;c.fill(el(x,y,rx,ry));c.globalAlpha=k};
 const arm=(k,cx,cy,hx,hy)=>{const d=`M ${k*60} 120 Q ${cx} ${cy} ${hx} ${hy}`;ln(d,44);ln(d,31,KNIT);sh(el(hx,hy,18,17),SKIN,5)};
 // 다리
 for(const k of [-1,1]){sh(`M ${k*8} 240 L ${k*58} 240 L ${k*54} 310 L ${k*12} 310 Z`,'#3d5a80');sh(el(k*40,318,36,18),'#fff8ee')}
 // 니트
 sh('M -52 90 C -100 110 -102 190 -96 252 L 96 252 C 102 190 100 110 52 90 Z',KNIT,7,[95,180,40,100]);
 ln('M -96 232 L 96 232',5);for(let x=-78;x<=78;x+=22)ln(`M ${x} 234 L ${x} 250`,4);
 // 머리
 sh('M -142 72 C -168 -40 -124 -152 0 -152 C 124 -152 168 -40 142 72 C 112 92 80 86 70 60 L -70 60 C -80 86 -112 92 -142 72 Z',HAIR);
 sh('M -106 -20 C -106 -80 -60 -104 0 -104 C 60 -104 106 -80 106 -20 C 106 66 62 102 0 102 C -62 102 -106 66 -106 -20 Z',SKIN,6,[108,30,26,80]);
 sh('M -112 -14 C -122 -100 -70 -138 0 -138 C 70 -138 122 -100 112 -14 C 92 -34 80 -56 74 -72 C 48 -40 -20 -30 -66 -46 C -74 -30 -94 -16 -112 -14 Z',HAIR,0);
 ln('M -30 -122 Q 30 -120 62 -92',5,'#7a5346');
 // 눈
 for(const k of [-1,1]){const x=k*44,y=8;
  if(blink){ln(`M ${x-11} ${y} L ${x+11} ${y}`,6);continue}
  if(mood==='happy'){ln(`M ${x-14} ${y+5} Q ${x} ${y-16} ${x+14} ${y+5}`,7);continue}
  if(mood==='cold'){ln(k<0?`M ${x-10} ${y-10} L ${x+8} ${y} L ${x-10} ${y+10}`:`M ${x+10} ${y-10} L ${x-8} ${y} L ${x+10} ${y+10}`,7);continue}
  const r=mood==='wow'?14:10.5;dot(x,y,r,r*1.14,'#2b1d17');dot(x+r*.32,y-r*.42,r*.36,r*.36,'#fff')}
 if(mood==='think')ln('M -60 -16 L -30 -14 M 30 -24 L 60 -30',6);
 for(const k of [-1,1])dot(k*72,42,21,13,'#ff8f86',.55);
 // 입
 if(mood==='wow')sh(el(0,56,10,13),'#a8434a',5);
 else if(mood==='happy')sh('M -19 46 Q 0 84 19 46 Z','#c9545a',5);
 else if(mood==='blow')sh(el(4,52,8,9),'#a8434a',5);
 else if(mood==='cold')ln('M -20 56 L -10 48 L 0 56 L 10 48 L 20 56',5);
 else if(mood==='think')ln('M -8 54 L 14 50',6);
 else ln('M -15 48 Q -7 59 0 48 Q 7 59 15 48',6);
 // 목도리
 if(o.scarf){sh('M 30 104 L 62 106 L 70 186 L 36 188 Z','#2f9e8f',6);sh('M -66 90 Q 0 112 66 90 Q 76 112 64 124 Q 0 148 -64 124 Q -76 112 -66 90 Z','#2f9e8f',6);ln('M 40 170 L 66 168 M -38 108 L -34 130 M 0 114 L 0 136 M 38 108 L 34 130',5,'#bfeee5')}
 // 팔 (표정에 맞는 자세)
 if(o.wave){const w=Math.sin(t*9)*18;arm(-1,-108,150,-96,204);arm(1,150,118,142+w,30)}
 else if(mood==='wow'){arm(-1,-140,150,-112,78);arm(1,140,150,112,78)}
 else if(mood==='happy'){arm(-1,-118,150,-146,96);arm(1,118,150,146,96)}
 else if(mood==='cold'){arm(-1,-120,190,22,166);arm(1,120,208,-24,190)}
 else if(mood==='think'){arm(-1,-108,150,-96,204);arm(1,132,190,42,98)}
 else{arm(-1,-108,150,-96,204);arm(1,108,150,96,204)}
}
const CACHE=new Map(),X0=220,Y0=200,CW=440,CH=580;
function sticker(o){const t=o.t||0,key=[o.mood,!!o.scarf,!!o.wave,o.wave?Math.round(Math.sin(t*9)*18):0,(t%3.1)>2.98].join('|');
 let b=CACHE.get(key);if(b)return b;
 const mk=()=>{const c=document.createElement('canvas');c.width=CW;c.height=CH;return c};
 const a=mk(),ag=a.getContext('2d');ag.translate(X0,Y0);draw(ag,o);
 const w=mk(),wg=w.getContext('2d');wg.drawImage(a,0,0);wg.globalCompositeOperation='source-in';wg.fillStyle='#fffaf0';wg.fillRect(0,0,CW,CH);
 b=mk();const bg=b.getContext('2d');for(let i=0;i<28;i++){const u=i*TAU/28;bg.drawImage(w,Math.cos(u)*19,Math.sin(u)*19)}bg.drawImage(a,0,0);CACHE.set(key,b);return b}
window.popo=(g,x,y,s,o={})=>{g.save();g.translate(x,y);g.scale(s,s);g.rotate(o.tilt||0);g.scale(.66,.66);g.translate(0,-92);
 if(o.paper){g.shadowColor='rgba(40,20,10,.33)';g.shadowOffsetX=8*s;g.shadowOffsetY=11*s;g.shadowBlur=4;g.drawImage(sticker(o),-X0,-Y0)}else draw(g,o);
 g.restore()};
})();

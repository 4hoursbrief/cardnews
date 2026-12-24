// 실제 상품 사진에서 상품만 오려 모든 화면의 '상품'으로 씁니다. 상품 모양을 지어 그리지 않습니다.
// 배경이 흰색이면 배경을 지우고, 생활 사진이거나 지우기가 미덥지 않으면 사진 전체를 카드로 씁니다.
(()=>{
const can=(w,h)=>{const c=document.createElement('canvas');c.width=Math.max(1,Math.round(w));c.height=Math.max(1,Math.round(h));return c};
const ctx=c=>c.getContext('2d',{willReadFrequently:true});

// 사진 전체를 둥근 흰 카드로
function card(src){const pad=Math.round(Math.max(src.width,src.height)*.035),c=can(src.width+pad*2,src.height+pad*2),q=ctx(c);
  q.fillStyle='#fff';q.beginPath();q.roundRect(0,0,c.width,c.height,pad*2);q.fill();q.drawImage(src,pad,pad);return {c,card:true}}

function cutout(img){
  const k=Math.min(1,800/Math.max(img.naturalWidth,img.naturalHeight)),w=Math.round(img.naturalWidth*k),h=Math.round(img.naturalHeight*k);
  const base=can(w,h),q=ctx(base);q.fillStyle='#fff';q.fillRect(0,0,w,h);q.imageSmoothingQuality='high';q.drawImage(img,0,0,w,h);
  const id=q.getImageData(0,0,w,h),d=id.data,N=w*h;
  const border=[];for(let x=0;x<w;x++)border.push(x,(h-1)*w+x);for(let y=1;y<h-1;y++)border.push(y*w,y*w+w-1);
  const med=ch=>{const a=border.map(i=>d[i*4+ch]).sort((m,n)=>m-n);return a[a.length>>1]};
  const bgc=[med(0),med(1),med(2)];
  const dist=i=>Math.max(Math.abs(d[i*4]-bgc[0]),Math.abs(d[i*4+1]-bgc[1]),Math.abs(d[i*4+2]-bgc[2]));
  const flat=border.filter(i=>dist(i)<=12).length/border.length;
  if(Math.min(...bgc)<228||flat<.9)return card(base);
  // 가장자리에서 배경색을 따라 번져 나감 (밝기가 갑자기 바뀌는 곳에서는 멈춤)
  // 두 번 지워 봄: 깐깐하게(거의 배경색만) / 느슨하게. 결과가 크게 다르면 흰 상품이 함께 지워질 수 있어 카드로.
  const lum=i=>(d[i*4]*3+d[i*4+1]*6+d[i*4+2])/10,st=new Int32Array(N);let sp=0;
  const flood=soft=>{const gone=new Uint8Array(N);let cnt=0;sp=0;for(const i of border)if(!gone[i]&&dist(i)<=12){gone[i]=1;cnt++;st[sp++]=i}
    while(sp){const i=st[--sp],x=i%w,li=lum(i);
      for(const j of [x>0?i-1:-1,x<w-1?i+1:-1,i-w,i+w]){if(j<0||j>=N||gone[j])continue;const dj=dist(j);
        if(dj<=4||(soft&&dj<=12&&Math.abs(lum(j)-li)<=4)){gone[j]=1;cnt++;st[sp++]=j}}}
    return [gone,cnt]};
  const [,strict]=flood(false),[gone,loose]=flood(true);
  if(loose-strict>(N-strict)*.07)return card(base);
  // 남은 덩어리: 아주 작은 것(글자·티끌)은 버림
  const lab=new Int32Array(N),sizes=[0];
  for(let s=0;s<N;s++){if(gone[s]||lab[s])continue;const n=sizes.length;let cnt=0;sp=0;lab[s]=n;st[sp++]=s;
    while(sp){const i=st[--sp],x=i%w;cnt++;for(const j of [x>0?i-1:-1,x<w-1?i+1:-1,i-w,i+w]){if(j<0||j>=N||gone[j]||lab[j])continue;lab[j]=n;st[sp++]=j}}
    sizes.push(cnt)}
  const big=Math.max(...sizes),ok=sizes.map((s,i)=>i>0&&s>=big*.06);
  let kept=0,all=0,parts=0;sizes.forEach((s,i)=>{all+=s;if(ok[i]){kept+=s;parts++}});
  const keep=new Uint8Array(N);let x0=w,y0=h,x1=0,y1=0;
  const L=new Int32Array(h).fill(w),R=new Int32Array(h).fill(-1),T=new Int32Array(w).fill(h),B=new Int32Array(w).fill(-1);
  for(let i=0;i<N;i++){if(!ok[lab[i]])continue;keep[i]=1;const x=i%w,y=(i/w)|0;x0=Math.min(x0,x);x1=Math.max(x1,x);y0=Math.min(y0,y);y1=Math.max(y1,y);
    L[y]=Math.min(L[y],x);R[y]=Math.max(R[y],x);T[x]=Math.min(T[x],y);B[x]=Math.max(B[x],y)}
  // 안쪽이 뻥 뚫렸으면(흰 상품이 배경과 함께 지워진 경우) 카드로
  let inside=0,hole=0;for(let y=y0;y<=y1;y++)for(let x=x0;x<=x1;x++)if(x>=L[y]&&x<=R[y]&&y>=T[x]&&y<=B[x]){inside++;if(!keep[y*w+x])hole++}
  const bw=x1-x0+1,bh=y1-y0+1;
  if(!kept||kept<N*.05||kept>N*.97||kept<bw*bh*.22||parts>8||(all-kept)>kept*.12||hole>inside*.3||Math.max(bw/w,bh/h)<.3)return card(base);
  // 흰 테두리가 남지 않게 한 겹 깎고 가장자리를 부드럽게
  const edge=i=>{const x=i%w;return (x>0&&!keep[i-1])||(x<w-1&&!keep[i+1])||(i>=w&&!keep[i-w])||(i<N-w&&!keep[i+w])};
  const a=new Uint8Array(N);for(let i=0;i<N;i++)a[i]=keep[i]?255:0;
  for(let i=0;i<N;i++)if(keep[i]&&edge(i))a[i]=110;
  for(let i=0;i<N;i++)d[i*4+3]=a[i];q.putImageData(id,0,0);
  const c=can(bw+4,bh+4);ctx(c).drawImage(base,x0,y0,bw,bh,2,2,bw,bh);return {c,card:false};
}

window.loadProduct=async src=>{const i=new Image();i.src=src;await i.decode();return cutout(i)};
// 모양만 한 색으로
window.tint=(c,color)=>{const o=can(c.width,c.height),q=ctx(o);q.drawImage(c,0,0);q.globalCompositeOperation='source-in';q.fillStyle=color;q.fillRect(0,0,o.width,o.height);return o};
// 상자 안에 맞춘 크기
window.fitBox=(c,mw,mh)=>{const k=Math.min(mw/c.width,mh/c.height);return [c.width*k,c.height*k]};
window.resized=(c,mw,mh)=>{const [w,h]=fitBox(c,mw,mh),o=can(w,h),q=ctx(o);q.imageSmoothingQuality='high';q.drawImage(c,0,0,o.width,o.height);return o};
// 흰 테두리 스티커 (콜라주)
window.sticker=(c,r,color)=>{const o=can(c.width+r*2+4,c.height+r*2+4),q=ctx(o),s=tint(c,color);
  for(const rr of [r,r*.6,r*.3])for(let i=0;i<28;i++){const a=i*Math.PI*2/28;q.drawImage(s,r+2+Math.cos(a)*rr,r+2+Math.sin(a)*rr)}
  q.drawImage(c,r+2,r+2);return o};
// 도트 그림 (8비트): 작게 줄여 색 수를 줄이고 검은 외곽선
window.pixelate=(c,n,ink)=>{const s=resized(c,n,n),q=ctx(s),id=q.getImageData(0,0,s.width,s.height),d=id.data;
  for(let i=0;i<d.length;i+=4){d[i+3]=d[i+3]>100?255:0;for(let k=0;k<3;k++){const v=(d[i+k]-128)*1.08+128;d[i+k]=Math.max(0,Math.min(255,Math.round(v/24)*24))}}
  q.putImageData(id,0,0);const o=can(s.width+2,s.height+2),p=ctx(o),sil=tint(s,ink);
  for(const [x,y] of [[0,1],[2,1],[1,0],[1,2]])p.drawImage(sil,x,y);p.drawImage(s,1,1);return o};
// 연필 선 그림: 사진의 윤곽과 경계를 따라 선을 뽑음
window.sketch=(c,ink)=>{const s=resized(c,620,620),w=s.width,h=s.height,q=ctx(s),a=q.getImageData(0,0,w,h).data;
  const g=new Float32Array(w*h),al=new Uint8Array(w*h);for(let i=0;i<w*h;i++){al[i]=a[i*4+3];const t=al[i]/255;g[i]=((a[i*4]*3+a[i*4+1]*6+a[i*4+2])/10)*t+255*(1-t)}
  const b=new Float32Array(w*h);for(let y=1;y<h-1;y++)for(let x=1;x<w-1;x++){const i=y*w+x;b[i]=(4*g[i]+2*(g[i-1]+g[i+1]+g[i-w]+g[i+w])+g[i-w-1]+g[i-w+1]+g[i+w-1]+g[i+w+1])/16}
  const o=can(w,h),p=ctx(o),od=p.createImageData(w,h),n=parseInt(ink.slice(1),16),rgb=[n>>16,(n>>8)&255,n&255];
  for(let y=2;y<h-2;y++)for(let x=2;x<w-2;x++){const i=y*w+x;
    const gx=b[i-w+1]+2*b[i+1]+b[i+w+1]-b[i-w-1]-2*b[i-1]-b[i+w-1],gy=b[i+w-1]+2*b[i+w]+b[i+w+1]-b[i-w-1]-2*b[i-w]-b[i-w+1];
    let v=Math.max(0,Math.min(255,(Math.hypot(gx,gy)-34)*4.2));
    if(al[i]>60&&(al[i-2]<60||al[i+2]<60||al[i-2*w]<60||al[i+2*w]<60))v=255;
    od.data.set([rgb[0],rgb[1],rgb[2],v],i*4)}
  p.putImageData(od,0,0);const t=can(w,h),tq=ctx(t);for(const [x,y] of [[0,0],[1,0],[0,1]])tq.drawImage(o,x,y);return t};
// 색연필로 칠한 느낌
window.crayon=c=>{const s=resized(c,620,620),o=can(s.width,s.height),q=ctx(o);q.filter='saturate(.88) brightness(1.05) contrast(1.04)';q.drawImage(s,0,0);q.filter='none';
  q.globalCompositeOperation='source-atop';q.strokeStyle='rgba(255,252,240,.20)';q.lineWidth=3;
  for(let x=-o.height;x<o.width;x+=11){q.beginPath();q.moveTo(x,o.height);q.lineTo(x+o.height,0);q.stroke()}return o};
})();

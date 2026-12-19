// Render the surface of revolution once. The animation composits the refracted
// grove, reflected light and surface waves without a WebGL dependency.
(() => {
  const canvas=document.getElementById('water'), ctx=canvas.getContext('2d');
  if(!ctx)return;
  const grove=document.querySelector('.hero-visual img');
  const TAU=Math.PI*2,{sin,cos,sqrt,abs,exp,min,max,pow}=Math;
  const clamp=(x,a=0,b=1)=>min(b,max(a,x));
  const surface=(w,h)=>{
    const s=document.createElement('canvas');s.width=w;s.height=h;return s;
  };
  const spot=(x,y,rx,ry)=>exp(-x*x/(rx*rx)-y*y/(ry*ry));
  function makeDroplet(round=false){
    const w=round?144:528,h=round?144:744;
    const tex=surface(900,506),tc=tex.getContext('2d',{willReadFrequently:true});
    tc.drawImage(grove,0,0,tex.width,tex.height);
    const photo=tc.getImageData(0,0,900,506).data;
    const out=surface(w,h),oc=out.getContext('2d');
    const layer=oc.createImageData(w,h),raw=layer.data;
    const sample=(u,v)=>(Math.round(clamp(v)*505)*900+Math.round(clamp(u)*899))*4;
    // Each horizontal slice gives a radius and the meridional derivative.
    for(let j=0;j<h;j++){
      const t=(j+.5)/h;
      const r=round?sqrt(t*(1-t))*w:w*1.275*t*sqrt(1-t)*(1+.019*sin(2*TAU*t));
      const dr=round?(1-2*t)/(2*sqrt(t*(1-t))):w*1.275/h*((1-1.5*t)/sqrt(1-t)*(1+.019*sin(2*TAU*t))+t*sqrt(1-t)*.038*TAU*cos(2*TAU*t));
      const factor=1/sqrt(1+dr*dr);
      for(let i=0;i<w;i++){
        let x=(i+.5-w/2)/r;
        if(abs(x)>1)continue;
        let z=sqrt(1-x*x),nx=x*factor,ny=-dr*factor,nz=z*factor;
        const k=(j*w+i)*4;
        const bend=.19+.43*nz;
        const u=.644-nx*bend+.027*sin(6*t),v=.46-ny*(.72+.34*nz)+.13*(.5-t);
        let base=sample(u,v);
        const ref=sample(.50+.485*sin(nx*3.4),.45+.49*sin(ny*3.7+.1));
        const fresnel=.025+.975*pow(1-nz,4);
        const rim=exp(-pow((nz-.17)/.09,2));
        const chamber=.35+.65*nz;
        const edge=clamp(1-nz*2.1);
        const light=spot(nx+.59,ny+.42,.145,.075)+.80*spot(nx+.63,ny+.33,.09,.027)
          +.32*spot(nx-.42,ny+.24,.35,.19)+.65*spot(nx-.66,ny-.52,.16,.035);
        const strip=exp(-pow((nx+.82+.095*ny)/.039,2))*exp(-pow((ny+.075)/.35,4));
        const side=exp(-pow((nx-.82+.08*ny)/.06,2))*exp(-pow((ny-.05)/.32,4));
        const arc=exp(-pow((nz-.38)/.055,2))*clamp(ny*1.6+.2)*(.8+.2*sin(nx*23));
        const sparkle=spot(nx+.51,ny+.44,.07,.04)+spot(nx-.43,ny-.7,.04,.04);
        const soft=spot(nx+.29,ny+.48,.6,.26)+.65*spot(nx-.2,ny-.86,.45,.12);
        const gg=.64*rim+.65*light+.9*strip+.52*side+.65*arc+.67*sparkle+.205*soft;
        const a=clamp((r-abs(i+.5-w/2))*factor);
        for(let ch=0;ch<3;ch++){
          const trans=photo[base+ch];
          const reflection=photo[ref+ch];
          const hue=ch===0?.85:ch===1?1.03:1.12;
          let col=((trans*.69+reflection*.20)*chamber+14)*hue;
          col+=edge*[23,51,60][ch]+fresnel*105+gg*[223,250,255][ch];
          col+=spot(nx,ny-.42,.68,.62)*[0,15,22][ch];
          raw[k+ch]=col;
        }
        raw[k+3]=a*254;
      }
    }
    oc.putImageData(layer,0,0);
    return out;
  }
  let W=0,H=0,scale=1,drop,pearl,raf=0,visible=true,last=0,seconds=0;
  let mx=0,my=0,px=0,py=0,burst=-20,hitX=0,hitY=0;
  const reduced=()=>document.documentElement.classList.contains('still');
  function resize(){
    const rect=canvas.getBoundingClientRect();
    W=rect.width; H=rect.height;
    scale=min(2,window.devicePixelRatio||1,1500/max(W,H));
    canvas.width=Math.round(W*scale); canvas.height=Math.round(H*scale);
    ctx.setTransform(scale,0,0,scale,0,0);
    if(drop)paint(seconds);
  }
  function glow(x,y,r,colour,flat=1){
    ctx.save();ctx.translate(x,y);ctx.scale(1,flat);
    const g=ctx.createRadialGradient(0,0,0,0,0,r);
    g.addColorStop(0,colour);g.addColorStop(1,'rgba(121,237,248,0)');
    ctx.fillStyle=g;ctx.fillRect(-r,-r,2*r,2*r);ctx.restore();
  }
  function ring(x,y,r,alpha,tick,wide){
    if(r<1||alpha<=0)return;
    ctx.save();ctx.translate(x,y);ctx.scale(1,.212);
    ctx.globalAlpha=alpha;
    const grad=ctx.createLinearGradient(-r,0,r,0);
    grad.addColorStop(0,'rgba(106,212,220,.25)');grad.addColorStop(.19,'#a8eefa');
    grad.addColorStop(.43,'rgba(130,220,238,.35)');grad.addColorStop(.65,'#ddfff8');
    grad.addColorStop(1,'rgba(108,204,212,.16)');
    for(let j=0;j<2;j++){
      ctx.beginPath();
      for(let i=0;i<=112;i++){
        const a=i*TAU/112;
        const radius=r*(1+.014*sin(6*a+tick)+.006*cos(13*a-tick*2))+j*4;
        ctx.lineTo(radius*cos(a),radius*sin(a));
      }
      ctx.closePath();ctx.strokeStyle=j?'rgba(180,236,237,.38)':grad;
      ctx.lineWidth=(j?1.2:3.4)*wide;ctx.stroke();
    }
    ctx.restore();
  }
  function shine(x,y,r,alpha){
    ctx.save();ctx.globalAlpha=alpha;glow(x,y,r,'rgba(223,255,251,.85)');
    ctx.translate(x,y);ctx.rotate(.19);ctx.fillStyle='#f4ffff';
    ctx.beginPath();ctx.moveTo(-r,0);ctx.lineTo(-1,-1);ctx.lineTo(0,-r*.65);ctx.lineTo(1,-1);ctx.lineTo(r,0);ctx.lineTo(1,1);ctx.lineTo(0,r*.65);ctx.lineTo(-1,1);ctx.fill();ctx.restore();
  }
  function paint(t){
    if(!drop||!W||!H)return;
    ctx.clearRect(0,0,W,H);
    const size=min(W*.695,H*.57), cx=W*.50+px*size*.09,cy=H*.44+py*size*.072;
    const surfaceY=H*.845;
    const age=t-burst, surge=age<1.4?sin(age*9)*exp(-age*2.5):0;
    const bob=sin(t*1.75)*size*.053+surge*size*.09;
    const tipY=cy-size*.5+bob;
    const x=cx+size*.019*sin(t*.96);
    const poolX=W*.5+px*size*.06;
    glow(poolX,surfaceY,size*.82,'rgba(84,217,230,.40)',.19);
    glow(poolX,surfaceY,size*.25,'rgba(203,253,255,.85)',.108);
    // The reflected tip and impact rings share the same physical origin.
    ctx.save();ctx.globalAlpha=.12;ctx.translate(poolX,surfaceY);
    ctx.scale(1,-.16);ctx.drawImage(drop,-.32*size,-size,size*.64,size);ctx.restore();
    const period=2.22,fall=(t+.18)%period, since=(fall+period-.65)%period;
    for(let k=0;k<3;k++){
      const f=(since+k*period)/(period*3);
      ring(poolX,surfaceY,(.04+f*.99)*size,(1-f)**1.45,t+k,1);
      ring(poolX,surfaceY,(.02+f*.95)*size,(1-f)**1.7*.52,t+k+.8,.6);
    }
    if(age<1.9)ring(hitX,hitY,size*age*.75,(1-age/1.9)*.95,t,1.3);
    // Refracted suspended droplets move on slightly offset paths.
    const satellites=[[-.48,-.27,.132,.9],[.49,.10,.155,1.35],[.34,-.39,.065,1.2],[-.445,.295,.056,1.52],[-.53,-.153,.037,1.65],[.48,-.08,.035,1.3]];
    for(const [sx,sy,sr,speed] of satellites){
      const dx=cx+size*(sx+.035*sin(t*speed+sy*8)),dy=cy+size*(sy+.065*cos(t*speed+sx*6));
      const d=size*sr;
      ctx.drawImage(pearl,dx-d/2,dy-d/2,d,d);
    }
    if(fall<.65){
      const f=fall/.65,d=size*(.013+.038*min(1,f*3));
      const yy=tipY+size*.995+(surfaceY-(tipY+size*.995))*f*f;
      ctx.drawImage(pearl,x+(poolX-x)*f-d/2,yy-d*.46,d,d*1.3);
    }
    if(since<.68){
      for(let k=0;k<12;k++){
        const f=since/.68,theta=k*2.39;
        const dx=poolX+cos(theta)*size*.174*f;
        const dy=surfaceY-size*.11*(1+.52*sin(theta*3))*4*f*(1-f)+sin(theta)*size*.024*f;
        const s=size*(.011+.01*sin(theta)**2)*(1-f);
        ctx.drawImage(pearl,dx-s*.5,dy-s*.5,s,s);
      }
    }
    const dw=size*drop.width/drop.height;
    ctx.save();ctx.translate(x,tipY+size*.5);
    ctx.rotate(.027*sin(t*1.15)+px*.023);
    ctx.shadowColor='rgba(5,31,32,.35)';ctx.shadowBlur=15;
    ctx.drawImage(drop,-dw*.5,-size*.5,dw,size);ctx.shadowBlur=0;
    shine(-size*.213,size*.02,size*.057,.35+.62*(cos(t*2.7)+1)/2);
    shine(size*.17,size*.366,size*.043,.26+.68*(sin(t*2.7)+1)/2);
    ctx.restore();
  }
  function animate(ms){
    raf=0;if(!visible||document.hidden||reduced())return;
    if(last>0 && ms-last<30){raf=requestAnimationFrame(animate);return}
    seconds+=last>0?min(.06,(ms-last)/1000):0;last=ms;
    px+=(mx-px)*.083;py+=(my-py)*.083;
    paint(seconds);raf=requestAnimationFrame(animate);
  }
  function sync(){
    if(raf)cancelAnimationFrame(raf);
    raf=0;last=0;
    if(!drop)return;
    if(visible&&!document.hidden&&!reduced())raf=requestAnimationFrame(animate);
    else paint(seconds);
  }
  canvas.addEventListener('pointermove',ev=>{
    const r=canvas.getBoundingClientRect();
    mx=2*(ev.clientX-r.left)/W-1;my=2*(ev.clientY-r.top)/H-1;
  },{passive:true});
  canvas.addEventListener('pointerleave',()=>{mx=my=0});
  canvas.addEventListener('pointerdown',ev=>{
    const r=canvas.getBoundingClientRect();hitX=ev.clientX-r.left;hitY=ev.clientY-r.top;burst=seconds;
  },{passive:true});
  if('IntersectionObserver' in window)new IntersectionObserver(entries=>{visible=entries[0].isIntersecting;sync()}).observe(canvas);
  addEventListener('motionchange',sync);document.addEventListener('visibilitychange',sync);
  new ResizeObserver(resize).observe(canvas);
  function boot(){
    if(!grove.naturalWidth)return;
    drop=makeDroplet();pearl=makeDroplet(true);resize();sync();
  }
  if(grove.complete)boot();else grove.addEventListener('load',boot,{once:true});
})();

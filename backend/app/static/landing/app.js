"use strict";
const languageButton=document.getElementById('lang');
const translatable=[...document.querySelectorAll('[data-ar]')].map(element=>({element,en:element.textContent,ar:element.dataset.ar}));
let current='en';
try{if(localStorage.getItem('og-overview-language')==='ar')current='ar';}catch{}
function setLanguage(language){
 current=language;
 const ar=language==='ar';
 document.documentElement.lang=language;
 document.documentElement.dir=ar?'rtl':'ltr';
 for(const item of translatable)item.element.textContent=ar?item.ar:item.en;
 languageButton.textContent=ar?'English':'العربية';
 languageButton.lang=ar?'en':'ar';
 languageButton.setAttribute('aria-label',ar?'Switch to English':'Switch to Arabic');
 document.title=ar?'OasisGuard AI | ري أكثر حكمة':'OasisGuard AI | Water wisely';
 document.getElementById('navigation').setAttribute('aria-label',ar?'التنقل الرئيسي':'Main navigation');
 document.querySelector('.hero-visual img').alt=ar?'رسم توضيحي لنخيل التمر والكثبان الصحراوية':'Illustration of date palms and desert dunes';
 document.querySelector('.root-image img').alt=ar?'رسم توضيحي لمنطقة جذور النخيل والري بالتنقيط':'Illustrative date palm root-zone and drip irrigation diagram';
 try{localStorage.setItem('og-overview-language',language);}catch{}
}
languageButton.addEventListener('click',()=>setLanguage(current==='en'?'ar':'en'));
setLanguage(current);

const motionButton=document.querySelector('#motion');
const prefersLess=window.matchMedia('(prefers-reduced-motion: reduce)');
let stopMotion=prefersLess.matches;
try{stopMotion=prefersLess.matches||localStorage.getItem('og-pause')==='true'}catch{}
let period='year';
function localize(){
 const ar=current==='ar';
 motionButton.querySelector('span').textContent=stopMotion?(ar?'تشغيل الحركة':'Play motion'):(ar?'إيقاف الحركة':'Pause motion');
 document.documentElement.classList.toggle('still',stopMotion);
 document.querySelector('.quick-stat').setAttribute('aria-label',ar?'نتائج المحاكاة':'Modeled results summary');
 document.querySelector('.period').setAttribute('aria-label',ar?'الفترة الزمنية':'Time period');
 const unit=period==='day'?(ar?'لتر/يوم':'L/day'):(ar?'م³/سنة':'m³/year');
 document.querySelectorAll('.bar-row bdi').forEach((el,i)=>{
    const value=[4380,3441.8][i];
    el.textContent=(period==='day'?Math.round(value*1000/365):value).toLocaleString('en-US')+' '+unit;
 });
}
document.querySelectorAll('[data-mode]').forEach(button=>button.addEventListener('click',()=>{
 period=button.dataset.mode;
 document.querySelectorAll('[data-mode]').forEach(b=>b.setAttribute('aria-pressed',String(b===button)));
 localize();
 if(!stopMotion)document.querySelectorAll('.bar-row bdi').forEach(el=>el.animate([{transform:'translateY(8px)',opacity:.45},{transform:'none',opacity:1}],{duration:340}));
}));
languageButton.addEventListener('click',localize);
motionButton.addEventListener('click',()=>{
 stopMotion=!stopMotion;
 try{localStorage.setItem('og-pause',String(stopMotion))}catch{}
 localize();window.dispatchEvent(new Event('motionchange'));
});
prefersLess.addEventListener('change',e=>{stopMotion=e.matches;localize();window.dispatchEvent(new Event('motionchange'))});
localize();
const hero=document.querySelector('.hero');
const rootImage=document.querySelector('.root-image');
let queued=false;
function scrollScene(){
 queued=false;
 const height=innerHeight;
 const y=hero.getBoundingClientRect();
 const root=rootImage.getBoundingClientRect();
 const progress=Math.min(1,Math.max(0,-y.top/y.height));
 hero.style.setProperty('--travel',stopMotion?'0px':progress*100+'px');
 rootImage.style.setProperty('--focus',stopMotion?1:1+Math.max(0,Math.min(1,(root.top-height*.2)/height))*.26);
}
function queueScroll(){ if(!queued){queued=true;requestAnimationFrame(scrollScene)} }
for(const event of ['scroll','resize','motionchange'])addEventListener(event,queueScroll,{passive:true});
scrollScene();
if('IntersectionObserver' in window){
 const observer=new IntersectionObserver(entries=>{
   for(const entry of entries){
     if(!entry.isIntersecting)continue;
     const item=entry.target;
     if(!stopMotion){
       if(item.matches('.comparison')){
         item.querySelectorAll('.bar').forEach((bar,i)=>bar.animate([{transform:'scaleX(.02)'},{transform:'scaleX(1)'}],{duration:850+i*280,easing:'cubic-bezier(.25,.65,.3,1)'}));
       }else{
         item.animate([{transform:'translateY(54px)',opacity:.35},{transform:'none',opacity:1}],{duration:720,easing:'cubic-bezier(.18,.74,.26,1)'});
       }
     }
     observer.unobserve(item);
   }
 },{threshold:.15});
 document.querySelectorAll('.section-heading h2,.process article,.resources a,.comparison,.guardrail,.final-cta h2').forEach(el=>observer.observe(el));
}

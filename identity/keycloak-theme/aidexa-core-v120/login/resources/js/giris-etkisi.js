/* KAR-049: giriş ve tek kullanımlık şifre ekranının hareketleri.
   Şifre kutusunda yalnız karakter sayısına bakılır; şifre okunmaz, saklanmaz, hiçbir yere gönderilmez.
   Hareketler girişi bekletmez; betik çalışmazsa sayfa aynen kullanılabilir. */
(function(){
  'use strict';
  const ADIM=6, KALP='M13.7 2L20 2L29.9 11.9L39.9 2L46.5 2L58 13.4L58 22.3L29.9 51.6L2 22.3L2 13.4Z';
  const NS='http://www.w3.org/2000/svg', KX=[232,374,516], FX=74, FY=22;
  const tek=(s,k)=>(k||document).querySelector(s), hepsi=(s,k)=>Array.from((k||document).querySelectorAll(s));
  const sahne=tek('.aidexa-sahne'), ark=tek('.aidexa-ark'), fener=tek('.aidexa-fener'), isik=tek('.aidexa-isik');
  if(!sahne||!ark||!fener||!isik)return;
  const durgun=matchMedia('(prefers-reduced-motion: reduce)');
  const kutular=hepsi('.ax-kutu',fener), huzme=tek('.ax-huzme',isik), hale=tek('.ax-hale',fener), koniler=Array.from(huzme.children);
  const soluk=tek('.ax-soluk',ark), parlak=tek('.ax-parlak',ark), kisa=hepsi('.aidexa-hat .ax-cizgi');
  const sifre=document.getElementById('password'), otp=document.getElementById('otp');
  const yap=(ad,oz,ust)=>{const e=document.createElementNS(NS,ad);for(const k in oz)e.setAttribute(k,oz[k]);ust.append(e);return e;};

  /* Deniz feneri. f: 0 sönük, 0-0,45 ışık etrafı bir kez tarar, 0,45-1 sırayla İyilik, Veri, Güven aydınlanır. */
  const yumusak=x=>x<.5?2*x*x:1-2*(1-x)*(1-x), rad=a=>a*Math.PI/180;
  function fenerCiz(f){
    const a=Math.min(1,f/.45), b=Math.max(0,(f-.45)/.55), d=yumusak(Math.min(1,b*2.2));
    const aci=f<.45?-200+190*yumusak(a):-10+23*d, yari=f<.45?7:7+10*d, boy=f<.45?420:120+470*yumusak(b);
    fener.classList.toggle('sonuk',f<=0);
    huzme.style.opacity=hale.style.opacity=Math.min(1,f*12);
    huzme.setAttribute('transform',`translate(${FX} ${FY}) rotate(${aci})`);
    [1,.72,.42].forEach((k,i)=>{const y=rad(yari*k),c=(boy*Math.cos(y)).toFixed(1),s=(boy*Math.sin(y)).toFixed(1);koniler[i].setAttribute('d',`M0 0L${c} -${s}A${boy} ${boy} 0 0 1 ${c} ${s}Z`);});
    kutular.forEach((k,i)=>k.style.setProperty('--s',f<.45?0:Math.min(1,Math.max(0,(boy-(KX[i]-FX)+10)/70)).toFixed(3)));
  }
  function fenerYak(){
    if(durgun.matches||otp||!sifre||sifre.getAttribute('aria-invalid')==='true'){fenerCiz(1);return;}
    fenerCiz(0);
    const SURE=3200, bas=performance.now()+250;
    (function kare(t){const f=Math.min(1,Math.max(0,(t-bas)/SURE));fenerCiz(f);if(f<1)requestAnimationFrame(kare);})(bas);
  }

  /* Arka plandaki altı uzun çizgi: 1, 3, 5 küçük kalbe; 2, 4, 6 İyilik, Veri, Güven kutularına gider. */
  let uzun=[], t=0, hedef=0, hizi=0, calisiyor=false;
  function yerlestir(){
    const s=sahne.getBoundingClientRect(), f=fener.getBoundingClientRect();
    isik.style.left=(f.left-s.left)+'px';isik.style.top=(f.top-s.top)+'px';isik.classList.add('yerinde');
    hepsi('.ax-kutuya',soluk).forEach(e=>e.remove());parlak.textContent='';uzun=[];
    const a=ark.getBoundingClientRect();
    if(a.width){
      const o=1440/a.width, m=f.width/640;
      const yollar=KX.map((x,i)=>{
        const y0=[715,690.5,666][i], x0=697+(y0-368.4)*.953, kx=(f.left-a.left+x*m)*o, ky=(f.top-a.top+126*m)*o, yy=ky+[86,62,38][i];
        return `M${x0} ${y0}H${x0-29}L${x0-29-Math.abs(yy-y0)} ${yy}H${kx+12}L${kx} ${yy-12}V${ky}`;
      });
      yollar.forEach(d=>yap('path',{d,class:'ax-kutuya'},soluk));
      for(let i=0;i<ADIM;i++){
        if(i%2){uzun.push({yol:yap('path',{d:yollar[(i-1)/2]},parlak)});continue;}
        const kaynak=tek(`[data-hat="${i+1}"]`,soluk), n=kaynak.getTotalLength(), u=kaynak.getPointAtLength(n), v=kaynak.getPointAtLength(n-6), yon=u.x>v.x?1:-1;
        const yol=yap('path',{d:kaynak.getAttribute('d')},parlak);
        uzun.push({yol,uc:yap('path',{class:'ax-uc',d:KALP,transform:`translate(${u.x+yon*13-15} ${u.y-12}) scale(.5)`},parlak)});
      }
      uzun.forEach(h=>{h.n=h.yol.getTotalLength();h.yol.style.strokeDasharray=h.n+' '+(h.n+9);});
    }
    ciz();
  }
  kisa.forEach(e=>{const n=e.getTotalLength();e._n=n;e.style.strokeDasharray=n+' '+(n+9);});
  function ciz(){
    for(let i=0;i<ADIM;i++){
      const p=Math.min(1,Math.max(0,t-i)), h=uzun[i], k=kisa[i];
      if(k){k.style.visibility=p>0?'visible':'hidden';k.style.strokeDashoffset=k._n*(1-Math.min(1,p*1.6));}
      if(h){h.yol.style.visibility=p>0?'visible':'hidden';h.yol.style.strokeDashoffset=h.n*(1-p);if(h.uc)h.uc.style.visibility=p>=1?'visible':'hidden';}
      if(i%2)kutular[(i-1)/2].classList.toggle('ax-bagli',p>=1);
    }
  }
  function say(n){
    hedef=Math.min(ADIM,n);
    if(durgun.matches){t=hedef;ciz();return;}
    hizi=Math.max(1/260,Math.abs(hedef-t)/450);   /* tek karakter 0,26 sn; toplu yazım en çok 0,45 sn */
    if(calisiyor)return;
    calisiyor=true;let once=performance.now();
    requestAnimationFrame(function kare(simdi){
      const gecen=Math.max(0,simdi-once);once=simdi;
      const hiz=hizi*gecen;
      t=t<hedef?Math.min(hedef,t+hiz):Math.max(hedef,t-hiz);
      ciz();
      if(t===hedef)calisiyor=false;else requestAnimationFrame(kare);
    });
  }

  if(sifre){
    /* Tarayıcının kendiliğinden doldurduğu şifrede uzunluk bazen 0 görünür; doluysa çizgiler tamamlanır. */
    const dolu=()=>{try{return sifre.matches(':autofill')||sifre.matches(':-webkit-autofill');}catch(_){try{return sifre.matches(':-webkit-autofill');}catch(e){return false;}}};
    const bak=()=>say(sifre.value.length||(dolu()?ADIM:0));
    ['input','change'].forEach(o=>sifre.addEventListener(o,bak));
    [100,500,1500].forEach(ms=>setTimeout(bak,ms));
    addEventListener('pageshow',bak);
  }
  const kod=otp&&otp.closest('.aidexa-kod');
  if(kod){
    const haneler=hepsi('.ax-hane',kod);
    kod.classList.add('kalpli');
    otp.setAttribute('maxlength','12');   /* boşluklu yapıştırma kabul edilir, aşağıda altı haneye iner */
    const bak=()=>{
      const v=otp.value.replace(/\D/g,'').slice(0,ADIM);
      if(v!==otp.value)otp.value=v;
      const odakta=document.activeElement===otp;
      if(odakta&&otp.selectionStart===otp.selectionEnd&&otp.selectionEnd!==v.length)otp.setSelectionRange(v.length,v.length);
      haneler.forEach((h,i)=>{h.classList.toggle('dolu',i<v.length);h.classList.toggle('sira',odakta&&i===v.length);h.classList.toggle('odak',odakta&&v.length===ADIM&&i===ADIM-1);h.lastElementChild.textContent=v[i]||'';});
      say(v.length);
    };
    ['input','change','focus','blur','click','keyup'].forEach(o=>otp.addEventListener(o,bak));
    addEventListener('pageshow',bak);
    bak();
  }

  fenerYak();
  yerlestir();
  let bekle=0;
  const yenile=()=>{cancelAnimationFrame(bekle);bekle=requestAnimationFrame(yerlestir);};
  addEventListener('resize',yenile);addEventListener('load',yenile);
  if(document.fonts&&document.fonts.ready)document.fonts.ready.then(yenile);
  if(window.ResizeObserver)new ResizeObserver(yenile).observe(tek('.login-pf-page')||sahne);
})();

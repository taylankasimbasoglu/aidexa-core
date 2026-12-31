/* EXA-130: hesap. Kurallar GYP tasarım dokümanı bölüm 2; tarih metinleri YYYY-AA-GG, bütün gün hesapları UTC ve tam sayıdır. */
export const AY=['Ocak','Şubat','Mart','Nisan','Mayıs','Haziran','Temmuz','Ağustos','Eylül','Ekim','Kasım','Aralık'];
export const GUN=['Pazar','Pazartesi','Salı','Çarşamba','Perşembe','Cuma','Cumartesi'];
const BIR_GUN=864e5, ms=t=>Date.parse(t+'T00:00:00Z'), iso=m=>new Date(m).toISOString().slice(0,10);
export const haftaGunu=t=>new Date(ms(t)).getUTCDay();
/* Öneri: bayramların ilk günü. 2028 ve sonrası yıl açılırken Diyanet takviminden doğrulanır. */
export const BAYRAM={2027:['2027-03-09','2027-05-16'],2028:['2028-02-26','2028-05-05'],2029:['2029-02-14','2029-04-24'],2030:['2030-02-04','2030-04-13']};
const SABIT=[['01-01','Yılbaşı'],['04-23','Ulusal Egemenlik ve Çocuk Bayramı'],['05-01','Emek ve Dayanışma Günü'],['05-19','Atatürk’ü Anma, Gençlik ve Spor Bayramı'],['07-15','Demokrasi ve Millî Birlik Günü'],['08-30','Zafer Bayramı'],['10-28','Cumhuriyet Bayramı Arifesi',1],['10-29','Cumhuriyet Bayramı']];
/* Resmî ve dini tatiller: {tarih:{ad,yarim}}. Aynı güne gelen iki tatil tek kayıtta birleşir. */
export function tatilListesi(y){
  const l=SABIT.map(([g,ad,yarim])=>({t:y.yil+'-'+g,ad,yarim:!!yarim}));
  [[y.ramazan,'Ramazan Bayramı',3],[y.kurban,'Kurban Bayramı',4]].forEach(([ilk,ad,n])=>{
    l.push({t:iso(ms(ilk)-BIR_GUN),ad:ad+' Arefesi',yarim:true});
    for(let i=0;i<n;i++) l.push({t:iso(ms(ilk)+i*BIR_GUN),ad:`${ad} ${i+1}. Gün`,yarim:false});
  });
  return l.sort((a,b)=>a.t<b.t?-1:a.t>b.t?1:0);
}
/* y.resmi: kullanıcının düzenlediği liste; yoksa kurala göre üretilen liste geçerlidir. */
export function tatiller(y){
  const s={};
  (y.resmi||tatilListesi(y)).forEach(({t,ad,yarim})=>{ if(!s[t]) s[t]={ad,yarim:!!yarim}; else { s[t].ad+=' + '+ad; s[t].yarim=s[t].yarim&&!!yarim; } });
  return s;
}
/* y: {yil,hedef,arefe,ramazan,kurban,manuel:[{t,ad}],giris:{haftaKodu:adet}} */
export function hesapla(y){
  const res=tatiller(y), man={};
  y.manuel.forEach(m=>man[m.t]=man[m.t]||m.ad);
  const gunTuru=t=>haftaGunu(t)===0?'pazar':res[t]&&(!res[t].yarim||!y.arefe)?'resmi':man[t]?'manuel':'acik';
  let kum=0, sonAy=-1;
  const aylar=AY.map((ad,i)=>{
    const a={no:i,ad,takvim:0,pazar:0,resmi:0,manuel:0,acik:0,haftalar:[]};
    const ilk=Date.UTC(y.yil,i,1), son=Date.UTC(y.yil,i+1,0);
    let h=null;
    for(let m=ilk;m<=son;m+=BIR_GUN){
      const t=iso(m), tur=gunTuru(t); a.takvim++; a[tur]++;
      if(!h||haftaGunu(t)===1){ h={kod:t,bas:t,bit:t,acik:0,kapali:[]}; a.haftalar.push(h); }
      h.bit=t; if(tur==='acik') h.acik++; else if(tur!=='pazar') h.kapali.push((res[t]||{}).ad||man[t]);
    }
    a.haftalar=a.haftalar.filter(w=>w.bas!==w.bit||haftaGunu(w.bas)!==0); // yalnız Pazar olan parça gösterilmez
    a.hedef=a.acik*y.hedef; a.kota=a.hedef+Math.max(0,-kum); a.verilen=0; a.fark=0; a.girilen=0;
    a.haftalar.forEach((w,n)=>{
      w.no=n+1; w.hedef=w.acik*y.hedef; const v=y.giris[w.kod]; w.verilen=v===undefined?null:v;
      if(w.verilen!==null){ w.fark=w.verilen-w.hedef; a.verilen+=w.verilen; a.fark+=w.fark; a.girilen++; kum+=w.fark; }
      w.kum=kum;
    });
    a.tamam=a.haftalar.every(w=>w.verilen!==null||!w.acik); // tümü kapalı hafta giriş beklemez
    a.kum=kum; if(a.girilen) sonAy=i;
    a.kalan=a.kota-a.verilen;
    a.durum=!a.girilen?'bekliyor':!a.tamam?'suruyor':kum>=0?'tuttu':a.fark>=0?'aytuttu':'acik';
    return a;
  });
  const top=k=>aylar.reduce((s,a)=>s+a[k],0);
  const sonraki=aylar[sonAy+1]||null;
  return {aylar,res,gunTuru,hedef:top('hedef'),verilen:top('verilen'),acik:top('acik'),kum,sonAy,ek:Math.max(0,-kum),sonraki,
    sonrakiKota:sonraki?sonraki.hedef+Math.max(0,-kum):null,beklenen:top('verilen')-top('fark')};
}

/* EXA-144: seçilen fotoğraf ve PDF'i göndermeye hazırlar; yönetim ekranı ve telefon formu birlikte kullanır. */
'use strict';
const b64=b=>{let s='';for(let i=0;i<b.length;i+=32768)s+=String.fromCharCode(...b.subarray(i,i+32768));return btoa(s)};
// Fotoğraf tarayıcıda küçültülür (en çok 700 KB); PDF olduğu gibi gider.
const oku=async f=>{const id=crypto.randomUUID();if(f.type=='application/pdf'||/\.pdf$/i.test(f.name)){if(f.size>716800)throw f.name+' 700 KB sınırından büyük. Dosyayı küçültüp yeniden seçin.';return{id,ad:f.name,icerik:b64(new Uint8Array(await f.arrayBuffer()))}}
let r;try{r=await createImageBitmap(f)}catch{throw f.name+' okunamadı. JPEG, PNG veya PDF dosyası seçin.'}
for(let en=1600,k=.82;;en*=.8,k-=.06){const o=Math.min(1,en/Math.max(r.width,r.height)),c=document.createElement('canvas');c.width=Math.max(1,r.width*o);c.height=Math.max(1,r.height*o);const x=c.getContext('2d');x.fillStyle='#fff';x.fillRect(0,0,c.width,c.height);x.drawImage(r,0,0,c.width,c.height);const i=c.toDataURL('image/jpeg',k).split(',')[1];if(i.length<9e5||en<500)return{id,ad:f.name.replace(/\.\w+$/,'')+'.jpg',icerik:i}}};

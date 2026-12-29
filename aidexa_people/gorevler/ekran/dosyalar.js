// Görev dosyaları: PDF, JPEG, PNG (en çok 700 KB) ya da internet bağlantısı. Dosya sunucuda şifreli saklanır; listeden kaldırılan silinmez.
import * as V from './veri.js';
import { bildir, dsDugme, h, simgeDugme } from './dom.js';
import { simge } from './simge.js';
import { hataGoster, yenile } from './islem.js';

const BAYT = 700 * 1024, TUR = ['application/pdf', 'image/jpeg', 'image/png'];
const boyut = n => (n >= 1024 * 1024 ? (n / 1048576).toFixed(1) + ' MB' : Math.max(1, Math.round(n / 1024)) + ' KB');
const oku = f => new Promise((ok, hata) => { const r = new FileReader(); r.onload = () => ok(String(r.result).split(',')[1] || ''); r.onerror = () => hata(new V.Hata(0, 'Dosya okunamadı.')); r.readAsDataURL(f); });

/** d: sunucudan gelen {items, kapali} ya da null (yükleniyor). */
export function dosyaBol(g, d, hata, duzenler) {
  const yol = i => `/gorevler/kayit/${g.id}/dosyalar/${i}`, bitir = async (f, haber) => { try { await f(); await yenile(g.id); bildir(haber); return true; } catch (e) { await hataGoster(e); return false; } };
  const kaldir = async x => { if (await window.AidexaUI.confirm({ title: 'Dosya görevden kaldırılsın mı?', message: `“${x.ad}” listeden çıkar.`, confirmText: 'Kaldır', danger: true })) await bitir(() => V.api('DELETE', yol(x.id), {}), 'Dosya kaldırıldı'); };
  const adres = h('input', { type: 'text', maxlength: '490', placeholder: 'https:// ile başlayan bağlantı', 'aria-label': 'Dosya bağlantısı', 'data-odak': 'd-dosya', onkeydown: e => { if (e.key === 'Enter') { e.preventDefault(); bagla(); } } });
  const bagla = async () => { const u = adres.value.trim(); if (!/^(https?:\/\/|mailto:)\S+$/i.test(u)) { bildir('Bağlantı https:// ile başlamalı', true); return adres.focus(); } delete adres.dataset.kirli; await bitir(() => V.api('PUT', yol(crypto.randomUUID()), { baglanti: u }), 'Bağlantı eklendi'); };
  const sec = h('input', { type: 'file', hidden: true, accept: '.pdf,.jpg,.jpeg,.png', 'aria-label': 'Dosya seç', onchange: async () => {
    const f = sec.files[0]; sec.value = ''; if (!f) return; if (!TUR.includes(f.type)) return bildir('Yalnız PDF, JPEG ve PNG dosyası yüklenebilir', true); if (f.size > BAYT) return bildir('Dosya en çok 700 KB olabilir', true); if (!f.size) return bildir('Dosya boş', true);
    await bitir(async () => V.api('PUT', yol(crypto.randomUUID()), { ad: f.name, icerik: await oku(f) }), 'Dosya eklendi');
  } });
  const l = d?.items || [];
  return h('section', { class: 'dosyalar', 'aria-label': 'Dosyalar' }, h('h3', {}, 'Dosyalar'), hata ? h('p', { class: 'hata-yazi' }, 'Dosyalar okunamadı.') : !d ? h('p', { class: 'soluk' }, 'Yükleniyor…') : l.length ? h('ul', {}, l.map(x => h('li', { class: 'dosya' }, simge(x.baglanti ? 'baglanti' : 'atac'),
    h('a', x.baglanti ? { href: x.baglanti, target: '_blank', rel: 'noopener noreferrer' } : { href: V.P + yol(x.id), download: x.ad }, x.ad), h('small', { class: 'soluk' }, [x.boyut && boyut(x.boyut), x.ekleyen].filter(Boolean).join(' · ')), duzenler && simgeDugme(x.ad + ': dosyayı kaldır', 'kapat', () => kaldir(x), 'mini')))) : h('p', { class: 'soluk' }, 'Dosya eklenmedi'),
  duzenler && d && [h('div', { class: 'satir-ekle' }, adres, dsDugme('ikinci', 'Bağlantı ekle', 'baglanti', bagla), !d.kapali && dsDugme('ikinci', 'Dosya yükle', 'yukle', () => sec.click(), { 'data-odak': 'd-yukle' }), sec), h('p', { class: 'soluk' }, d.kapali || 'PDF, JPEG ya da PNG; en çok 700 KB.')]);
}

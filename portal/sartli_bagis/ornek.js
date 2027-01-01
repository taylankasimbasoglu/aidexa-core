// KAR-058: "Örnek listeyle dene". Yalnız ekranda gösterilir; sunucuya gitmez, kayıt yazmaz. Uydurma ad yalnız bu dosyada bulunur.
export const ORNEK = {
  bagis: { uygun: 2, hatali: 1, satir: [{ s: 4, ok: false, sonuc: 'Bu belge numarası daha önce girilmiş.', h: ['07.12.2026', 'ÖRN-010', 'Örnek Bağışçı 12', 'Gıda', '1.000'] }, { s: 2, ok: true, sonuc: 'Uygun', h: ['05.12.2026', 'ÖRN-010', 'Örnek Bağışçı 10', 'Gıda', '2.500 TL'] }, { s: 3, ok: true, sonuc: 'Uygun', h: ['06.12.2026', 'ÖRN-011', 'Örnek Bağışçı 11', 'Eğitim', '4 × 1.250 TL'] }] },
  cikis: { uygun: 2, hatali: 1, satir: [{ s: 4, ok: false, sonuc: 'Bu belge numarasıyla bağış yok.', h: ['22.12.2026', 'ÖRN-099', 'Örnek Aile 9', 'Gıda', '1.000', 'GM-ÖRN-22'] }, { s: 2, ok: true, sonuc: 'Uygun', h: ['20.12.2026', 'ÖRN-001', 'Örnek Aile 7', 'Kış yardımı', '5.000 TL', 'GM-ÖRN-20'] }, { s: 3, ok: true, sonuc: 'Uygun', h: ['21.12.2026', 'ÖRN-002', 'Örnek Aile 8', 'Eğitim', '2 kart', 'GM-ÖRN-21'] }] }
};

# AIDEXA — Karar Belgesi Arşivi (salt okunur GitHub kopyası)

Bu klasör AIDEXA'nın Linear'daki yetkili karar ve koordinasyon belgelerinin **salt okunur, sürüm kontrollü kopyasıdır**.

* **Yetkili kaynak Linear'dır.** Kararlar yalnız Linear'da yazılır ve değiştirilir. Bu klasördeki dosyalar ikinci bir bağımsız karar kaynağı değildir.
* Bu dosyalara elle karar, not veya düzeltme eklenmez. Dosya adının değişmesi belge kimliğini değiştirmez; eşleştirme `manifest.json` içindeki `linear_id` ile yapılır.
* Amaç: ChatGPT, Claude Code ve Codex'in aynı karar metinlerini eksiksiz okuyabilmesi.

## Yapı

```
docs/governance/
  CURRENT/                       Linear belgelerinin güncel kopyaları
    modules/                     modül tasarım belgeleri
  manifest.json                  belge kimliği, yol, sürüm ve SHA-256 kayıtları
  sync-log.json                  aktarım geçmişi
  README.md                      bu dosya
```

## Dosya biçimi

Her dosya sabit bir salt okunur üst bilgiyle başlar (kaynak bağlantısı, Linear kimliği, `updatedAt`, içerik SHA-256). Üst bilgi `<!-- AIDEXA-GOVERNANCE-HEADER-END -->` satırıyla biter. Bu satırdan sonraki her şey Linear'daki Markdown içeriğinin **değiştirilmemiş** halidir.

`sha256`, yalnız bu işaret satırından sonraki özgün içerik (UTF-8 bayt) üzerinden hesaplanır. Böylece üst bilgi bütünlük kontrolünü bozmaz.

## Bütünlük kontrolü

Depo kökünde:

```sh
python3 - <<'PY'
import hashlib, json
m = json.load(open("docs/governance/manifest.json", encoding="utf-8"))
end = (m["header_end_marker"] + "\n").encode()
bad = 0
for d in m["documents"]:
    raw = open("docs/governance/" + d["path"], "rb").read()
    body = raw.split(end, 1)[1]
    ok = hashlib.sha256(body).hexdigest() == d["sha256"] and len(body) == d["bytes"]
    bad += not ok
    print("TAMAM " if ok else "HATA  ", d["path"])
print("hata:", bad)
PY
```

## Güncellik kontrolü (her çalışma oturumunda)

1. Belge `manifest.json` içinde var mı?
2. Linear'daki `updatedAt` değeri manifestteki değerle aynı mı? Farklıysa GitHub kopyası eskidir; karar için Linear okunur ve kopya yeni bir aktarım PR'ı ile güncellenir.
3. GitHub kopyası güncel mi (en son aktarım `sync-log.json`)?
4. SHA-256 bütünlüğü yukarıdaki komutla doğrulanır.

## Aktarım yöntemi

* İlk aktarım (GOV-SYNC-04) elle yapıldı: yazıcı ajan ve ondan bağımsız denetçi ajan belgeleri ayrı ayrı Linear'dan aldı. İki kopya her belgede bayt bayt aynı çıktıktan sonra bu klasöre yazıldı. `exported_by`/`checked_by` alanlarında kişi adı değil teknik kanal adı kullanılır.
* Otomatik senkronizasyon (GitHub Actions, Linear API anahtarı) bu aşamanın kapsamı dışındadır ve ayrıca onay gerektirir.
* Bazı belgelerdeki `<linear-image>` bağlantıları Linear'ın birkaç dakikalık imzalı adresleridir. İçerik değiştirilmediği için aynen korunmuştur. Bu adresler süresi dolduğu için açılmaz; görsel için Linear belgesi kullanılır.

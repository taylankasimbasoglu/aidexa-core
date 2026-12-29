"""EXA-109 / GRV-K01…K20: Görevler modülü. A-267: ayrılabilir paket.

kurallar.py saf iş kuralları, veri.py tek veri erişimi, hizmet.py işlemler. AIDEXA'ya yalnız temel.py (doğrulama ve hatalar)
ile aidexa.py (oturum, bildirim, İşe Başlatma bağı, adresler) bağlanır. Personel, birim ve İşe Başlatma bağını okuyan
sorgular veri.py içindedir; paket taşınırken yalnız bu üç dosya değişir.
"""

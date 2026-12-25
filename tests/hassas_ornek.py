"""Hassas veri testleri için çalışma anında üretilen değerler. Depoya gerçekçi TC veya IBAN yazılmaz."""
import base64, io, os, random


def tc():
    d = [random.randint(1, 9)] + [random.randint(0, 9) for _ in range(8)]
    d.append((sum(d[0::2]) * 7 - sum(d[1::2])) % 10); d.append(sum(d) % 10)
    return ''.join(map(str, d))


def iban():
    bban = '00000' + '0' + ''.join(random.choices('0123456789', k=16))  # 00000: var olmayan banka kodu
    return 'TR%02d%s' % (98 - int(bban + '292700') % 97, bban)


def anahtar(): return base64.b64encode(os.urandom(32)).decode()


def anahtar_yaz(yol, *satirlar, izin=0o400):
    if os.path.exists(yol): os.chmod(yol, 0o600)
    with open(yol, 'w') as f: f.write('\n'.join(satirlar) + '\n')
    os.chmod(yol, izin); return yol


def pdf(): return b'%PDF-1.4\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF\n'


def png():
    from PIL import Image
    b = io.BytesIO(); Image.new('RGB', (20, 20), 'white').save(b, 'PNG'); return b.getvalue()


def b64(b): return base64.b64encode(b).decode()

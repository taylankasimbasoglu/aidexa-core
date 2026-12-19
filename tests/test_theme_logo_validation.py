"""DS-07 / EXA-64 (2dd514c2, 8db1b6ad): logo PNG dogrulamasi. Veritabani gerektirmez; Pillow ile calisir.
Kabul: yalniz PNG (icerikten), seffaf zemin, en az 512x512, en fazla 2 MB; gecmeyen dosya hata kodu ile reddedilir."""
import base64
import importlib.util
import io
import unittest

MISSING = [m for m in ('PIL',) if importlib.util.find_spec(m) is None]


def png(w=600, h=600, mode='RGBA', alpha=0):
    from PIL import Image
    img = Image.new(mode, (w, h), (10, 120, 90, 255) if mode == 'RGBA' else (10, 120, 90))
    if mode == 'RGBA' and alpha is not None:
        img.putpixel((0, 0), (10, 120, 90, alpha))
    buf = io.BytesIO(); img.save(buf, 'PNG')
    return buf.getvalue()


@unittest.skipIf(MISSING, 'Pillow gerekli')
class LogoValidation(unittest.TestCase):
    def setUp(self):
        from aidexa_people import theme_logo as tl
        self.tl = tl

    def code(self, data):
        with self.assertRaises(self.tl.LogoRejected) as cm:
            self.tl.inspect_png(data)
        return cm.exception.code

    def test_transparent_png_accepted(self):
        self.assertEqual(self.tl.inspect_png(png(600, 520)), (600, 520))

    def test_exact_minimum_accepted(self):
        self.assertEqual(self.tl.inspect_png(png(512, 512)), (512, 512))

    def test_opaque_png_rejected(self):
        self.assertEqual(self.code(png(600, 600, alpha=None)), 'LOGO_NOT_TRANSPARENT')

    def test_too_small_rejected(self):
        self.assertEqual(self.code(png(511, 900)), 'LOGO_TOO_SMALL')

    def test_jpeg_content_rejected_even_with_png_name(self):
        from PIL import Image
        buf = io.BytesIO(); Image.new('RGB', (600, 600)).save(buf, 'JPEG')
        self.assertEqual(self.code(buf.getvalue()), 'LOGO_NOT_PNG')

    def test_corrupt_png_rejected(self):
        self.assertEqual(self.code(self.tl.PNG_SIGNATURE + b'\x00' * 64), 'LOGO_CORRUPT')

    def test_oversize_rejected_before_parsing(self):
        self.assertEqual(self.code(self.tl.PNG_SIGNATURE + b'\x00' * (self.tl.MAX_BYTES)), 'LOGO_TOO_LARGE')

    def test_empty_rejected(self):
        self.assertEqual(self.code(b''), 'LOGO_EMPTY')

    def test_decode_rejects_bad_base64(self):
        with self.assertRaises(self.tl.LogoRejected) as cm:
            self.tl.decode_upload('!!!not-base64!!!')
        self.assertEqual(cm.exception.code, 'LOGO_BAD_ENCODING')

    def test_decode_round_trip(self):
        data = png(600, 600)
        self.assertEqual(self.tl.decode_upload(base64.b64encode(data).decode()), data)

    def test_decode_rejects_oversize_text(self):
        with self.assertRaises(self.tl.LogoRejected) as cm:
            self.tl.decode_upload('A' * (self.tl.ENCODED_LIMIT + 1))
        self.assertEqual(cm.exception.code, 'LOGO_TOO_LARGE')

    def test_rejection_is_invalid_for_api_wrapper(self):
        from aidexa_people.domain import Invalid
        self.assertTrue(issubclass(self.tl.LogoRejected, Invalid))


if __name__ == '__main__':
    unittest.main()

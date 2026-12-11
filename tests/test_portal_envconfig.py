import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'portal'))
import envconfig as c


class Defaults(unittest.TestCase):
    def test_defaults_equal_live_values(self):
        self.assertEqual(c.public_origin({}), 'https://www.aidexacore.org.tr')
        self.assertEqual(c.trusted_hosts({}), ['www.aidexacore.org.tr'])
        self.assertEqual(c.oidc_issuer({}), 'https://www.aidexacore.org.tr/auth/realms/aidexa')
        self.assertEqual(c.oidc_client_id({}), 'aidexa-portal')
        self.assertEqual(c.oidc_realm({}), 'aidexa')

    def test_blank_values_use_defaults(self):
        self.assertEqual(c.public_origin({'AIDEXA_PUBLIC_ORIGIN': '  '}), c.DEFAULT_ORIGIN)

    def test_test_environment(self):
        env = {'AIDEXA_PUBLIC_ORIGIN': 'https://test.aidexacore.org.tr',
               'OIDC_ISSUER': 'https://test.aidexacore.org.tr/auth/realms/aidexa-test'}
        self.assertEqual(c.public_origin(env), 'https://test.aidexacore.org.tr')
        self.assertEqual(c.trusted_hosts(env), ['test.aidexacore.org.tr'])
        self.assertEqual(c.oidc_realm(env), 'aidexa-test')

    def test_explicit_hosts_must_include_origin_host(self):
        env = {'AIDEXA_PUBLIC_ORIGIN': 'https://test.aidexacore.org.tr', 'AIDEXA_TRUSTED_HOSTS': 'test.aidexacore.org.tr, other.example.org'}
        self.assertEqual(c.trusted_hosts(env), ['test.aidexacore.org.tr', 'other.example.org'])
        with self.assertRaises(ValueError):
            c.trusted_hosts({'AIDEXA_TRUSTED_HOSTS': 'test.aidexacore.org.tr'})


class Invalid(unittest.TestCase):
    def test_bad_origins(self):
        for v in ['http://www.aidexacore.org.tr', 'https://www.aidexacore.org.tr/', 'https://www.aidexacore.org.tr/x',
                  'https://www.aidexacore.org.tr?a=1', 'https://u:p@www.aidexacore.org.tr', 'https://www.aidexacore.org.tr:8443',
                  'https://*.aidexacore.org.tr', 'www.aidexacore.org.tr', 'https://', 'https://www.aidexacore.org.tr#f',
                  'https://a.example.org@evil.example.org']:
            with self.subTest(v=v), self.assertRaises(ValueError):
                c.public_origin({'AIDEXA_PUBLIC_ORIGIN': v})

    def test_bad_hosts(self):
        for v in ['*', '*.aidexacore.org.tr', '.aidexacore.org.tr', 'www.aidexacore.org.tr,', ',', 'a b', 'www.aidexacore.org.tr:443', 'https://www.aidexacore.org.tr']:
            with self.subTest(v=v), self.assertRaises(ValueError):
                c.trusted_hosts({'AIDEXA_TRUSTED_HOSTS': v})

    def test_bad_issuer(self):
        for v in ['http://www.aidexacore.org.tr/auth/realms/aidexa', 'https://www.aidexacore.org.tr/auth/realms/aidexa/',
                  'https://www.aidexacore.org.tr/auth', 'https://www.aidexacore.org.tr/auth/realms/aidexa?x=1',
                  'https://u@www.aidexacore.org.tr/auth/realms/aidexa']:
            with self.subTest(v=v), self.assertRaises(ValueError):
                c.oidc_issuer({'OIDC_ISSUER': v})

    def test_bad_client(self):
        for v in ['a b', 'x/y', 'a' * 65]:
            with self.subTest(v=v), self.assertRaises(ValueError):
                c.oidc_client_id({'OIDC_CLIENT_ID': v})


if __name__ == '__main__':
    unittest.main()

import ipaddress
import unittest

from siniflandirma import ag_turu, siniflandir

TABLO = {
    "8.8.8.8": "public", "192.0.0.9": "public", "2606:4700:4700::1111": "public",
    "10.1.2.3": "private", "172.16.0.1": "private", "172.31.255.255": "private",
    "192.168.1.10": "private", "172.32.0.1": "public",
    "127.0.0.1": "loopback", "::1": "loopback",
    "169.254.10.1": "link_local", "fe80::1": "link_local",
    "100.64.0.1": "cgnat", "100.127.255.255": "cgnat", "100.128.0.1": "public",
    "224.0.0.251": "multicast", "ff02::1": "multicast",
    "240.0.0.1": "reserved", "4000::1": "reserved", "fec0::1": "reserved",
    "255.255.255.255": "broadcast",
    "192.0.2.1": "documentation", "198.51.100.1": "documentation",
    "203.0.113.1": "documentation", "2001:db8::1": "documentation",
    "3fff::1": "documentation",
    "198.18.0.1": "benchmarking", "198.19.255.255": "benchmarking",
    "2001:2::1": "benchmarking",
    "0.0.0.0": "unspecified", "::": "unspecified", "0.1.2.3": "this_network",
    "192.0.0.1": "protocol", "100::1": "discard",
    "fc00::1": "ula", "fd12:3456::1": "ula",
    "::ffff:8.8.8.8": "ipv4_mapped", "64:ff9b::808:808": "nat64",
    "2002:c000:204::1": "6to4",
    "2001:0:4136:e378:8000:63bf:3fff:fdd2": "teredo",
}


def s(metin, **kw):
    return siniflandir(ipaddress.ip_address(metin), **kw)


class SiniflamaTesti(unittest.TestCase):
    def test_tablo(self):
        for adres, tur in TABLO.items():
            with self.subTest(adres=adres):
                self.assertEqual(s(adres).tur, tur)

    def test_genel(self):
        self.assertTrue(s("8.8.8.8").genel)
        for adres in ("10.0.0.1", "100.64.0.1", "192.0.2.1", "fd00::1", "4000::1"):
            with self.subTest(adres=adres):
                self.assertFalse(s(adres).genel)
        self.assertTrue(s("192.0.2.1", belgeleme_genel=True).genel)
        self.assertFalse(s("10.0.0.1", belgeleme_genel=True).genel)

    def test_gomulu_ipv4(self):
        self.assertEqual(s("::ffff:192.168.1.1").gomulu, {"ipv4": "192.168.1.1"})
        self.assertFalse(s("::ffff:192.168.1.1").genel)
        self.assertTrue(s("::ffff:8.8.8.8").genel)
        self.assertEqual(s("64:ff9b::808:808").gomulu, {"ipv4": "8.8.8.8"})
        self.assertEqual(s("2002:c000:204::1").gomulu, {"ipv4": "192.0.2.4"})
        # RFC 4380 örneği
        self.assertEqual(
            s("2001:0:4136:e378:8000:63bf:3fff:fdd2").gomulu,
            {"teredo_server": "65.54.227.120", "teredo_client": "192.0.2.45"})

    def test_ag_turu(self):
        def tur(cidr):
            sonuc = ag_turu(ipaddress.ip_network(cidr))
            return sonuc and sonuc[0]
        self.assertEqual(tur("10.0.0.0/8"), "private")
        self.assertEqual(tur("192.168.1.0/24"), "private")
        self.assertEqual(tur("8.8.8.0/24"), "public")
        self.assertEqual(tur("224.0.0.0/4"), "multicast")
        self.assertEqual(tur("fc00::/7"), "ula")
        for karisik in ("0.0.0.0/0", "8.0.0.0/5", "192.0.0.0/8", "::/0", "2000::/3"):
            with self.subTest(ag=karisik):
                self.assertIsNone(tur(karisik))


if __name__ == "__main__":
    unittest.main()

import ipaddress
import unittest

from ag_islemleri import ag_bilgisi, analiz_et, birlestir, cakismalar, icinde_mi


def ag(metin):
    return ipaddress.ip_network(metin)


class CidrTesti(unittest.TestCase):
    def test_ipv4_24(self):
        b = ag_bilgisi(ag("192.168.1.0/24"))
        self.assertEqual(b["broadcast_address"], "192.168.1.255")
        self.assertEqual(b["netmask"], "255.255.255.0")
        self.assertEqual(b["wildcard"], "0.0.0.255")
        self.assertEqual((b["first_host"], b["last_host"], b["num_hosts"]),
                         ("192.168.1.1", "192.168.1.254", 254))

    def test_31_ve_32(self):
        b = ag_bilgisi(ag("10.0.0.0/31"))
        self.assertIsNone(b["broadcast_address"])
        self.assertEqual((b["first_host"], b["last_host"], b["num_hosts"]),
                         ("10.0.0.0", "10.0.0.1", 2))
        self.assertEqual(ag_bilgisi(ag("10.0.0.5/32"))["num_hosts"], 1)

    def test_ipv6(self):
        b = ag_bilgisi(ag("2001:db8::/64"))
        self.assertIsNone(b["broadcast_address"])
        self.assertEqual(b["num_hosts"], 2 ** 64)
        self.assertEqual(b["last_host"], "2001:db8::ffff:ffff:ffff:ffff")

    def test_analiz_et(self):
        s = analiz_et(" 192.168.1.130/25 ")
        self.assertTrue(s["host_bits_set"])
        self.assertEqual(s["network"]["cidr"], "192.168.1.128/25")
        self.assertEqual(analiz_et("192.168.1.10")["lan_guess"], "192.168.1.0/24")
        karisik = analiz_et("0.0.0.0/0")
        self.assertEqual(karisik["type"], "mixed")
        self.assertIsNone(karisik["is_public"])
        for bozuk in ("999.1.1.1", "abc", "10.0.0.0/33", ""):
            with self.subTest(girdi=bozuk), self.assertRaises(ValueError):
                analiz_et(bozuk)

    def test_bolge_ekli_ag(self):
        s = analiz_et("fe80::%eth0/64")
        self.assertEqual((s["type"], s["network"]["cidr"]), ("link_local", "fe80::/64"))
        self.assertFalse(s["host_bits_set"])

    def test_icinde(self):
        ip = ipaddress.ip_address
        self.assertTrue(icinde_mi(ip("10.1.2.3"), ag("10.0.0.0/8")))
        self.assertFalse(icinde_mi(ip("11.1.2.3"), ag("10.0.0.0/8")))
        self.assertTrue(icinde_mi(ip("::ffff:10.1.2.3"), ag("10.0.0.0/8")))
        self.assertFalse(icinde_mi(ip("2001:db8::1"), ag("10.0.0.0/8")))
        self.assertFalse(icinde_mi(ip("10.1.2.3"), ag("2001:db8::/32")))

    def test_birlestir_karisik_surum(self):
        sonuc = birlestir([ag("2001:db8::/33"), ag("10.0.1.0/24"), ag("10.0.0.0/24"),
                           ag("2001:db8:8000::/33"), ag("10.0.0.7/32")])
        self.assertEqual([str(a) for a in sonuc], ["10.0.0.0/23", "2001:db8::/32"])

    def test_cakisma(self):
        b = cakismalar([ag("10.0.0.0/8"), ag("10.1.0.0/16"), ag("10.1.0.0/16"),
                        ag("192.0.2.0/24")])
        self.assertEqual([(x["kind"], x["network"], x["other"]) for x in b],
                         [("contained", "10.1.0.0/16", "10.0.0.0/8"),
                          ("duplicate", "10.1.0.0/16", "10.1.0.0/16")])

    def test_karsi_liste(self):
        b = cakismalar([ag("198.51.100.7/32"), ag("203.0.113.0/24")],
                       [ag("198.51.100.0/28"), ag("203.0.113.9/32"),
                        ag("192.0.2.0/24")])
        self.assertEqual(sorted((x["kind"], x["network"], x["other"]) for x in b),
                         [("cross", "198.51.100.7/32", "198.51.100.0/28"),
                          ("cross", "203.0.113.0/24", "203.0.113.9/32")])

    def test_karsi_listenin_kendi_tekrari_raporlanmaz(self):
        self.assertEqual(cakismalar([ag("10.0.0.0/8")],
                                    [ag("192.0.2.0/24"), ag("192.0.2.0/24")]), [])


if __name__ == "__main__":
    unittest.main()

import unittest
from helpers import Harness, rss, olx, vinted, Resp
import elektronika


def deal(title):
    return {"title": title, "desc": "", "kind": "rss", "is_err": False, "temp": None, "pct": None, "price_pln": 100.0}


class TestMatch(unittest.TestCase):
    cfg = Harness("config.json", []).cfg

    def m(self, title):
        p = elektronika.match(deal(title), self.cfg)
        return p["name"] if p else None

    def test_models(self):
        self.assertEqual(self.m("Głośnik JBL Flip 6 niebieski za 349 zł"), "JBL Flip 6")
        self.assertEqual(self.m("Słuchawki Sony WH-CH720N"), "Sony WH-CH720N")
        self.assertEqual(self.m("Sony WHCH720N czarne"), "Sony WH-CH720N")
        self.assertEqual(self.m("Xiaomi Smart Band 9 Pro"), "Xiaomi Smart Band 9 Pro")
        self.assertEqual(self.m("Xiaomi Smart Band 9 – promocja"), "Xiaomi Smart Band 9")
        self.assertEqual(self.m("Kontroler Xbox Wireless Controller Carbon Black"), "Pad Xbox Wireless Controller")
        self.assertEqual(self.m("Pad Sony DualSense biały"), "Pad DualSense (PS5)")
        self.assertEqual(self.m("Logitech G502 X Lightspeed"), "Logitech G502 X")
        self.assertEqual(self.m("Logitech G502 Hero"), "Logitech G502 Hero")
        self.assertEqual(self.m("HyperX Cloud III"), "HyperX Cloud III")

    def test_excluded(self):
        self.assertIsNone(self.m("Etui do JBL Flip 6"))
        self.assertIsNone(self.m("Stacja ładująca DualSense"))
        self.assertIsNone(self.m("Pad DualSense Edge"))
        self.assertIsNone(self.m("JBL Flip 6 odnowiony"))
        self.assertIsNone(self.m("Apple AirTag 4 szt."))
        self.assertIsNone(self.m("Samsung telewizor 55 cali"))

    def test_general_info(self):
        d = dict(deal("Słuchawki Bose QuietComfort 45 za 199 zł"), pct=55)
        self.assertTrue(elektronika.is_general(d, self.cfg))
        self.assertFalse(elektronika.is_general(dict(deal("Etui do Bose QC45"), pct=55), self.cfg))
        self.assertFalse(elektronika.is_general(dict(deal("Bose QC45"), pct=10, temp=50), self.cfg))
        self.assertFalse(elektronika.is_general(dict(deal("Krzesło biurowe"), pct=70), self.cfg))


class TestRun(unittest.TestCase):
    def test_alert_and_threshold(self):
        listings = [("Pad DualSense nowy folia", p, True) for p in (290, 300, 310, 320)] + \
                   [("DualSense uszkodzony drift", 80, False), ("Pad DualSense lewy analog", 100, False)]
        h = Harness("config.json", [
            ("pepper.pl/rss/nowe", lambda p: Resp(None, 200, rss([
                ("Pad Sony DualSense za 179 zł", "https://p/ds", None, ""),
                ("JBL Flip 6 za 199 zł", "https://p/flip", None, ""),
                ("Telewizor LG 55 za 1999 zł", "https://p/tv", None, "")]))),
            ("olx.pl/api", lambda p: Resp(olx(listings if "dualsense" in p["query"] else
                                              [("JBL Flip 6", 230, True)] * 5))),
            ("vinted.pl/api", lambda p: Resp(vinted([]))),
            ("vinted.pl/", lambda p: Resp(None, 200, "<html>")),
        ])
        res = h.run()
        self.assertEqual(len(h.sent), 1, [s["text"] for s in h.sent])
        self.assertIn("DualSense", h.sent[0]["text"])
        self.assertEqual(res["funnel"]["rozpoznane"], 2)
        self.assertEqual(res["funnel"]["zysk_za_maly"], 1)

    def test_ai_identifies_model_outside_catalog(self):
        import json
        from unittest import mock
        import ai
        def post(url, **kw):
            prompt = kw["json"]["contents"][0]["parts"][0]["text"]
            if "Tytuł okazji" in prompt:
                obj = {"resellable": True, "name": "Beats Solo 4", "query": "beats solo 4", "must": ["beats", "solo 4"],
                       "exclude": ["pro"]}
            else:
                obj = {"private_new_prices_pln": [420, 430, 440, 450], "shop_min_pln": 449, "quick_sale_pln": 410,
                       "confidence": 0.7}
            return Resp({"candidates": [{"content": {"parts": [{"text": json.dumps(obj)}]}}]})
        h = Harness("config.json", [
            ("pepper.pl/rss/nowe", lambda p: Resp(None, 200, rss([("Słuchawki Beats Solo 4 za 199 zł", "https://p/b4", None, "")]))),
            ("olx.pl/api", lambda p: Resp(None, 403, "x")), ("vinted.pl", lambda p: Resp(None, 404, "x"))])
        with mock.patch.object(ai.requests, "post", post), mock.patch.object(ai.time, "sleep", lambda s: None):
            res = h.run(env={"GEMINI_API_KEY": "k"})
        self.assertEqual(res["funnel"].get("rozpoznane_przez_ai"), 1)
        self.assertEqual(len(h.sent), 1)
        self.assertIn("Beats Solo 4", h.sent[0]["text"])


if __name__ == "__main__":
    unittest.main()

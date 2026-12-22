import json
import unittest

import sok


class Test(unittest.TestCase):
    def test_tal_och_datum(self):
        self.assertEqual(sok.tal("7\u00a0809 kr"), 7809)
        self.assertEqual(sok.tal("64.8"), 64.8)
        self.assertEqual(sok.datum("Tillgänglig 1 februari, 2027"), "2027-02-01")
        self.assertEqual(sok.datum("Inflytt efter ök."), "")

    def test_fast2(self):
        o = {"objektNr": "1", "adress": "Sveagatan 8", "omrade": "Vasastaden", "typOvergripande": "2 rum", "yta": 67.4,
             "hyra": "8 690", "inflyttningDatum": "2027-03-01", "detaljUrl": "/x", "poang": "1 471 poäng"}
        svar = "jQuery1(" + json.dumps({"data": {"objektlistabilder@lagenheter": [o, {**o, "typOvergripande": "Corridor room"}]}}) + ");"
        a, b = sok.fast2("Stångåstaden", "https://www.stangastaden.se")(svar)
        self.assertEqual((a["rum"], a["hyra"], a["poang"]), (2, 8690, 1471))
        self.assertFalse(sok.passar(b, "Stångåstaden"))

    def test_victoriahem(self):
        kort = ('<a href="https://minasidor.victoriahem.se/ledigt/detalj/id/53-1" class="object-card-link"><img alt="{0}"/>'
                '<ul><li>{1}</li><li>{0}</li></ul>Antal rum: 2 Storlek: 65 m <sup>2</sup> Hyra: 8 683 kr/mån Tillgänglig: 2027-04-01</a>')
        svar = json.dumps({"partialView": kort.format("Rusthållaregården 33", "Linköping - Nygård") + kort.format("Bäckgatan 4", "Norrköping - Hageby")})
        a, b = sok.victoriahem(svar)
        self.assertEqual((a["omrade"], a["yta"], a["hyra"], a["inflytt"]), ("Linköping - Nygård", 65, 8683, "2027-04-01"))
        self.assertTrue(sok.passar(a, "Victoriahem"))
        self.assertFalse(sok.passar(b, "Victoriahem"))

    def test_fel_behaller_gamla(self):
        g = {"id": "willhem-1", "vard": "Willhem", "hyra": 1, "sedd": "2026-12-01"}
        bostader, status = sok.slaihop([("Willhem", None, "fel")], [g], {}, "2026-12-23T08:00+01:00")
        self.assertEqual(bostader, [g])
        self.assertTrue(status["kallor"]["Willhem"]["fel"])


if __name__ == "__main__":
    unittest.main()

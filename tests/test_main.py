import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import main


class RandevuTakipTestleri(unittest.TestCase):
    def test_ornek_veri_20_kayit_ve_beklenen_durumlarda(self):
        kayitlar = main.ornek_randevular_olustur()
        self.assertEqual(len(kayitlar), 20)
        self.assertEqual(sum(r.durum == main.COMPLETED for r in kayitlar), 10)
        self.assertEqual(sum(r.durum == main.ACTIVE for r in kayitlar), 6)
        self.assertEqual(sum(r.durum == main.CANCELLED for r in kayitlar), 4)

    def test_randevu_baslangici_tam_saat_olmali(self):
        with self.assertRaises(ValueError):
            main.tarih_saat_dogrula("2026-12-10", "09:30")

    def test_jsondaki_sonlu_olmayan_ucret_reddedilir(self):
        kayit = {
            "ad": "Ornek Kisi", "tarih": "2026-12-10", "saat": "09:00",
            "hizmet": "Masaj", "ucret": float("nan"), "maliyet": 300,
            "durum": main.ACTIVE, "id": 1,
        }
        with tempfile.TemporaryDirectory() as klasor:
            dosya = Path(klasor) / "randevular.json"
            dosya.write_text(json.dumps([kayit]), encoding="utf-8")
            with patch.object(main, "DATA_FILE", dosya):
                with self.assertRaisesRegex(ValueError, "sonlu sayilar"):
                    main.randevulari_yukle()

    def test_rapor_hic_kullanilmayan_hizmetleri_de_gosterir(self):
        randevu = main.Randevu(
            ad="Ornek Kisi", tarih="2026-12-10", saat="09:00", hizmet="Masaj",
            ucret=800, maliyet=300, durum=main.COMPLETED, id=1,
        )
        cikti = io.StringIO()
        with contextlib.redirect_stdout(cikti):
            main.gelir_kar_hesapla([randevu])
        self.assertIn("Pilates", cikti.getvalue())
        self.assertIn("Yoga", cikti.getvalue())


if __name__ == "__main__":
    unittest.main()

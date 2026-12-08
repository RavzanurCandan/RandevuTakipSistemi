"""Saglik merkezi icin terminal tabanli randevu takip uygulamasi."""
from __future__ import annotations

import json
import math
from dataclasses import asdict, dataclass
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent
DATA_FILE = BASE_DIR / "randevular.json"
SERVICES: dict[str, dict[str, float]] = {
    "Masaj": {"ucret": 800.0, "maliyet": 300.0},
    "Cilt Bakimi": {"ucret": 600.0, "maliyet": 200.0},
    "Yoga": {"ucret": 400.0, "maliyet": 100.0},
    "Pilates": {"ucret": 500.0, "maliyet": 150.0},
}
ACTIVE = "Aktif"
COMPLETED = "Tamamlandi"
CANCELLED = "Iptal Edildi"


@dataclass
class Kisi:
    """Randevu sahibinin temel bilgisi."""

    ad: str


@dataclass
class Randevu(Kisi):
    """Kisi sinifindan kalitim alan randevu kaydi."""

    tarih: str
    saat: str
    hizmet: str
    ucret: float
    maliyet: float
    durum: str = ACTIVE
    id: int = 0

    @property
    def kar(self) -> float:
        return round(self.ucret - self.maliyet, 2)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def randevulari_kaydet(randevular: list[Randevu]) -> None:
    """Kayitlari ayni klasordeki JSON dosyasina atomik olarak yazar."""
    gecici = DATA_FILE.with_suffix(".json.tmp")
    try:
        with gecici.open("w", encoding="utf-8") as dosya:
            json.dump([r.to_dict() for r in randevular], dosya, ensure_ascii=False, indent=2)
        gecici.replace(DATA_FILE)
    except OSError as hata:
        gecici.unlink(missing_ok=True)
        raise RuntimeError(f"Randevular kaydedilemedi: {hata}") from hata


def randevulari_yukle() -> list[Randevu]:
    """JSON kayitlarini yukler; eski kayitlara eksik ID/maliyet alanlarini ekler."""
    if not DATA_FILE.exists():
        return []
    try:
        with DATA_FILE.open("r", encoding="utf-8-sig") as dosya:
            veriler = json.load(dosya)
        if not isinstance(veriler, list):
            raise ValueError("JSON kok degeri bir liste olmali.")
        randevular: list[Randevu] = []
        for sira, veri in enumerate(veriler, start=1):
            if not isinstance(veri, dict):
                raise ValueError(f"{sira}. kayit bir nesne degil.")
            ad = str(veri["ad"]).strip()
            hizmet = str(veri["hizmet"]).strip()
            if not ad or hizmet not in SERVICES:
                raise ValueError(f"{sira}. kayitta musteri adi veya hizmet gecersiz.")
            tarih, saat = tarih_saat_dogrula(str(veri["tarih"]), str(veri["saat"]))
            durum = str(veri.get("durum", ACTIVE))
            if durum not in {ACTIVE, COMPLETED, CANCELLED}:
                raise ValueError(f"{sira}. kayitta bilinmeyen durum: {durum}")
            fiyat = SERVICES[hizmet]
            ucret = float(veri.get("ucret", fiyat["ucret"]))
            maliyet = float(veri.get("maliyet", fiyat["maliyet"]))
            if not math.isfinite(ucret) or not math.isfinite(maliyet) or ucret < 0 or maliyet < 0:
                raise ValueError(f"{sira}. kayitta ucret ve maliyet sifir veya daha buyuk, sonlu sayilar olmali.")
            randevu_id = int(veri.get("id", sira))
            if randevu_id <= 0:
                raise ValueError(f"{sira}. kayitta randevu ID pozitif olmali.")
            randevular.append(Randevu(
                ad=ad, tarih=tarih, saat=saat, hizmet=hizmet,
                ucret=ucret, maliyet=maliyet,
                durum=durum, id=randevu_id,
            ))
        idler = [r.id for r in randevular]
        if len(idler) != len(set(idler)):
            raise ValueError("Randevu ID degerleri benzersiz olmali.")
        return randevular
    except (OSError, json.JSONDecodeError, KeyError, TypeError, ValueError) as hata:
        raise ValueError(f"Randevular yuklenemedi: {hata}") from hata


def tarih_saat_dogrula(tarih: str, saat: str) -> tuple[str, str]:
    """ISO tarihini ve saatini dogrulayip standart bicimde dondurur."""
    try:
        tarih_degeri = datetime.strptime(tarih.strip(), "%Y-%m-%d").date()
        saat_degeri = datetime.strptime(saat.strip(), "%H:%M").time()
    except ValueError as hata:
        raise ValueError("Tarih YYYY-AA-GG, saat SS:DD biciminde girilmeli.") from hata
    if saat_degeri.minute != 0:
        raise ValueError("Randevular bir saat surer; baslangic saati tam saat olmali.")
    return tarih_degeri.isoformat(), saat_degeri.strftime("%H:%M")


def randevu_ekle(randevular: list[Randevu], ad: str, tarih: str, saat: str, hizmet: str) -> Randevu:
    ad = ad.strip()
    hizmet = hizmet.strip()
    if len(ad) < 2:
        raise ValueError("Musteri adi en az iki karakter olmali.")
    if hizmet not in SERVICES:
        raise ValueError(f"Gecersiz hizmet. Secenekler: {', '.join(SERVICES)}")
    tarih, saat = tarih_saat_dogrula(tarih, saat)
    if any(r.tarih == tarih and r.saat == saat and r.durum == ACTIVE for r in randevular):
        raise ValueError("Bu tarih ve saatte baska bir aktif randevu var.")
    fiyat = SERVICES[hizmet]
    kayit = Randevu(
        ad=ad, tarih=tarih, saat=saat, hizmet=hizmet,
        ucret=fiyat["ucret"], maliyet=fiyat["maliyet"],
        id=max((r.id for r in randevular), default=0) + 1,
    )
    randevular.append(kayit)
    randevulari_kaydet(randevular)
    return kayit


def randevulari_listele(randevular: list[Randevu], yalnizca_aktif: bool = False) -> None:
    kayitlar = [r for r in randevular if not yalnizca_aktif or r.durum == ACTIVE]
    if not kayitlar:
        print("Gosterilecek randevu yok.")
        return
    print(f"{'ID':<4} {'Tarih':<12} {'Saat':<6} {'Musteri':<22} {'Hizmet':<14} {'Ucret':>8} {'Durum'}")
    print("-" * 83)
    for r in sorted(kayitlar, key=lambda x: (x.tarih, x.saat, x.id)):
        print(f"{r.id:<4} {r.tarih:<12} {r.saat:<6} {r.ad:<22} {r.hizmet:<14} {r.ucret:>7.0f} TL {r.durum}")


def randevu_ara(randevular: list[Randevu], aranan: str) -> list[Randevu]:
    eslesenler = [r for r in randevular if aranan.strip().casefold() in r.ad.casefold()]
    randevulari_listele(eslesenler)
    return eslesenler


def randevu_durumu_degistir(randevular: list[Randevu], randevu_id: int, yeni_durum: str) -> Randevu:
    for r in randevular:
        if r.id == randevu_id:
            if r.durum != ACTIVE:
                raise ValueError("Yalnizca aktif randevular iptal edilebilir veya tamamlanabilir.")
            r.durum = yeni_durum
            randevulari_kaydet(randevular)
            return r
    raise ValueError(f"{randevu_id} numarali randevu bulunamadi.")


def randevu_iptal_et(randevular: list[Randevu], randevu_id: int) -> Randevu:
    return randevu_durumu_degistir(randevular, randevu_id, CANCELLED)


def randevu_tamamla(randevular: list[Randevu], randevu_id: int) -> Randevu:
    return randevu_durumu_degistir(randevular, randevu_id, COMPLETED)


def gelir_kar_hesapla(randevular: list[Randevu]) -> None:
    tamamlananlar = [r for r in randevular if r.durum == COMPLETED]
    if not tamamlananlar:
        print("Tamamlanmis randevu bulunmuyor.")
        return
    gelir = sum(r.ucret for r in tamamlananlar)
    kar = sum(r.kar for r in tamamlananlar)
    marj = (kar / gelir * 100) if gelir else 0
    ortalama = float(np.mean([r.ucret for r in tamamlananlar]))
    print(f"Tamamlanan randevu: {len(tamamlananlar)}")
    print(f"Toplam gelir: {gelir:.2f} TL")
    print(f"Toplam kar: {kar:.2f} TL")
    print(f"Kar marji: %{marj:.2f}")
    print(f"Ortalama hizmet ucreti (NumPy): {ortalama:.2f} TL")
    tablo = pd.DataFrame([{"Hizmet": r.hizmet, "Gelir": r.ucret, "Kar": r.kar} for r in tamamlananlar])
    ozet = tablo.groupby("Hizmet").agg(
        Tamamlanan_Randevu=("Hizmet", "count"), Gelir=("Gelir", "sum"), Kar=("Kar", "sum")
    ).reindex(SERVICES.keys(), fill_value=0).rename_axis("Hizmet").reset_index()
    print("\nHizmet turune gore ozet (Pandas):")
    print(ozet.to_string(index=False, formatters={"Gelir": "{:.2f}".format, "Kar": "{:.2f}".format}))


def ornek_randevular_olustur() -> list[Randevu]:
    """Ilk calistirmada kullanilacak 20 sentetik ornek kaydi dondurur."""
    kayitlar: list[Randevu] = []
    baslangic = date(2026, 12, 10)
    hizmet_adlari = list(SERVICES)
    durumlar = [COMPLETED] * 10 + [ACTIVE] * 6 + [CANCELLED] * 4
    for i, durum in enumerate(durumlar, start=1):
        gun = baslangic + timedelta(days=(i - 1) // 5)
        saat = f"{9 + ((i - 1) % 5):02d}:00"
        hizmet = hizmet_adlari[(i - 1) % len(hizmet_adlari)]
        fiyat = SERVICES[hizmet]
        kayitlar.append(Randevu(
            ad=f"Ornek Musteri {i:02d}", tarih=gun.isoformat(), saat=saat,
            hizmet=hizmet, ucret=fiyat["ucret"], maliyet=fiyat["maliyet"], durum=durum, id=i,
        ))
    return kayitlar


def randevu_sec_ve_durum_yap(randevular: list[Randevu], tamamla: bool) -> None:
    randevulari_listele(randevular, yalnizca_aktif=True)
    try:
        randevu_id = int(input("Randevu ID: ").strip())
        sonuc = randevu_tamamla(randevular, randevu_id) if tamamla else randevu_iptal_et(randevular, randevu_id)
        print(f"Randevu durumu: {sonuc.durum}")
    except (ValueError, RuntimeError) as hata:
        print(f"Uyari: {hata}")


def menu() -> None:
    try:
        randevular = randevulari_yukle()
    except ValueError as hata:
        print(f"Hata: {hata}. JSON dosyasini duzeltmeden kayitlar degistirilmeyecek.")
        return
    if not DATA_FILE.exists():
        randevular = ornek_randevular_olustur()
        randevulari_kaydet(randevular)
        print("20 anonim ornek randevu olusturuldu.")
    print(f"{len(randevular)} randevu yuklendi.")
    while True:
        print("\n=== RANDEVU TAKIP SISTEMI ===")
        print("1. Randevu ekle\n2. Randevulari listele\n3. Musteri ara")
        print("4. Randevu iptal et\n5. Randevu tamamla\n6. Gelir/kar raporu\n0. Cikis")
        try:
            secim = input("Seciminiz: ").strip()
            if secim == "1":
                print("Hizmetler: " + ", ".join(f"{ad} ({bilgi['ucret']:.0f} TL)" for ad, bilgi in SERVICES.items()))
                kayit = randevu_ekle(randevular, input("Musteri adi: "), input("Tarih (YYYY-AA-GG): "), input("Saat (SS:DD): "), input("Hizmet: "))
                print(f"Randevu eklendi. ID: {kayit.id}")
            elif secim == "2":
                randevulari_listele(randevular)
            elif secim == "3":
                randevu_ara(randevular, input("Aranacak musteri adi: "))
            elif secim in {"4", "5"}:
                randevu_sec_ve_durum_yap(randevular, tamamla=(secim == "5"))
            elif secim == "6":
                gelir_kar_hesapla(randevular)
            elif secim == "0":
                print("Program kapatiliyor.")
                break
            else:
                print("Uyari: 0-6 arasinda bir menu secimi yapin.")
        except (ValueError, RuntimeError) as hata:
            print(f"Uyari: {hata}")
        except (EOFError, KeyboardInterrupt):
            print("\nGirdi sonlandi. Program kapatiliyor.")
            break


if __name__ == "__main__":
    menu()


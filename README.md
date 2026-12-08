# Randevu Takip Sistemi

Sağlık merkezi için Python ile hazırlanmış terminal tabanlı randevu takip uygulaması.

## Gereksinimler

- Python 3.10 veya üzeri
- NumPy
- Pandas

## VS Code'da çalıştırma

1. Bu klasörü VS Code'da **File > Open Folder** ile açın.
2. VS Code terminalini açın (**Terminal > New Terminal**).
3. Sanal ortam oluşturup etkinleştirin:

   ```powershell
   py -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

   Windows etkinleştirme izni engellenirse aynı terminalde `Set-ExecutionPolicy -Scope Process Bypass` komutunu çalıştırıp etkinleştirme komutunu yeniden deneyin.

4. Bağımlılıkları kurun ve programı başlatın:

   ```powershell
   python -m pip install -r requirements.txt
   python main.py
   ```

`F5` ile çalıştırmak için VS Code Python eklentisinin kurulu olması gerekir. İlk açılışta yorumlayıcı olarak `.venv` içindeki Python'u seçin.

## Özellikler

- Randevu ekleme, listeleme, müşteri adına göre arama, iptal ve tamamlama
- Aynı gün ve saatte ikinci bir aktif randevuyu engelleme (her randevu 1 saat)
- Tamamlanan hizmetler için toplam gelir, kâr, kâr marjı ve NumPy ile ortalama ücret
- Pandas ile hizmet bazında tamamlanan randevu sayısı, gelir ve kâr özeti
- Kayıtları `randevular.json` dosyasında kalıcı saklama
- `Kisi` sınıfından türetilmiş `Randevu` sınıfı ve işlem bazında fonksiyonlar

Tarih `YYYY-AA-GG`, saat `SS:DD` biçiminde girilir; randevular tam saatte başlar. Hizmetler ve ücretleri `main.py` içindeki `SERVICES` sözlüğünde tanımlıdır. Uygulama JSON dosyasını program dosyasının bulunduğu klasörden okur. Dosya yoksa 20 anonim örnek kayıt oluşturur; mevcut dosyaya tekrar örnek eklemez.

## Örnek veri

İlk çalıştırma verisi sentetiktir: 10 tamamlanmış, 6 aktif ve 4 iptal edilmiş randevu. `randevular.json` örnek veriyi içerir. Gerçek müşteri bilgilerini GitHub'a yüklemeyin.

## Ödev teslim kontrolü

- Python kaynak kodu, JSON kayıt dosyası ve bu README proje klasöründedir.
- PDF, GitHub bağlantısı ve en az 5 anlamlı commit de istiyor. Kendi GitHub deponuzu oluşturup bu klasörü oraya yükleyin ve geliştirme adımlarını ayrı, anlamlı commit'lerle kaydedin; burada GitHub hesabınıza erişmeden bağlantı veya commit geçmişi oluşturulmadı.

## Kontrolleri çalıştırma

Proje klasöründeki VS Code terminalinde:

```powershell
python -m unittest discover -s tests -v
```

VS Code **Terminal > Run Task** menüsünden `Odev kontrollerini calistir` görevini de seçebilirsiniz. Kontroller örnek veri dağılımını, tam saat kuralını, bozuk ücret verisinin reddedilmesini ve raporun tüm hizmetleri göstermesini inceler.

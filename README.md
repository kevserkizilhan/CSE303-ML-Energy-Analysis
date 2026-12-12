# Kurulum ve Çalıştırma Rehberi (Windows)

Bu rehber, projenin bir Windows bilgisayarda sıfırdan kurulup çalıştırılmasını anlatır. GPU gerekmez. Deneyler Intel Core i7-12650H işlemcili ve 16 GB RAM'li bir dizüstü bilgisayarda çalıştırıldı.

## En kolay yol: tek tıkla çalıştırma

Klasördeki **`CALISTIR.bat`** dosyasına çift tıklayın. Bu dosya sırasıyla:

1. Sanal ortamı oluşturur.
2. Kütüphaneleri kurar.
3. Hızlı testi çalıştırır.
4. 45 deneyi çalıştırır.

Kurulum çıktıları `setup_log.txt`, test çıktıları `test_log.txt`, deney ilerlemesi `run_log.txt` dosyasına yazılır. Aşağıdaki adımlar aynı işi elle yapmak içindir.

## 1. Python kurulumu

1. https://www.python.org/downloads/ adresinden **Python 3.11 veya 3.12** sürümünü indirin.
2. Kurulumun ilk ekranında **"Add python.exe to PATH"** kutusunu işaretleyin.
3. Kurulumu kontrol etmek için PowerShell'i açın ve şunu yazın:

```powershell
python --version
```

## 2. Proje klasörüne geçme ve sanal ortam

ZIP dosyasını bir klasöre açın (örnek: `C:\CSE303_Project`). PowerShell'de:

```powershell
cd C:\CSE303_Project
python -m venv venv
.\venv\Scripts\Activate.ps1
```

Etkinleştirme komutu "running scripts is disabled" hatası verirse önce şunu çalıştırıp tekrar deneyin:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

## 3. Kütüphanelerin kurulumu

```powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
```

## 4. Hızlı test (yaklaşık 1 dakika)

Kodun bilgisayarınızda sorunsuz çalıştığını sentetik veriyle kontrol eder. Çıktılar `test_output\` klasörüne yazılır. **Bu sonuçlar raporda kullanılmaz.**

```powershell
python main.py --test
```

## 5. Asıl deney (yaklaşık 20 dakika)

Deney başlamadan önce:

- Bilgisayarı prize takın, diğer programları (tarayıcı, oyun, Discord vb.) kapatın.
- Deney sürerken bilgisayarı kullanmayın; ölçümler etkilenir.
- Windows güç planını deney boyunca değiştirmeyin.

```powershell
python main.py
```

İlk çalıştırmada veri seti OpenML'den indirilir (internet gerekir) ve `data\` klasörüne kaydedilir. Ekranda `[ 1/45] ... [45/45]` şeklinde ilerleme görünür.

CodeCarbon bu bilgisayarda donanım enerji sayaçlarını okuyamaz ve gücü işlemci yükünden tahmin eder. Bu beklenen bir durumdur; makalede enerji değerleri bu nedenle "tahmin" olarak sunulmuştur.

Raporlanan enerji yalnızca CPU ve RAM enerjisinin toplamıdır. Kullanılmayan ekran kartının CodeCarbon tarafından tahmin edilen enerjisi ayrı bir sütunda tutulur ve toplama eklenmez.

Var olan `results.csv` dosyasından `summary.csv` ve grafikleri yeniden üretmek için:

```powershell
python main.py --reanalyze
```

## 6. Oluşan dosyalar

| Dosya / klasör | İçerik |
|---|---|
| `results\results.csv` | 45 deneyin ham sonuçları (her satır bir deney) |
| `results\summary.csv` | Algoritma × veri oranı bazında ortalama (`_mean`) ve standart sapma (`_std`) |
| `results\system_info.json` | İşlemci, RAM, işletim sistemi ve kütüphane sürümleri |
| `results\dataset_info.json` | Veri seti bilgileri (örnek, özellik, sınıf sayıları) |
| `figures\fig1 ... fig5 .png` | Beş grafik grubu |
| `energy_logs\emissions.csv` | CodeCarbon'un her ölçüm penceresi için tuttuğu kayıtlar |

## 7. Makaleyi sonuçlardan üretme

Makale, IEEE'nin resmi konferans şablonu (US Letter, 2024 sürümü) üzerine kurulur. Şablon `tools\ieee_conference_template_letter.docx` dosyasındadır. Tablolar ve grafikler makaleye doğrudan CSV'den aktarılır:

```powershell
pip install python-docx
python tools\build_paper_ieee.py
```

Bu komut `paper\paper_ieee.docx` dosyasını oluşturur. PDF için dosyayı Word'de açıp **Dosya → Farklı Kaydet → PDF** seçin. Word, sayfa düzenini LibreOffice'ten biraz farklı hesaplayabilir; PDF'i aldıktan sonra sayfa sayısının 6 olduğunu kontrol edin.

## 8. Sık karşılaşılan sorunlar

- **`fetch_openml` bağlantı hatası:** İnternet bağlantısını kontrol edip komutu tekrar çalıştırın; veri bir kez indirildikten sonra internet gerekmez.
- **`ModuleNotFoundError`:** Sanal ortamın etkin olduğundan (satır başında `(venv)` yazmalı) emin olun ve 3. adımı tekrarlayın.
- **Deney yarıda kesildi:** `results\results.csv` her deneyden sonra kaydedilir, ancak tutarlı ortalamalar için `python main.py` komutunu baştan çalıştırın.

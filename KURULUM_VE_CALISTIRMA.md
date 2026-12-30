# Kurulum ve Çalıştırma Rehberi (Windows)

Projenin genel tanıtımı ve sonuçları [README.md](README.md) dosyasındadır. Bu dosya yalnızca Windows'ta adım adım kurulumu anlatır.

## Tek tıkla çalıştırma

`CALISTIR.bat` dosyasına çift tıklayın. Sanal ortamı kurar, kütüphaneleri yükler, hızlı testi ve ardından 45 deneyi çalıştırır. Yeni sonuçlar `new_run\` klasörüne yazılır, rapordaki `results\` klasörü değişmez. Çıktılar `setup_log.txt`, `test_log.txt` ve `run_log.txt` dosyalarındadır.

## Elle kurulum

1. https://www.python.org/downloads/ adresinden **Python 3.12 veya daha yeni** bir sürüm kurun. Deneyde 3.13.7 kullanıldı. Python 3.11 yeterli değildir, çünkü kullanılan NumPy 2.5.5 en az 3.12 ister. Kurulumda **"Add python.exe to PATH"** kutusunu işaretleyin.
2. PowerShell'de proje klasörüne geçin ve sanal ortamı kurun:

```powershell
python -m venv venv
```

```powershell
.\venv\Scripts\Activate.ps1
```

"running scripts is disabled" hatası alırsanız önce şunu çalıştırın:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

3. Kütüphaneleri yükleyin:

```powershell
pip install -r requirements.txt
```

4. Hızlı testi çalıştırın. Sentetik veri kullanır, sonuçları raporda kullanılmaz:

```powershell
python main.py --test
```

5. Asıl deneyi çalıştırın (bizim bilgisayarımızda yaklaşık 20 dakika sürdü). Bilgisayarı prize takın, diğer programları kapatın ve deney sırasında bilgisayarı kullanmayın:

```powershell
python main.py --out new_run
```

İlk çalıştırmada veri seti internetten `data\` klasörüne indirilir.

## Makaleyi yeniden üretme

```powershell
python tools\build_paper_ieee.py
```

Bu komut `paper\CSE303_Paper_Revised.docx` dosyasını üretir (varsa üzerine yazar). PDF için dosyayı Word'de açıp **Farklı Kaydet → PDF** seçin ve sayfa sayısını kontrol edin. Metin `tools\paper_text.py` içindedir. Tablolar CSV'den okunur, ama cümlelerin içindeki sayılar elle yazılmıştır: deney tekrarlanırsa bunlar da güncellenmelidir.

## Sık karşılaşılan sorunlar

- **`fetch_openml` bağlantı hatası:** İnternet bağlantısını kontrol edip tekrar deneyin.
- **`ModuleNotFoundError`:** Sanal ortam etkin değildir. Satır başında `(venv)` görünmelidir.
- **"already holds experiment results":** Program var olan sonuçları korur. `--out` ile başka bir klasör adı verin.
- **Deney yarıda kesildi:** Tamamlanan deneyler `results.csv` dosyasında kalır, ancak program kaldığı yerden devam etmez. Yeni bir klasörle baştan başlatın.

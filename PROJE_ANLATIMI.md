# Proje Anlatımı

**Ders:** CSE303 Algorithm Analysis
**Proje:** Yapay Zekâ Algoritmalarında Zaman, Bellek, Enerji ve Performans Karmaşıklığının Deneysel Analizi
**Grup üyeleri:** 230610025 – Eda Nur Akbolat, 230610050 – Kevser Kızılhan, 230610041 – Zeynep Güneş, 230610061 – Şevval Dağ
**Seçilen konu:** Machine Learning (Makine Öğrenmesi) modelleri

## 1. Amaç

Üç klasik sınıflandırma algoritmasını (Logistic Regression, K-Nearest Neighbors, Random Forest) yalnızca doğruluk açısından değil; eğitim ve tahmin süresi, en yüksek RAM kullanımı ve enerji tüketimi açısından da karşılaştırmak. Ölçülen sonuçlar, her algoritmanın teorik Big-O karmaşıklığıyla ilişkilendirilir.

## 2. Veri seti

**OpenML "electricity" (data_id = 151).** Avustralya'nın New South Wales elektrik piyasasına ait 45.312 kayıt (Mayıs 1996 – Aralık 1998) içerir. Her kayıt 30 dakikalık bir dönemi temsil eder. 8 sayısal özellik vardır: date, day, period, nswprice, nswdemand, vicprice, vicdemand, transfer. Hedef değişken `class`, fiyatın 24 saatlik hareketli ortalamaya göre yükselip yükselmediğini (UP/DOWN) gösterir.

Sınıf dağılımı: DOWN 26.075, UP 19.237. Eksik değer yoktur. Bölme sonrası 36.249 eğitim ve 9.063 test örneği elde edilir.

Bu veri seti seçildi çünkü:

- Ölçeklenme eğrilerinin anlamlı olmasına yetecek büyüklüktedir.
- Bütün özellikleri sayısaldır, bu nedenle ön işleme basittir.
- Bir dizüstü işlemcide 45 deney yaklaşık 20 dakikada biter.

## 3. Yöntem

- **Veri bölme:** Sabit tohum (seed = 42) ile katmanlı (stratified) %80 eğitim / %20 test bölmesi yapılır. Bütün deneylerde aynı test kümesi kullanılır.
- **Veri sızıntısının önlenmesi:** Eksik değer doldurma (median) ve standartlaştırma bir `Pipeline` içindedir. Pipeline yalnızca eğitim verisiyle eğitilir; test verisi hiçbir şekilde eğitime katılmaz.
- **Veri büyüklükleri:** Eğitim kümesinin %25, %50 ve %100'ü kullanılır. Alt örnekler yalnızca eğitim kümesinden alınır.
- **Tekrar:** Her konfigürasyon 5 kez tekrarlanır (seed 43–47). Toplam 3 × 3 × 5 = 45 deney yapılır.
- **Adil karşılaştırma:** Bütün modeller aynı ön işlemeyi, aynı test kümesini ve aynı donanımı kullanır. Bütün modellerde `n_jobs = 1` (tek scikit-learn işçisi) ayarlıdır, böylece scikit-learn'ün paralelleştirmesi sonuçları etkilemez. NumPy/BLAS kütüphanelerinin kendi iç iş parçacıkları ise sınırlandırılmamıştır.
- **Model ayarları:**
  - Logistic Regression: lbfgs çözücü, C = 1
  - KNN: k = 5, kd-tree
  - Random Forest: 100 ağaç, varsayılan ayarlar

## 4. Ölçümler

| Ölçüm | Nasıl ölçülüyor |
|---|---|
| Training / Inference Time | `time.perf_counter` ile tek bir eğitim ve test kümesinin tamamı üzerinde tek bir tahmin süresi |
| Peak RAM | `psutil` ile işlemin RSS belleği 2 ms aralıkla örneklenir; aşama başlamadan önceki değere göre en yüksek artış raporlanır |
| Training / Inference Energy | CodeCarbon ile tahmin edilir. Kısa işlemler yaklaşık 10 saniyelik bir pencere hedeflenerek k kez tekrarlanır (k = ⌈10 s / tek ölçüm süresi⌉); enerji = pencere enerjisi / k. Tekrarlar ilk ölçümden hızlı koştuğu için gerçekleşen pencereler 1,8–15,5 s sürdü (ortanca 10,4 s; 90 pencerenin 41'i 10 saniyenin altında). |
| Accuracy, Precision, Recall, F1 | Test kümesinde hesaplanır; precision, recall ve F1 için makro ortalama kullanılır |

Bütün ölçümler için 5 tekrarın ortalaması ve standart sapması `summary.csv` dosyasına yazılır.

**Önemli notlar:**

- **Enerji bir tahmindir.** CodeCarbon bu bilgisayarda gücü fiziksel olarak ölçemiyor. İşlemci gücünü yükten hesaplayan bir model kullanıyor (15,6–30,4 W), RAM gücünü ise sabit 10 W kabul ediyor. Bu nedenle enerji değerleri makalede "tahmini enerji" olarak sunuldu ve en çok algoritmalar arası göreli karşılaştırma için anlamlıdır.
- **Ekran kartı enerjisi hesaba katılmadı.** Raporlanan enerji = CPU + RAM. Bilgisayarda bir RTX 4050 ekran kartı var ama deneylerde hiç kullanılmadı. CodeCarbon'un bu kart için verdiği güç değerleri gerçek dışıydı (3.435 W'a kadar), bu yüzden GPU terimi toplama eklenmedi. Ham değerleri `energy_logs/emissions.csv` dosyasında duruyor.

## 5. Teorik karmaşıklık (özet)

Gösterim: n = eğitim örneği, d = özellik sayısı, m = test örneği, B = ağaç sayısı, K = her bölünmede denenen özellik sayısı, T = iterasyon sayısı.

| Model | Eğitim | Tahmin (m örnek) | Model belleği |
|---|---|---|---|
| Logistic Regression (L-BFGS) | O(T·n·d) | O(m·d) | O(d) |
| KNN (kd-tree) | O(d·n log n) | Ortalama O(m·d·log n), en kötü O(m·n·d) | O(n·d) |
| Random Forest | Ortalama Θ(B·K·n log² n) | Ortalama O(m·B·log n) | O(B·n) |

Beklentiler:

- **Logistic Regression:** Eğitimi yaklaşık doğrusal büyür. Tahmin süresi eğitim verisinin büyüklüğünden bağımsızdır.
- **KNN:** Eğitimi çok ucuzdur, çünkü yalnızca ağaç kurar ve veriyi saklar. Buna karşılık tahmin maliyeti ve belleği eğitim verisi büyüdükçe artar.
- **Random Forest:** Eğitimi en pahalı olandır ve doğrusalın biraz üzerinde büyür. Modelin belleği n ile doğrusal artar.
- **Enerji:** E = P_ort × T ilişkisi nedeniyle enerji eğrilerinin süre eğrilerine benzemesi beklenir.

## 6. Sonuçlar

**Deney ortamı:** Windows 11 dizüstü bilgisayar, Intel Core i7-12650H (10 çekirdek / 16 iş parçacığı), 15,7 GB RAM, Python 3.13.7, scikit-learn 1.9.1, CodeCarbon 3.3.3. GPU kullanılmadı. 45 deney toplam 1.195 saniye (yaklaşık 20 dakika) sürdü.

Eğitim verisinin %100'ü kullanıldığında sonuçlar (5 tekrarın ortalaması):

| Model | Eğitim süresi | Tahmin süresi | Eğitim enerjisi | Tahmin enerjisi | Eğitim tepe RAM (artış) | F1 |
|---|---|---|---|---|---|---|
| Logistic Regression | 0,072 s | 0,003 s | 2,27 J | 0,05 J | 219 MB (+9,2) | 0,741 |
| KNN | 0,123 s | 0,298 s | 2,94 J | 7,39 J | 221 MB (+8,8) | 0,835 |
| Random Forest | 4,39 s | 0,164 s | 122,2 J | 4,37 J | 278 MB (+62,6) | 0,906 |

Tepe RAM, işlemin toplam belleğidir (Python ve kütüphaneler dahil, yaklaşık 210 MB taban). Parantez içindeki değer, eğitim sırasında bu tabana göre oluşan en yüksek artıştır.

**Teori ve deney karşılaştırması** (veri 4 katına çıkınca, %25'ten %100'e):

- **Logistic Regression:** Eğitim süresi 3,4 kat arttı, yani yaklaşık doğrusal; teorik beklenti O(T·n·d). Tahmin enerjisi neredeyse hiç değişmedi (1,05 kat); bu da O(m·d) beklentisine, yani n'den bağımsız olmasına uyuyor.
- **KNN:** Eğitim enerjisi 4,63 kat arttı. Teorik n log n oranı 4,61 kat olduğu için neredeyse birebir örtüşüyor. Tahmin süresi yalnızca 1,4 kat arttı; kaba kuvvet arama olsaydı 4 kat artardı. Bu, kd-tree'nin logaritmik arama beklentisiyle uyumlu. Yalnızca üç veri büyüklüğü olduğu için büyüme mertebesi kesin olarak kanıtlanamaz.
- **Random Forest:** Eğitim süresi 4,1 kat arttı. Bu, ortalama durum üst sınırının (n log² n, 5,3 kat) altında kalıyor ve n log n'ye (4,6 kat) yakın. Tahmin süresi 1,18 kat arttı; ağaç derinliğinin log n ile büyümesine (1,15 kat) uygun. Bellek 3,7 kat arttı, bu da O(B·n) beklentisine uyuyor.
- **Enerji ve süre ilişkisi:** Enerji/süre oranı bütün modellerde yaklaşık 18–31 W çıktı. Yani E = P_ort × T ilişkisi geçerli ve zaman karmaşıklığı enerjiyi de iyi öngörüyor.

**Trade-off:**

- Random Forest en yüksek başarıyı verdi (F1 0,906). Ancak toplam enerjisi (126,6 J) KNN'nin (10,3 J) yaklaşık 12 katı, Logistic Regression'ın (2,3 J) yaklaşık 55 katı.
- KNN'in eğitim maliyeti düşük ve Logistic Regression'a yakın (2,94 J'e karşı 2,27 J), ama tahmin maliyeti üç model içinde en yüksek.
- Logistic Regression en ucuz model, fakat veri arttıkça başarısı artmıyor (F1 0,741'de sabit kalıyor).
- Verinin yalnızca %25'iyle eğitilen Random Forest (F1 0,859), verinin tamamıyla eğitilen KNN'den (F1 0,835) daha başarılı.

Tüm sayılar `results/summary.csv`, grafikler `figures/` klasöründedir.

## 7. Dosya yapısı

```
main.py                     Bütün deney kodu (tek dosya)
CALISTIR.bat                Windows'ta kurulum + deneyleri tek tıkla çalıştırır
requirements.txt            Gerekli kütüphaneler
results/                    results.csv, summary.csv, system_info.json, dataset_info.json
figures/                    5 grafik grubu (PNG, 300 dpi)
energy_logs/                CodeCarbon ölçüm kayıtları (emissions.csv, 90 ölçüm penceresi)
logs/                       Kurulum, test ve deney çalıştırma çıktıları
paper/                      İngilizce makale (DOCX + PDF)
tools/                      Makaleyi CSV'den üreten yardımcı betik
KURULUM_VE_CALISTIRMA.md    Kurulum ve çalıştırma rehberi
PROJE_ANLATIMI.md           Bu dosya
```

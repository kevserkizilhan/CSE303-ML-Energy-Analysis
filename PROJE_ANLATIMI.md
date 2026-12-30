# Proje Anlatımı

Sunuma hazırlık için soru-cevap biçiminde özet. Kod açıklamaları ve savunma soruları [SAVUNMA_HAZIRLIK.md](SAVUNMA_HAZIRLIK.md) dosyasındadır. Aşağıdaki sayılar 5 tekrarın ortalamasıdır ve `results/summary.csv` dosyasından alınmıştır.

## Projeyi neden yaptık?

Makine öğrenmesi modelleri çoğunlukla yalnızca doğruluklarına göre karşılaştırılır. Oysa bir modelin süresi, belleği ve enerjisi de önemlidir. Üç algoritmayı bu dört açıdan karşılaştırdık ve derste öğrendiğimiz Big-O analizinin gerçek ölçümlerle ne kadar uyuştuğuna baktık.

## Neden bu üç algoritmayı seçtik?

Üçü de aynı sınıflandırma problemini çözer ama çalışma mantıkları ve maliyetleri farklıdır:

- **Logistic Regression (LR):** Doğrusal bir modeldir. Eğitimden geriye yalnızca birkaç katsayı kalır.
- **K-Nearest Neighbors (KNN):** Eğitim verisini saklar. Asıl işi tahmin sırasında yapar.
- **Random Forest (RF):** 100 karar ağacı kurar. Asıl işi eğitim sırasında yapar.

## Neden Electricity veri setini kullandık?

OpenML'deki "electricity" veri seti (data_id = 151), Avustralya'nın New South Wales bölgesindeki elektrik piyasasının 45.312 yarım saatlik kaydını içerir. Hedef, fiyatın son 24 saatin ortalamasına göre yüksek mi (UP) düşük mü (DOWN) olduğudur.

- Üç farklı eğitim boyutunu karşılaştırmaya yetecek kadar büyüktür.
- 8 özelliği vardır, eksik değeri yoktur. Bu yüzden ön işlemesi basittir. Gün dışındaki özellikler OpenML'de zaten 0–1 aralığına ölçeklenmiş olarak gelir.
- Az özellikli olması KNN'in kd-tree yapısı için uygundur.
- 45 deney bir dizüstü bilgisayarda yaklaşık 20 dakikada biter.

## Deneyleri nasıl gerçekleştirdik?

1. Veriyi sınıf oranlarını koruyarak rastgele %80 eğitim (36.249) ve %20 test (9.063) olarak böldük. Test kümesi bütün deneylerde aynıdır.
2. Eğitim kümesinin %25, %50 ve %100'ünü kullandık.
3. Her modele aynı ön işlemeyi uyguladık: eksik değer doldurma ve standartlaştırma. Bu adımlar yalnızca eğitim verisinden öğrenir, böylece test verisinden bilgi sızmaz.
4. Her konfigürasyonu 5 kez tekrarladık: 3 model × 3 boyut × 5 tekrar = 45 deney.
5. Eğitimi (`fit`) ve tahmini (`predict`) ayrı ayrı ölçtük.

KNN ve RF'te `n_jobs=1` ile tek işçi kullandık. LR'de bu ayar yoktur, çünkü kullandığımız sürümde `n_jobs` parametresinin LR'ye etkisi yoktur. NumPy'nin altındaki BLAS kütüphanesinin iş parçacıklarını sınırlamadık.

## Zaman karmaşıklığını nasıl hesapladık?

Algoritmanın adımlarını sayarak ve kaynaklardan yararlanarak. n = eğitim örneği, d = özellik, m = test örneği, T = iterasyon, B = ağaç, K = bölünmede denenen özellik sayısı.

| Model | Eğitim | Tahmin | Model belleği |
|---|---|---|---|
| LR | O(T·n·d): her iterasyonda bütün veri okunur | O(m·d): örnek başına bir çarpım-toplam | O(d) |
| KNN (kd-tree) | O(d·n log n): ağaç kurulur | Ortalama O(m·d·log n), en kötü O(m·n·d) | O(n·d) |
| RF | Ortalama Θ(B·K·n log² n) | Ortalama O(m·B·log n) | O(B·n) |

Süreyi `time.perf_counter` ile ölçtük. Sonra veri 4 kat büyüdüğünde ölçülen artışı, formülün verdiği artışla karşılaştırdık.

## RAM kullanımını nasıl ölçtük?

`psutil` ile işlemin kullandığı belleği (RSS) ayrı bir iş parçacığında 2 ms'de bir okuduk. En yüksek değeri ve başlangıca göre artışı (ΔRAM) kaydettik. Artışa bakıyoruz, çünkü toplam değerin yaklaşık 210 MB'ı Python, kütüphaneler ve veri setidir.

## Enerji tüketimini nasıl tahmin ettik?

CodeCarbon kütüphanesiyle. Bu bir **tahmindir**, güç ölçer cihazla ölçüm değildir.

- CodeCarbon saniyede bir örnek alır ama bazı işlemler birkaç milisaniye sürer. Bu yüzden işlemi k = ⌈10 s / tek süre⌉ kez tekrarlayıp toplam enerjiyi k'ye böldük.
- 10 saniye bir **hedeftir, alt sınır değildir**. Tekrarlar ilk çağrıdan çoğunlukla hızlı olduğu için gerçek pencereler 1,8–15,5 s sürdü (ortanca 10,4 s). 90 pencerenin 41'i 10 saniyeden kısaydı.
- **Raporlanan enerji = CPU + RAM.** Modeller ekran kartını kullanmadığı için CodeCarbon'un GPU tahminini çıkardık.
- `logs/run_log.txt` bu düzeltmeden önce yazıldığı için oradaki değerler GPU'yu da içerir. Örnek (1. deney, LR eğitimi): log 1,170 J = CPU + RAM 0,673 J + GPU 0,496 J. CSV'de 0,673 J yazar.

## Sonuçlar (eğitim verisinin %100'ü)

| Model | Eğitim süresi | Tahmin süresi | Eğitim enerjisi | Tahmin enerjisi | Eğitim ΔRAM | F1 |
|---|---|---|---|---|---|---|
| LR | 0,072 s | 0,003 s | 2,27 J | 0,05 J | 9,2 MB | 0,741 |
| KNN | 0,123 s | 0,298 s | 2,94 J | 7,39 J | 8,8 MB | 0,835 |
| RF | 4,39 s | 0,164 s | 122,2 J | 4,37 J | 62,6 MB | 0,906 |

## Neden Random Forest daha fazla enerji tüketiyor?

100 ayrı ağaç kurar. Her ağacın her düğümünde örnekleri sıralayıp en iyi bölünmeyi arar. Bu yüzden eğitimi uzun sürer (4,39 s). Tahmini güç üç modelde birbirine yakın olduğundan (yaklaşık 26–30 W), enerji farkının nedeni süredir: E = P × T. RF toplamda KNN'in yaklaşık 12 katı, LR'nin yaklaşık 55 katı enerji kullandı.

## KNN neden tahmin aşamasında daha maliyetli?

Eğitimde yalnızca veriyi saklar ve kd-tree kurar. Tahminde ise her test örneği için ağaçta gezip uzaklık hesaplayarak en yakın 5 komşuyu bulur. LR aynı iş için yalnızca 8 çarpma ve toplama yapar. Örnek başına yaklaşık 0,8 mJ'e karşı 6 µJ.

## Logistic Regression neden daha hızlı?

Eğitimi, birkaç iterasyon boyunca basit matris işlemleridir ve bunlar hızlı kütüphanelerle yapılır. Tahmini tek bir çarpım-toplamdır ve eğitim verisinin büyüklüğüne bağlı değildir. Karşılığında modeli basittir: F1 değeri veri artsa da 0,741'de kaldı.

## Deney sonuçları teorik karmaşıklıkla ne kadar uyumlu?

Veri 4 kat büyüyünce (%25 → %100):

| Ölçüm | Ölçülen artış | Teorik beklenti | Yorum |
|---|---|---|---|
| LR eğitim süresi | 3,4 kat | 4 kat (doğrusal) | Yakın |
| KNN eğitim enerjisi | 4,6 kat | 4,6 kat (n log n) | Uyumlu, ama tekrarlarda 3,9–5,4 arasında değişti. Doğrusal artış da dışlanamaz |
| RF eğitim süresi | 4,1 kat | 5,3 kat (n log² n) | Beklenenden az |
| LR tahmin enerjisi | 1,05 kat | 1 kat | Uyumlu |
| KNN tahmin süresi | 1,4 kat | 1,15 kat (log n) ile 4 kat (kaba kuvvet) arası | Logaritmaya daha yakın |
| RF tahmin süresi | 1,2 kat | 1,15 kat (log n) | Uyumlu |
| RF eğitim ΔRAM | 3,7 kat | 4 kat (O(B·n)) | Yakın |

Sonuçlar teoriyle **uyumludur ama teoriyi kanıtlamaz**: yalnızca üç veri boyutu ve beş tekrar var.

## Çalışmanın sınırlamaları nelerdir?

- **Enerji tahmindir.** Kayıtlarda tahmini CPU gücü ile CPU kullanımı arasında ilişki görülmedi (r = −0,04) ve gücün hangi yöntemle bulunduğu kayıtta yazmıyor. Güç neredeyse sabit olduğu için "enerji süreyle orantılı" sonucu bağımsız bir kanıt değildir.
- **Rastgele bölme.** Veri zamana bağlıdır. Rastgele bölünce bir test kaydının yarım saat öncesi ve sonrası eğitimde olabilir. Skorlar gerçek geleceği tahmin etmeye göre yüksek çıkabilir. Bu özellikle KNN ve RF'e yarayabilir.
- **Tekrarlar arasında kayma var.** Ortalama tahmini güç 1. tekrarda 32,7 W, 5. tekrarda 24,4 W'tır. Deney sırası da rastgele değildi.
- **Süre tek çağrıdan ölçüldü.** Örneğin KNN'in %50 eğitiminde bir tekrar 0,301 s, diğerleri 0,036–0,067 s sürdü.
- **Kapsam dar.** Tek veri seti, tek bilgisayar ve ayarlanmamış modeller kullandık. İstatistiksel anlamlılık testi yapmadık.

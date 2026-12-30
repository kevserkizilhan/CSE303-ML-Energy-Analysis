# Sunum ve Sözlü Savunma Hazırlığı

Amaç ezberlemek değil, anlamaktır. Önce [PROJE_ANLATIMI.md](PROJE_ANLATIMI.md) dosyasını, sonra `main.py` ile birlikte bu dosyayı okuyun.

## 1. Kodun akışı ve önemli fonksiyonlar

`main()` → veriyi yükle → `run_experiments()` → her deney için `run_one()` → `summarise()` → `make_figures()`

| Fonksiyon | Ne yapar? | Bilinmesi gereken nokta |
|---|---|---|
| `load_electricity` | Veri setini OpenML'den indirir | `day` sütunu kategori olarak gelir, 1–7 sayısına çevrilir |
| `make_test_data` | `--test` için sentetik veri üretir | Raporda kullanılmaz |
| `make_models` | Üç modeli aynı ön işlemeyle kurar | Ölçekleme KNN için şarttır: yoksa büyük sayılı özellik uzaklığı belirler |
| `measure_time_and_ram` | Fonksiyonu bir kez çağırır, süreyi ve tepe RAM'i ölçer | RAM'i ikinci bir iş parçacığı izler, çünkü ana iş parçacığı eğitimle meşguldür |
| `measure_energy` | Fonksiyonu k kez çağırır, enerjiyi k'ye böler | 10 saniye hedeftir. GPU enerjisi saklanır ama toplanmaz |
| `run_one` | Bir deneyin eğitim ve tahmin ölçümlerini yapar | Sonucu CSV'nin bir satırıdır |
| `run_experiments` | Veriyi böler, 45 deneyi sırayla çalıştırır | Test kümesi sabittir, alt örnekler yalnızca eğitimden alınır |
| `summarise` | Ortalama ve standart sapmayı hesaplar | Toplamlar önce her deney için hesaplanır |
| `make_figures` | Beş grafiği çizer | Süre ve enerjide logaritmik eksen kullanılır, çünkü değerler 100 kattan fazla farklıdır |

## 2. Kütüphaneler

| Kütüphane | Görevi |
|---|---|
| scikit-learn | Modeller, ön işleme, veri bölme, başarı ölçütleri |
| pandas / NumPy | Tablolar, CSV dosyaları, sayısal işlemler |
| Matplotlib | Grafikler |
| psutil | İşlemin RAM kullanımı |
| CodeCarbon | Enerji tahmini |
| py-cpuinfo | İşlemcinin adını okuma |
| python-docx | Yalnızca makalenin Word dosyasını üretme |

`time`, `threading`, `gc`, `json`, `argparse` Python ile birlikte gelir.

## 3. Algoritmaların çalışma mantığı

**Logistic Regression.** Özelliklerin ağırlıklı toplamını alır ve sigmoid fonksiyonuyla 0–1 arasında bir olasılığa çevirir. Eğitim, hatayı (log-loss) azaltan ağırlıkları bulmaktır. L-BFGS bunu adım adım yapar.

**KNN.** Yeni örneğe en yakın 5 eğitim örneğini bulur, çoğunluğun sınıfını verir. kd-tree, uzayı ikiye bölerek aramayı hızlandırır: yakın olamayacak bölgeler hiç kontrol edilmez.

**Random Forest.** Her ağaç, verinin rastgele çekilmiş bir örneklemiyle eğitilir (bootstrap) ve her bölünmede yalnızca K = 2 rastgele özelliği dener. Böylece ağaçlar farklı hatalar yapar. scikit-learn ağaçların olasılıklarının ortalamasını alır.

## 4. Big-O hesaplamaları

**LR eğitimi, O(T·n·d):** Bir iterasyonda n örneğin her biri için d çarpma yapılır → n·d. T iterasyon → T·n·d.

**KNN eğitimi, O(d·n log n):** Ağaç her seviyede veriyi ortadan böler → yaklaşık log n seviye. Her seviyede n örneğin d özelliğine bakılır → n·d.

**KNN tahmini:** Bir sorgu iyi durumda log n seviye iner → d·log n. Ağaç dal eleyemezse bütün örneklere bakar → n·d. m örnek için m ile çarpılır.

**RF eğitimi, Θ(B·K·n log² n):** Bir seviyede K özellik için örnekler sıralanır → K·n log n. Dengeli ağaçta log n seviye vardır → K·n log² n. B ağaç → B ile çarpılır. En kötü durumda (her bölünme tek örnek ayırırsa) derinlik n olur → B·K·n² log n.

**RF tahmini:** Her ağaçta kökten yaprağa inilir → log n. B ağaç, m örnek → m·B·log n.

**Beklenen artışlar** (n: 9.062 → 36.249):

| Büyüme | Oran |
|---|---|
| log n | 10,498 / 9,112 = 1,15 |
| n | 4,00 |
| n log n | 4,00 × 1,152 = 4,61 |
| n log² n | 4,00 × 1,152² = 5,31 |

Oran alınınca sabitler ve logaritmanın tabanı sadeleşir. Bu yüzden Big-O ile ölçümü oranlar üzerinden karşılaştırdık.

## 5. Sonuçları yorumlama

- **Tek bir kazanan yok.** RF başarıda, LR maliyette en iyidir.
- **Eğitim ve tahmin ayrı düşünülmeli.** Eğitim bir kez, tahmin defalarca yapılır.
- **RF verinin %25'iyle bile** (F1 0,859; 34,5 J) bütün veriyle eğitilen KNN'den (F1 0,835; 10,3 J) başarılıdır, ama yaklaşık 3,3 kat fazla enerji kullanır.
- **KNN her zaman RF'ten ucuz değildir.** Eğitimde yaklaşık 119 J daha az, tahmin başına ise yaklaşık 0,33 mJ daha fazla harcar. Bu iki sayıdan yaklaşık 360.000 tahminden sonra RF'in toplamda daha ucuz olacağı hesaplanır. Bu bir hesaptır, ölçmedik.
- **"Uyumlu" ile "kanıtladı" aynı şey değildir.** Sunumda "teoriyi kanıtladık" demeyin.

## 6. Sorular ve cevaplar

**Yöntem**

1. **Neden 45 deney?** 3 model × 3 veri boyutu × 5 tekrar.
2. **Neden 5 tekrar?** Süre ve enerji ölçümleri arka plan programları gibi nedenlerle değişir. Tekrar, ortalama ve standart sapma hesaplamayı sağlar.
3. **Stratified split nedir?** Sınıf oranlarını eğitim ve testte aynı tutan bölmedir. Verimizde DOWN yaklaşık %57,5'tir.
4. **Neden aynı test kümesi?** Sonuçlar arasındaki farkın test verisinden değil, modelden veya eğitim boyutundan gelmesi için.
5. **Veri sızıntısı nedir, nasıl önlediniz?** Test bilgisinin eğitime karışmasıdır. Standartlaştırma pipeline içinde olduğu için ortalamayı ve standart sapmayı yalnızca eğitim verisinden öğrenir.
6. **Veri sızıntısını tamamen önlediniz mi?** Ön işleme açısından evet. Ama veri zamana bağlı olduğu için rastgele bölmede komşu kayıtlar eğitim ve teste dağılır. Bu, skorları yükseltebilecek dolaylı bir bilgi geçişidir ve makalede sınırlama olarak yazılıdır.
7. **Eksik değer yoksa imputer neden var?** Pipeline'ı eksik değerlere karşı güvenli yapar. Bu veride değerleri değiştirmez.
8. **Seed ne işe yarar?** Rastgele işlemlerin tekrar üretilebilmesini sağlar. Bölme için 42, tekrarlar için 43–47 kullandık.
9. **%100 veride LR ve KNN skorlarının standart sapması neden 0?** Eğitim verisi her tekrarda aynıdır ve bu iki model rastgelelik içermez. RF rastgele örneklem ve özellik seçtiği için değişir.
10. **`n_jobs=1` bütün modeller için geçerli mi?** Hayır. KNN'in tahminini ve RF'in eğitim ile tahminini tek işçiye sınırlar. Kullandığımız scikit-learn 1.9.1'de LR için `n_jobs` parametresinin etkisi yoktur, bu yüzden vermedik. BLAS iş parçacıkları da ayrıca sınırlandırılmadı.

**Ölçüm**

11. **Neden `time.time` değil `perf_counter`?** `perf_counter` kısa süreler için daha hassastır ve sistem saati değişse de geri gitmez.
12. **RAM neden ayrı bir iş parçacığıyla ölçülüyor?** Tepe değer eğitim sırasında oluşur. Yalnızca önce ve sonra ölçseydik kaçırırdık.
13. **ΔRAM modelin boyutu mudur?** Hayır. Geçici kopyaları da içerir. Örneğin LR'nin modeli 9 parametredir ama ΔRAM 9,2 MB'tır. İşlem önceden ayrılmış belleği yeniden kullanırsa değer gereğinden küçük de çıkabilir (KNN %25: 0,03 MB).
14. **Enerjiyi gerçekten ölçtünüz mü?** Hayır, CodeCarbon ile tahmin ettik. Mutlak değerlere değil, modeller arasındaki orana bakmak daha doğrudur.
15. **Neden işlemi k kez tekrarladınız?** CodeCarbon saniyede bir örnek alır. 3 ms süren bir tahmini tek başına yakalayamaz.
16. **Pencereler neden bazen 10 saniyeden kısa?** k, ilk çağrının süresinden hesaplanır. İlk çağrı yavaşsa k küçük çıkar. En kısa pencere KNN %50, 5. tekrardır: ilk çağrı 0,301 s sürdüğü için k = 34 oldu, sonraki çağrılar hızlı olduğu için pencere 1,8 s sürdü.
17. **Log ile CSV'deki enerji neden farklı?** Log, GPU tahminini de içerir. Modeller GPU kullanmadığı için sonradan çıkarıldı: CSV = log − GPU. Ham GPU değerleri `emissions.csv` dosyasındadır.
18. **GPU'yu çıkarmak sonucu ne kadar değiştirdi?** GPU, CodeCarbon toplamının yaklaşık %53'üydü. Çıkarınca bütün değerler kabaca yarıya indi, modellerin sıralaması değişmedi.
19. **Enerji neden süreyle orantılı çıktı?** Tahmini güç bütün modellerde yakındı (gruplarda 25,7–30,1 W). E = P × T olduğundan enerji süreyi izler. Güç de bir tahmin olduğu için bu, fiziksel bir kanıt sayılmaz.

**Algoritmalar ve karmaşıklık**

20. **KNN'e neden "lazy learner" denir?** Eğitimde model parametresi öğrenmez, veriyi saklar. Hesabı tahmine bırakır.
21. **kd-tree her zaman hızlı mıdır?** Hayır. Özellik sayısı arttıkça az dal elenir ve arama O(n·d)'ye yaklaşır. Bizde d = 8 olduğu için uygundur.
22. **RF eğitimi neden n log² n?** Bir log n sıralamadan, diğeri ağacın derinliğinden gelir.
23. **RF neden 5,3 kat değil 4,1 kat büyüdü?** Kesin nedenini ölçmedik. Big-O sabitleri ve küçük terimleri göstermez. Ağaçlar yapraklar saf olunca erken durabilir ve ölçümler gürültülüdür.
24. **KNN eğitiminin n log n olduğunu kanıtladınız mı?** Hayır. Ortalama 4,63 kat, 4,61'e çok yakındır ama tekrarlarda 3,9–5,4 arasında değişti. Üç boyut ve bu gürültüyle n ile n log n ayırt edilemez.
25. **LR'nin başarısı neden veriyle artmadı?** Doğrusal bir sınır çizer. Bu sınır problemi yeterince ifade edemiyorsa daha çok veri yardımcı olmaz (yüksek bias).
26. **O ile Θ farkı nedir?** O üst sınırdır, Θ hem üst hem alt sınırdır. "En kötü" ve "ortalama" durum ise bundan ayrı bir konudur: hangi girdiyi düşündüğümüzü söyler.
27. **En kötü durumda hangi model en kötü büyür?** RF eğitimi: ağaçlar tamamen dengesiz olursa n² log n.

**Sonuçlar**

28. **Neden yalnızca accuracy yetmez?** Sınıflar tam dengeli değildir. Hep DOWN diyen bir model bile yaklaşık %57,5 accuracy alır. Precision, recall ve F1 bunu ortaya çıkarır.
29. **Macro average nedir?** Ölçüt her sınıf için ayrı hesaplanır ve eşit ağırlıkla ortalaması alınır.
30. **Hangi modeli önerirsiniz?** Başarı öncelikliyse RF, maliyet öncelikliyse LR. Bu öneri yalnızca bu veri seti ve ayarlar için geçerlidir.
31. **Bu model elektrik fiyatını tahmin etmede kullanılabilir mi?** Bu deneyle söylenemez. Bunun için geçmişle eğitip gelecekte test eden kronolojik bir bölme gerekir.
32. **Standart sapma sıfırın altına inen hata çubuğu ne demek?** KNN %50 eğitim süresinde sapma (0,113 s) ortalamadan (0,100 s) büyüktür. Süre negatif olamaz. Bu, tek bir çok yavaş tekrarın (0,301 s) etkisini gösterir.
33. **Farkların istatistiksel olarak anlamlı olduğunu gösterdiniz mi?** Test yapmadık. RF ile diğerleri arasındaki enerji farkı çok büyüktür ama "istatistiksel olarak anlamlı" ifadesini kullanmıyoruz.
34. **Projeyi tekrar yapsanız neyi değiştirirdiniz?** Güç ölçer cihaz, kronolojik bölme, rastgele deney sırası, daha çok veri boyutu ve süre için de birden çok çağrı.

## 7. Özellikle öğrenilmesi gereken konular

1. Üç algoritmanın karmaşıklığını kendi cümlelerinizle türetmek (bölüm 4)
2. `measure_time_and_ram` ve `measure_energy` fonksiyonlarını satır satır açıklamak
3. Enerjinin neden tahmin olduğu ve GPU'nun neden çıkarıldığı
4. Rastgele bölmenin zamana bağlı veride yarattığı sorun
5. "Uyumlu" ile "kanıtlandı" arasındaki fark

Herkes bir bölümü sunsa da sorular bütün gruba gelebilir. Birbirinize 6. bölümden rastgele sorular sorun.

## 8. Yapay zekâ kullanım beyanı

Düzenlenmiş makalenin Acknowledgment bölümünde, bu son düzenlemede yapay zekâ kullanıldığı yazılıdır: metin dilinin düzenlenmesi, kodun sadeleştirilmesi ve sayıların kontrolü. Dokümanların (README, bu dosya ve diğerleri) düzenlenmesinde de yapay zekâ kullanıldı. Deney verileri üretilmedi veya değiştirilmedi.

**Teslimden önce yapılması gerekenler:**

- Dersin yapay zekâ kuralını öğretim üyesine veya ders dokümanına sorun.
- Projenin önceki aşamalarında da yapay zekâ kullandıysanız beyana ekleyin. Bunu yalnızca siz bilirsiniz.
- Makaleyi ve kodu baştan sona okuyun. Açıklayamadığınız bir cümleyi veya satırı bırakmayın.

# İnme Riski Tahmini — Klinik Verilerle Sınıflandırma

> **Bu bir eğitim projesidir, tıbbi karar aracı değildir.**

Yaş, hipertansiyon, kalp hastalığı, kan şekeri gibi klinik ve demografik bilgilerden bir kişinin inme geçirip geçirmediğini tahmin eden bir makine öğrenmesi projesi.

**Canlı demo:** https://inme-tahmini-elif.streamlit.app

## Problem

Veri setinde inme geçirenler sadece **%4,9**. Bu yüzden her şeye "inme yok" diyen bir model bile **%95 doğruluk** alır, ama hiçbir hastayı yakalamaz. Bu projede amaç yüksek doğruluk değil, **inme geçirenleri olabildiğince kaçırmayan** ve kararlarının gerekçesi açıklanabilen bir tarama modeli kurmak.

## Veri ve kaynak

- **Veri seti:** [Stroke Prediction Dataset](https://www.kaggle.com/datasets/fedesoriano/stroke-prediction-dataset), Kaggle (fedesoriano). Dosya: `healthcare-dataset-stroke-data.csv`
- **Boyut:** 5110 kişi, 10 özellik, hedef sütun `stroke` (0 = hayır, 1 = evet). Tekrarlı satır yok.
- **Eksik değer:** `bmi` sütununda 201 eksik.
- Veri sözlüğü notebook'un 1. bölümünde.

Veri dosyası depoya eklenmedi. Çalıştırmadan önce Kaggle'dan indirip `data/` klasörüne koyun (bkz. *Nasıl çalıştırılır*).

## Yöntem

1. **Keşifçi veri analizi:** 7 grafik ve yorumları. Yaşın en güçlü belirleyici olduğu, hipertansiyon ve kalp hastalığında inme oranının 3–4 kat arttığı görüldü.
2. **Stratified %80 / %20 eğitim–test ayrımı:** İnme oranı iki parçada da %4,9.
3. **Sızıntıyı önleyen `Pipeline`:** Eksik doldurma (ortanca), standartlaştırma ve one-hot kodlama sadece eğitim verisinden öğreniliyor.
4. **Deneyler:** 5 model türüyle 7 deney, tekrarlı 5 katlı çapraz doğrulama (5 kat × 3 tekrar), sadece eğitim verisinde. Bütün deneyler [`reports/deney_takip.csv`](reports/deney_takip.csv) dosyasında.
5. **Eşik ayarı:** Eşik test verisine bakılmadan, eğitim verisinin out-of-fold tahminleriyle seçildi. Hedef: duyarlılık ≥ %85.
6. **Test:** Final model test verisinde yalnızca bir kez değerlendirildi. Güven aralıkları bootstrap ile hesaplandı.
7. **Risk seviyeleri, özellik önemi ve hata analizi.**

## Özgün katkılar

- **"BMI eksik" kısayolu:** BMI'ı eksik olan kişilerde inme oranı %19,9, ölçülmüş olanlarda %4,3. Bu bilgi modele verildiğinde PR-AUC 0,19'dan 0,23'e çıktı (Deney 4). Ama bu artış biyolojik değil, büyük ihtimalle veri toplama sürecinden kaynaklanan bir iz. Gerçek hayatta güvenilmez olacağı için **final modelde kullanılmadı.**
- **Klinik gerekçeli eşik:** Taramada bir inme hastasını kaçırmak, yanlış alarmdan çok daha pahalı. Bu yüzden eşik 0,50 yerine 0,43 seçildi. Bu değişiklik kaçırılan inme sayısını testte 10'dan 8'e indirdi.
- **Risk seviyeleri:** "Var / yok" yerine düşük / orta / yüksek risk grupları. Her grup için gerçekte gözlenen inme oranı raporlanıyor, çünkü dengeli ağırlıklı modelin skoru bir olasılık değil.
- **Hata analizi:** Kaçırılan 8 inme hastasının hepsi 47 yaş veya altında ve hiçbirinde hipertansiyon ya da kalp hastalığı yok. Ayrıntılar [`reports/hata_analizi.csv`](reports/hata_analizi.csv) dosyasında; tıp öğrencisinin klinik yorumu için hazırlandı.

## Sonuçlar

### Deneyler (eğitim verisi, 5 kat × 3 tekrar çapraz doğrulama, eşik 0,50)

| No | Model | Sınıf ağırlığı | Duyarlılık | Özgüllük | ROC-AUC | PR-AUC | Doğruluk |
|---|---|---|---|---|---|---|---|
| 1 | Tembel model (hep 0) | – | 0,000 | 1,000 | 0,500 | 0,049 | **0,951** |
| 2 | Lojistik Regresyon | Yok | 0,000 | 1,000 | 0,838 | 0,183 | 0,951 |
| **3** | **Lojistik Regresyon** | **Dengeli** | **0,799** | **0,737** | **0,837** | **0,188** | 0,740 |
| 4 | Lojistik Regresyon + BMI eksik göstergesi | Dengeli | 0,794 | 0,750 | 0,851 | 0,227 | 0,752 |
| 5 | Karar Ağacı (derinlik 4) | Dengeli | 0,799 | 0,668 | 0,787 | 0,131 | 0,674 |
| 6 | Random Forest (300 ağaç) | Dengeli | 0,707 | 0,799 | 0,838 | 0,183 | 0,795 |
| 7 | Gradient Boosting (200 ağaç) | Dengeli | 0,717 | 0,768 | 0,830 | 0,193 | 0,766 |

Rastgele bir modelin PR-AUC değeri inme oranına (0,049) eşittir. Standart sapmalar deney takip dosyasında.

**Seçilen model: Deney 3.** Random Forest ve Gradient Boosting daha iyi sonuç vermedi; farklar standart sapmanın içinde. Lojistik regresyon daha basit ve açıklanabilir. Deney 4 kısayol riski nedeniyle seçilmedi.

### Final model, test verisi (1022 kişi, 50 inme)

| Metrik | Değer | %95 güven aralığı |
|---|---|---|
| Duyarlılık | **0,840** (50 inmenin 42'si yakalandı) | 0,735 – 0,936 |
| Özgüllük | 0,683 | 0,657 – 0,712 |
| Kesinlik | 0,120 | – |
| ROC-AUC | 0,839 | 0,783 – 0,893 |
| PR-AUC | 0,259 | 0,173 – 0,370 |

### Karışıklık matrisi (test)

![Karışıklık matrisi](figures/09_karisiklik_matrisi.png)

|  | Tahmin: inme yok | Tahmin: inme var |
|---|---|---|
| **Gerçek: inme yok** | 664 | 308 (yanlış alarm) |
| **Gerçek: inme var** | 8 (kaçırılan) | 42 |

**Yorum:** Model inme vakalarının %84'ünü yakalıyor. Bunun bedeli, inme geçirmeyenlerin yaklaşık üçte birine yanlış alarm verilmesi. Bu yüzden model tanı koymak için değil, **ek kontrol önerilecek kişileri seçmek için** bir tarama aracı olarak düşünülmeli. "Risk var" denen kişilerde inme oranı %12. Bu, genel oranın (%4,9) yaklaşık 2,5 katı.

### Risk seviyeleri

| Seviye | Model skoru | Eğitimde gerçek inme oranı | Testte gerçek inme oranı |
|---|---|---|---|
| Düşük | < 0,43 | %1,1 | %1,2 |
| Orta | 0,43 – 0,75 | %8,7 | %4,9 |
| Yüksek | ≥ 0,75 | %17,8 | %21,9 |

Testteki orta grupta sadece 10 inme vakası olduğu için bu grubun oranı belirsiz.

### Model ne öğrendi?

Yaş açık ara en önemli özellik. Odds oranlarına göre yaştaki her 10 yıllık artış inme odds'unu yaklaşık **2,3 kat**, hipertansiyon **1,9 kat**, kan şekerindeki 50 mg/dL'lik artış **1,3 kat** artırıyor. Bu, bilinen klinik risk faktörleriyle uyumlu.

## Sınırlılıklar

- **Küçük pozitif sınıf:** Testte sadece 50 inme vakası var, güven aralıkları geniş.
- **Kesitsel veri:** İnmenin ne zaman olduğu bilinmiyor. Model "inme geçirecek mi?" değil, "inme geçirmiş mi?" sorusunu cevaplıyor. Bazı ölçümler inmeden sonra yapılmış olabilir.
- **Eksik risk faktörleri:** Atriyal fibrilasyon, kolesterol ve aile öyküsü gibi önemli bilgiler veride yok. Bu yüzden bilinen risk faktörü olmayan genç hastalar kaçırılıyor.
- **Veri kaynağı belirsiz:** Verinin nereden geldiği bilinmiyor, model başka bir topluluğa doğrudan genellenemez.
- **Veri toplama izleri:** BMI eksikliğinin inmeyle güçlü ilişkisi, başka izler de olabileceğini gösteriyor.
- **Skor bir olasılık değil:** Dengeli sınıf ağırlığı nedeniyle model skoru risk yüzdesi olarak okunmamalı.



## Nasıl çalıştırılır

1. Depoyu klonlayın ve klasöre girin:
   ```bash
   git clone <depo-adresi>
   cd inme-tahmini
   ```
2. Sanal ortam kurup kütüphaneleri yükleyin:
   ```bash
   python -m venv .venv
   # Windows: .venv\Scripts\activate
   # macOS / Linux: source .venv/bin/activate
   pip install -r requirements.txt
   ```
3. [Kaggle sayfasından](https://www.kaggle.com/datasets/fedesoriano/stroke-prediction-dataset) veriyi indirin ve `healthcare-dataset-stroke-data.csv` dosyasını `data/` klasörüne koyun.
4. **Notebook:** `notebooks/inme_tahmini.ipynb` dosyasını açın ve **Run All** ile çalıştırın. Grafikler `figures/`, deney kayıtları ve hata analizi `reports/`, model `models/` klasörüne kaydedilir.
5. **Arayüz:**
   ```bash
   streamlit run app.py
   ```
   Model dosyası scikit-learn 1.9.1 ile kaydedildi. Sizdeki sürüm farklıysa ve yükleme hatası alırsanız notebook'u bir kez çalıştırın; dosya yeniden oluşur.

## Proje yapısı

```
inme-tahmini/
├── README.md
├── requirements.txt
├── .gitignore
├── app.py                      # Streamlit arayüzü
├── data/                       # veri dosyası buraya (depoda yok)
├── notebooks/
│   └── inme_tahmini.ipynb      # EDA, deneyler, eşik, test, hata analizi
├── figures/                    # notebook'un ürettiği grafikler
├── reports/
│   ├── deney_takip.csv         # 7 deney + final test kaydı
│   └── hata_analizi.csv        # yanlış tahmin edilen hastalar
└── models/
    └── inme_modeli.joblib      # final model + eşikler
```

## Kaynaklar

- fedesoriano, *Stroke Prediction Dataset*, Kaggle: https://www.kaggle.com/datasets/fedesoriano/stroke-prediction-dataset
- Takım tarafından referans olarak verilen notebook'lar:
  - EDA örneği: https://www.kaggle.com/code/abdullahkse/stroke-data-eda
  - Lojistik regresyon ve SHAP: https://www.kaggle.com/code/jacopoferretti/causes-of-stroke-log-regr-partial-dependence-shap
- scikit-learn dokümantasyonu: https://scikit-learn.org


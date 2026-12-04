# Hibrit Zeki Sistemler — FNN-RSA ve FNN-GWO Entegrasyonu

Bu proje, bulanık-sinir ağı (TSK-1 / ANFIS) mimarisinin öncül parametrelerini **Reptile Search Algorithm (RSA)** ve ek karşılaştırma algoritması olarak **Grey Wolf Optimizer (GWO)** ile optimize etmek, elde edilen hibrit modelleri depodaki ve sonradan eklenen temel makine öğrenmesi/sinir ağı modelleriyle adil bir protokol altında karşılaştırmak amacıyla geliştirilmiştir.

## Atıf
Bu çalışma, **[uguryuzgec/Neuro-Fuzzy-Learning-Lab](https://github.com/uguryuzgec/Neuro-Fuzzy-Learning-Lab)** atıftaki temel alınarak oluşturulmuştur. atıftaki veri setleri, sabit veri bölünmeleri (`*_split42.csv`), temel modeller ve çekirdek eğitim/değerlendirme altyapısı aynen korunmuştur.

---

## Tarafımdan Eklenen ve Değiştirilen Bölümler

Orijinal ders dosyalarında (`course_core.py`, `optimizers.py`, `run_course.py`, `plots.py`, `run_interactive.py`) **hiçbir değişiklik yapılmamıştır**. Okunabilirlik amacıyla tüm yeni bileşenler ayrı Python dosyaları olarak eklenmiş ve gerekli çekirdek fonksiyonlar atıftan `import` edilerek kullanılmıştır:

* **`python/custom_optimizers.py`** *(Yeni)*
  * `optimizers.py` içerisindeki `_initialize` ve `_result` yardımcı fonksiyonlarını kullanarak atıfın değerlendirme bütçesi (`max_evals`) ve sınır kontrolü sözleşmesine tam uyumlu iki metasezgisel algoritma ekler.
    * `optimizer_rsa`: **Reptile Search Algorithm (RSA)** — 4 fazlı keşif/sömürü; yüksek yürüyüş, göbek yürüyüşü, av koordinasyonu, av işbirliği güncelleme mekanizması.
    * `optimizer_gwo`: **Grey Wolf Optimizer (GWO)** — Alfa, beta ve delta lider kurt hiyerarşisine dayalı konum güncelleme mekanizması.
* **`python/custom_models.py`** *(Yeni)*
  * Depoda hazır bulunmayan iki temel karşılaştırma modelini (`scikit-learn` tabanlı **SVM** ve **Random Forest**) hem regresyon (`SVR`, `RandomForestRegressor`) hem de sınıflandırma (`SVC`, `RandomForestClassifier`) görevleri için mevcut veri protokolüne uyumlu şekilde ekler.
* **`python/run_experiments.py`** *(Yeni)*
  * `course_core.py`, `optimizers.py`, `custom_optimizers.py` ve `custom_models.py` modüllerini birleştirerek sabit bölünmeler (`split42`) üzerinde toplam **12 modeli** (`Ridge`, `kNN`, `SVM`, `RF`, `MLP`, `ELM`, `RVFL`, `ANFIS`, `FNN-GA`, `FNN-PSO`, `FNN-RSA`, `FNN-GWO`) tek bir akışta çalıştırır.
  * Atıftaki sınıflandırma çıktısına eksik olan **`macro_precision`** ve **`macro_recall`** metriklerini ekler (`extended_classification_metrics`).
  * Tüm metrikleri (`metrics.csv`, `summary.json`) ve model tahmin/yakınsama/karışıklık matrisi verilerini (`.npz`) `results_custom/` klasörüne kaydeder.
* **`python/generate_report_pdf.py`** *(Yeni)*
  * `run_experiments.py` çıktılarını okuyarak deney protokolü kapağını, test sonuç tablolarını, amaç fonksiyonu değerlendirme sayısı (FE) tabanlı ortak yakınsama grafiklerini, model karşılaştırma grafiklerini ve vektörel karışıklık matrislerini içeren çok sayfalı PDF raporu (`deney_raporu.pdf`) üretir.
* **`README.md`** *(Güncellendi)*
  * Atıf, eklenen modüller, proje yapısı, kurulum/çalıştırma adımları ve 12 modelli ilk aşama sonuçları eklendi.

### Proje Yapısı
```text
Neuro-Fuzzy-Learning-Lab/
├── data/                         # Orijinal veri setleri ve sabit *_split42.csv bölünmeleri
├── python/
│   ├── course_core.py            # (Orijinal - değiştirilmedi)
│   ├── optimizers.py             # (Orijinal - değiştirilmedi)
│   ├── run_course.py             # (Orijinal - değiştirilmedi)
│   ├── plots.py                  # (Orijinal - değiştirilmedi)
│   ├── custom_optimizers.py      # [YENİ] RSA ve GWO optimizatörleri
│   ├── custom_models.py          # [YENİ] SVM ve Random Forest karşılaştırma modelleri
│   ├── run_experiments.py        # [YENİ] 12 modelli deney çalıştırıcı ve genişletilmiş metrikler
│   ├── generate_report_pdf.py    # [YENİ] Çok sayfalı PDF rapor üretici
│   └── requirements.txt
└── results_custom/               # Deney çıktıları (CSV, JSON, NPZ, PDF)
```

---

## Yöntem ve Deney Protokolü

* **Optimize Edilen Parametreler ve Çözüm Gösterimi:** TSK-1 bulanık-sinir ağı yapısındaki Gaussian üyelik fonksiyonlarının merkez ($C$) ve log-genişlik ($\log \sigma$) parametreleri $D = 2 \times R \times d$ boyutlu sürekli bir vektör ($\theta = [C, \log \sigma]$) olarak temsil edilerek metasezgisel algoritmalarla optimize edilir. Kural sonuç katsayıları ($\beta$) her aday çözüm için eğitim verisi üzerinden Ridge düzenlileştirmeli en küçük kareler yöntemiyle analitik olarak çözülür.
* **Parametre Sınırları:** Adil karşılaştırma için Atıftaki `course_core.bounds` sınırları aynen korunmuştur (merkezler eğitim verisinin $[\min - 0.5, \max + 0.5]$ aralığında, log-genişlikler $[\ln(0.15), \ln(3.0)]$ aralığında). Her güncelleme sonrası `np.clip` ile sınır kontrolü uygulanır.
* **Amaç Fonksiyonu ve Veri İzolasyonu:** Ön işleme (standartlaştırma/kodlama) parametreleri yalnızca eğitim verisinden öğrenilir. Aday çözümler yalnızca doğrulama (validation) seti RMSE değeriyle değerlendirilir; test verisi eğitim veya parametre seçiminde kesinlikle kullanılmaz.
* **Durdurma Koşulu ve Bütçe:** `classroom` profilinde kural sayısı `6`, Ridge cezası `1e-4`, popülasyon büyüklüğü `16`, toplam amaç fonksiyonu değerlendirme bütçesi `max_evals = 320` (başlangıç popülasyonu değerlendirmeleri dahil) ve rastgelelik tohumu `seed=11` kullanılmıştır. Optimizasyon tam `320` değerlendirmede sonlanır.

### Bilimsel Kaynaklar
* **RSA:** Abualigah, L., Abd Elaziz, M., Sumari, P., Geem, Z. W., & Gandomi, A. H. (2022). *Reptile Search Algorithm (RSA): A nature-inspired meta-heuristic optimizer*. Expert Systems with Applications, 191, 116158.
* **GWO:** Mirjalili, S., Mirjalili, S. M., & Lewis, A. (2014). *Grey Wolf Optimizer*. Advances in Engineering Software, 69, 46–61.

---

## Kurulum ve Çalıştırma

### 1. Gereksinimler
Python 3.10+ ile temel bağımlılıkları (`numpy`, `matplotlib`) ve ek karşılaştırma modelleri için `scikit-learn` paketini kurun:

```bash
cd python
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pip install scikit-learn
```

### 2. Deneyleri Çalıştırma (1 Regresyon + 1 Sınıflandırma)
`yacht` (regresyon) ve `wine` (sınıflandırma) veri setleri üzerinde 12 modelin tamamını çalıştırmak için:

```bash
python3 run_experiments.py --profile classroom --datasets yacht wine
```

### 3. PDF Raporu Oluşturma
Kaydedilen deney sonuçlarından `results_custom/classroom/deney_raporu.pdf` dosyasını üretmek için:

```bash
python3 generate_report_pdf.py
```

---

## Deney Sonuçları (`classroom`, `seed=11`, `split42`)

### Regresyon: `yacht` (Yacht Hydrodynamics)

| Model | Test RMSE | Test MAE | Test R² | Val RMSE | Süre (s) | FE |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| Ridge | 10.0754 | 8.3608 | 0.5619 | 9.8178 | 0.000 | - |
| kNN | 11.7143 | 6.4223 | 0.4078 | 12.3272 | 0.000 | - |
| SVM | 7.5621 | 4.1334 | 0.7532 | 8.5841 | 0.001 | - |
| RF | 0.9036 | 0.5101 | 0.9965 | 1.2336 | 0.070 | - |
| MLP | 4.1906 | 2.8033 | 0.9242 | 4.4686 | 0.049 | - |
| ELM | 7.2617 | 5.4987 | 0.7724 | 7.2841 | 0.000 | - |
| RVFL | 6.3974 | 4.5130 | 0.8234 | 6.3475 | 0.000 | - |
| ANFIS | 1.1176 | 0.8106 | 0.9946 | 1.6134 | 0.130 | - |
| FNN-GA | 1.8405 | 1.3433 | 0.9854 | 1.9906 | 0.185 | 320 |
| FNN-PSO | 1.7961 | 1.1906 | 0.9861 | 1.8220 | 0.176 | 320 |
| **FNN-RSA** | **1.3889** | **0.9685** | **0.9917** | **1.1521** | **0.174** | **320** |
| **FNN-GWO** | **1.7756** | **1.1993** | **0.9864** | **1.3305** | **0.177** | **320** |

### Sınıflandırma: `wine` (Wine)

| Model | Accuracy (%) | Macro-Prec | Macro-Rec | Macro-F1 | Bal. Acc (%) | Süre (s) | FE |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| Ridge | 100.00 | 1.0000 | 1.0000 | 1.0000 | 100.00 | 0.000 | - |
| kNN | 100.00 | 1.0000 | 1.0000 | 1.0000 | 100.00 | 0.000 | - |
| SVM | 97.44 | 0.9792 | 0.9697 | 0.9734 | 96.97 | 0.002 | - |
| RF | 100.00 | 1.0000 | 1.0000 | 1.0000 | 100.00 | 0.063 | - |
| MLP | 100.00 | 1.0000 | 1.0000 | 1.0000 | 100.00 | 0.047 | - |
| ELM | 97.44 | 0.9762 | 0.9778 | 0.9762 | 97.78 | 0.000 | - |
| RVFL | 94.87 | 0.9556 | 0.9556 | 0.9524 | 95.56 | 0.000 | - |
| ANFIS | 97.44 | 0.9762 | 0.9697 | 0.9718 | 96.97 | 0.129 | - |
| FNN-GA | 100.00 | 1.0000 | 1.0000 | 1.0000 | 100.00 | 0.444 | 320 |
| FNN-PSO | 100.00 | 1.0000 | 1.0000 | 1.0000 | 100.00 | 0.419 | 320 |
| **FNN-RSA** | **100.00** | **1.0000** | **1.0000** | **1.0000** | **100.00** | **0.418** | **320** |
| **FNN-GWO** | **100.00** | **1.0000** | **1.0000** | **1.0000** | **100.00** | **0.425** | **320** |

> Detaylı yakınsama eğrileri, tahmin grafikleri ve karışıklık matrisleri `results_custom/classroom/deney_raporu.pdf` dosyasında yer almaktadır.

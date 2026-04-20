# Dinamik Eşikler ve Adaptif Kampanya Stratejisi

Bu döküman, `ai_service` içerisindeki kural tabanlı kampanya karar motorunun (Rule-Based Decision Engine) geliştirilmesi ve farklı kafe tiplerine (butik vs. büyük zincirler) uyum sağlaması için izlenecek stratejiyi özetler.

## 1. Problem Tanımı: Statik Eşiklerin Riski

Mevcut sistem (`v1-rule-based-campaign-decision`), kampanya skorlarını belirlerken **mutlak ve sabit** (static) eşik değerleri kullanmaktadır. 

**Örnek Sorun:**
- **Kural:** `if visits >= 5.0: score += 15`
- **Senaryo:** Bir "Take-away" kahvecisi için ayda 5 ziyaret düşük kalabilirken, lüks bir "Butik Tatlıcı" için ayda 5 ziyaret o müşteriyi en sadık (VIP) dilimine sokabilir.
- **Sonuç:** Sabit eşikler, farklı iş modellerine sahip kafeler arasında birine "optimal" hizmet verirken diğerini yanlış analiz edebilir.

## 2. Hedef: Göreceli (Relative) Analiz ve Normalizasyon

Sistemin "her kafe için tek bir standart" yerine, **"her kafeyi kendi geçmişi ve kitlesiyle kıyaslaması"** hedeflenmektedir.

### Önerilen Metotlar

| Metot | Açıklama | Avantajı |
| :--- | :--- | :--- |
| **Normalizasyon** | Kafenin kendi tarihsel ortalamasını (Mean) baz alma. | Kafenin büyüklüğünden bağımsız başarı ölçümü sağlar. |
| **Yüzdelik Dilimler (Percentiles)** | Müşterileri "En çok gelen %10" veya "En çok harcayan %20" gibi dilimlere ayırma. | Butik kafede 3 ziyaret, büyük kafede 30 ziyaret olsa bile "Sadık Müşteri" tanımını standardize eder. |
| **Adaptif İndirimler** | İndirim oranlarını sabit (%10 gibi) değil, kafenin ortalama sepet karlılığına göre belirleme. | Kafenin zarar etmesini önler, karlılığı korur. |

---

## 3. Yapılacaklar Listesi (Roadmap)

### Faz 1: Altyapı Hazırlığı (Kısa Vade)
- [ ] `CafeMetricsService`'e kafenin genel ortalamalarını (Mean/Median) ekle.
- [ ] `scoring.py` içerisinde kullanılan sabit rakamları (örn: 220 TL, 5 ziyaret) konfigüre edilebilir bir yapıya veya dinamik parametrelere taşı.
- [ ] Kafe bazlı "Benchmark" verisi oluşturma: Kafenin "Yoğun", "Orta" veya "Düşük" frekanslı olup olmadığını tespit et.

### Faz 2: Algoritmik Dönüşüm (Orta Vade)
- [ ] **RFM Skorlama Revizyonu:** Mutlak rakamlar yerine 1-5 arası normalize edilmiş skorlar kullan.
- [ ] **Dinamik Eşik Motoru:** `parameter_generator.py` içindeki eşikleri `(cafe_avg_visits * 1.2)` gibi formüllere bağla.
- [ ] **A/B Test Altyapısı:** Önerilen kampanyanın başarı oranını izleyecek geri bildirim (Feedback Loop) mekanizmasını tasarla.

### Faz 3: Makine Öğrenimi Entegrasyonu (Uzun Vade)
- [ ] Kural tabanlı sistemden toplanan başarılı kampanya verileriyle bir "Success Predictor" modeli eğit.
- [ ] `CampaignDecisionService`'e "ML Prediction" katmanı ekle.

---

## 4. Uygulama Notları

> [!IMPORTANT]
> Sistem dinamik hale getirilirken "Soğuk Başlangıç" (Cold Start) problemi unutulmamalıdır. Yeni açılan ve geçmiş verisi olmayan bir kafe için sistem, güvenli bir "Global Standart" eşiği ile başlamalı; veri toplandıkça o kafeye özel dinamik eşiklere geçiş yapmalıdır.

> [!TIP]
> Bir kafenin butik mi yoksa büyük mü olduğunu anlamak için `active_customer_count` ve `avg_daily_transaction_volume` metrikleri arasındaki oran kullanılabilir.

# AI Campaign Service – Faz 1 Mimari Dokümanı

## 1. Amaç

Bu servis, loyalty SaaS projesi için kafe bazlı AI destekli kampanya önerileri üretir.

Faz 1 hedefleri:

- kafe bazlı müşteri segmentasyonu yapmak
- ürün birlikteliklerini (product affinity) çıkarmak
- temel kafe metriklerini hesaplamak
- bu çıktılara göre en uygun kampanya tipini seçmek

Faz 1 kampanya tipleri:

- `StampCard`
- `ComboReward`
- `PointsMultiplier`

Faz 1 segmentleri:

- `VIP`
- `Regular`
- `At Risk`
- `New`

---

## 2. Genel Mimari Yaklaşım

Servis MCP benzeri pipeline tabanlı bir yapıda tasarlanmıştır.

Akış:

`Raw Input -> Segmentation Pipeline -> Product Affinity Pipeline -> Cafe Metrics Pipeline -> Campaign Decision Pipeline -> Final Recommendation`

Bu yapı sayesinde her adım bağımsız geliştirilebilir, test edilebilir ve ileride ayrı ayrı iyileştirilebilir.

---

## 3. Temel Tasarım Prensibi

AI servis, veri kaynağından bağımsız olacak şekilde tasarlanmıştır.

Yani pipeline katmanı şunu umursamaz:

- veri CSV'den mi geldi
- veritabanından mı geldi
- backend API payload'ından mı geldi

Pipeline katmanının tek beklentisi canonical modellerdir:

- `TransactionRecord`
- `BasketRecord`

CSV loader'lar sadece geliştirme ve test amaçlı adapter katmanıdır.

Production'da bunların yerini:
- DB adapter
- backend payload mapper
- repository layer

alabilir.

---

## 4. Faz 1 Pipeline'ları

### 4.1 Segmentation Pipeline

Amaç:
- Kafe bazında müşterileri davranışlarına göre segmente etmek

Kullanılan ana feature'lar:
- `recency_days`
- `total_orders`
- `total_spent`
- `avg_order_value`
- `orders_last_30d`
- `spend_last_30d`
- `orders_last_90d`
- `spend_last_90d`
- `customer_lifetime_days`
- percentile tabanlı:
  - `frequency_percentile`
  - `monetary_percentile`
  - `recency_percentile`

Segmentler:
- `New`
- `VIP`
- `At Risk`
- `Regular`

Çıktılar:
- customer-level segment result
- cafe-level segment summary

---

### 4.2 Product Affinity Pipeline

Amaç:
- Sepet bazlı ürün birlikteliklerini çıkarmak
- `ComboReward` için aday ürün çiftlerini üretmek

Kaynak:
- `qrcodes.csv` içindeki `line_items_json`

Temel mantık:
- basket-based counting
- unique product set per basket
- product pair generation
- support / confidence / lift hesaplama

Faz 1'de uygulanan filtreler:
- beverage -> food yönü
- minimum support
- minimum confidence
- minimum lift
- minimum pair count

Çıktı:
- campaign için kullanılabilir beverage-to-food affinity rules

---

### 4.3 Cafe Metrics Pipeline

Amaç:
- Kafe düzeyinde temel davranış ve satış metriklerini üretmek

Temel metrikler:
- `total_transactions`
- `active_customer_count`
- `total_revenue`
- `avg_order_value`
- `avg_items_per_order`
- `avg_monthly_visits_per_customer`
- `repeat_purchase_rate`
- `avg_days_between_orders`
- `beverage_order_share`

Ürün bazlı metrikler:
- `top_products`
- `low_performing_products`

Bu pipeline özellikle şunlar için önemlidir:
- `StampCard` threshold belirleme
- `PointsMultiplier` uygunluk sinyali
- düşük performanslı ürün analizi

---

### 4.4 Campaign Decision Pipeline

Amaç:
- Segmentation, Product Affinity ve Cafe Metrics çıktılarından en uygun kampanya tipini seçmek

Faz 1 kampanya seçenekleri:
- `StampCard`
- `ComboReward`
- `PointsMultiplier`

Yöntem:
- rule-based weighted scoring

Alt parçalar:
- `scoring.py`
- `parameter_generator.py`
- `service.py`

Çıktı:
- selected campaign
- scoring breakdown
- reason codes

---

## 5. Campaign Type Seçim Mantığı

### 5.1 StampCard

Ne zaman öne çıkar:
- içecek ağırlıklı işletme varsa
- müşteri ziyaret sıklığı yüksekse
- repeat purchase davranışı güçlüyse
- revisit cycle kısa ise
- `Regular` segment baskınsa

Örnek parametreler:
- `target_segment = Regular`
- `stamp_threshold = 8`
- `reward_product_type = FreeDrink`

---

### 5.2 ComboReward

Ne zaman öne çıkar:
- güçlü beverage-to-food affinity rule varsa
- cross-sell potansiyeli görünüyorsa
- sepetlerde çoklu ürün davranışı varsa
- düşük performanslı ürün itilebiliyorsa

Örnek parametreler:
- `primary_product = Iced Vanilla Latte`
- `secondary_product = Blueberry Muffin`
- `discount_percentage = 10`

---

### 5.3 PointsMultiplier

Ne zaman öne çıkar:
- `VIP` segment anlamlıysa
- `At Risk` segmentte reactivation fırsatı varsa
- `New` segmentte activation ihtiyacı varsa

Örnek parametreler:
- `target_segment = At Risk`
- `multiplier_value = 2.0`

---

## 6. Orchestrator

Orchestrator, tüm pipeline'ları sırayla çalıştırır.

Akış:

1. Segmentation çalıştırılır
2. Product Affinity çalıştırılır
3. Cafe Metrics çalıştırılır
4. Campaign Decision çalıştırılır
5. Final response döndürülür

Dosya:
- `app/orchestrators/campaign_orchestrator.py`

Amaç:
- pipeline’ları tek yerden yönetmek
- API tarafında tek endpoint ile uçtan uca akış sağlamak

---

## 7. Klasör Yapısı

```text
ai-service/
│
├── app/
│   ├── main.py
│   │
│   ├── api/
│   │   └── routers/
│   │       ├── health.py
│   │       └── orchestrator.py
│   │
│   ├── orchestrators/
│   │   └── campaign_orchestrator.py
│   │
│   ├── schemas/
│   │   ├── segmentation.py
│   │   ├── product_affinity.py
│   │   ├── cafe_metrics.py
│   │   ├── campaign.py
│   │   └── orchestrator.py
│   │
│   ├── services/
│   │   ├── transaction_loader.py
│   │   └── qr_loader.py
│   │
│   └── pipelines/
│       ├── segmentation/
│       │   ├── features.py
│       │   ├── rules.py
│       │   ├── inference.py
│       │   └── service.py
│       │
│       ├── product_affinity/
│       │   ├── features.py
│       │   ├── rules.py
│       │   ├── inference.py
│       │   └── service.py
│       │
│       ├── cafe_metrics/
│       │   ├── features.py
│       │   └── service.py
│       │
│       └── campaign_decision/
│           ├── scoring.py
│           ├── parameter_generator.py
│           └── service.py
│
├── scripts/
│   ├── run_segmentation_demo.py
│   ├── run_product_affinity_demo.py
│   ├── run_cafe_metrics_demo.py
│   └── run_campaign_decision_demo.py
│
└── data/
    └── raw/
```

---

## 8. Canonical Veri Modelleri

### 8.1 TransactionRecord

AI servis içindeki temel transaction modeli:

- `transaction_id`
- `tenant_id`
- `cafe_id`
- `customer_id`
- `amount_spent`
- `points_earned`
- `completed_at`
- `items`

Bu model özellikle:
- segmentation
- cafe metrics
- campaign decision

akışlarında kullanılır.

---

### 8.2 BasketRecord

Product affinity için kullanılan basket modeli:

- `basket_id`
- `tenant_id`
- `cafe_id`
- `customer_id`
- `created_at`
- `items`

Bu model:
- sepet bazlı ürün birlikteliklerini çıkarmak için kullanılır

---

## 9. CSV Adapter Katmanı

Geliştirme aşamasında kullanılan adapter'lar:

### TransactionCsvLoader
Kaynak:
- `loyalty_transactions.csv`

Görev:
- transaction kayıtlarını canonical `TransactionRecord` modeline dönüştürmek
- gerekirse `qrcodes.csv` ile join yaparak item bilgilerini eklemek

### QrCsvLoader
Kaynak:
- `qrcodes.csv`

Görev:
- QR / basket verisini canonical `BasketRecord` modeline dönüştürmek

Not:
Bu loader'lar production bağımlılığı değildir.
Sadece test ve demo adapter'ıdır.

---

## 10. FastAPI Katmanı

### Health Endpoint

`GET /ai/health`

Döner:
- servis ayakta mı
- temel health kontrolü

### Orchestrator Endpoint

`POST /ai/orchestrator/campaign-recommendation`

Amaç:
- tek request ile uçtan uca recommendation akışını çalıştırmak

Beklenen input:
- `tenant_id`
- `cafe_id`
- `transactions`
- `baskets`

Beklenen output:
- selected campaign
- scoring breakdown
- model version

---

## 11. Uçtan Uca Faz 1 Çıktısı

Demo akışında şu yapı doğrulanmıştır:

- Segmentation başarılı
- Product Affinity başarılı
- Cafe Metrics başarılı
- Campaign Decision başarılı

Örnek başarılı recommendation:
- `campaign_type = StampCard`
- `target_segment = Regular`
- `stamp_threshold = 8`
- `reward_product_type = FreeDrink`

Bu sonuç, şu sinyallerle desteklenmiştir:
- yüksek beverage order share
- güçlü repeat purchase rate
- iyi ziyaret sıklığı
- baskın `Regular` segment

---

## 12. Production Entegrasyon Notu

Bu AI servis doğrudan CSV'ye bağlı değildir.

Production'da önerilen akış:

1. Cafe admin web uygulamasında giriş yapar
2. SaaS backend ilgili `tenant_id` ve `cafe_id`'yi bilir
3. Backend veritabanından ilgili kafe datasını çeker
4. Bu veri AI servisin canonical request formatına map edilir
5. AI service orchestrator endpoint çağrılır
6. Kampanya önerisi geri döner

Önerilen mimari:
- SaaS backend veri erişimini yönetir
- AI service sadece inference / scoring / recommendation yapar

Bu yaklaşım:
- tenant güvenliğini backend'de tutar
- AI servisi DB şemasından bağımsız kılar
- mikroservis sorumluluklarını temiz ayırır

---

## 13. Faz 1 Sonuç

Faz 1 sonunda ortaya çıkan servis:
- modüler
- pipeline tabanlı
- açıklanabilir
- test edilebilir
- production entegrasyonuna uygun

Durum:
- AI service MVP tamamlandı
- sonraki adımlar stabilizasyon ve backend entegrasyonudur

---

## 14. Sonraki Adımlar

Önerilen sonraki işler:

1. scoring calibration iyileştirmeleri
2. pipeline bazlı ayrı API endpoint’ler
3. unit + integration test kapsamını genişletme
4. orchestrator request contract’ını sabitleme
5. SaaS backend -> AI service payload mapper yazımı
6. gerçek DB / API entegrasyonu

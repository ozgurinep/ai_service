# Backend → AI Service Payload Contract (Faz 1)

## 1. Amaç

Bu doküman, SaaS backend ile AI Campaign Service arasındaki veri sözleşmesini tanımlar.

Amaç:
- backend tarafının AI servise hangi verileri göndereceğini netleştirmek
- request/response yapısını sabitlemek
- production entegrasyonunda belirsizliği azaltmak

Faz 1 scope:
- `StampCard`
- `ComboReward`
- `PointsMultiplier`

---

## 2. Entegrasyon Yaklaşımı

Önerilen akış:

1. Cafe admin backend'e giriş yapar
2. Backend giriş yapan kullanıcının `tenant_id` ve `cafe_id` bilgisini belirler
3. Backend, veritabanından sadece ilgili kafe scope'undaki verileri çeker
4. Backend bu verileri AI servisin canonical request modeline map eder
5. Backend, AI servisin orchestrator endpoint'ini çağırır
6. AI servis kampanya önerisini döner
7. Backend bu öneriyi UI'a sunar veya campaign creation akışına bağlar

Bu yaklaşımda:
- tenant güvenliği backend'de kalır
- AI servis DB şemasına bağımlı olmaz
- AI servis sadece recommendation logic ile ilgilenir

---

## 3. Faz 1 Endpoint

### Endpoint
`POST /ai/orchestrator/campaign-recommendation`

### Amaç
Tek request ile uçtan uca campaign recommendation üretmek.

---

## 4. Request Modeli

### 4.1 Üst Seviye Request

```json
{
  "tenant_id": "tenant_123",
  "cafe_id": "cafe_456",
  "transactions": [],
  "baskets": []
}
```

Alanlar:

- `tenant_id`: ilgili tenant kimliği
- `cafe_id`: ilgili kafe kimliği
- `transactions`: segmentation + cafe metrics için transaction verisi
- `baskets`: product affinity için basket verisi

---

### 4.2 TransactionRecord

Her transaction kaydı aşağıdaki formatta olmalıdır:

```json
{
  "transaction_id": "tx_1",
  "tenant_id": "tenant_123",
  "cafe_id": "cafe_456",
  "customer_id": "cust_1",
  "amount_spent": 150.0,
  "points_earned": 50,
  "completed_at": "2026-03-29T10:30:00",
  "items": [
    {
      "product_id": "prod_1",
      "category_id": "cat_1",
      "product_name": "Iced Caffè Latte",
      "quantity": 1,
      "unit_price": 150.0
    }
  ]
}
```

### Alan açıklamaları

- `transaction_id`: transaction benzersiz kimliği
- `tenant_id`: transaction'ın ait olduğu tenant
- `cafe_id`: transaction'ın ait olduğu kafe
- `customer_id`: işlemi yapan müşteri
- `amount_spent`: transaction toplam tutarı
- `points_earned`: bu transaction ile kazanılan puan
- `completed_at`: işlemin tamamlandığı zaman
- `items`: transaction içindeki ürünler

### Not
Faz 1'de `items` alanı boş bırakılmamalıdır.
Çünkü `Cafe Metrics Pipeline` ürün bazlı metrikleri bu alandan çıkarır.

---

### 4.3 Transaction Item

```json
{
  "product_id": "prod_1",
  "category_id": "cat_1",
  "product_name": "Iced Caffè Latte",
  "quantity": 1,
  "unit_price": 150.0
}
```

Alanlar:
- `product_id`: ürün kimliği
- `category_id`: kategori kimliği
- `product_name`: ürün adı
- `quantity`: transaction içindeki miktar
- `unit_price`: ürünün birim fiyatı

---

### 4.4 BasketRecord

Product affinity için basket verisi aşağıdaki formatta olmalıdır:

```json
{
  "basket_id": "qr_1",
  "tenant_id": "tenant_123",
  "cafe_id": "cafe_456",
  "customer_id": "cust_1",
  "created_at": "2026-03-29T10:29:00",
  "items": [
    {
      "product_id": "prod_1",
      "category_id": "cat_1",
      "product_name": "Iced Caffè Latte",
      "quantity": 1,
      "unit_price": 150.0
    },
    {
      "product_id": "prod_2",
      "category_id": "cat_2",
      "product_name": "Blueberry Muffin",
      "quantity": 1,
      "unit_price": 65.0
    }
  ]
}
```

Alanlar:
- `basket_id`: basket / qr / order group kimliği
- `tenant_id`: basket'ın ait olduğu tenant
- `cafe_id`: basket'ın ait olduğu kafe
- `customer_id`: ilgili müşteri
- `created_at`: basket oluşum zamanı
- `items`: sepet içindeki ürünler

### Not
`Product Affinity Pipeline` basket bazlı çalıştığı için:
- bir sepet içindeki tüm ürünler aynı kayıtta toplanmalıdır
- parçalı item listeleri gönderilmemelidir

---

## 5. Backend Tarafında Veri Nasıl Toplanmalı?

Backend, AI service çağrısından önce şu veri setlerini hazırlamalıdır:

### 5.1 Transaction Listesi
İlgili kafe için seçilen zaman aralığındaki tüm transaction'lar:
- amount
- points
- completed_at
- customer_id
- item listesi

### 5.2 Basket Listesi
İlgili transaction/basket/qr yapısından:
- basket_id
- created_at
- customer_id
- item listesi

### 5.3 Scope
Backend sadece şu scope içindeki verileri göndermelidir:
- tek `tenant_id`
- tek `cafe_id`

AI servis ekstra guard uygular, ama asıl doğru filtreleme backend tarafında yapılmalıdır.

---

## 6. Zaman Aralığı Önerisi

Faz 1 için önerilen varsayılan veri penceresi:

- son **90 gün**
- veya kampanya tipi gereksinimine göre son **30-180 gün**

Önerilen başlangıç:
- Segmentation: son 90-180 gün
- Product Affinity: son 60-90 gün
- Cafe Metrics: son 90 gün

İlk production sürümünde backend tek bir standart pencere ile başlayabilir:
- son 90 gün

---

## 7. Minimum Veri Gereksinimi

AI servis teorik olarak daha az veriyle de çalışabilir, ancak recommendation kalitesi için önerilen minimumlar:

### Segmentation için
- en az 50 müşteri
- en az 200 transaction

### Product Affinity için
- en az 300 basket
- anlamlı basket item çeşitliliği

### Cafe Metrics için
- ürün item verisi eksiksiz olmalı

### Campaign Decision için
- cafe metrics mutlaka başarılı olmalı
- segmentation summary boş olmamalı
- affinity rules boş olabilir, ama bu `ComboReward` skorunu düşürür

---

## 8. Response Modeli

AI servis orchestrator endpoint'i şu yapıda döner:

```json
{
  "tenant_id": "tenant_123",
  "cafe_id": "cafe_456",
  "status": "success",
  "campaign_decision": {
    "tenant_id": "tenant_123",
    "cafe_id": "cafe_456",
    "status": "success",
    "selected_campaign": {
      "campaign_type": "StampCard",
      "target_segment": "Regular",
      "primary_product_id": null,
      "primary_product_name": null,
      "secondary_product_id": null,
      "secondary_product_name": null,
      "stamp_threshold": 8,
      "reward_product_type": "FreeDrink",
      "multiplier_value": null,
      "discount_percentage": null,
      "score": 78.0,
      "reason_codes": [
        "beverage_led_business",
        "high_visit_frequency",
        "strong_repeat_behavior"
      ]
    },
    "scoring_breakdown": [
      {
        "campaign_type": "StampCard",
        "score": 78.0,
        "reason_codes": [
          "beverage_led_business",
          "high_visit_frequency"
        ]
      },
      {
        "campaign_type": "ComboReward",
        "score": 61.0,
        "reason_codes": [
          "affinity_rules_available"
        ]
      },
      {
        "campaign_type": "PointsMultiplier",
        "score": 57.0,
        "reason_codes": [
          "meaningful_vip_segment"
        ]
      }
    ],
    "model_version": "v1-rule-based-campaign-decision"
  },
  "model_version": "v1-orchestrated-campaign-flow"
}
```

---

## 9. Backend'in Response'u Nasıl Kullanması Gerekir?

Backend response'u aldıktan sonra aşağıdaki alanları UI veya business flow'a taşımalıdır:

### Ana gösterilecek alanlar
- `selected_campaign.campaign_type`
- `selected_campaign.target_segment`
- `selected_campaign.score`
- `selected_campaign.reason_codes`

### Kampanya tipine göre gösterilecek alanlar

#### StampCard
- `stamp_threshold`
- `reward_product_type`

#### ComboReward
- `primary_product_name`
- `secondary_product_name`
- `discount_percentage`

#### PointsMultiplier
- `target_segment`
- `multiplier_value`

### Opsiyonel gelişmiş görünüm
- `scoring_breakdown`
  - admin isterse ikinci ve üçüncü en uygun kampanya tipini de görebilir

---

## 10. Backend Mapping Notları

Backend tarafında mevcut entity modellerinden AI request'e map yapılırken şu mantık izlenmelidir:

### Transaction → TransactionRecord
Alan eşlemesi örneği:
- `Transaction.Id` → `transaction_id`
- `Transaction.TenantId` → `tenant_id`
- `Transaction.CafeId` → `cafe_id`
- `Transaction.EndUserId` → `customer_id`
- `Transaction.AmountSpent` → `amount_spent`
- `Transaction.Points` → `points_earned`
- `Transaction.CompletedAt` → `completed_at`

### Basket/QR → BasketRecord
Alan eşlemesi örneği:
- `QRCode.Id` → `basket_id`
- `QRCode.TenantId` → `tenant_id`
- `QRCode.CafeId` → `cafe_id`
- `QRCode.CustomerId` → `customer_id`
- `QRCode.CreatedAt` → `created_at`

### Basket item / Order item → Item
- `ProductId` → `product_id`
- `CategoryId` → `category_id`
- `ProductName` → `product_name`
- `Quantity` → `quantity`
- `UnitPrice` → `unit_price`

---

## 11. Hata Senaryoları

### `status = success`
AI servis recommendation üretmiştir.

### `status = failed`
Orchestrator akışının kritik bir adımı tamamlanamamıştır.

### `campaign_decision.status = no_decision`
Pipeline çalışmıştır ama final recommendation üretilememiştir.

### `campaign_decision.status = invalid_input`
Gönderilen payload scope veya içerik olarak tutarsızdır.

---

## 12. Backend İçin En İyi Pratikler

- AI servise sadece ilgili cafe scope'undaki veri gönderilmeli
- request öncesi tenant/cafe authorization backend'de çözülmeli
- item verileri eksiksiz gönderilmeli
- büyük payload'larda gereksiz alanlar temizlenmeli
- orchestrator request contract sabit tutulmalı

---

## 13. Faz 1 İçin Önerilen Entegrasyon Stratejisi

### Adım 1
Backend içinde bir mapper/service yaz:
- `BuildAiCampaignRequest(tenantId, cafeId, dateRange)`

### Adım 2
Bu servis veritabanından:
- transactions
- basket/qr
- item details

çekip canonical payload üretir.

### Adım 3
Bu payload AI servisin orchestrator endpoint'ine gönderilir.

### Adım 4
Gelen response UI tarafında recommendation card olarak gösterilir.

---

## 14. Sonuç

AI servis ile backend arasındaki entegrasyon için en doğru yaklaşım:

- veri erişimi backend'de
- AI recommendation logic AI serviste
- iletişim canonical JSON contract üzerinden

Bu sayede:
- AI servis daha temiz kalır
- backend yetki ve veri kontrolünü korur
- gelecekte DB yapısı değişse bile AI pipeline'lar minimum etkilenir

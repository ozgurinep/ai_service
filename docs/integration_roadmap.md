# AI Servisi Entegrasyon Yol Haritası (Roadmap)

Bu döküman, `ai_service` (Python/FastAPI) ile ana projenin (.NET/Clean Architecture) birbirine nasıl bağlanacağını ve uçtan uca kampanya oluşturma akışının nasıl kurulacağını tanımlar.

## 1. Mimari Genel Bakış

Ana backend (LoyaltySaaS) ile AI Servisi arasındaki iletişim **Senkron REST API** üzerinden gerçekleşecektir. 

**Akış Şeması:**
`Admin UI` -> `LoyaltySaaS.Api` -> `AI Servisi` -> `Öneri` -> `Admin Onayı` -> `Kampanya Oluşturma`

---

## 2. Entegrasyon Fazları

### Faz 1: Altyapı ve İletişim Hattı (Infrastructure)
*   **API Client Tanımlama:** `.NET` tarafındaki `LoyaltySaaS.Infrastructure` katmanında `IAiServiceClient` arayüzü ve `HttpClient` implementasyonu oluşturulmalı.
*   **Docker Orkestrasyonu:** `docker-compose.yml` dosyasına `ai_service` eklenerek her iki servisin aynı ağ (network) üzerinden haberleşmesi sağlanmalı.
*   **Security (API Key):** AI servisine sadece ana backend'den gelen istekleri kabul etmesi için `X-API-KEY` doğrulaması eklenmeli.

### Faz 2: Veri Köprüsü (Data Bridge)
*   **İşlem Transferi:** `.NET` tarafındaki `LoyaltySaaS.Application` katmanında, belirli bir kafenin son X aylık işlemlerini (transactions) toplayıp AI servisine uygun formata (`TransactionRecord`) dönüştürecek bir servis yazılmalı.
*   **Büyük Veri Yönetimi:** İlk aşamada veriler JSON olarak gönderilebilir. Ancak veri büyüdükçe AI servisinin ana veritabanına (salt okunur / readonly replica) doğrudan erişimi yetkilendirilmeli.

### Faz 3: Backend Business Logic (Application Layer)
*   **Yeni Command/Query:** `.NET` tarafında `GetAiCampaignRecommendationQuery` gibi bir handler yazılmalı.
    *   Bu handler: Gerekli filtreleri (kafe id, tarih vb.) alır.
    *   İşlemleri toplar ve AI servisine gönderir.
    *   Gelen `CampaignRecommendation` cevabını ana sistemdeki `Campaign` modeline map eder.

### Faz 4: Frontend Entegrasyonu (Admin UI)
*   **AI Öneri Butonu:** Kafe Admin panelinde "AI ile Kampanya Oluştur" butonu eklenmeli.
*   **Kampanya Önizleme:** AI'dan gelen önerinin (Puan çarpanı, Combo indirimi vb.) grafiksel veya okunabilir bir formatta admin'e sunulması.
*   **Düzenle ve Onayla:** Admin'in AI tarafından önerilen değerleri (örn: %10 indirim yerine %15 yapma) değiştirebilmesi ve onaylayarak yayına alması.

### Faz 5: Feedback Loop (Geri Bildirim Döngüsü)
*   **Başarı Takibi:** Yayına alınan her AI kampanyasının "AI_GENERATED" olarak işaretlenmesi.
*   **Loglama:** Kampanya bittiğinde elde edilen ciro ve katılım verilerinin AI servisine (veya bir log sistemine) iletilerek algoritmanın iyileştirilmesi için veri toplanması.

---

## 3. Kritik Başarı Faktörleri

> [!IMPORTANT]
> **Hata Yönetimi (Error Handling):** AI servisi o an ulaşılamaz durumdaysa veya bir hata dönerse, ana sistemde (Main Portal) bir çökme yaşanmamalı; kullanıcıya "AI servisi şu an meşgul" uyarısı verilerek manuel kampanya ekranına yönlendirilmeli.

> [!WARNING]
> **Performans:** 100.000+ işlem (transaction) olan kafelerde veri transferi paket boyutunu aşabilir. Bu durumda "Aggregated Metrics" (önceden özetlenmiş metrikler) gönderilmeli.

---

## 4. Uygulama Adımları (Next Steps)

1. [ ] `.NET` Backend'de `LoyaltySaaS.Infrastructure` projesine AI Servis istemcisini ekle.
2. [ ] Gerekli `request/response` modellerini .NET tarafında DTO olarak tanımla.
3. [ ] `docker-compose.yml` dosyasını `ai_service` portlarını internal/external olarak ayırarak güncelle.

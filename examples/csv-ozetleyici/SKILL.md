---
name: csv-ozetleyici
description: CSV dosyalarındaki sütunları özetler; satır sayısı, boş hücreler ve sayısal sütunların toplam, ortalama, en küçük ve en büyük değerlerini çıkarır. Kullanıcı bir CSV ya da tablo dosyasının özetini, istatistiğini veya hızlı bir kontrolünü istediğinde kullan.
license: MIT
---

# CSV Özetleyici

## Ne zaman kullanılır

- Kullanıcı bir CSV dosyası paylaşıp "bu veride ne var", "özetle" ya da "kontrol et" dediğinde
- Bir tablonun boş hücre, hatalı sayı ya da aykırı değer içerip içermediği sorulduğunda

## Talimatlar

1. Dosyayı kendin satır satır okumak yerine özet betiğini çalıştır:

   ```bash
   python scripts/ozet.py veri.csv
   ```

   Ayraç virgül değilse `--ayrac ";"` ekle. Türkçe ondalık virgülü (`1.234,56`) betik kendisi tanır.
2. Betiğin JSON çıktısını oku. Her sütun için tür, boş hücre sayısı ve sayısal özet bulunur.
3. Kullanıcıya önce en önemli bulguyu söyle (ör. "320 satırın 14'ünde tutar boş"), sonra kısa bir tablo ver.
4. Sütun anlamları ya da rapor biçimi konusunda emin değilsen [references/rapor-bicimi.md](references/rapor-bicimi.md) dosyasına bak.

## Örnek

Kullanıcı: "satislar.csv dosyasını özetler misin?"

Yapılacak: `python scripts/ozet.py satislar.csv` çalıştır, ardından satır sayısını, boş hücreleri ve tutar sütununun toplamını ve ortalamasını birkaç satırda anlat.

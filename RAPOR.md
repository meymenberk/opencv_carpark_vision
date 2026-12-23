# Hafta 1 Raporu: Nesne Takibi ve Giriş-Çıkış Sayımı

Muhammed Eymen Berk

## Ne yaptım

Üstten çekilmiş bir otopark videosunda arabaları takip edip park alanına giren ve çıkanları sayan bir program. YOLO ya da hazır model kullanmadım, sadece OpenCV var.

## Nasıl çalışıyor

Her karede sırayla şunlar oluyor:

1. **Hizalama:** Video drone ile çekildiği için kamera biraz kayıyor. Her kareyi ilk kareye hizalıyorum (ORB + RANSAC).
2. **Hareketi bulma:** MOG2 arka planı öğreniyor, arka plana uymayan pikselleri işaretliyor. Gölgeleri atıyorum.
3. **Maskeyi temizleme:** Opening küçük noktaları siliyor, closing delikleri kapatıyor. Sonra konturlardan kutu çıkarıyorum, çok küçükleri atıyorum.
4. **Takip:** Her arabanın bir sonraki yerini hızına göre tahmin ediyorum. Yeni kutuyu en yakın tahminle eşleştiriyorum, böylece ID aynı kalıyor.
5. **Sayım:** Arabanın merkezi çizginin hangi tarafında diye bakıyorum. Taraf değişirse geçmiş demektir, yönüne göre giriş ya da çıkış oluyor.

Doluluk = başlangıç + giriş - çıkış

![İşlem adımları](rapor_gorselleri/adimlar.jpg)

## Test

Yolun iki tarafında park yeri olduğu için iki çizgi koydum. Yoldan park yerine geçiş giriş sayılıyor.

| | Giriş | Çıkış | Doluluk |
|---|---|---|---|
| Videoda olan | 1 | 0 | 1 |
| Programın saydığı | 1 | 0 | 1 |

Videoda bir araba park ediyor, program onu saydı. Yoldan düz geçen üç arabayı saymadı. Doluluk video başladıktan sonraki değişimi gösteriyor, baştan park halinde olanlar dahil değil.

![Park eden araba](rapor_gorselleri/park.jpg)

## Karşılaştığım sorunlar

**Duran araba kayboluyordu.** İlk başta iki kareyi birbirinden çıkarıyordum, duran şey hemen kayboluyordu. MOG2'ye geçtim.

**Kamera kayması.** Kamera kayınca park halindeki arabaların kenarları da hareket gibi görünüyordu. Hizalama ekleyince maske temizlendi. Sayım hizalama kapalıyken de 1 çıkıyor, yani bu videoda faydası daha çok sahte kutuları azaltmak oldu.

![Hizalama kapalı ve açık](rapor_gorselleri/hizalama.jpg)

**Palmiyeler.** Rüzgarda sallanan ağaçlar da kutulanıyordu. MOG2 eşiğini 25'ten 80'e çıkardım. Bir de başladığı yerden 60 piksel uzaklaşmayan şeyleri saymıyorum. Bundan sonra bu videoda ağaç kutusu kalmadı.

**Aynı arabanın iki kere sayılması.** Merkez çizginin üstünde titrerse birkaç kere sayılabilir. Çizginin iki yanında 8 piksellik boşluk bıraktım, araba karşı tarafta 3 kare kalmadan da saymıyorum.

## Eksikler

- Tek videoyla test ettim. Videoda çıkan araba yok, alt sıraya giren de yok. Araba dışında bir nesne de denemedim.
- Yan yana giden iki şey tek kutu olabilir, o zaman ID karışabilir.
- Çizginin tam üstünde çok sallanan bir ağaç olursa yanlış sayabilir.
- Çizgi ve eşik değerleri her video için elle ayarlanıyor.

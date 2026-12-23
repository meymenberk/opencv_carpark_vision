# Giriş-Çıkış Sayacı

Videodaki hareketli nesneleri takip edip çizgiden geçenleri sayar. Rapor: `RAPOR.md`

## Kurulum

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Çalıştırma

```bash
python calistir.py
```

Bu, otopark videosunu hazır ayarlarla açar. Çıkmak için `q`.

Başka video için:

```bash
python main.py --video videos/video.mp4 --line 0,295,1280,295,up
```

Çizgi formatı `x1,y1,x2,y2,yön`. Yön, girişin hangi tarafa olduğu (`up`, `down`, `left`, `right`). Birden fazla `--line` yazılabilir.

Çizgiyi fareyle seçmek için `--line` yerine `--select-line`: iki tık çizginin uçları, üçüncü tık sayılacak alanın içi, sonra Enter.

## Ayarlar

| Ayar | Varsayılan | |
|---|---|---|
| `--min-area` | 400 | bundan küçük lekeleri at |
| `--var-threshold` | 50 | büyüdükçe hassasiyet azalır |
| `--min-move` | 60 | bu kadar piksel yol almayanı sayma |
| `--stabilize` | kapalı | kamera kayıyorsa aç |
| `--initial` | 0 | başlangıç doluluğu |
| `--output` | yok | sonucu mp4 olarak kaydet |
| `--show-mask` | kapalı | maskeyi de göster |

Diğerleri için `python main.py --help`

## Dosyalar

- `detector.py`: hareketi bulup kutu çıkarır
- `tracker.py`: kutulara ID verir
- `counter.py`: çizgiden geçenleri sayar
- `main.py`: hepsini birleştirir, ekrana çizer
- `videos/`: test videosu
- `ciktilar/`: sonuç videosu ve ekran görüntüleri

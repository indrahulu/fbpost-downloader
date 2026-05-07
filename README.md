# Facebook Page Post Downloader

Download teks dan gambar dari postingan terakhir di suatu Facebook Page menggunakan **Apify Facebook Posts Scraper**.

## Setup

```powershell
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

## Mendapatkan Apify API Token

1. Buat akun gratis di [apify.com](https://apify.com) (tersedia free tier)
2. Buka [console.apify.com/settings/integrations](https://console.apify.com/settings/integrations)
3. Salin **Personal API token** Anda

> Free tier Apify mencakup $5 kredit/bulan, cukup untuk ~500-1000 postingan.

## Menjalankan

```powershell
venv\Scripts\activate
python main.py
```

Aplikasi akan menanyakan:
- **URL Facebook Page** — contoh: `https://www.facebook.com/namahalaman`
- **Jumlah postingan** yang akan didownload
- **Jumlah postingan yang di-skip** (dihitung dari postingan terbaru)

API token dibaca otomatis dari file `.env`.

## Menjalankan Test

```powershell
python -m pytest test_main.py -v
```

## Struktur Output

```
downloads/
  122107068680776041/
    data.txt
    images/
      image_01.jpg
      image_02.jpg
```

File `data.txt` berisi tanggal postingan dan teks.

## Catatan

- Nama folder menggunakan **post ID** dari Facebook. Jika folder sudah ada, datanya akan ditimpa dengan data terbaru.
- Proses scraping bisa memakan waktu 1-3 menit per run karena dijalankan di cloud Apify.
- Bisa mengakses halaman publik maupun halaman yang diikuti akun Anda.

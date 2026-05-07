import os
import sys
import re
import requests
from datetime import datetime
from apify_client import ApifyClient
from dotenv import load_dotenv

load_dotenv()

ACTOR_ID = "apify/facebook-posts-scraper"


def extract_page_identifier(url: str) -> str:
    """Ekstrak nama/ID halaman dari URL Facebook."""
    url = url.strip().rstrip('/')
    match = re.search(r'(?:facebook\.com/)([^/?#:]+)', url)
    if match:
        identifier = match.group(1)
        if identifier not in ('home', 'pages', 'groups', 'events', 'watch', 'profile.php'):
            return identifier
    return url


def fetch_posts(page_url: str, api_token: str, total_needed: int) -> list:
    """Ambil postingan dari halaman via Apify Facebook Posts Scraper."""
    client = ApifyClient(api_token)
    run_input = {
        "startUrls": [{"url": page_url}],
        "resultsLimit": total_needed,
    }
    run = client.actor(ACTOR_ID).call(run_input=run_input)
    items = list(client.dataset(run["defaultDatasetId"]).iterate_items())
    return items


def extract_images(post: dict) -> list:
    """Ekstrak semua URL gambar dari postingan Apify."""
    images = []
    for media in post.get('media') or []:
        # Gunakan resolusi tinggi jika tersedia, fallback ke thumbnail
        photo_image = media.get('photo_image') or {}
        url = photo_image.get('uri') or media.get('thumbnail')
        if url:
            images.append(url)
    return images


def download_image(url: str, filepath: str) -> bool:
    """Download gambar dari URL ke filepath."""
    try:
        headers = {
            'User-Agent': (
                'Mozilla/5.0 (Windows NT 10.0; Win64; x64) '
                'AppleWebKit/537.36 (KHTML, like Gecko) '
                'Chrome/120.0.0.0 Safari/537.36'
            )
        }
        response = requests.get(url, headers=headers, stream=True, timeout=30)
        response.raise_for_status()
        with open(filepath, 'wb') as f:
            for chunk in response.iter_content(chunk_size=8192):
                f.write(chunk)
        return True
    except Exception as e:
        print(f"    [!] Gagal mendownload gambar: {e}")
        return False


def get_image_extension(url: str) -> str:
    """Tentukan ekstensi gambar dari URL."""
    clean_url = url.split('?')[0]
    ext = os.path.splitext(clean_url)[1].lower()
    if ext in ('.jpg', '.jpeg', '.png', '.gif', '.webp'):
        return ext
    return '.jpg'


def prompt_int(message: str, minimum: int = 0) -> int:
    """Minta input integer dari user dengan validasi."""
    while True:
        try:
            value = int(input(message).strip())
            if value < minimum:
                print(f"  Nilai harus >= {minimum}. Coba lagi.")
                continue
            return value
        except ValueError:
            print("  Input tidak valid, masukkan angka bulat.")


def main():
    print("=" * 45)
    print("   Facebook Page Post Downloader")
    print("=" * 45)
    print()

    page_url = input("URL Facebook Page  : ").strip()
    if not page_url:
        print("[ERROR] URL tidak boleh kosong.")
        sys.exit(1)

    count = prompt_int("Jumlah postingan yang didownload : ", minimum=1)
    skip  = prompt_int("Jumlah postingan yang di-skip    : ", minimum=0)

    api_token = os.getenv("APIFY_API_TOKEN", "").strip()
    if not api_token:
        print("[ERROR] APIFY_API_TOKEN tidak ditemukan di file .env")
        print("Tambahkan baris berikut ke file .env:")
        print("  APIFY_API_TOKEN=token_anda_di_sini")
        print("Buat token di: https://console.apify.com/settings/integrations")
        sys.exit(1)

    total_needed = skip + count

    print(f"\nMengambil {total_needed} postingan dari: {page_url}")
    print("Mohon tunggu, proses ini bisa memakan waktu beberapa menit...\n")

    try:
        all_posts = fetch_posts(page_url, api_token, total_needed)
    except Exception as e:
        print(f"[ERROR] Gagal mengambil postingan: {e}")
        sys.exit(1)

    if len(all_posts) <= skip:
        print(
            f"[ERROR] Hanya ditemukan {len(all_posts)} postingan, "
            f"tidak cukup untuk melewati {skip} postingan."
        )
        sys.exit(1)

    selected_posts = all_posts[skip:skip + count]

    print(f"Ditemukan {len(selected_posts)} postingan. Mulai proses download...\n")

    os.makedirs('downloads', exist_ok=True)

    for i, post in enumerate(selected_posts, 1):
        time_str = post.get('time')
        if time_str:
            post_time = datetime.fromisoformat(time_str.replace('Z', '+00:00'))
        else:
            post_time = datetime.now()

        post_id     = post.get('postId') or post_time.strftime('%Y-%m-%d-%H%M')
        folder_path = os.path.join('downloads', post_id)

        os.makedirs(folder_path, exist_ok=True)
        print(f"[{i}/{len(selected_posts)}] {post_id}")

        # Simpan teks postingan (diawali tanggal)
        date_line = post_time.strftime('Tanggal: %Y-%m-%d %H:%M')
        text      = post.get('text') or ''
        text_path = os.path.join(folder_path, 'data.txt')
        with open(text_path, 'w', encoding='utf-8') as f:
            f.write(date_line + '\n\n' + text)
        print(f"  Teks disimpan ({len(text)} karakter)")

        # Download gambar
        images = extract_images(post)
        if images:
            images_folder = os.path.join(folder_path, 'images')
            os.makedirs(images_folder, exist_ok=True)
            print(f"  Mendownload {len(images)} gambar...")
            for j, img_url in enumerate(images, 1):
                ext      = get_image_extension(img_url)
                filename = f"image_{j:02d}{ext}"
                img_path = os.path.join(images_folder, filename)
                success  = download_image(img_url, img_path)
                status   = "OK" if success else "GAGAL"
                print(f"    [{status}] {filename}")
        else:
            print("  Tidak ada gambar")

    print()
    print("=" * 45)
    print(f"Selesai! {len(selected_posts)} postingan disimpan di folder 'downloads'.")
    print("=" * 45)


if __name__ == '__main__':
    main()

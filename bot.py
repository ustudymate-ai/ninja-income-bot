#!/usr/bin/env python3
"""
Ninja Heroes New Era - Daily Reward Claimer
Buat klaim hadiah harian otomatis ke Ninja Income Event
https://kageherostudio.com/event/?event=daily

USAGE:
  python bot.py

CATATAN:
  - Pastikan paket 'requests' dan 'beautifulsoup4' sudah terinstall
  - Kredensial disimpan di .env file
"""

import os
import re
import requests
from bs4 import BeautifulSoup
from datetime import datetime

# Load .env
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

EMAIL = os.getenv("NH_EMAIL", "")
PASSWORD = os.getenv("NH_PASSWORD", "")
TARGET_SERVER = os.getenv("NH_SERVER", "49")  # Server yang dipilih

BASE_URL = "https://kageherostudio.com/event"
LOGIN_URL = f"{BASE_URL}/index_.php?act=login"
CHECK_LOGIN_URL = f"{BASE_URL}/index_.php?act=check_login"
DAILY_URL = f"{BASE_URL}/index_.php?act=daily"
EVENT_URL = f"{BASE_URL}/?event=daily"

session = requests.Session()
session.headers.update({
    'User-Agent': 'Mozilla/5.0 (Linux; Android 10) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Mobile Safari/537.36',
    'Accept': 'application/json, text/javascript, */*; q=0.01',
    'Accept-Language': 'en-US,en;q=0.9',
    'X-Requested-With': 'XMLHttpRequest',
    'Referer': EVENT_URL,
})

def login():
    """Login ke akun Ninja Heroes"""
    # Dapatkan cookie dulu
    session.get(EVENT_URL)
    
    payload = {
        'txtuserid': EMAIL,
        'txtpassword': PASSWORD,
    }
    
    r = session.post(LOGIN_URL, data=payload)
    try:
        resp = r.json()
        print(f"[{datetime.now()}] Login response:", resp)
        return resp.get('message') == 'success'
    except Exception as e:
        print(f"Error parsing login response: {e}")
        print(r.text[:500])
        return False

def get_server_id():
    """Ambil ID server setelah login"""
    # Cek login status dulu
    r = session.post(CHECK_LOGIN_URL)
    try:
        resp = r.json()
        if resp.get('message') != 'success':
            print("Belum login, coba login dulu.")
            return None
    except:
        # Jika response bukan JSON, mungkin masih redirect atau halaman biasa
        pass
    
    # Ambil halaman event, parse dropdown server
    r = session.get(EVENT_URL)
    if r.status_code != 200:
        print(f"Gagal mengambil halaman event: {r.status_code}")
        return None
    
    soup = BeautifulSoup(r.text, 'html.parser')
    
    # Cari <select name="selserver">
    select = soup.find('select', {'name': 'selserver'})
    if not select:
        print("Dropdown server tidak ditemukan.")
        # Debug: tampilkan 500 karakter pertama
        print(soup.prettify()[:1000])
        return None
    
    # Cari opsi yang cocok dengan target server
    target_texts = [
        f"Server {TARGET_SERVER}",
        TARGET_SERVER,  # kadang hanya angka
        f"Server {TARGET_SERVER.strip()}",
    ]
    
    for opt in select.find_all('option'):
        val = opt.get('value')
        text = opt.get_text(strip=True)
        if not val:
            continue
        # Cek apakah teks opsi mengandung target
        if any(t in text for t in target_texts) or val == TARGET_SERVER:
            print(f"Menemukan server: '{text}' dengan value '{val}'")
            return val
    
    # Jika tidak ditemukan, tampilkan semua opsi untuk debugging
    print("Tidak menemukan server yang cocok. Opsi yang tersedia:")
    for opt in select.find_all('option'):
        val = opt.get('value')
        text = opt.get_text(strip=True)
        if val:
            print(f"  value='{val}', text='{text}'")
    return None

def claim_daily(server_id):
    """Klaim hadiah harian"""
    # Ambil halaman event
    r = session.get(EVENT_URL)
    soup = BeautifulSoup(r.text, 'html.parser')
    
    # Cari item yang bisa diklaim (bukan grayscale, biasanya .reward-star)
    item = soup.find('div', class_='dailyClaim reward-star')
    if not item:
        # Cari item lain yang tidak ber-grayscale
        items = soup.find_all('div', class_='dailyClaim')
        item = None
        for div in items:
            if 'grayscale' not in div.get('class', []):
                item = div
                break
    
    if not item:
        print("Tidak ada hadiah yang bisa diklaim hari ini.")
        return False
    
    item_id = item.get('data-id')
    period_id = item.get('data-period')
    item_name = item.get('data-name')
    
    print(f"Mengklaim: {item_name} (ID: {item_id}, Period: {period_id}, Server: {server_id})")
    
    payload = {
        'itemId': item_id,
        'periodId': period_id,
        'selserver': server_id,
    }
    
    r = session.post(DAILY_URL, data=payload)
    try:
        resp = r.json()
        print(f"Claim response:", resp)
        return resp.get('message') == 'success'
    except Exception as e:
        print(f"Error claiming: {e}")
        print(r.text[:500])
        return False

def main():
    if not EMAIL or not PASSWORD:
        print("ERROR: NH_EMAIL dan NH_PASSWORD harus di-set di .env")
        print("Buat file .env dengan isi:")
        print("NH_EMAIL=your-email@example.com")
        print("NH_PASSWORD=your-password-here")
        print("NH_SERVER=49")
        return
    
    print(f"[{datetime.now()}] === Ninja Income Daily Claim ===")
    
    # Step 1: Login
    if not login():
        print("Login gagal!")
        return
    
    print("Login berhasil!")
    
    # Step 2: Ambil ID server 49
    server_id = get_server_id()
    if not server_id:
        print("Gagal mendapatkan ID server.")
        return
    
    # Step 3: Klaim hadiah
    if claim_daily(server_id):
        print("Berhasil mengklaim hadiah!")
    else:
        print("Gagal mengklaim hadiah.")

if __name__ == "__main__":
    main()
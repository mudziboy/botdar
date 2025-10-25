# app/client/violetmedia_client.py

import requests
import hashlib
import hmac
import time
from app.config import VIOLET_API_KEY, VIOLET_SECRET_KEY, VIOLET_SANDBOX_BASE, VIOLET_CALLBACK_URL

def create_signature(ref_kode: str, nominal: int) -> str:
    """Membuat Signature HMAC-SHA256 sesuai format API Violet Media."""
    # Format: ref_kode + apikey_ + amount_
    message = f"{ref_kode}{VIOLET_API_KEY}{nominal}"
    signature = hmac.new(
        VIOLET_SECRET_KEY.encode('utf-8'),
        message.encode('utf-8'),
        hashlib.sha256
    ).hexdigest()
    return signature

def create_violet_invoice(amount: int, chat_id: int, method: str = "QRIS") -> tuple[dict, str]:
    """
    Membuat permintaan transaksi QRIS baru ke Violet Media (Sandbox).
    Mengembalikan: (response_data, ref_kode)
    """
    
    url = f"{VIOLET_SANDBOX_BASE}create"
    # Ref Kode unik untuk transaksi, kita sematkan chat_id
    ref_kode = f"TOPUP-{chat_id}-{int(time.time())}" 
    
    # Signature harus dibuat dari ref_kode + apikey + nominal
    signature = create_signature(ref_kode, amount)
    
    # Parameter postdata menggunakan format dictionary
    payload = {
        "api_key": VIOLET_API_KEY,
        "secret_key": VIOLET_SECRET_KEY,
        "channel_payment": method,
        "ref_kode": ref_kode,
        "nominal": amount,
        "cus_nama": f"User-{chat_id}",
        "cus_email": f"user{chat_id}@telegram.com",
        "cus_phone": "081234567890", # Wajib diisi
        "produk": "Topup Saldo Bot",
        # URL Callback akan dipanggil oleh Violet Media saat status berubah
        "url_redirect": VIOLET_CALLBACK_URL, 
        "url_callback": VIOLET_CALLBACK_URL,
        "expired_time": int(time.time()) + (24 * 60 * 60), # 24 jam
        "signature": signature
    }
    
    try:
        response = requests.post(url, data=payload, timeout=20)
        response.raise_for_status() 
        return response.json(), ref_kode
    except requests.exceptions.RequestException as e:
        print(f"Error saat membuat invoice Violet Media: {e}")
        return None, ref_kode

def check_violet_status(ref_kode: str, ref_id: str) -> dict:
    """Mengecek status pembayaran Violet Media menggunakan ref_kode dan ref_id."""
    url = f"{VIOLET_SANDBOX_BASE}transactions"
    
    payload = {
        "api_key": VIOLET_API_KEY,
        "secret_key": VIOLET_SECRET_KEY,
        "ref": ref_kode, 
        "ref_id": ref_id # ID Transaksi dari response create
    }
    
    try:
        # Violet Media menggunakan GET untuk cek transaksi
        response = requests.get(url, params=payload, timeout=10)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        print(f"Error saat cek status Violet Media: {e}")
        return None

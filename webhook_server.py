# webhook_server.py

from flask import Flask, request, jsonify
import hashlib
import asyncio
import hmac # <-- Tambahkan impor hmac untuk Violet Media
import json # <-- Tambahkan impor json

# --- VARIABEL BARU VIOLET MEDIA ---
from app.config import VIOLET_API_KEY, VIOLET_SECRET_KEY, VIOLET_CALLBACK_URL
# --- VARIABEL LAMA ATLANTIC DIHAPUS ---
# ATLANTIC_API_USERNAME = "ganti_dengan_username_api_anda" # PENTING: Hapus

# Variabel global untuk menyimpan referensi
bot_instance = None
balance_service_instance = None
reff_id_map_instance = None


# Nama variabel diubah menjadi 'app' agar Gunicorn bisa menemukannya
app = Flask(__name__)

# --- ENDPOINT CALLBACK VIOLET MEDIA BARU ---
@app.route('/callback', methods=['POST'])
def violetmedia_callback():
    print("Menerima callback dari Violet Media...")
    
    # 1. Ambil Signature dari Header
    signature = request.headers.get('X-Callback-Signature')
    
    # 2. Ambil data JSON dari body
    try:
        data = request.json
    except Exception as e:
        print(f"Error parsing JSON: {e}")
        return jsonify({"status": "error", "message": "Invalid JSON"}), 400

    refid = data.get('ref') # ref dari Violet Media
    merchantRef = data.get('id_reference') # ref_kode kita (TOPUP-chat_id-timestamp)
    status = data.get('status')
    
    if not refid or not merchantRef or not status:
        return jsonify({"status": "error", "message": "Missing required data"}), 400
    
    # 3. Verifikasi Signature
    # Pembuatan signature: hash_hmac('sha256', $refid, $apikey)
    expected_signature = hmac.new(
        VIOLET_API_KEY.encode('utf-8'),
        refid.encode('utf-8'),
        hashlib.sha256
    ).hexdigest()

    if signature != expected_signature:
        print(f"❌ Signature Tidak Valid! Diterima: {signature}, Harusnya: {expected_signature}")
        # Kembalikan HTTP 200 OK agar Violet Media tidak mengulang kiriman
        return jsonify({"status": "success", "message": "Invalid signature verified"}), 200 
    
    # 4. Verifikasi IP (Opsional namun disarankan)
    # Anda perlu mengkonfigurasi server Anda (misalnya Nginx/Apache) untuk meneruskan IP asli
    # if request.remote_addr not in ['202.155.132.37', '2001:df7:5300:9::122']:
    #     print(f"❌ IP Callback tidak dikenal: {request.remote_addr}")
    #     return jsonify({"status": "success", "message": "IP not whitelisted"}), 200

    # 5. Proses Status
    if status == 'success':
        try:
            # ref_kode kita adalah ID referensi yang kita kirimkan
            # Kita menggunakan mapping reff_id_to_chat_id_map untuk mencari chat_id
            
            # Violet Media tidak mengirim nominal, kita perlu ambil dari data yang disimpan di map
            # Namun, karena kita tidak menyimpan nominal di map, kita ambil nominal dari body callback.
            # Asumsi: Callback body mengandung nominal (sesuai contoh PHP yang Anda berikan)
            nominal_diterima = data.get('nominal', 0)
            
            # Kita ekstrak chat_id dari merchantRef (ref_kode)
            # Format kita: TOPUP-chat_id-timestamp. Kita ekstrak chat_id
            try:
                chat_id_str = merchantRef.split('-')[1] 
                chat_id = int(chat_id_str)
            except (IndexError, ValueError):
                print(f"❌ Gagal memparsing chat_id dari merchantRef: {merchantRef}")
                return jsonify({"status": "success", "message": "Invalid merchantRef format"}), 200
            
            if nominal_diterima and nominal_diterima > 0:
                balance_service_instance.add_balance(chat_id, nominal_diterima)
                success_message = f"✅ Top Up Otomatis Berhasil! Saldo sebesar *Rp {nominal_diterima:,}* telah ditambahkan."
                
                # Mengirim pesan secara asynchronous
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                # Pastikan bot_instance sudah diinisialisasi
                loop.run_until_complete(bot_instance.send_message(chat_id=chat_id, text=success_message, parse_mode="Markdown"))
                loop.close()

                # Hapus dari map jika ingin mencegah pemrosesan ganda
                # Meskipun Violet Media akan mengirim status lain, kita hapus setelah sukses
                # for key, cid in list(reff_id_map_instance.items()):
                #     if str(cid) == str(chat_id) and key.startswith(merchantRef.split('|')[0]):
                #         del reff_id_map_instance[key]
                        
                print(f"✅ Saldo {nominal_diterima} ditambahkan ke ChatID {chat_id}")
                return jsonify({"status": "success"}), 200
            
            return jsonify({"status": "success", "message": "Nominal zero or missing"}), 200

        except Exception as e:
            print(f"Error processing Violet Media webhook: {e}")
            return jsonify({"status": "success", "message": "Internal error"}), 200

    elif status in ['kadaluarsa', 'expired', 'gagal', 'failed']:
        print(f"Status transaksi {merchantRef} adalah {status}")
        return jsonify({"status": "success"}), 200

    # Status lain (pending, dsb)
    return jsonify({"status": "success"}), 200

# --- KODE LAMA ATLANTIC DIHAPUS (HANYA SIMPAN LOGIKA SET GLOBAL) ---

# Fungsi untuk menginisialisasi variabel global
def init_webhook_server(bot, balance_service, reff_map):
    global bot_instance, balance_service_instance, reff_id_map_instance
    bot_instance = bot
    balance_service_instance = balance_service
    reff_id_map_instance = reff_map

def run_webhook_server(port=8070):
    # Menggunakan gunicorn/waitress untuk menjalankan server
    # Jika menggunakan gunicorn, baris ini mungkin tidak diperlukan
    print(f"Starting Flask server on port {port}...")
    # app.run(host='0.0.0.0', port=port, debug=False)

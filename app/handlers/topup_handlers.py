from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes
import urllib.parse
import qrcode
import io
import time
import traceback

from app.service.auth import AuthInstance
from app.service.balance_service import BalanceServiceInstance

# --- IMPOR BARU VIOLET MEDIA ---
from app.client.violetmedia_client import create_violet_invoice, check_violet_status
# --- IMPOR LAMA ATLANTIC DIHAPUS ---
# from app.client.atlantic import get_deposit_methods, create_deposit_request, request_instant_deposit, check_deposit_status

from .user_handlers import show_main_menu_bot
from app.config import user_states, USER_STATE_ENTER_TOPUP_AMOUNT, reff_id_to_chat_id_map, USER_STATE_ENTER_DEPOSIT_ID


async def topup_menu_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    # Logika tidak berubah, hanya teks tombol yang diubah di bawah
    query = update.callback_query
    await query.answer()
    chat_id = update.effective_chat.id
    active_user = AuthInstance.get_active_user(chat_id)
    if not active_user:
        await context.bot.send_message(chat_id=chat_id, text="Silakan login terlebih dahulu.")
        return
        
    balance = BalanceServiceInstance.get_balance(chat_id)
    message = (f"Saldo Aplikasi Anda saat ini: *Rp {balance:,.0f}*\\n\\n"
               "Silakan pilih metode Top Up di bawah ini:")
    # Ganti 'Top Up Otomatis (QRIS INSTANT)' menjadi 'Top Up Otomatis (Violet Media)'
    keyboard = [[InlineKeyboardButton("💳 Top Up Manual (Admin)", callback_data='topup_manual')],
                [InlineKeyboardButton("🤖 Top Up Otomatis (Violet Media)", callback_data='topup_auto')],
                [InlineKeyboardButton("⬅️ Kembali", callback_data='menu_main')]]
    
    await query.edit_message_text(message, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown")

async def topup_action_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    chat_id = update.effective_chat.id
    action = query.data

    if action == 'topup_auto':
        await query.message.edit_text("Silakan masukkan jumlah saldo yang ingin Anda top up via QRIS Violet Media (contoh: 50000).")
        user_states[chat_id] = USER_STATE_ENTER_TOPUP_AMOUNT
    
    elif action == 'topup_manual':
        # Logika topup manual tetap sama
        pass

async def topup_amount_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> bool:
    chat_id = update.effective_chat.id
    text = update.message.text
    if user_states.get(chat_id) != USER_STATE_ENTER_TOPUP_AMOUNT:
        return False

    try:
        amount = int(text.strip())
        if amount < 1500: # Minimal transaksi di API adalah 1500
            await update.message.reply_text("Jumlah top up minimal adalah Rp 1,500.")
            return True

        user_states.pop(chat_id, None)
        msg = await update.message.reply_text("⏳ Membuat invoice QRIS Violet Media...")
        
        # --- LOGIKA LAMA ATLANTIC DIHAPUS ---

        # --- LOGIKA BARU VIOLET MEDIA DIMULAI ---
        violet_response, ref_kode = create_violet_invoice(amount, chat_id, "QRIS")

        if violet_response and violet_response.get('success'):
            data = violet_response.get('data', {})
            
            ref_id = data.get('id_reference') # ID Transaksi dari Violet Media
            qr_string = data.get('qr_url') # Violet Media memberikan QR URL/string
            final_amount = data.get('nominal')
            
            # Key untuk cek status: ref_kode|ref_id
            deposit_key = f"{ref_kode}|{ref_id}"
            reff_id_to_chat_id_map[deposit_key] = chat_id 
            
            keyboard = [[InlineKeyboardButton("✅ Cek Status Pembayaran", callback_data=f"check_deposit_{deposit_key}")]]
            
            caption = (f"✅ Invoice Top Up berhasil dibuat via *Violet Media*.\n\n"
                       f"Silakan scan QRIS di bawah untuk membayar *Rp {final_amount:,}*.\n\n"
                       f"Ref Kode Anda: `{ref_kode}`\n"
                       f"ID Transaksi: `{ref_id}`\n\n"
                       f"Link QR: {qr_string}\n" # Kirim sebagai link karena tidak selalu berupa gambar langsung
                       f"Setelah pembayaran berhasil, saldo akan masuk secara otomatis *via Callback*.")
            
            await msg.edit_text(caption, parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(keyboard))
        
        else:
            error_msg = violet_response.get('message', 'Unknown API Error') if violet_response else 'No Response'
            await msg.edit_text(f"❌ Gagal membuat invoice QRIS Violet Media: {error_msg}")

    except Exception as e:
        print(f"Error di topup_amount_handler: {traceback.format_exc()}")
        await update.message.reply_text(f"Terjadi error teknis: `{str(e)}`", parse_mode="Markdown")

    return True


async def check_deposit_status_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer("Mengecek status...")
    
    # Ambil ref_kode|ref_id dari callback data
    deposit_key = query.data.replace("check_deposit_", "")
    try:
        ref_kode, ref_id = deposit_key.split('|')
    except ValueError:
        return await query.message.edit_text("❌ Format ID Deposit tidak valid.", parse_mode="Markdown")
        
    status_data = check_violet_status(ref_kode, ref_id) 
    
    if status_data and status_data.get('success'):
        # Data transaksi Violet Media ada di 'data'
        status_info = status_data.get('data', {})
        status_text = status_info.get('status', 'N/A')
        
        status_emoji = {
            "success": "✅ Berhasil", "pending": "⏳ Pending", "expired": "❌ Kedaluwarsa",
            "failed": "❗️ Gagal", "processing": "⚙️ Diproses", "error": "❗️ Gagal", "gagal": "❗️ Gagal"
        }
        emoji = status_emoji.get(status_text.lower(), "❓")

        pesan = (
            f"Berikut adalah status transaksi Violet Media Anda:\n\n"
            f"<b>Ref Kode:</b> {status_info.get('ref_kode', 'N/A')}\n"
            f"<b>ID Transaksi:</b> {status_info.get('id_reference', 'N/A')}\n"
            f"<b>Nominal:</b> Rp {int(status_info.get('nominal', 0)):,}\n"
            f"<b>Metode:</b> {status_info.get('channel_payment', 'N/A')}\n"
            f"<b>Status:</b> {emoji} ({status_text.upper()})\n\n"
            f"<i>*Status diambil langsung dari server Violet Media.</i>"
        )
        await query.message.edit_text(pesan, parse_mode="HTML", reply_markup=None) 
    else:
        error_msg = status_data.get('message', 'Unknown Error') if status_data else 'No Response'
        await query.message.edit_text(f"❌ Gagal mengecek status deposit: {error_msg}", parse_mode="Markdown", reply_markup=None)

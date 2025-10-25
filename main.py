from telegram.ext import Application, CommandHandler, MessageHandler, CallbackQueryHandler, filters
# --- IMPOR BARU UNTUK WEBHOOK ---
import threading 
from webhook_server import init_webhook_server, run_webhook_server
from app.service.balance_service import BalanceService
# --- IMPOR BARU UNTUK WEBHOOK ---

from app.config import BOT_TOKEN, reff_id_to_chat_id_map
from app.handlers.user_handlers import *
from app.handlers.package_handlers import *
from app.handlers.payment_handlers import *
from app.handlers.topup_handlers import *
from app.handlers.admin_handlers import *

# Inisialisasi service
BalanceServiceInstance = BalanceService()


async def master_message_handler(update, context):
    if await login_flow_handler(update, context): return
    if await topup_amount_handler(update, context): return
    if await handle_deposit_id_input(update, context): return
    if await admin_input_handler(update, context): return
    await show_main_menu_bot(update, context)

def main():
    application = Application.builder().token(BOT_TOKEN).build()

    # Perintah
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("topup", admin_topup_command))
    application.add_handler(CommandHandler("migrate", migrate_user_data_command))

    # Callbacks
    application.add_handler(CallbackQueryHandler(main_menu_callback_handler, pattern='^menu_'))
    application.add_handler(CallbackQueryHandler(topup_menu_handler, pattern='^menu_topup$'))
    application.add_handler(CallbackQueryHandler(topup_action_handler, pattern='^topup_'))
    application.add_handler(CallbackQueryHandler(check_deposit_status_handler, pattern='^check_deposit_'))
    # ... (handler lain tidak diubah)

    # Message Handler
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, master_message_handler))
    
    # --- INISIALISASI WEBHOOK SERVER BARU ---
    # Inisialisasi variabel global di webhook_server.py
    init_webhook_server(application.bot, BalanceServiceInstance, reff_id_to_chat_id_map)
    
    # Menjalankan server Flask di thread terpisah (disarankan menggunakan Gunicorn)
    # Jika Anda menggunakan Gunicorn, bagian threading ini harus dihapus.
    # Karena Anda menggunakan systemd service untuk gunicorn (berdasarkan file install-bot),
    # kita tidak perlu threading. Namun, untuk memastikan kode berjalan, kita tetapkan
    # asumsikan Anda akan menjalankan BOT dan WEBHOOK secara terpisah menggunakan Gunicorn.
    # Jika menggunakan Gunicorn/systemd, kita hanya perlu bagian init_webhook_server()
    
    print("BOT Token ditemukan, bot utama dijalankan...")
    application.run_polling()
    # ------------------------------------------

if __name__ == "__main__":
    main()

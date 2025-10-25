import os
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")

# --- KONSTANTA VIOLET MEDIA (MODE SANDBOX) BARU ---
# Pastikan nilai ini sesuai dengan yang terdaftar di Violet Media
VIOLET_API_KEY = "J05AljeyS8uZd67Hcwn4rgaALpC2vbf"
VIOLET_SECRET_KEY = "J5c98tq1rHPlZCdwnLyApA4ajiD7eLxgf0osBhmvS32u6kzb"
VIOLET_SANDBOX_BASE = "https://violetmediapay.com/api/sanbox/"
VIOLET_CALLBACK_URL = "https://rahmarie.my.id/callback"
# --- ---------------------------------------- ---

ADMIN_IDS = [1469244768] 

user_states = {}
reff_id_to_chat_id_map = {}

# Definisi State Pengguna (tetap sama)
USER_STATE_MENU_MAIN = 0
USER_STATE_ENTER_PHONE = 1
USER_STATE_ENTER_OTP = 2
USER_STATE_SELECTING_PACKAGE = 4
USER_STATE_CONFIRM_PURCHASE = 5
USER_STATE_SELECTING_PAYMENT_METHOD = 6
USER_STATE_SELECTING_EWALLET = 7
USER_STATE_ENTER_EWALLET_NUMBER = 8
USER_STATE_ENTER_TOPUP_AMOUNT = 9
USER_STATE_ADMIN_TOPUP_NUMBER = 10
USER_STATE_ADMIN_TOPUP_AMOUNT = 11
USER_STATE_ADMIN_SWITCH_NUMBER = 12
USER_STATE_ENTER_DEPOSIT_ID = 13

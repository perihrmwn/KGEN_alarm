#!/usr/bin/env python3

import requests
import time
from datetime import datetime

TELEGRAM_BOT_TOKEN = "8145328307:AAEkjt9D35v0na9mYNHJxSuY777XJ2nQTBQ"
TELEGRAM_CHANNEL_ID = "@kgen_alarm"
APTOS_ADDRESS = "0xcae7ee976f7ecbbe84df54f1f6d55b4104f1efd0f513e36313b164d986c1a197"
CHECK_INTERVAL = 30

class AptosChannelMonitor:
    def __init__(self, address, bot_token, channel_id):
        self.address = address
        self.bot_token = bot_token
        self.channel_id = channel_id
        self.aptos_api = "https://fullnode.mainnet.aptoslabs.com/v1"
        self.seen_transactions = set()
        
    def send_to_channel(self, message):
        url = f"https://api.telegram.org/bot{self.bot_token}/sendMessage"
        payload = {
            "chat_id": self.channel_id,
            "text": message,
            "parse_mode": "HTML",
            "disable_web_page_preview": False
        }
        try:
            response = requests.post(url, json=payload)
            result = response.json()
            if result.get("ok"):
                print(f"✅ Pesan terkirim ke channel")
                return True
            else:
                print(f"❌ Gagal kirim: {result.get('description')}")
                return False
        except Exception as e:
            print(f"❌ Error: {e}")
            return False
    
    def get_account_transactions(self, limit=10):
        url = f"{self.aptos_api}/accounts/{self.address}/transactions"
        params = {"limit": limit}
        try:
            response = requests.get(url, params=params, timeout=10)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            print(f"❌ Error mengambil transaksi: {e}")
            return []
    
    def format_amount(self, amount_octas):
        apt = int(amount_octas) / 100_000_000
        return f"{apt:,.8f} APT"
    
    def is_incoming_transaction(self, tx):
        try:
            if "events" in tx:
                for event in tx["events"]:
                    if event.get("type", "").endswith("::coin::CoinReceive"):
                        if event.get("data", {}).get("account") == self.address:
                            return True, event.get("data", {}).get("amount", "0")
            
            if "changes" in tx:
                for change in tx["changes"]:
                    if (change.get("type") == "write_resource" and 
                        change.get("address") == self.address and
                        "0x1::coin::CoinStore" in change.get("data", {}).get("type", "")):
                        return True, None
            
            return False, None
        except Exception as e:
            print(f"⚠️ Error cek transaksi: {e}")
            return False, None
    
    def format_transaction_message(self, tx, amount=None):
        tx_hash = tx.get("hash", "Unknown")
        tx_version = tx.get("version", "Unknown")
        timestamp = datetime.fromtimestamp(int(tx.get("timestamp", 0)) / 1_000_000)
        sender = tx.get("sender", "Unknown")
        
        amount_text = ""
        if amount:
            amount_text = f"\n💰 <b>Jumlah:</b> {self.format_amount(amount)}"
        
        message = f"""
🔔 <b>TRANSAKSI MASUK TERDETEKSI!</b>

📍 <b>Wallet:</b> <code>{self.address[:10]}...{self.address[-8:]}</code>
{amount_text}
👤 <b>Dari:</b> <code>{sender[:10]}...{sender[-8:]}</code>
🔖 <b>Hash:</b> <code>{tx_hash[:20]}...</code>
📊 <b>Version:</b> {tx_version}
⏰ <b>Waktu:</b> {timestamp.strftime('%Y-%m-%d %H:%M:%S')}

🔗 <a href="https://aptoscan.com/transaction/{tx_hash}">Lihat Detail di Aptoscan</a>
"""
        return message.strip()
    
    def monitor(self):
        print("🚀 Memulai monitoring Aptos untuk Channel Telegram...")
        print(f"📍 Address: {self.address}")
        print(f"📢 Channel: {self.channel_id}")
        print(f"⏱️  Interval: {CHECK_INTERVAL} detik")
        print("=" * 70)
        
        welcome_msg = f"""
✅ <b>Bot Monitoring Aptos Aktif!</b>

📍 Memantau wallet: <code>{self.address[:10]}...{self.address[-8:]}</code>

Anda akan mendapat notifikasi setiap ada transaksi masuk ke wallet ini.

⏱️ Update setiap {CHECK_INTERVAL} detik
"""
        self.send_to_channel(welcome_msg.strip())
        
        while True:
            try:
                transactions = self.get_account_transactions(limit=5)
                
                for tx in transactions:
                    tx_hash = tx.get("hash")
                    
                    if tx_hash in self.seen_transactions:
                        continue
                    
                    is_incoming, amount = self.is_incoming_transaction(tx)
                    
                    if is_incoming:
                        print(f"✅ Transaksi incoming: {tx_hash}")
                        message = self.format_transaction_message(tx, amount)
                        self.send_to_channel(message)
                        self.seen_transactions.add(tx_hash)
                    else:
                        self.seen_transactions.add(tx_hash)
                
                if len(self.seen_transactions) > 100:
                    self.seen_transactions = set(list(self.seen_transactions)[-50:])
                
                current_time = datetime.now().strftime('%H:%M:%S')
                print(f"⏳ Cek selesai [{current_time}] - Menunggu {CHECK_INTERVAL} detik...")
                time.sleep(CHECK_INTERVAL)
                
            except KeyboardInterrupt:
                print("\n⛔ Monitoring dihentikan")
                goodbye_msg = "⛔ Bot monitoring telah dihentikan."
                self.send_to_channel(goodbye_msg)
                break
            except Exception as e:
                print(f"❌ Error: {e}")
                time.sleep(CHECK_INTERVAL)

def main():
    if TELEGRAM_BOT_TOKEN == "YOUR_BOT_TOKEN_HERE":
        print("❌ ERROR: Silakan isi TELEGRAM_BOT_TOKEN!")
        print("\n📖 Cara setup:")
        print("1. Buat bot via @BotFather (/newbot)")
        print("2. Buat channel Telegram")
        print("3. Tambahkan bot sebagai admin di channel")
        print("4. Isi TELEGRAM_BOT_TOKEN dan TELEGRAM_CHANNEL_ID")
        print("\nChannel ID format:")
        print("   - Public channel: @nama_channel")
        print("   - Private channel: -100xxxxxxxxxx")
        return
    
    monitor = AptosChannelMonitor(
        address=APTOS_ADDRESS,
        bot_token=TELEGRAM_BOT_TOKEN,
        channel_id=TELEGRAM_CHANNEL_ID
    )
    
    monitor.monitor()

if __name__ == "__main__":
    main()
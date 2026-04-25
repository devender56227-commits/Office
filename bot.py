import re
import json
import requests
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes
from telegram.constants import ParseMode

BOT_TOKEN = "8771071391:AAEfXgfjjxukETaPPVlhf3UYXwIO-0ZO1kc"  # BotFather token
API_URL = "https://api.vectorxo.online/lookup"
API_KEY = "vectorxo"
DEV = "@venom_xhere"

class AadharFinderBot:
    async def fetch_aadhar_data(self, mobile):
        try:
            params = {"key": API_KEY, "mobile": mobile}
            resp = requests.get(API_URL, params=params, timeout=12)
            
            if resp.status_code == 200:
                data = resp.json()
                
                # AADHAR + ADDRESS focused response
                return {
                    "success": data.get("success", False),
                    "mobile": data.get("mobile", ""),
                    "name": data.get("name", ""),
                    "state": data.get("state", ""),
                    "district": data.get("district", ""),
                    "operator": data.get("operator", ""),
                    
                    # AADHAR SPECIFIC
                    "aadhar": data.get("addon", {}).get("aadhar", "N/A"),
                    "address": data.get("addon", {}).get("address", "N/A"),
                    "full_address": data.get("addon", {}).get("full_address", "N/A"),
                    
                    # EXTRA
                    "alternates": data.get("addon", {}).get("alternates", []),
                    "raw_data": data
                }
            return None
        except:
            return None
    
    async def chain_aadhar_scan(self, start_num):
        all_results = []
        numbers_to_scan = [re.sub(r'[^\d]', '', start_num)[-10:]]
        
        for i in range(3):  # 3 rounds
            new_numbers = []
            
            for mobile in numbers_to_scan:
                if len(mobile) != 10: continue
                
                data = await self.fetch_aadhar_data(mobile)
                if data and data.get("success"):
                    result = {
                        "scan_round": i+1,
                        "mobile": mobile,
                        "aadhar": data["aadhar"],
                        "address": data["address"],
                        "full_address": data["full_address"],
                        "name": data["name"],
                        "state": data["state"],
                        "alternates": data["alternates"][:2]
                    }
                    all_results.append(result)
                    
                    # Chain next alternates
                    for alt in data["alternates"][:2]:
                        alt_clean = re.sub(r'[^\d]', '', str(alt))
                        if len(alt_clean) == 10:
                            new_numbers.append(alt_clean)
            
            numbers_to_scan = new_numbers[:3]  # Max 3 next
            
            if not numbers_to_scan: break
        
        return all_results

finder = AadharFinderBot()

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        f"🔍 **AADHAR + ADDRESS FINDER**\n\n"
        f"📱 Number bhejo:\n"
        f"`9896489638`\n\n"
        f"⚡ **Milta hai:**\n"
        f"• Aadhar Number\n"
        f"• Complete Address\n"
        f"• Name/State/District\n"
        f"• Chain Alternates\n\n"
        f"👨‍💻 {DEV}",
        parse_mode=ParseMode.MARKDOWN
    )

async def find_aadhar(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text or update.message.caption or ""
    
    # Indian mobile detect ONLY
    pattern = r'(?:\+?91|0)?[6-9]\d{9}'
    numbers = re.findall(pattern, text)
    
    if not numbers:
        return  # SILENT - Unknown ignore
    
    mobile = re.sub(r'[^\d]', '', numbers[0])[-10:]
    
    msg = await update.message.reply_text("🔍 **AADHAR SCANNING...**")
    
    try:
        results = await finder.chain_aadhar_scan(mobile)
        
        if not results:
            await msg.edit_text("❌ **No Aadhar Data**")
            return
        
        # MASTER JSON - Aadhar Focus
        output = {
            "target_mobile": mobile,
            "total_found": len(results),
            "developer": DEV,
            "aadhar_results": results
        }
        
        # GREEN JSON BOX
        json_text = json.dumps(output, indent=2, ensure_ascii=False)
        final_output = f"```\n{json_text}\n```"
        
        await msg.edit_text(final_output, parse_mode=ParseMode.MARKDOWN)
        
    except Exception as e:
        await msg.edit_text(f"❌ Error: {str(e)}")

def main():
    app = Application.builder().token(BOT_TOKEN).build()
    
    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.ALL, find_aadhar))
    
    print("🔍 Aadhar Finder LIVE!")
    app.run_polling()

if __name__ == '__main__':
    main()
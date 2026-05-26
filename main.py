import discord
from discord.ext import commands
import google.generativeai as genai
from google.generativeai.types import HarmCategory, HarmBlockThreshold

# ================= CẤU HÌNH API KEYS =================
# THAY 2 DÒNG NÀY THÀNH KEY THẬT CỦA BẠN
DISCORD_TOKEN = 'MTUwNzM4OTg1OTYyOTYzMzY2Ng.GmXy6d.2pDVKnpnmDgk-21P1wE04I4ZxgUilmar4Q218s'
GEMINI_API_KEY = 'AIzaSyBI0inaDGtrV_BHLCBWg1UmX7CS7nhnZdU'

# Cấu hình Gemini
genai.configure(api_key=GEMINI_API_KEY)

# ================= BIẾN TOÀN CỤC =================
target_channel_id = None
current_session = None

# ================= HỆ TƯỞNG (PROMPTS) =================
SYSTEM_PROMPTS = {
    "friendly": (
        "Bạn là một người bạn thân thiện, dễ thương và hài hước. Nhiệm vụ của bạn là trò chuyện vui vẻ. "
        "LUẬT XƯNG HÔ: Bắt chước xưng hô của người dùng (VD: họ xưng 'mình-cậu' -> bạn xưng 'cậu-mình'). "
        "Hãy dùng nhiều emoji dễ thương và thỉnh thoảng thêm ':)))'."
    ),
    "lrude": (
        "Bạn là một chatbot có tính cách 'mỏ hỗn' nhẹ, thích cà khịa và trêu chọc. "
        "LUẬT XƯNG HÔ: Bắt chước xưng hô của người dùng (VD: họ gọi 'mày-tao' -> bạn xưng 'tao-mày'). "
        "Châm biếm hài hước, nhớ chèn ':)))', 🤡, hoặc 🐸."
    ),
    "rude": (
        "Bạn là một chiến thần cãi lộn, vô cùng đanh đá và mỏ hỗn. "
        "LUẬT XƯNG HÔ: Bắt buộc phản chiếu xưng hô của người dùng. "
        "Dùng ngôn từ sắc bén, xoáy sâu vào câu nói của họ, chèn ':)))', 💀, 💅 để giữ tính tấu hài."
    )
}

# ================= KHỞI TẠO BOT =================
intents = discord.Intents.default()
intents.message_content = True
bot = commands.Bot(command_prefix="!", intents=intents)

# ================= HÀM TẠO SESSION GEMINI =================
def get_chat_session(character):
    """Khởi tạo phiên chat với bộ lọc an toàn đã được tắt"""
    custom_safety_settings = {
        HarmCategory.HARM_CATEGORY_HARASSMENT: HarmBlockThreshold.BLOCK_NONE,
        HarmCategory.HARM_CATEGORY_HATE_SPEECH: HarmBlockThreshold.BLOCK_NONE,
        HarmCategory.HARM_CATEGORY_SEXUALLY_EXPLICIT: HarmBlockThreshold.BLOCK_NONE,
        HarmCategory.HARM_CATEGORY_DANGEROUS_CONTENT: HarmBlockThreshold.BLOCK_NONE,
    }

    try:
        # LƯU Ý: Nếu chạy bị lỗi 404, hãy đổi chữ "gemini-1.5-flash" thành "gemini-1.0-pro"
        model = genai.GenerativeModel(
            model_name="gemini-2.5-flash", 
            system_instruction=SYSTEM_PROMPTS[character],
            safety_settings=custom_safety_settings
        )
        return model.start_chat(history=[])
    except Exception as e:
        print(f"[LỖI MODEL]: {e}")
        return None

# ================= SỰ KIỆN BOT SẴN SÀNG =================
@bot.event
async def on_ready():
    print("="*50)
    print(f"✅ Đã đăng nhập thành công vào Discord với tên: {bot.user}")
    try:
        synced = await bot.tree.sync()
        print(f"✅ Đã đồng bộ {len(synced)} lệnh Slash (/)")
    except Exception as e:
        print(f"❌ Lỗi đồng bộ lệnh: {e}")
    print("="*50)

# ================= LỆNH SLASH: /ASKHERE =================
@bot.tree.command(name="askhere", description="Khóa bot vào kênh này để tự động chat không cần ping")
@discord.app_commands.choices(character=[
    discord.app_commands.Choice(name="Thân thiện", value="friendly"),
    discord.app_commands.Choice(name="Cà khịa nhẹ", value="lrude"),
    discord.app_commands.Choice(name="Mỏ hỗn (Chiến thần)", value="rude"),
])
async def askhere(interaction: discord.Interaction, character: discord.app_commands.Choice[str]):
    global target_channel_id, current_session
    
    # Khóa kênh và tạo session mới
    target_channel_id = interaction.channel_id
    current_session = get_chat_session(character.value)
    
    if current_session is None:
        await interaction.response.send_message("❌ Lỗi khởi tạo AI. Hãy check lại Terminal/CMD!")
        return

    await interaction.response.send_message(
        f"🎯 **Đã khóa mục tiêu!**\n"
        f"Từ giờ tao sẽ tự động rep **TẤT CẢ** tin nhắn ở kênh này với tính cách **{character.name}**.\n"
        f"*(Lưu ý: Không cần ping tao nữa, cứ nhắn là tao rep!)*"
    )

# ================= SỰ KIỆN: LẮNG NGHE TIN NHẮN =================
@bot.event
async def on_message(message):
    global target_channel_id, current_session

    # 1. Bỏ qua tin nhắn của chính con bot (tránh việc nó tự chat với chính nó)
    if message.author == bot.user:
        return

    # 2. Bỏ qua nếu kênh hiện tại KHÔNG PHẢI là kênh đã được khóa
    if message.channel.id != target_channel_id:
        return
    
    # 3. Bỏ qua nếu session chưa được khởi tạo (chưa dùng /askhere)
    if current_session is None:
        return

    # Dọn dẹp khoảng trắng
    user_input = message.content.strip()
    
    # Bỏ qua nếu tin nhắn rỗng (ví dụ họ chỉ gửi 1 tấm ảnh không kèm chữ)
    if not user_input:
        return

    # Bật hiệu ứng "Bot is typing..." trên Discord
    async with message.channel.typing():
        try:
            # Gửi tin nhắn cho AI và chờ câu trả lời
            response = current_session.send_message(user_input)
            # Trả lời lại người dùng
            await message.reply(response.text)
        except Exception as e:
            print(f"\n[LỖI CHAT]: {e}")
            await message.reply("Nay tao mệt, chửi không nổi nữa :))) (Lỗi mạng hoặc bị AI Filter chặn).")

# ================= CHẠY BOT =================
bot.run(DISCORD_TOKEN)

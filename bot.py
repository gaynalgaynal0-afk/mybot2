import flask
import threading
import os

# Create a tiny Flask app to trick Render's health check
app = flask.Flask(__name__)

@app.route('/')
def index():
    return "Bot is running!"

def run_flask():
    # Render provides the PORT variable automatically
    port = int(os.environ.get("PORT", 10000))
    app.run(host='0.0.0.0', port=port)

# Start Flask in a separate thread so it doesn't block the bot
threading.Thread(target=run_flask).start()

# ... rest of your bot code here ...
import os
import telebot
from telebot import types
from patcher import patch_mp4  # Importing your provided logic

# Replace with your actual Bot Token from @BotFather
API_TOKEN = 'YOUR_BOT_TOKEN_HERE'
bot = telebot.TeleBot(API_TOKEN)

# Temporary storage for user file paths
user_data = {}

@bot.message_handler(content_types=['video', 'document'])
def handle_video(message):
    # Determine if it's a video file or a document sent as a file
    file_id = None
    if message.content_type == 'video':
        file_id = message.video.file_id
    elif message.document and message.document.mime_type.startswith('video/'):
        file_id = message.document.file_id

    if not file_id:
        bot.reply_to(message, "Please send a valid MP4 video file.")
        return

    # Download the file
    bot.reply_to(message, "📥 Downloading video...")
    file_info = bot.get_file(file_id)
    downloaded_file = bot.download_file(file_info.file_path)
    
    input_path = f"input_{message.chat.id}.mp4"
    with open(input_path, 'wb') as f:
        f.write(downloaded_file)
    
    # Store the path and ask for the scale factor
    user_data[message.chat.id] = input_path
    
    markup = types.InlineKeyboardMarkup()
    markup.add(types.InlineKeyboardButton("0.5x Speed", callback_data="scale_0.5"))
    markup.add(types.InlineKeyboardButton("0.25x Speed", callback_data="scale_0.25"))
    
    bot.send_message(message.chat.id, "Select the scale factor:", reply_markup=markup)

@bot.callback_query_handler(func=lambda call: call.data.startswith('scale_'))
def process_scale(call):
    chat_id = call.message.chat.id
    input_path = user_data.get(chat_id)
    
    if not input_path or not os.path.exists(input_path):
        bot.answer_callback_query(call.id, "Error: File not found.")
        return

    scale_factor = float(call.data.split('_')[1])
    output_path = f"patched_{chat_id}.mp4"

    bot.edit_message_text(f"⚙️ Patching with {scale_factor}x factor...", chat_id, call.message.message_id)

    try:
        # Call your patcher.py function
        patch_mp4(input_path, output_path, scale_factor=scale_factor)
        
        # Send the patched file
        with open(output_path, 'rb') as video:
            bot.send_video(chat_id, video, caption=f"Done! Scale Factor: {scale_factor}")
            
    except Exception as e:
        bot.send_message(chat_id, f"❌ An error occurred: {str(e)}")
    finally:
        # Cleanup files to save space on Render
        if os.path.exists(input_path): os.remove(input_path)
        if os.path.exists(output_path): os.remove(output_path)
        if chat_id in user_data: del user_data[chat_id]

if __name__ == "__main__":
    print("Bot is running...")
    bot.infinity_polling()

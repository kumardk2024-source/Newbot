import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    BOT_TOKEN = os.getenv('BOT_TOKEN')
    GOOGLE_API_KEY = os.getenv('GOOGLE_API_KEY')
    ADMIN_IDS = [int(x.strip()) for x in os.getenv('ADMIN_IDS', '').split(',') if x.strip()]
    DATABASE_URL = os.getenv('DATABASE_URL', 'sqlite:///quiz_bot.db')
    ENCRYPTION_KEY = os.getenv('ENCRYPTION_KEY')
    BOT_MODE = os.getenv('BOT_MODE', 'polling')
    WEBAPP_URL = os.getenv('WEBAPP_URL', 'https://yourusername.github.io/quiz_bot/registration.html')
    
    # क्विज सेटिंग्स
    MIN_QUESTIONS = 5
    MAX_QUESTIONS = 50
    TIMER_OPTIONS = [10, 15, 30, 60]
    CLASSES = list(range(6, 13))
    SUBJECTS = ['गणित', 'विज्ञान', 'अंग्रेज़ी', 'हिंदी', 'सामाजिक विज्ञान']
    
    # PDF सेटिंग्स
    PDF_FONT_PATH = 'static/fonts/NotoSansDevanagari-Regular.ttf'
    PDF_FONT_BOLD_PATH = 'static/fonts/NotoSansDevanagari-Bold.ttf'
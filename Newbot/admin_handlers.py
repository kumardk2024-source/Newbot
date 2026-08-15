import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes
from telegram.constants import ParseMode

from config import Config
from quiz_creator import QuizCreationManager, QuizCreationState
from database import db

logger = logging.getLogger(__name__)

class QuizCreationHandlers:
    
    @staticmethod
    async def start_quiz_creation(update: Update, context: ContextTypes.DEFAULT_TYPE):
        user_id = update.effective_user.id
        
        if user_id not in Config.ADMIN_IDS:
            await update.message.reply_text(
                "⛔ *एक्सेस निषेध!*",
                parse_mode=ParseMode.MARKDOWN
            )
            return
        
        session = QuizCreationManager.get_or_create_session(user_id)
        
        await update.message.reply_text(
            "📝 *नई क्विज बनाएं*\n\n"
            "सबसे पहले, अपनी क्विज का *टाइटल* भेजें।\n"
            "(जैसे: 'Aptitude Test' या 'बियर्स के बारे में 10 सवाल')\n\n"
            "💡 /cancel से किसी भी समय बंद कर सकते हैं।",
            parse_mode=ParseMode.MARKDOWN
        )
        context.user_data['creating_quiz'] = True
        context.user_data['quiz_step'] = 'title'
    
    @staticmethod
    async def handle_quiz_creation(update: Update, context: ContextTypes.DEFAULT_TYPE):
        user_id = update.effective_user.id
        text = update.message.text.strip()
        
        if not context.user_data.get('creating_quiz'):
            return
        
        session = QuizCreationManager.get_session(user_id)
        if not session:
            await update.message.reply_text(
                "❌ *सेशन नहीं मिला!*\n/create से शुरू करें।",
                parse_mode=ParseMode.MARKDOWN
            )
            context.user_data['creating_quiz'] = False
            return
        
        step = context.user_data.get('quiz_step')
        
        if step == 'title':
            if len(text) < 3:
                await update.message.reply_text(
                    "❌ *टाइटल बहुत छोटा है!*",
                    parse_mode=ParseMode.MARKDOWN
                )
                return
            
            success = session.start_creation(text)
            if not success:
                await update.message.reply_text(
                    "❌ *त्रुटि!*",
                    parse_mode=ParseMode.MARKDOWN
                )
                context.user_data['creating_quiz'] = False
                return
            
            context.user_data['quiz_step'] = 'description'
            await update.message.reply_text(
                f"✅ *टाइटल सेव किया:* '{text}'\n\n"
                "अब *विवरण* भेजें। (/skip से छोड़ें)",
                parse_mode=ParseMode.MARKDOWN
            )
        
        elif step == 'description':
            if text.lower() == '/skip':
                description = "कोई विवरण नहीं"
            else:
                description = text
            
            session.set_description(description)
            context.user_data['quiz_step'] = 'question'
            
            await update.message.reply_text(
                "✅ *विवरण सेव किया*\n\n"
                "अब *पहला सवाल* भेजें।\n\n"
                "⚠️ *चेतावनी:* यह बोट गुमनाम पोल नहीं बना सकता।\n"
                "ग्रुप में यूजर्स को दूसरों के वोट दिखेंगे।",
                parse_mode=ParseMode.MARKDOWN
            )
            session.start_new_question()
        
        elif step == 'question':
            if text.lower() == '/cancel':
                await cancel_quiz_creation(update, context)
                return
            
            session.set_question_text(text)
            context.user_data['quiz_step'] = 'options'
            
            await update.message.reply_text(
                "✅ *सवाल सेव किया*\n\n"
                "अब *4 ऑप्शन* भेजें (नई लाइन में):\n"
                "विकल्प A\nविकल्प B\nविकल्प C\nविकल्प D",
                parse_mode=ParseMode.MARKDOWN
            )
        
        elif step == 'options':
            if text.lower() == '/skip':
                options = ['विकल्प A', 'विकल्प B', 'विकल्प C', 'विकल्प D']
            else:
                options = [line.strip() for line in text.split('\n') if line.strip()]
                if len(options) != 4:
                    await update.message.reply_text(
                        f"❌ *4 ऑप्शन चाहिए!* आपने {len(options)} भेजे।",
                        parse_mode=ParseMode.MARKDOWN
                    )
                    return
            
            session.set_options(options)
            context.user_data['quiz_step'] = 'correct_answer'
            
            buttons = [
                [InlineKeyboardButton(f"✅ विकल्प {i+1}", callback_data=f"correct_{i}")]
                for i in range(4)
            ]
            keyboard = InlineKeyboardMarkup(buttons)
            
            await update.message.reply_text(
                "✅ *ऑप्शन सेव किए*\n\n👇 *सही जवाब चुनें:*",
                parse_mode=ParseMode.MARKDOWN,
                reply_markup=keyboard
            )
    
    @staticmethod
    async def handle_correct_answer_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
        query = update.callback_query
        await query.answer()
        
        user_id = update.effective_user.id
        data = query.data
        
        if data.startswith('correct_'):
            correct_index = int(data.split('_')[1])
            
            session = QuizCreationManager.get_session(user_id)
            if not session:
                await query.edit_message_text("❌ *सेशन नहीं मिला!*", parse_mode=ParseMode.MARKDOWN)
                return
            
            session.set_correct_answer(correct_index)
            context.user_data['quiz_step'] = 'confirm'
            
            await show_quiz_summary(update, context, session)

async def show_quiz_summary(update: Update, context: ContextTypes.DEFAULT_TYPE, session):
    summary = session.get_quiz_summary()
    
    msg = f"📝 *क्विज सारांश*\n{'─' * 30}\n📌 *टाइटल:* {summary['title']}\n📝 *विवरण:* {summary['description']}\n📊 *कुल सवाल:* {summary['total_questions']}\n{'─' * 30}\n\n"
    
    for i, q in enumerate(summary['questions'], 1):
        msg += f"*Q{i}.* {q['question']}\n"
        for j, opt in enumerate(q['options']):
            is_correct = "✅" if j == q['correct_answer'] else "  "
            msg += f"   {is_correct} {j+1}. {opt}\n"
        msg += "\n"
    
    buttons = [
        [InlineKeyboardButton("➕ और सवाल", callback_data="add_more")],
        [InlineKeyboardButton("✅ क्विज पूरी करें", callback_data="finish_quiz")],
        [InlineKeyboardButton("❌ कैंसल", callback_data="cancel_quiz")]
    ]
    keyboard = InlineKeyboardMarkup(buttons)
    
    if update.callback_query:
        await update.callback_query.edit_message_text(msg, parse_mode=ParseMode.MARKDOWN, reply_markup=keyboard)
    else:
        await update.message.reply_text(msg, parse_mode=ParseMode.MARKDOWN, reply_markup=keyboard)

async def handle_quiz_summary_actions(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    user_id = update.effective_user.id
    data = query.data
    
    session = QuizCreationManager.get_session(user_id)
    if not session:
        await query.edit_message_text("❌ *सेशन नहीं मिला!*", parse_mode=ParseMode.MARKDOWN)
        return
    
    if data == "add_more":
        session.start_new_question()
        context.user_data['quiz_step'] = 'question'
        await query.edit_message_text(
            "📝 *नया सवाल*\n\nसवाल का टेक्स्ट भेजें:",
            parse_mode=ParseMode.MARKDOWN
        )
    
    elif data == "finish_quiz":
        summary = session.finish_quiz()
        QuizCreationManager.delete_session(user_id)
        context.user_data['creating_quiz'] = False
        
        share_link = f"https://t.me/your_bot_username?start=quiz_{session.quiz_id}"
        
        await query.edit_message_text(
            f"🎉 *क्विज पूरी हो गई!*\n\n"
            f"📝 *{summary['title']}*\n"
            f"📊 *कुल सवाल:* {summary['total_questions']}\n\n"
            f"🔗 *शेयर करें:* {share_link}",
            parse_mode=ParseMode.MARKDOWN
        )
    
    elif data == "cancel_quiz":
        QuizCreationManager.delete_session(user_id)
        context.user_data['creating_quiz'] = False
        await query.edit_message_text("❌ *कैंसल!*", parse_mode=ParseMode.MARKDOWN)

async def cancel_quiz_creation(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    QuizCreationManager.delete_session(user_id)
    context.user_data['creating_quiz'] = False
    context.user_data['quiz_step'] = None
    
    await update.message.reply_text(
        "❌ *क्विज क्रिएशन कैंसल!*",
        parse_mode=ParseMode.MARKDOWN
    )
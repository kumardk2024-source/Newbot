import logging
import json
import asyncio
from datetime import datetime

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, KeyboardButton, ReplyKeyboardMarkup, WebAppInfo
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ContextTypes, MessageHandler, filters
from telegram.constants import ParseMode

from config import Config
from database import db
from quiz_manager import QuizManager
from pdf_generator import PDFGenerator
from leaderboard import LeaderboardManager
from security import SecurityManager
from admin_handlers import QuizCreationHandlers, handle_quiz_summary_actions, cancel_quiz_creation

logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

pdf_gen = PDFGenerator()
user_sessions = {}

WEBAPP_URL = Config.WEBAPP_URL

# ==================== KEYBOARDS ====================

def get_main_menu_keyboard():
    web_app_button = KeyboardButton(
        text="📝 रजिस्टर करें / Register",
        web_app=WebAppInfo(url=WEBAPP_URL)
    )
    
    buttons = [
        [web_app_button],
        [InlineKeyboardButton("🎯 AI Quiz", callback_data="ai_quiz")],
        [InlineKeyboardButton("📚 NCERT Quiz (6-12)", callback_data="ncert_quiz")],
        [InlineKeyboardButton("✏️ अपनी क्विज बनाएं", callback_data="create_quiz")],
        [InlineKeyboardButton("🏆 लीडरबोर्ड", callback_data="leaderboard")],
        [InlineKeyboardButton("🔧 हेल्प", callback_data="help")]
    ]
    return ReplyKeyboardMarkup(buttons, resize_keyboard=True)

def get_language_keyboard():
    buttons = [
        [InlineKeyboardButton("🇮🇳 हिंदी", callback_data="lang_hindi")],
        [InlineKeyboardButton("🇬🇧 English", callback_data="lang_english")]
    ]
    return InlineKeyboardMarkup(buttons)

def get_subject_keyboard(language='hindi'):
    if language == 'hindi':
        subjects = ['गणित', 'विज्ञान', 'अंग्रेज़ी', 'हिंदी', 'सामाजिक विज्ञान']
    else:
        subjects = ['Mathematics', 'Science', 'English', 'Hindi', 'Social Science']
    
    buttons = [[InlineKeyboardButton(s, callback_data=f"subject_{s}")] for s in subjects]
    buttons.append([InlineKeyboardButton("🔙 वापस", callback_data="back_to_menu")])
    return InlineKeyboardMarkup(buttons)

def get_class_keyboard():
    buttons = [[InlineKeyboardButton(f"Class {i}", callback_data=f"class_{i}")] for i in range(6, 13)]
    buttons.append([InlineKeyboardButton("🔙 वापस", callback_data="back_to_menu")])
    return InlineKeyboardMarkup(buttons)

def get_timer_keyboard():
    timers = [10, 15, 30, 60]
    buttons = [[InlineKeyboardButton(f"{t} सेकंड", callback_data=f"timer_{t}")] for t in timers]
    buttons.append([InlineKeyboardButton("🔙 वापस", callback_data="back_to_menu")])
    return InlineKeyboardMarkup(buttons)

def get_question_count_keyboard():
    counts = [5, 10, 15, 20, 25, 50]
    buttons = [[InlineKeyboardButton(str(c), callback_data=f"qcount_{c}")] for c in counts]
    buttons.append([InlineKeyboardButton("🔙 वापस", callback_data="back_to_menu")])
    return InlineKeyboardMarkup(buttons)

def get_quiz_controls_keyboard():
    buttons = [
        [InlineKeyboardButton("⏸️ पॉज़", callback_data="pause_quiz")],
        [InlineKeyboardButton("⏹️ स्टॉप", callback_data="stop_quiz")]
    ]
    return InlineKeyboardMarkup(buttons)

def get_resume_keyboard():
    return InlineKeyboardMarkup([[InlineKeyboardButton("▶️ रिज्यूम", callback_data="resume_quiz")]])

# ==================== COMMAND HANDLERS ====================

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    user_id = user.id
    
    if db.is_registered(user_id):
        msg = (
            "👋 *नमस्ते!* स्वागत है Edugyan2 Quiz Bot में!\n\n"
            "👇 नीचे से कोई भी ऑप्शन चुनें:"
        )
    else:
        msg = (
            "👋 *नमस्ते!* स्वागत है Edugyan2 Quiz Bot में!\n\n"
            "📝 कृपया पहले *रजिस्टर* करें।\n"
            "नीचे *📝 रजिस्टर करें* बटन पर क्लिक करें।"
        )
    
    keyboard = get_main_menu_keyboard()
    await update.message.reply_text(msg, parse_mode=ParseMode.MARKDOWN, reply_markup=keyboard)

async def handle_webapp_data(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    data = update.message.web_app_data
    
    if not data:
        await update.message.reply_text("❌ डेटा नहीं मिला!")
        return
    
    try:
        user_data = json.loads(data.data)
        
        if user_data.get('action') == 'register':
            full_name = user_data.get('full_name', '').strip()
            mobile = user_data.get('mobile', '').strip()
            state = user_data.get('state', '').strip()
            district = user_data.get('district', '').strip()
            
            if not all([full_name, mobile, state, district]):
                await update.message.reply_text("❌ *सभी फील्ड भरें!*", parse_mode=ParseMode.MARKDOWN)
                return
            
            if not SecurityManager.validate_mobile(mobile):
                await update.message.reply_text("❌ *गलत मोबाइल नंबर!*", parse_mode=ParseMode.MARKDOWN)
                return
            
            if db.is_registered(user_id):
                await update.message.reply_text("ℹ️ *आप पहले से रजिस्टर्ड हैं!*", parse_mode=ParseMode.MARKDOWN)
                return
            
            user = db.register_user(
                user_id=user_id,
                username=update.effective_user.username,
                full_name=full_name,
                mobile=mobile,
                state=state,
                district=district
            )
            
            await update.message.reply_text(
                f"✅ *रजिस्ट्रेशन सफल!* 🎉\n\n"
                f"👤 *नाम:* {full_name}\n"
                f"📱 *मोबाइल:* {mobile}\n"
                f"📍 *राज्य:* {state}\n"
                f"🏙️ *जिला:* {district}\n\n"
                "अब आप सभी क्विज खेल सकते हैं! 🚀",
                parse_mode=ParseMode.MARKDOWN,
                reply_markup=get_main_menu_keyboard()
            )
            
    except Exception as e:
        logger.error(f"WebApp error: {e}")
        await update.message.reply_text(f"❌ *त्रुटि:* {str(e)}", parse_mode=ParseMode.MARKDOWN)

# ==================== QUIZ HANDLERS ====================

async def handle_quiz_selection(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    user_id = update.effective_user.id
    data = query.data
    
    if data == "back_to_menu":
        await show_main_menu(update, user_id)
        return
    
    if data == "ai_quiz":
        context.user_data['quiz_type'] = 'ai'
        await query.edit_message_text("🌐 *भाषा चुनें:*", parse_mode=ParseMode.MARKDOWN, reply_markup=get_language_keyboard())
        return
    
    if data == "ncert_quiz":
        context.user_data['quiz_type'] = 'ncert'
        await query.edit_message_text("🌐 *भाषा चुनें:*", parse_mode=ParseMode.MARKDOWN, reply_markup=get_language_keyboard())
        return
    
    if data.startswith("lang_"):
        language = data.split("_")[1]
        context.user_data['language'] = language
        
        if context.user_data.get('quiz_type') == 'ncert':
            await query.edit_message_text("📚 *कक्षा चुनें:*", parse_mode=ParseMode.MARKDOWN, reply_markup=get_class_keyboard())
        else:
            await query.edit_message_text("📚 *विषय चुनें:*", parse_mode=ParseMode.MARKDOWN, reply_markup=get_subject_keyboard(language))
        return
    
    if data.startswith("class_"):
        class_level = int(data.split("_")[1])
        context.user_data['class_level'] = class_level
        await query.edit_message_text("📚 *विषय चुनें:*", parse_mode=ParseMode.MARKDOWN, reply_markup=get_subject_keyboard(context.user_data.get('language', 'hindi')))
        return
    
    if data.startswith("subject_"):
        subject = data.split("_")[1]
        context.user_data['subject'] = subject
        await query.edit_message_text("🔢 *कितने सवाल?*", parse_mode=ParseMode.MARKDOWN, reply_markup=get_question_count_keyboard())
        return
    
    if data.startswith("qcount_"):
        count = int(data.split("_")[1])
        context.user_data['total_questions'] = count
        await query.edit_message_text("⏱️ *टाइमर चुनें:*", parse_mode=ParseMode.MARKDOWN, reply_markup=get_timer_keyboard())
        return
    
    if data.startswith("timer_"):
        timer = int(data.split("_")[1])
        context.user_data['timer'] = timer
        await start_quiz(update, context)
        return
    
    if data == "create_quiz":
        await QuizCreationHandlers.start_quiz_creation(update, context)
        return
    
    if data == "leaderboard":
        await show_leaderboard(update, context)
        return
    
    if data == "help":
        await query.edit_message_text(
            "🔧 *हेल्प*\n\n"
            "🎯 AI Quiz - AI से जनरेटेड\n"
            "📚 NCERT Quiz - 6-12 कक्षा\n"
            "✏️ अपनी क्विज - खुद बनाएं\n"
            "🏆 लीडरबोर्ड - टॉप 50\n\n"
            "💡 पॉज़/स्टॉप का इस्तेमाल करें",
            parse_mode=ParseMode.MARKDOWN,
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 वापस", callback_data="back_to_menu")]])
        )
        return

async def show_main_menu(update, user_id):
    user = db.get_user(user_id)
    keyboard = get_main_menu_keyboard()
    msg = "👇 नीचे से कोई ऑप्शन चुनें:"
    
    if update.callback_query:
        await update.callback_query.edit_message_text(msg, parse_mode=ParseMode.MARKDOWN, reply_markup=keyboard)
    else:
        await update.message.reply_text(msg, parse_mode=ParseMode.MARKDOWN, reply_markup=keyboard)

async def start_quiz(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    query = update.callback_query
    
    quiz_data = {
        'quiz_type': context.user_data.get('quiz_type'),
        'subject': context.user_data.get('subject'),
        'language': context.user_data.get('language', 'hindi'),
        'class_level': context.user_data.get('class_level', 10),
        'total_questions': context.user_data.get('total_questions', 10),
        'timer': context.user_data.get('timer', 30)
    }
    
    quiz_manager = QuizManager(user_id)
    context.user_data['quiz_manager'] = quiz_manager
    
    await query.edit_message_text("🔄 *सवाल जनरेट हो रहे हैं...*", parse_mode=ParseMode.MARKDOWN)
    
    try:
        questions = await quiz_manager.initialize_quiz(
            quiz_type=quiz_data['quiz_type'],
            subject=quiz_data['subject'],
            language=quiz_data['language'],
            class_level=quiz_data['class_level'],
            total_questions=quiz_data['total_questions'],
            timer=quiz_data['timer']
        )
        
        if not questions:
            await query.edit_message_text("❌ *सवाल नहीं आए!*", parse_mode=ParseMode.MARKDOWN)
            return
        
        await show_question(update, context)
        
    except Exception as e:
        logger.error(f"Quiz start error: {e}")
        await query.edit_message_text(f"❌ *त्रुटि:* {str(e)}", parse_mode=ParseMode.MARKDOWN)

async def show_question(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    quiz_manager = context.user_data.get('quiz_manager')
    
    if not quiz_manager:
        return
    
    question_data = quiz_manager.get_current_question()
    
    if not question_data:
        await show_quiz_result(update, context)
        return
    
    timer = quiz_manager.session.timer_seconds if quiz_manager.session else 30
    context.user_data['question_start_time'] = datetime.now()
    
    option_buttons = []
    for idx, option in enumerate(question_data['options']):
        label = f"{['A', 'B', 'C', 'D'][idx]}. {option}"
        option_buttons.append([InlineKeyboardButton(label, callback_data=f"ans_{idx}")])
    
    control_buttons = get_quiz_controls_keyboard()
    keyboard = option_buttons + control_buttons.keyboard
    
    score_data = quiz_manager.get_score_data()
    score_text = f"📝 *स्कोर:* {score_data['score'] if score_data else 0}"
    
    msg = (
        f"❓ *Q{question_data['index']}/{question_data['total']}*\n\n"
        f"{question_data['question']}\n\n"
        f"⏱️ *टाइमर:* {timer} सेकंड\n"
        f"{score_text}"
    )
    
    if update.callback_query:
        await update.callback_query.edit_message_text(
            msg, parse_mode=ParseMode.MARKDOWN, reply_markup=InlineKeyboardMarkup(keyboard)
        )
    else:
        await update.message.reply_text(
            msg, parse_mode=ParseMode.MARKDOWN, reply_markup=InlineKeyboardMarkup(keyboard)
        )
    
    if timer > 0:
        asyncio.create_task(start_timer(update, context, timer))

async def start_timer(update: Update, context: ContextTypes.DEFAULT_TYPE, duration):
    await asyncio.sleep(duration)
    quiz_manager = context.user_data.get('quiz_manager')
    if quiz_manager and quiz_manager.get_current_question():
        await auto_skip_question(update, context)

async def auto_skip_question(update: Update, context: ContextTypes.DEFAULT_TYPE):
    quiz_manager = context.user_data.get('quiz_manager')
    if not quiz_manager:
        return
    
    quiz_manager.save_answer(-1, False, quiz_manager.session.timer_seconds)
    await show_question(update, context)

async def handle_answer(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    user_id = update.effective_user.id
    data = query.data
    
    if data == "pause_quiz":
        quiz_manager = context.user_data.get('quiz_manager')
        if quiz_manager:
            quiz_manager.pause_quiz()
            await query.edit_message_text(
                "⏸️ *पॉज़ किया!*", parse_mode=ParseMode.MARKDOWN, reply_markup=get_resume_keyboard()
            )
        return
    
    if data == "resume_quiz":
        quiz_manager = context.user_data.get('quiz_manager')
        if quiz_manager:
            quiz_manager.resume_quiz()
            await show_question(update, context)
        return
    
    if data == "stop_quiz":
        quiz_manager = context.user_data.get('quiz_manager')
        if quiz_manager:
            quiz_manager.stop_quiz()
            await query.edit_message_text("⏹️ *स्टॉप किया!* /result से रिजल्ट देखें।", parse_mode=ParseMode.MARKDOWN)
            context.user_data['quiz_stopped'] = True
        return
    
    if data.startswith("ans_"):
        selected = int(data.split("_")[1])
        quiz_manager = context.user_data.get('quiz_manager')
        
        if not quiz_manager:
            return
        
        start_time = context.user_data.get('question_start_time', datetime.now())
        time_taken = (datetime.now() - start_time).seconds
        
        is_correct = quiz_manager.check_answer(selected)
        quiz_manager.save_answer(selected, is_correct, time_taken)
        
        q = quiz_manager.questions[quiz_manager.current_question_index - 1]
        feedback = "✅ *सही!* 🎉" if is_correct else f"❌ *गलत!*\nसही था: {q.get('options', [])[q.get('correct', 0)]}"
        
        if q.get('explanation'):
            feedback += f"\n\n📖 {q.get('explanation')}"
        
        await query.edit_message_text(f"{feedback}\n\n⏳ अगला...", parse_mode=ParseMode.MARKDOWN)
        await asyncio.sleep(1.5)
        await show_question(update, context)

async def show_quiz_result(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    quiz_manager = context.user_data.get('quiz_manager')
    
    if not quiz_manager:
        return
    
    score_data = quiz_manager.complete_quiz()
    if not score_data:
        return
    
    user = db.get_user(user_id)
    entries = db.session.query(Leaderboard).filter_by(quiz_id=quiz_manager.session.session_id).count()
    rank = entries + 1
    
    db.save_leaderboard_entry(
        user_id=user_id,
        quiz_id=quiz_manager.session.session_id,
        quiz_type=quiz_manager.session.quiz_type,
        score=score_data['score'],
        total=score_data['total'],
        correct=score_data['correct'],
        wrong=score_data['wrong'],
        skipped=score_data['skipped'],
        percentage=score_data['percentage'],
        rank=rank
    )
    
    msg = (
        f"🏁 *क्विज पूरी!*\n\n"
        f"✅ *सही:* {score_data['correct']}\n"
        f"❌ *गलत:* {score_data['wrong']}\n"
        f"⬜ *छोड़े:* {score_data['skipped']}\n"
        f"⭐ *अंक:* {score_data['score']}/{score_data['total']}\n"
        f"🎯 *प्रतिशत:* {score_data['percentage']:.1f}%\n"
        f"🏆 *रैंक:* #{rank}"
    )
    
    buttons = [
        [InlineKeyboardButton("📄 PDF", callback_data="download_pdf")],
        [InlineKeyboardButton("🏆 लीडरबोर्ड", callback_data="view_leaderboard")],
        [InlineKeyboardButton("🔄 नई क्विज", callback_data="new_quiz")]
    ]
    keyboard = InlineKeyboardMarkup(buttons)
    
    if update.callback_query:
        await update.callback_query.edit_message_text(msg, parse_mode=ParseMode.MARKDOWN, reply_markup=keyboard)
    else:
        await update.message.reply_text(msg, parse_mode=ParseMode.MARKDOWN, reply_markup=keyboard)

async def handle_result_actions(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    data = query.data
    
    if data == "download_pdf":
        await generate_and_send_pdf(update, context)
    elif data == "view_leaderboard":
        await show_leaderboard(update, context)
    elif data == "new_quiz":
        context.user_data.clear()
        await show_main_menu(update, update.effective_user.id)

async def generate_and_send_pdf(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    user_id = update.effective_user.id
    
    await query.edit_message_text("📄 *PDF जनरेट हो रही है...*", parse_mode=ParseMode.MARKDOWN)
    
    try:
        quiz_manager = context.user_data.get('quiz_manager')
        if not quiz_manager:
            await query.edit_message_text("❌ डेटा नहीं मिला!")
            return
        
        user = db.get_user(user_id)
        if not user:
            await query.edit_message_text("❌ यूजर नहीं मिला!")
            return
        
        session = quiz_manager.session
        quiz_data = {
            'subject': session.subject,
            'class_level': session.class_level,
            'language': session.language,
            'total_questions': session.total_questions
        }
        
        answers = db.get_session_answers(session.session_id)
        answers_data = []
        for ans in answers:
            answers_data.append({
                'question_text': ans.question_text,
                'option_a': ans.option_a,
                'option_b': ans.option_b,
                'option_c': ans.option_c,
                'option_d': ans.option_d,
                'correct_answer': ans.correct_answer,
                'selected_option': ans.selected_option,
                'is_correct': ans.is_correct,
                'explanation': ans.explanation
            })
        
        score_data = quiz_manager.get_score_data()
        if not score_data:
            score_data = {'score': 0, 'total': session.total_questions, 'correct': 0, 'wrong': 0, 'skipped': session.total_questions, 'percentage': 0}
        
        user_data = {
            'full_name': user.full_name,
            'state': user.state,
            'district': user.district,
            'mobile': user.mobile
        }
        
        pdf_bytes = pdf_gen.generate_report(user_data, quiz_data, answers_data, score_data)
        
        filename = f"quiz_report_{user_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
        
        await context.bot.send_document(
            chat_id=update.effective_chat.id,
            document=pdf_bytes,
            filename=filename,
            caption="📊 *आपकी क्विज रिपोर्ट*",
            parse_mode=ParseMode.MARKDOWN
        )
        
        await query.edit_message_text("✅ *PDF भेज दी गई!*", parse_mode=ParseMode.MARKDOWN)
        
    except Exception as e:
        logger.error(f"PDF error: {e}")
        await query.edit_message_text(f"❌ *त्रुटि:* {str(e)}", parse_mode=ParseMode.MARKDOWN)

async def show_leaderboard(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    
    quiz_manager = context.user_data.get('quiz_manager')
    quiz_id = quiz_manager.session.session_id if quiz_manager else None
    
    leaderboard = LeaderboardManager.get_leaderboard(quiz_id=quiz_id, limit=50)
    
    if not leaderboard:
        msg = "🏆 *लीडरबोर्ड*\n\nअभी तक कोई डेटा नहीं है!"
    else:
        msg = "🏆 *लीडरबोर्ड (टॉप 50)*\n\n"
        for item in leaderboard:
            rank_emoji = "🥇" if item['rank'] == 1 else "🥈" if item['rank'] == 2 else "🥉" if item['rank'] == 3 else f"#{item['rank']}"
            msg += f"{rank_emoji} *{item['full_name']}* - {item['percentage']:.1f}% ({item['score']}/{item['total']})\n"
            msg += f"   📍 {item['state']}\n\n"
    
    buttons = [[InlineKeyboardButton("🔙 वापस", callback_data="back_to_menu")]]
    keyboard = InlineKeyboardMarkup(buttons)
    
    await query.edit_message_text(msg, parse_mode=ParseMode.MARKDOWN, reply_markup=keyboard)

# ==================== MAIN ====================

async def handle_button(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    data = query.data
    
    if data.startswith("ans_") or data in ["pause_quiz", "resume_quiz", "stop_quiz"]:
        await handle_answer(update, context)
        return
    
    if data in ["download_pdf", "view_leaderboard", "new_quiz"]:
        await handle_result_actions(update, context)
        return
    
    if data in ["add_more", "finish_quiz", "cancel_quiz"]:
        await handle_quiz_summary_actions(update, context)
        return
    
    if data.startswith("correct_") or data == "back_to_options":
        await QuizCreationHandlers.handle_correct_answer_callback(update, context)
        return
    
    await handle_quiz_selection(update, context)

def main():
    app = Application.builder().token(Config.BOT_TOKEN).build()
    
    # Commands
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("create", QuizCreationHandlers.start_quiz_creation))
    app.add_handler(CommandHandler("cancel", cancel_quiz_creation))
    app.add_handler(CommandHandler("help", lambda u, c: u.message.reply_text("🔧 /start से शुरू करें")))
    
    # WebApp Data
    app.add_handler(MessageHandler(filters.StatusUpdate.WEB_APP_DATA, handle_webapp_data))
    
    # Quiz Creation Messages
    app.add_handler(MessageHandler(
        filters.TEXT & ~filters.COMMAND,
        QuizCreationHandlers.handle_quiz_creation
    ))
    
    # Buttons
    app.add_handler(CallbackQueryHandler(handle_button))
    
    logger.info("🤖 Edugyan2 Quiz Bot शुरू हो रहा है...")
    app.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == "__main__":
    main()
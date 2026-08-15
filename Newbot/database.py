from models import Session, User, QuizSession, UserAnswer, Leaderboard, UserCreatedQuiz, UserQuizQuestion
from datetime import datetime
from sqlalchemy import desc, func

db_session = Session()

class DatabaseManager:
    def __init__(self):
        self.session = db_session
    
    # ---------- यूजर ऑपरेशंस ----------
    def register_user(self, user_id, username, full_name, mobile, state, district):
        user = User(
            user_id=user_id,
            username=username,
            full_name=full_name,
            mobile=mobile,
            state=state,
            district=district
        )
        self.session.add(user)
        self.session.commit()
        return user
    
    def get_user(self, user_id):
        return self.session.query(User).filter_by(user_id=user_id).first()
    
    def is_registered(self, user_id):
        return self.get_user(user_id) is not None
    
    def get_all_users(self, limit=100):
        return self.session.query(User).limit(limit).all()
    
    # ---------- क्विज सेशन ----------
    def create_quiz_session(self, user_id, quiz_type, subject, language, class_level, total_questions, timer_seconds):
        session = QuizSession(
            user_id=user_id,
            quiz_type=quiz_type,
            subject=subject,
            language=language,
            class_level=class_level,
            total_questions=total_questions,
            timer_seconds=timer_seconds,
            status='active'
        )
        self.session.add(session)
        self.session.commit()
        return session
    
    def get_active_session(self, user_id):
        return self.session.query(QuizSession).filter_by(
            user_id=user_id,
            status='active'
        ).first()
    
    def update_session_status(self, session_id, status):
        session = self.session.query(QuizSession).filter_by(session_id=session_id).first()
        if session:
            session.status = status
            if status in ['completed', 'stopped']:
                session.end_time = datetime.now()
            self.session.commit()
            return session
        return None
    
    def update_session_score(self, session_id, score):
        session = self.session.query(QuizSession).filter_by(session_id=session_id).first()
        if session:
            session.score = score
            self.session.commit()
            return session
        return None
    
    # ---------- जवाब स्टोर करना ----------
    def save_answer(self, session_id, question_data, selected_option, is_correct, time_taken, explanation=''):
        answer = UserAnswer(
            session_id=session_id,
            question_text=question_data.get('question', ''),
            option_a=question_data.get('options', [''])[0] if len(question_data.get('options', [])) > 0 else '',
            option_b=question_data.get('options', [''])[1] if len(question_data.get('options', [])) > 1 else '',
            option_c=question_data.get('options', [''])[2] if len(question_data.get('options', [])) > 2 else '',
            option_d=question_data.get('options', [''])[3] if len(question_data.get('options', [])) > 3 else '',
            correct_answer=question_data.get('correct', 0),
            selected_option=selected_option,
            is_correct=is_correct,
            time_taken=time_taken,
            explanation=explanation
        )
        self.session.add(answer)
        self.session.commit()
        return answer
    
    def get_session_answers(self, session_id):
        return self.session.query(UserAnswer).filter_by(session_id=session_id).all()
    
    # ---------- लीडरबोर्ड ----------
    def save_leaderboard_entry(self, user_id, quiz_id, quiz_type, score, total, correct, wrong, skipped, percentage, rank):
        entry = Leaderboard(
            user_id=user_id,
            quiz_id=quiz_id,
            quiz_type=quiz_type,
            score=score,
            total_questions=total,
            correct_answers=correct,
            wrong_answers=wrong,
            skipped_answers=skipped,
            percentage=percentage,
            rank=rank
        )
        self.session.add(entry)
        self.session.commit()
        return entry
    
    def get_leaderboard(self, quiz_id=None, limit=50):
        query = self.session.query(Leaderboard).order_by(desc(Leaderboard.percentage))
        if quiz_id:
            query = query.filter_by(quiz_id=quiz_id)
        return query.limit(limit).all()
    
    def get_user_rank(self, user_id, quiz_id):
        entry = self.session.query(Leaderboard).filter_by(
            user_id=user_id,
            quiz_id=quiz_id
        ).first()
        return entry.rank if entry else None
    
    # ---------- यूजर क्विज ----------
    def create_user_quiz(self, creator_user_id, title, description='', subject='Custom', language='hindi'):
        import random
        import string
        share_code = ''.join(random.choices(string.ascii_uppercase + string.digits, k=6))
        
        quiz = UserCreatedQuiz(
            creator_user_id=creator_user_id,
            quiz_title=title,
            description=description,
            subject=subject,
            language=language,
            share_code=share_code
        )
        self.session.add(quiz)
        self.session.commit()
        return quiz
    
    def add_question_to_user_quiz(self, quiz_id, question, options, correct_answer, question_number, media_type=None, media_id=None):
        q = UserQuizQuestion(
            quiz_id=quiz_id,
            question=question,
            option_a=options[0] if len(options) > 0 else '',
            option_b=options[1] if len(options) > 1 else '',
            option_c=options[2] if len(options) > 2 else '',
            option_d=options[3] if len(options) > 3 else '',
            correct_answer=correct_answer,
            question_number=question_number,
            media_type=media_type,
            media_id=media_id
        )
        self.session.add(q)
        self.session.commit()
        
        # क्विज में कुल सवाल अपडेट करें
        quiz = self.get_user_quiz(quiz_id)
        if quiz:
            quiz.total_questions = self.session.query(UserQuizQuestion).filter_by(quiz_id=quiz_id).count()
            self.session.commit()
        
        return q
    
    def get_user_quiz(self, quiz_id):
        return self.session.query(UserCreatedQuiz).filter_by(quiz_id=quiz_id).first()
    
    def get_user_quiz_questions(self, quiz_id):
        return self.session.query(UserQuizQuestion).filter_by(quiz_id=quiz_id).order_by(UserQuizQuestion.question_number).all()
    
    def get_all_user_quizzes(self, limit=50):
        return self.session.query(UserCreatedQuiz).order_by(desc(UserCreatedQuiz.created_at)).limit(limit).all()

db = DatabaseManager()
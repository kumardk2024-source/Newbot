import logging
from typing import Dict, List, Optional
from datetime import datetime
from database import db

logger = logging.getLogger(__name__)

class QuizCreationState:
    TITLE = 'title'
    DESCRIPTION = 'description'
    QUESTION = 'question'
    OPTIONS = 'options'
    CORRECT_ANSWER = 'correct_answer'
    CONFIRM = 'confirm'
    COMPLETE = 'complete'

class QuizCreator:
    def __init__(self, user_id: int):
        self.user_id = user_id
        self.quiz_id = None
        self.title = None
        self.description = None
        self.questions = []
        self.current_question = None
        self.current_step = QuizCreationState.TITLE
        self.temp_data = {}
        self.created_at = datetime.now()
        
    def start_creation(self, title: str) -> bool:
        try:
            quiz = db.create_user_quiz(
                creator_user_id=self.user_id,
                quiz_title=title
            )
            self.quiz_id = quiz.quiz_id
            self.title = title
            self.current_step = QuizCreationState.DESCRIPTION
            return True
        except Exception as e:
            logger.error(f"Quiz creation error: {e}")
            return False
    
    def set_description(self, description: str):
        self.description = description
        self.current_step = QuizCreationState.QUESTION
        
    def start_new_question(self):
        self.current_question = {
            'question': '',
            'options': ['', '', '', ''],
            'correct_answer': -1,
            'media': None
        }
        self.current_step = QuizCreationState.QUESTION
        
    def set_question_text(self, question_text: str):
        if self.current_question:
            self.current_question['question'] = question_text
            self.current_step = QuizCreationState.OPTIONS
            
    def set_options(self, options: List[str]):
        if self.current_question and len(options) == 4:
            self.current_question['options'] = options
            self.current_step = QuizCreationState.CORRECT_ANSWER
            
    def set_correct_answer(self, correct_index: int):
        if self.current_question and 0 <= correct_index <= 3:
            self.current_question['correct_answer'] = correct_index
            self.save_current_question()
            self.current_step = QuizCreationState.CONFIRM
            
    def save_current_question(self):
        if not self.current_question or self.quiz_id is None:
            return False
            
        try:
            q = self.current_question
            question = db.add_question_to_user_quiz(
                quiz_id=self.quiz_id,
                question=q['question'],
                options=q['options'],
                correct_answer=q['correct_answer'],
                question_number=len(self.questions) + 1
            )
            self.questions.append(q.copy())
            return True
        except Exception as e:
            logger.error(f"Save question error: {e}")
            return False
    
    def get_quiz_summary(self):
        return {
            'title': self.title,
            'description': self.description,
            'total_questions': len(self.questions),
            'questions': self.questions,
            'quiz_id': self.quiz_id,
            'created_at': self.created_at
        }
    
    def finish_quiz(self):
        self.current_step = QuizCreationState.COMPLETE
        quiz = db.get_user_quiz(self.quiz_id)
        if quiz:
            quiz.is_published = True
            db.session.commit()
        return self.get_quiz_summary()

class QuizCreationManager:
    _sessions: Dict[int, QuizCreator] = {}
    
    @classmethod
    def get_session(cls, user_id: int):
        return cls._sessions.get(user_id)
    
    @classmethod
    def create_session(cls, user_id: int):
        session = QuizCreator(user_id)
        cls._sessions[user_id] = session
        return session
    
    @classmethod
    def delete_session(cls, user_id: int):
        if user_id in cls._sessions:
            del cls._sessions[user_id]
    
    @classmethod
    def get_or_create_session(cls, user_id: int):
        session = cls.get_session(user_id)
        if not session:
            session = cls.create_session(user_id)
        return session
from sqlalchemy import create_engine, Column, Integer, String, Boolean, DateTime, Float, Text, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
from datetime import datetime
from config import Config

Base = declarative_base()
engine = create_engine(Config.DATABASE_URL)
Session = sessionmaker(bind=engine)

class User(Base):
    __tablename__ = 'users'
    
    user_id = Column(Integer, primary_key=True)
    username = Column(String(100))
    full_name = Column(String(200))
    mobile = Column(String(15))
    state = Column(String(100))
    district = Column(String(100))
    registered_at = Column(DateTime, default=datetime.now)
    is_active = Column(Boolean, default=True)
    
    quiz_sessions = relationship("QuizSession", back_populates="user")
    leaderboard_entries = relationship("Leaderboard", back_populates="user")
    created_quizzes = relationship("UserCreatedQuiz", back_populates="creator")

class QuizSession(Base):
    __tablename__ = 'quiz_sessions'
    
    session_id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey('users.user_id'))
    quiz_type = Column(String(20))
    subject = Column(String(50))
    language = Column(String(10))
    class_level = Column(Integer)
    total_questions = Column(Integer)
    timer_seconds = Column(Integer)
    start_time = Column(DateTime, default=datetime.now)
    end_time = Column(DateTime)
    status = Column(String(20), default='active')
    score = Column(Integer, default=0)
    
    user = relationship("User", back_populates="quiz_sessions")
    answers = relationship("UserAnswer", back_populates="session")

class UserAnswer(Base):
    __tablename__ = 'user_answers'
    
    id = Column(Integer, primary_key=True)
    session_id = Column(Integer, ForeignKey('quiz_sessions.session_id'))
    question_text = Column(Text)
    option_a = Column(String(500))
    option_b = Column(String(500))
    option_c = Column(String(500))
    option_d = Column(String(500))
    correct_answer = Column(Integer)
    selected_option = Column(Integer)
    is_correct = Column(Boolean)
    time_taken = Column(Integer)
    explanation = Column(Text)
    
    session = relationship("QuizSession", back_populates="answers")

class UserCreatedQuiz(Base):
    __tablename__ = 'user_created_quizzes'
    
    quiz_id = Column(Integer, primary_key=True)
    creator_user_id = Column(Integer, ForeignKey('users.user_id'))
    quiz_title = Column(String(200))
    description = Column(Text)
    subject = Column(String(50))
    language = Column(String(10))
    total_questions = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.now)
    is_published = Column(Boolean, default=False)
    share_code = Column(String(20))
    
    creator = relationship("User", back_populates="created_quizzes")
    questions = relationship("UserQuizQuestion", back_populates="quiz")

class UserQuizQuestion(Base):
    __tablename__ = 'user_quiz_questions'
    
    id = Column(Integer, primary_key=True)
    quiz_id = Column(Integer, ForeignKey('user_created_quizzes.quiz_id'))
    question = Column(Text)
    option_a = Column(String(500))
    option_b = Column(String(500))
    option_c = Column(String(500))
    option_d = Column(String(500))
    correct_answer = Column(Integer)
    question_number = Column(Integer)
    media_type = Column(String(20))
    media_id = Column(String(100))
    
    quiz = relationship("UserCreatedQuiz", back_populates="questions")

class Leaderboard(Base):
    __tablename__ = 'leaderboard'
    
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey('users.user_id'))
    quiz_id = Column(Integer)
    quiz_type = Column(String(20))
    score = Column(Integer)
    total_questions = Column(Integer)
    correct_answers = Column(Integer)
    wrong_answers = Column(Integer)
    skipped_answers = Column(Integer)
    percentage = Column(Float)
    rank = Column(Integer)
    created_at = Column(DateTime, default=datetime.now)
    
    user = relationship("User", back_populates="leaderboard_entries")

Base.metadata.create_all(engine)
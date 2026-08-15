import asyncio
from datetime import datetime
from database import db
from gemini_ai import GeminiAI

class QuizManager:
    def __init__(self, user_id):
        self.user_id = user_id
        self.session = None
        self.questions = []
        self.current_question_index = 0
        self.answers = []
        self.question_start_time = None
        self.is_paused = False
        
    async def initialize_quiz(self, quiz_type, subject, language, class_level, total_questions, timer):
        """क्विज इनिशियलाइज़ करें"""
        
        self.session = db.create_quiz_session(
            user_id=self.user_id,
            quiz_type=quiz_type,
            subject=subject,
            language=language,
            class_level=class_level,
            total_questions=total_questions,
            timer_seconds=timer
        )
        
        if quiz_type == 'ncert':
            self.questions = await GeminiAI.generate_ncert_questions(
                subject, class_level, language, total_questions
            )
        else:
            self.questions = await GeminiAI.generate_ai_quiz_questions(
                subject, language, total_questions
            )
        
        self.current_question_index = 0
        self.answers = []
        return self.questions
    
    def get_current_question(self):
        """मौजूदा सवाल लौटाएं"""
        if self.current_question_index < len(self.questions):
            q = self.questions[self.current_question_index]
            return {
                'index': self.current_question_index + 1,
                'total': len(self.questions),
                'question': q.get('question', ''),
                'options': q.get('options', []),
                'correct': q.get('correct', 0),
                'explanation': q.get('explanation', '')
            }
        return None
    
    def check_answer(self, selected_option):
        """जवाब चेक करें"""
        if self.current_question_index < len(self.questions):
            q = self.questions[self.current_question_index]
            return selected_option == q.get('correct', -1)
        return False
    
    def save_answer(self, selected_option, is_correct, time_taken):
        """जवाब सेव करें"""
        if self.current_question_index >= len(self.questions):
            return True
            
        q = self.questions[self.current_question_index]
        answer_data = {
            'question': q.get('question', ''),
            'options': q.get('options', []),
            'correct': q.get('correct', 0)
        }
        
        db.save_answer(
            session_id=self.session.session_id,
            question_data=answer_data,
            selected_option=selected_option,
            is_correct=is_correct,
            time_taken=time_taken,
            explanation=q.get('explanation', '')
        )
        
        self.answers.append({
            'question_text': q.get('question', ''),
            'option_a': q.get('options', [])[0] if len(q.get('options', [])) > 0 else '',
            'option_b': q.get('options', [])[1] if len(q.get('options', [])) > 1 else '',
            'option_c': q.get('options', [])[2] if len(q.get('options', [])) > 2 else '',
            'option_d': q.get('options', [])[3] if len(q.get('options', [])) > 3 else '',
            'correct_answer': q.get('correct', 0),
            'selected_option': selected_option,
            'is_correct': is_correct,
            'time_taken': time_taken,
            'explanation': q.get('explanation', '')
        })
        
        self.current_question_index += 1
        
        # स्कोर अपडेट करें
        correct_count = sum(1 for a in self.answers if a.get('is_correct', False))
        db.update_session_score(self.session.session_id, correct_count)
        
        return self.current_question_index >= len(self.questions)
    
    def complete_quiz(self):
        """क्विज पूरी करें"""
        if self.session:
            db.update_session_status(self.session.session_id, 'completed')
            
            correct = sum(1 for a in self.answers if a.get('is_correct', False))
            wrong = len(self.answers) - correct
            skipped = self.session.total_questions - len(self.answers)
            
            return {
                'score': correct,
                'total': self.session.total_questions,
                'correct': correct,
                'wrong': wrong,
                'skipped': skipped,
                'percentage': (correct / self.session.total_questions * 100) if self.session.total_questions > 0 else 0
            }
        return None
    
    def pause_quiz(self):
        """क्विज पॉज़ करें"""
        if self.session:
            db.update_session_status(self.session.session_id, 'paused')
            self.is_paused = True
            return True
        return False
    
    def resume_quiz(self):
        """क्विज रिज्यूम करें"""
        if self.session and self.is_paused:
            db.update_session_status(self.session.session_id, 'active')
            self.is_paused = False
            return True
        return False
    
    def stop_quiz(self):
        """क्विज स्टॉप करें"""
        if self.session:
            db.update_session_status(self.session.session_id, 'stopped')
            return True
        return False
    
    def get_score_data(self):
        """स्कोर डेटा लौटाएं"""
        if not self.answers:
            return None
        
        correct = sum(1 for a in self.answers if a.get('is_correct', False))
        wrong = len(self.answers) - correct
        skipped = self.session.total_questions - len(self.answers)
        
        return {
            'score': correct,
            'total': self.session.total_questions,
            'correct': correct,
            'wrong': wrong,
            'skipped': skipped,
            'percentage': (correct / self.session.total_questions * 100) if self.session.total_questions > 0 else 0
        }
from database import db
from models import Leaderboard, User
from sqlalchemy import desc

class LeaderboardManager:
    
    @staticmethod
    def get_leaderboard(quiz_id=None, limit=50):
        query = db.session.query(
            Leaderboard,
            User
        ).join(User, Leaderboard.user_id == User.user_id)
        
        if quiz_id:
            query = query.filter(Leaderboard.quiz_id == quiz_id)
        
        query = query.order_by(
            desc(Leaderboard.percentage),
            desc(Leaderboard.correct_answers)
        ).limit(limit)
        
        results = []
        for entry, user in query.all():
            results.append({
                'rank': entry.rank,
                'username': user.username if user else 'Unknown',
                'full_name': user.full_name if user else 'Unknown',
                'state': user.state if user else 'Unknown',
                'score': entry.score,
                'total': entry.total_questions,
                'percentage': entry.percentage,
                'correct': entry.correct_answers,
                'wrong': entry.wrong_answers
            })
        
        return results
    
    @staticmethod
    def get_user_rank(user_id, quiz_id):
        entry = db.session.query(Leaderboard).filter_by(
            user_id=user_id,
            quiz_id=quiz_id
        ).first()
        return entry.rank if entry else None
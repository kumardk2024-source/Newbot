import random
import string
from datetime import datetime

def generate_share_code(length=6):
    """शेयर कोड जनरेट करें"""
    return ''.join(random.choices(string.ascii_uppercase + string.digits, k=length))

def format_time(seconds):
    """सेकंड को मिनट:सेकंड में बदलें"""
    minutes = seconds // 60
    remaining_seconds = seconds % 60
    return f"{minutes:02d}:{remaining_seconds:02d}"

def calculate_percentage(score, total):
    """प्रतिशत कैलकुलेट करें"""
    if total == 0:
        return 0
    return round((score / total) * 100, 2)

def get_rank_emoji(rank):
    """रैंक के हिसाब से इमोजी दें"""
    if rank == 1:
        return "🥇"
    elif rank == 2:
        return "🥈"
    elif rank == 3:
        return "🥉"
    else:
        return f"#{rank}"
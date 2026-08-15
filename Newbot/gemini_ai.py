import google.generativeai as genai
import json
import re
from config import Config

genai.configure(api_key=Config.GOOGLE_API_KEY)
model = genai.GenerativeModel('gemini-pro')

class GeminiAI:
    @staticmethod
    async def generate_ncert_questions(subject, class_level, language, num_questions=10):
        """NCERT 6-12 के आधार पर सवाल जनरेट करें"""
        
        lang_text = "Hindi" if language == 'hindi' else 'English'
        
        prompt = f"""
        Generate {num_questions} multiple choice questions based on NCERT curriculum for Class {class_level} {subject} in {lang_text} language.
        
        Each question should follow this JSON format exactly:
        {{
            "questions": [
                {{
                    "question": "Question text here",
                    "options": ["A option", "B option", "C option", "D option"],
                    "correct": 0,
                    "explanation": "Brief explanation why this is correct"
                }}
            ]
        }}
        
        Important rules:
        1. correct should be 0, 1, 2, or 3 (index of correct option)
        2. Questions should be age-appropriate for Class {class_level}
        3. Cover different chapters of {subject}
        4. Mix of easy, medium, and hard questions
        5. Provide accurate NCERT-based answers
        
        Return ONLY the JSON, no additional text.
        """
        
        try:
            response = model.generate_content(prompt)
            json_text = response.text
            json_text = re.sub(r'```json\s*', '', json_text)
            json_text = re.sub(r'```\s*', '', json_text)
            json_text = json_text.strip()
            
            data = json.loads(json_text)
            return data.get('questions', [])
            
        except Exception as e:
            print(f"Gemini API Error: {e}")
            return GeminiAI._get_fallback_questions(subject, class_level, language, num_questions)
    
    @staticmethod
    async def generate_ai_quiz_questions(subject, language, num_questions=10, difficulty='medium'):
        """AI जनरेटेड क्विज सवाल"""
        
        lang_text = "Hindi" if language == 'hindi' else 'English'
        
        prompt = f"""
        Generate {num_questions} {difficulty} difficulty multiple choice questions about {subject} in {lang_text} language.
        
        These are general knowledge questions, not necessarily NCERT-based.
        
        Format:
        {{
            "questions": [
                {{
                    "question": "Question text",
                    "options": ["Option A", "Option B", "Option C", "Option D"],
                    "correct": 0,
                    "explanation": "Brief explanation"
                }}
            ]
        }}
        
        Return ONLY the JSON.
        """
        
        try:
            response = model.generate_content(prompt)
            json_text = response.text
            json_text = re.sub(r'```json\s*', '', json_text)
            json_text = re.sub(r'```\s*', '', json_text)
            json_text = json_text.strip()
            
            data = json.loads(json_text)
            return data.get('questions', [])
            
        except Exception as e:
            print(f"Gemini API Error: {e}")
            return GeminiAI._get_fallback_questions(subject, 10, language, num_questions)
    
    @staticmethod
    def _get_fallback_questions(subject, class_level, language, num_questions):
        """फॉलबैक सवाल"""
        fallback = []
        for i in range(min(num_questions, 5)):
            fallback.append({
                'question': f'सैंपल सवाल {i+1}: {subject} के बारे में?',
                'options': ['विकल्प A', 'विकल्प B', 'विकल्प C', 'विकल्प D'],
                'correct': i % 4,
                'explanation': f'यह {subject} का बेसिक सवाल है।'
            })
        return fallback
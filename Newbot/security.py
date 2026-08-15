from cryptography.fernet import Fernet
import base64
import hashlib
import os
import re
from config import Config

class SecurityManager:
    
    @staticmethod
    def get_cipher():
        """एन्क्रिप्शन साइफर प्राप्त करें"""
        key = Config.ENCRYPTION_KEY
        if not key:
            key = base64.urlsafe_b64encode(os.urandom(32)).decode()
            print(f"⚠️ नई एन्क्रिप्शन की जनरेट की गई: {key}")
            print("कृपया इसे .env में ENCRYPTION_KEY= के साथ सेट करें")
        return Fernet(key.encode() if isinstance(key, str) else key)
    
    @staticmethod
    def encrypt_data(data):
        """डेटा एन्क्रिप्ट करें"""
        cipher = SecurityManager.get_cipher()
        return cipher.encrypt(data.encode()).decode()
    
    @staticmethod
    def decrypt_data(encrypted_data):
        """डेटा डिक्रिप्ट करें"""
        cipher = SecurityManager.get_cipher()
        return cipher.decrypt(encrypted_data.encode()).decode()
    
    @staticmethod
    def hash_mobile(mobile):
        """मोबाइल नंबर हैश करें"""
        return hashlib.sha256(mobile.encode()).hexdigest()
    
    @staticmethod
    def validate_mobile(mobile):
        """मोबाइल नंबर वैलिडेशन"""
        pattern = r'^[6-9]\d{9}$'
        return re.match(pattern, mobile) is not None
    
    @staticmethod
    def sanitize_input(text):
        """इनपुट सैनिटाइज़ करें"""
        return re.sub(r'[^a-zA-Z0-9\s\-_.]', '', text)
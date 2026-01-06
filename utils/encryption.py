import base64
import hashlib
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from config import settings
from typing import Union, Dict, Any
from shared_logging import get_service_logger

logger = get_service_logger("auth-service")

class EncryptionService:
    """Service for encrypting and decrypting data"""
    
    def __init__(self):
        self.key = self._derive_key()
        self.cipher = Fernet(self.key)
    
    def _derive_key(self) -> bytes:
        """Derive encryption key from settings"""
        password = settings.encryption_key.encode()
        salt = settings.encryption_salt.encode()
        
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt,
            iterations=100000,
        )
        key = base64.urlsafe_b64encode(kdf.derive(password))
        return key
    
    def encrypt(self, data: Union[str, bytes]) -> str:
        """Encrypt data and return base64 encoded string"""
        if isinstance(data, str):
            data = data.encode('utf-8')
        
        encrypted_data = self.cipher.encrypt(data)
        return base64.urlsafe_b64encode(encrypted_data).decode('utf-8')
    
    def decrypt(self, encrypted_data: str) -> str:
        """Decrypt base64 encoded encrypted data"""
        try:
            encrypted_bytes = base64.urlsafe_b64decode(encrypted_data.encode('utf-8'))
            decrypted_data = self.cipher.decrypt(encrypted_bytes)
            return decrypted_data.decode('utf-8')
        except Exception as e:
            raise ValueError(f"Failed to decrypt data: {str(e)}")

    def hash_for_search(self, data: str) -> str:
        """Create a deterministic hash for searchable fields like email"""
        # Use HMAC with the same key for deterministic hashing
        secret_key = self.key[:32]  # Use first 32 bytes of the key
        return hashlib.sha256(secret_key + data.encode('utf-8')).hexdigest()
    
    def encrypt_dict(self, data: dict) -> dict:
        """Encrypt sensitive fields in a dictionary"""
        encrypted_data = {}
        # Extended list of sensitive fields that should be encrypted
        sensitive_fields = [
            'email', 'phone', 'address', 'firstname', 'lastname', 'primaryphoneno',
            'ssn', 'passport_number', 'drivers_license', 'bank_account', 'credit_card',
            'date_of_birth', 'social_security_number'
        ]

        for key, value in data.items():
            if key.lower() in sensitive_fields and value is not None:
                try:
                    encrypted_data[key] = self.encrypt(str(value))
                    logger.debug(f"Encrypted field: {key}")
                except Exception as e:
                    logger.error(f"Failed to encrypt field {key}: {e}")
                    encrypted_data[key] = value
            else:
                encrypted_data[key] = value

        return encrypted_data

    def decrypt_dict(self, data: dict) -> dict:
        """Decrypt sensitive fields in a dictionary"""
        decrypted_data = {}
        # Extended list of sensitive fields that should be decrypted
        sensitive_fields = [
            'email', 'phone', 'address', 'firstname', 'lastname', 'primaryphoneno',
            'ssn', 'passport_number', 'drivers_license', 'bank_account', 'credit_card',
            'date_of_birth', 'social_security_number'
        ]

        for key, value in data.items():
            if key.lower() in sensitive_fields and value is not None:
                try:
                    decrypted_data[key] = self.decrypt(str(value))
                    logger.debug(f"Decrypted field: {key}")
                except ValueError:
                    # If decryption fails, assume data is not encrypted
                    logger.warning(f"Failed to decrypt field {key}, assuming unencrypted")
                    decrypted_data[key] = value
            else:
                decrypted_data[key] = value

        return decrypted_data

# Global encryption service instance
encryption_service = EncryptionService()

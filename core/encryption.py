"""
AES-256-GCM Encryption Utility for Chat Messages
Provides secure encryption/decryption for all chat messages
"""
import os
import base64
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from django.conf import settings


class MessageEncryption:
    """
    AES-256-GCM encryption for chat messages
    - 256-bit key strength
    - Authenticated encryption (prevents tampering)
    - Unique nonce for each message
    """
    
    def __init__(self):
        """Initialize encryption with key from settings"""
        self.key = self._get_or_create_key()
        self.aesgcm = AESGCM(self.key)
    
    def _get_or_create_key(self):
        """Get encryption key from environment or generate new one"""
        key_string = getattr(settings, 'MESSAGE_ENCRYPTION_KEY', None)
        
        if not key_string:
            raise ValueError(
                "MESSAGE_ENCRYPTION_KEY not found in settings. "
                "Please add it to your .env file. "
                "Generate one with: python -c 'from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())'"
            )
        
        # Derive 256-bit key from the key string using PBKDF2
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,  # 256 bits
            salt=b'bim_chat_salt_2024',  # Static salt (in production, use random salt per installation)
            iterations=100000,
        )
        key = kdf.derive(key_string.encode())
        return key
    
    def encrypt(self, plaintext: str) -> str:
        """
        Encrypt a message using AES-256-GCM
        
        Args:
            plaintext: The message to encrypt
            
        Returns:
            Prefixed base64-encoded encrypted message with nonce
        """
        if not plaintext:
            return plaintext
        
        try:
            # Generate a random 96-bit nonce (12 bytes)
            nonce = os.urandom(12)
            
            # Encrypt the message
            ciphertext = self.aesgcm.encrypt(
                nonce,
                plaintext.encode('utf-8'),
                None  # No additional authenticated data
            )
            
            # Combine nonce + ciphertext and encode as base64
            encrypted_data = nonce + ciphertext
            # Add version prefix for reliable detection
            return 'ENC:v1:' + base64.b64encode(encrypted_data).decode('utf-8')
            
        except Exception as e:
            print(f"Encryption error: {e}")
            raise
    
    def decrypt(self, encrypted_text: str) -> str:
        """
        Decrypt a message using AES-256-GCM
        
        Args:
            encrypted_text: Prefixed base64-encoded encrypted message
            
        Returns:
            Decrypted plaintext message
        """
        if not encrypted_text:
            return encrypted_text
        
        # Check for encryption marker prefix
        if encrypted_text.startswith('ENC:v1:'):
            # New format with version prefix
            encrypted_text = encrypted_text[7:]  # Remove 'ENC:v1:' prefix
        else:
            # Legacy check: if it doesn't look encrypted, return as-is
            if len(encrypted_text) < 20 and not encrypted_text.endswith('='):
                return encrypted_text
            # For backward compatibility, try to decrypt legacy messages
        
        try:
            # Try to decode from base64
            encrypted_data = base64.b64decode(encrypted_text.encode('utf-8'))
            
            # Check if data is long enough to contain nonce + ciphertext
            if len(encrypted_data) < 13:  # At least 12 bytes nonce + 1 byte data
                # Not properly encrypted, return as-is (legacy plaintext)
                return encrypted_text
            
            # Extract nonce (first 12 bytes) and ciphertext
            nonce = encrypted_data[:12]
            ciphertext = encrypted_data[12:]
            
            # Decrypt the message
            plaintext = self.aesgcm.decrypt(
                nonce,
                ciphertext,
                None  # No additional authenticated data
            )
            
            return plaintext.decode('utf-8')
            
        except Exception as e:
            # If decryption fails, it's likely plaintext
            # Return original text for backward compatibility
            return encrypted_text


# Global instance
_encryption_instance = None

def get_encryption():
    """Get or create global encryption instance"""
    global _encryption_instance
    if _encryption_instance is None:
        _encryption_instance = MessageEncryption()
    return _encryption_instance


def encrypt_message(plaintext: str) -> str:
    """Convenience function to encrypt a message"""
    return get_encryption().encrypt(plaintext)


def decrypt_message(encrypted_text: str) -> str:
    """Convenience function to decrypt a message"""
    return get_encryption().decrypt(encrypted_text)

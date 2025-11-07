"""
Logging configuration for monitoring and audit trails
"""
import logging
from django.conf import settings
from django.utils import timezone
import json
import os

# Create logs directory if it doesn't exist
LOGS_DIR = os.path.join(settings.BASE_DIR, 'logs')
os.makedirs(LOGS_DIR, exist_ok=True)

# Logging configuration
LOGGING_CONFIG = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'verbose': {
            'format': '[{levelname}] {asctime} {module} {process:d} {thread:d} {message}',
            'style': '{',
        },
        'simple': {
            'format': '[{levelname}] {asctime} {message}',
            'style': '{',
        },
        'json': {
            '()': 'pythonjsonlogger.jsonlogger.JsonFormatter',
            'format': '%(asctime)s %(name)s %(levelname)s %(message)s'
        },
    },
    'filters': {
        'require_debug_true': {
            '()': 'django.utils.log.RequireDebugTrue',
        },
    },
    'handlers': {
        'console': {
            'level': 'INFO',
            'class': 'logging.StreamHandler',
            'formatter': 'simple'
        },
        'file': {
            'level': 'INFO',
            'class': 'logging.handlers.RotatingFileHandler',
            'filename': os.path.join(LOGS_DIR, 'app.log'),
            'maxBytes': 10485760,  # 10MB
            'backupCount': 5,
            'formatter': 'verbose',
        },
        'error_file': {
            'level': 'ERROR',
            'class': 'logging.handlers.RotatingFileHandler',
            'filename': os.path.join(LOGS_DIR, 'error.log'),
            'maxBytes': 10485760,
            'backupCount': 5,
            'formatter': 'verbose',
        },
        'report_audit': {
            'level': 'INFO',
            'class': 'logging.handlers.RotatingFileHandler',
            'filename': os.path.join(LOGS_DIR, 'report_audit.log'),
            'maxBytes': 10485760,
            'backupCount': 10,
            'formatter': 'verbose',
        },
        'security': {
            'level': 'WARNING',
            'class': 'logging.handlers.RotatingFileHandler',
            'filename': os.path.join(LOGS_DIR, 'security.log'),
            'maxBytes': 10485760,
            'backupCount': 10,
            'formatter': 'verbose',
        },
    },
    'loggers': {
        'django': {
            'handlers': ['console', 'file'],
            'level': 'INFO',
            'propagate': False,
        },
        'django.request': {
            'handlers': ['error_file'],
            'level': 'ERROR',
            'propagate': False,
        },
        'core.reports': {
            'handlers': ['report_audit', 'console'],
            'level': 'INFO',
            'propagate': False,
        },
        'core.security': {
            'handlers': ['security', 'console'],
            'level': 'WARNING',
            'propagate': False,
        },
    },
    'root': {
        'handlers': ['console', 'file'],
        'level': 'INFO',
    },
}


class AuditLogger:
    """Audit logger for tracking important actions"""
    
    def __init__(self):
        self.logger = logging.getLogger('core.reports')
        self.security_logger = logging.getLogger('core.security')
    
    def log_report_created(self, report_id: int, reporter_id: int, reported_user_id: int, report_type: str):
        """Log report creation"""
        self.logger.info(
            f"Report created: ID={report_id}, Reporter={reporter_id}, "
            f"ReportedUser={reported_user_id}, Type={report_type}"
        )
    
    def log_report_verified(self, report_id: int, admin_id: int, action_taken: str):
        """Log report verification"""
        self.logger.info(
            f"Report verified: ID={report_id}, Admin={admin_id}, "
            f"Action={action_taken}"
        )
    
    def log_report_rejected(self, report_id: int, admin_id: int, reason: str):
        """Log report rejection"""
        self.logger.info(
            f"Report rejected: ID={report_id}, Admin={admin_id}, "
            f"Reason={reason}"
        )
    
    def log_content_deleted(self, content_type: str, content_id: int, report_id: int):
        """Log content deletion"""
        self.logger.warning(
            f"Content deleted: Type={content_type}, ID={content_id}, "
            f"ReportID={report_id}"
        )
    
    def log_user_banned(self, user_id: int, ban_count: int, report_count: int):
        """Log user ban"""
        self.security_logger.warning(
            f"User auto-banned: UserID={user_id}, BanCount={ban_count}, "
            f"ReportCount={report_count}"
        )
    
    def log_rate_limit_exceeded(self, user_id: int, action: str, ip_address: str):
        """Log rate limit violation"""
        self.security_logger.warning(
            f"Rate limit exceeded: UserID={user_id}, Action={action}, "
            f"IP={ip_address}"
        )
    
    def log_suspicious_activity(self, user_id: int, activity: str, details: dict):
        """Log suspicious activity"""
        self.security_logger.warning(
            f"Suspicious activity: UserID={user_id}, Activity={activity}, "
            f"Details={json.dumps(details)}"
        )
    
    def log_admin_action(self, admin_id: int, action: str, target_id: int, details: str):
        """Log admin actions"""
        self.logger.info(
            f"Admin action: AdminID={admin_id}, Action={action}, "
            f"Target={target_id}, Details={details}"
        )


# Global audit logger instance
audit_logger = AuditLogger()

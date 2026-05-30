"""
gmail 패키지 — Gmail API 연동 모듈
"""
from gmail.auth import get_gmail_service
from gmail.client import GmailClient

__all__ = ["get_gmail_service", "GmailClient"]

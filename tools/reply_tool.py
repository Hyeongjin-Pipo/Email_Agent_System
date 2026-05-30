"""
tools/reply_tool.py — 자동 답장 도구

LangChain @tool 데코레이터로 정의된 도구로,
에이전트가 자동 답장이 가능하다고 판단한 이메일에 대해 답장을 보냅니다.
"""
import json
from datetime import datetime
from langchain_core.tools import tool

from config import PROCESSED_EMAILS_FILE


# 모듈 레벨에서 Gmail 클라이언트 참조를 보관
_gmail_client = None


def set_gmail_client(client):
    """Gmail 클라이언트를 설정합니다. main.py에서 초기화 시 호출됩니다."""
    global _gmail_client
    _gmail_client = client


@tool
def reply_to_email(
    to: str,
    subject: str,
    body: str,
    original_email_id: str,
    thread_id: str = "",
    message_id_header: str = "",
) -> str:
    """이메일에 자동 답장을 보냅니다.

    Args:
        to: 수신자 이메일 주소
        subject: 답장 제목 (보통 "Re: 원래제목")
        body: 답장 본문 내용
        original_email_id: 원본 이메일 ID
        thread_id: 스레드 ID (답장 연결용)
        message_id_header: Message-ID 헤더 (References 헤더용)

    Returns:
        답장 발송 결과 문자열
    """
    if not _gmail_client:
        return "[ERROR] Gmail 클라이언트가 초기화되지 않았습니다."

    try:
        # Gmail API로 답장 발송
        result = _gmail_client.send_reply(
            to=to,
            subject=subject,
            body=body,
            thread_id=thread_id if thread_id else None,
            in_reply_to=message_id_header if message_id_header else None,
        )

        # 처리 로그 저장
        _log_processed_email(
            email_id=original_email_id,
            action="AUTO_REPLY",
            details={
                "to": to,
                "subject": subject,
                "body_preview": body[:200],
                "sent_message_id": result.get("message_id"),
            },
        )

        return (
            f"[SUCCESS] 답장 발송 완료!\n"
            f"  수신자: {to}\n"
            f"  제목: {subject}\n"
            f"  발송 ID: {result.get('message_id', 'N/A')}"
        )

    except Exception as e:
        return f"[ERROR] 답장 발송 실패: {str(e)}"


def _log_processed_email(email_id: str, action: str, details: dict):
    """처리된 이메일을 로그 파일에 기록합니다."""
    try:
        with open(PROCESSED_EMAILS_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        data = {"processed": [], "updated_at": None}

    data["processed"].append(
        {
            "email_id": email_id,
            "action": action,
            "details": details,
            "processed_at": datetime.now().isoformat(),
        }
    )
    data["updated_at"] = datetime.now().isoformat()

    with open(PROCESSED_EMAILS_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

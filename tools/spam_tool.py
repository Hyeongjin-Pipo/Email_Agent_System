"""
tools/spam_tool.py — 스팸 등록 도구

스팸으로 판별된 이메일의 발신자를 spam_list.json에 등록하고,
Gmail에서 해당 메일에 SPAM 라벨을 부여합니다.
"""
import json
from datetime import datetime
from langchain_core.tools import tool

from config import SPAM_LIST_FILE, PROCESSED_EMAILS_FILE


# 모듈 레벨에서 Gmail 클라이언트 참조를 보관
_gmail_client = None


def set_gmail_client(client):
    """Gmail 클라이언트를 설정합니다. main.py에서 초기화 시 호출됩니다."""
    global _gmail_client
    _gmail_client = client


@tool
def register_spam(
    email_id: str,
    sender: str,
    reason: str,
) -> str:
    """스팸 메일을 스팸 DB에 등록하고 Gmail에서 스팸 라벨을 부여합니다.

    Args:
        email_id: 스팸 이메일의 ID
        sender: 스팸 발신자 이메일 주소
        reason: 스팸으로 판별한 이유

    Returns:
        스팸 등록 결과 문자열
    """
    results = []

    # 1. 스팸 리스트에 발신자 등록
    try:
        with open(SPAM_LIST_FILE, "r", encoding="utf-8") as f:
            spam_data = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        spam_data = {"spam_senders": [], "spam_keywords": [], "updated_at": None}

    # 중복 확인 후 등록
    if sender not in spam_data["spam_senders"]:
        spam_data["spam_senders"].append(sender)
        spam_data["updated_at"] = datetime.now().isoformat()

        with open(SPAM_LIST_FILE, "w", encoding="utf-8") as f:
            json.dump(spam_data, f, ensure_ascii=False, indent=2)

        results.append(f"  ✅ 스팸 발신자 등록: {sender}")
    else:
        results.append(f"  ℹ️ 이미 등록된 스팸 발신자: {sender}")

    # 2. Gmail에서 스팸 라벨 부여
    if _gmail_client:
        try:
            _gmail_client.mark_as_spam(email_id)
            results.append(f"  ✅ Gmail 스팸 라벨 적용 (ID: {email_id})")
        except Exception as e:
            results.append(f"  ⚠️ Gmail 스팸 라벨 적용 실패: {str(e)}")
    else:
        results.append("  ⚠️ Gmail 클라이언트 미연결 — 로컬 DB만 업데이트")

    # 3. 처리 로그 기록
    _log_processed_email(
        email_id=email_id,
        action="SPAM_REGISTERED",
        details={
            "sender": sender,
            "reason": reason,
        },
    )

    return (
        f"[SPAM] 스팸 등록 완료\n"
        + "\n".join(results)
        + f"\n  사유: {reason}"
    )


def is_known_spam_sender(sender: str) -> bool:
    """발신자가 이미 등록된 스팸 발신자인지 확인합니다."""
    try:
        with open(SPAM_LIST_FILE, "r", encoding="utf-8") as f:
            spam_data = json.load(f)
        return sender in spam_data.get("spam_senders", [])
    except (FileNotFoundError, json.JSONDecodeError):
        return False


def get_spam_keywords() -> list[str]:
    """등록된 스팸 키워드 목록을 반환합니다."""
    try:
        with open(SPAM_LIST_FILE, "r", encoding="utf-8") as f:
            spam_data = json.load(f)
        return spam_data.get("spam_keywords", [])
    except (FileNotFoundError, json.JSONDecodeError):
        return []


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

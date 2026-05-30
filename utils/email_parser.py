"""
utils/email_parser.py — Gmail API raw 응답을 정규화된 JSON으로 변환

Gmail API의 messages.get() 응답에서 헤더, 본문, 메타데이터를 추출하여
에이전트가 처리하기 쉬운 깔끔한 딕셔너리 형태로 변환합니다.
"""
import base64
from datetime import datetime
from typing import Optional


def _get_header(headers: list[dict], name: str) -> str:
    """이메일 헤더에서 특정 필드 값을 추출합니다."""
    for header in headers:
        if header.get("name", "").lower() == name.lower():
            return header.get("value", "")
    return ""


def _decode_body(data: str) -> str:
    """Base64url 인코딩된 이메일 본문을 디코딩합니다."""
    if not data:
        return ""
    try:
        decoded = base64.urlsafe_b64decode(data).decode("utf-8", errors="replace")
        return decoded
    except Exception:
        return ""


def _extract_body(payload: dict) -> str:
    """
    이메일 payload에서 텍스트 본문을 추출합니다.
    
    MIME 구조를 재귀적으로 탐색하여 text/plain 또는 text/html 본문을 찾습니다.
    """
    mime_type = payload.get("mimeType", "")
    body_data = payload.get("body", {}).get("data", "")

    # 단순 텍스트 메시지
    if mime_type == "text/plain" and body_data:
        return _decode_body(body_data)

    # multipart 메시지 — parts를 재귀 탐색
    parts = payload.get("parts", [])
    
    # text/plain 우선 탐색
    for part in parts:
        if part.get("mimeType") == "text/plain":
            data = part.get("body", {}).get("data", "")
            if data:
                return _decode_body(data)

    # text/plain이 없으면 text/html 시도
    for part in parts:
        if part.get("mimeType") == "text/html":
            data = part.get("body", {}).get("data", "")
            if data:
                return _decode_body(data)

    # 중첩 multipart 재귀 탐색
    for part in parts:
        if part.get("mimeType", "").startswith("multipart/"):
            result = _extract_body(part)
            if result:
                return result

    # 아무것도 없으면 snippet 사용
    return ""


def _extract_attachments(payload: dict) -> list[dict]:
    """이메일 첨부파일 정보를 추출합니다."""
    attachments = []
    parts = payload.get("parts", [])

    for part in parts:
        filename = part.get("filename", "")
        if filename:
            attachments.append(
                {
                    "filename": filename,
                    "mime_type": part.get("mimeType", ""),
                    "size": part.get("body", {}).get("size", 0),
                }
            )
        # 중첩 parts 재귀 탐색
        if part.get("parts"):
            attachments.extend(_extract_attachments(part))

    return attachments


def parse_gmail_message(raw_message: dict) -> dict:
    """
    Gmail API의 messages.get() 응답을 정규화된 JSON 딕셔너리로 변환합니다.

    Args:
        raw_message: Gmail API의 messages.get(format='full') 응답

    Returns:
        정규화된 이메일 딕셔너리:
        {
            "id": str,
            "thread_id": str,
            "from": str,
            "to": str,
            "subject": str,
            "body": str,
            "date": str,
            "labels": list[str],
            "is_read": bool,
            "snippet": str,
            "attachments": list[dict],
            "message_id_header": str  # In-Reply-To 용
        }
    """
    payload = raw_message.get("payload", {})
    headers = payload.get("headers", [])

    # 본문 추출
    body = _extract_body(payload)
    if not body:
        body = raw_message.get("snippet", "")

    # 본문 길이 제한 (LLM 컨텍스트 관리)
    max_body_length = 3000
    if len(body) > max_body_length:
        body = body[:max_body_length] + "\n... (본문이 잘렸습니다)"

    # 라벨 정보
    labels = raw_message.get("labelIds", [])
    is_read = "UNREAD" not in labels

    # 날짜 파싱
    date_str = _get_header(headers, "Date")
    internal_date_ms = raw_message.get("internalDate", "0")
    if not date_str:
        try:
            timestamp = int(internal_date_ms) / 1000
            date_str = datetime.fromtimestamp(timestamp).isoformat()
        except (ValueError, OSError):
            date_str = ""

    return {
        "id": raw_message.get("id", ""),
        "thread_id": raw_message.get("threadId", ""),
        "from": _get_header(headers, "From"),
        "to": _get_header(headers, "To"),
        "subject": _get_header(headers, "Subject"),
        "body": body,
        "date": date_str,
        "labels": labels,
        "is_read": is_read,
        "snippet": raw_message.get("snippet", ""),
        "attachments": _extract_attachments(payload),
        "message_id_header": _get_header(headers, "Message-ID"),
    }

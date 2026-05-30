"""
tools/schedule_tool.py — 스케줄 업데이트 도구

이메일에서 추출한 일정 정보를 schedule.json에 저장합니다.
"""
import json
from datetime import datetime
from langchain_core.tools import tool

from config import SCHEDULE_FILE, PROCESSED_EMAILS_FILE


@tool
def update_schedule(
    email_id: str,
    event_title: str,
    event_date: str,
    event_time: str = "",
    event_location: str = "",
    event_description: str = "",
    participants: str = "",
) -> str:
    """이메일에서 추출한 일정 정보를 스케줄 DB에 등록합니다.

    Args:
        email_id: 일정 정보가 포함된 이메일 ID
        event_title: 일정 제목
        event_date: 일정 날짜 (예: "2026-06-01")
        event_time: 일정 시간 (예: "15:00", 없으면 빈 문자열)
        event_location: 일정 장소 (없으면 빈 문자열)
        event_description: 일정 설명 (없으면 빈 문자열)
        participants: 참석자 (없으면 빈 문자열)

    Returns:
        스케줄 등록 결과 문자열
    """
    # 스케줄 파일 로드
    try:
        with open(SCHEDULE_FILE, "r", encoding="utf-8") as f:
            schedule_data = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        schedule_data = {"events": [], "updated_at": None}

    # 새 일정 추가
    new_event = {
        "id": f"evt_{len(schedule_data['events']) + 1:04d}",
        "title": event_title,
        "date": event_date,
        "time": event_time,
        "location": event_location,
        "description": event_description,
        "participants": participants,
        "source_email_id": email_id,
        "created_at": datetime.now().isoformat(),
    }

    schedule_data["events"].append(new_event)
    schedule_data["updated_at"] = datetime.now().isoformat()

    # 저장
    with open(SCHEDULE_FILE, "w", encoding="utf-8") as f:
        json.dump(schedule_data, f, ensure_ascii=False, indent=2)

    # 처리 로그 기록
    _log_processed_email(
        email_id=email_id,
        action="SCHEDULE_UPDATED",
        details={
            "event_title": event_title,
            "event_date": event_date,
            "event_time": event_time,
            "event_location": event_location,
        },
    )

    result = (
        f"[SCHEDULE] 일정 등록 완료!\n"
        f"  📅 제목: {event_title}\n"
        f"  📆 날짜: {event_date}"
    )
    if event_time:
        result += f" {event_time}"
    if event_location:
        result += f"\n  📍 장소: {event_location}"
    if participants:
        result += f"\n  👥 참석자: {participants}"

    return result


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

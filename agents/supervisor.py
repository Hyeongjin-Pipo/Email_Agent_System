"""
agents/supervisor.py — Supervisor 에이전트 (작업 분배)

이메일 목록을 받아 LangGraph의 Send API를 사용하여
각 이메일을 개별 워커 에이전트에게 병렬로 분배합니다.
"""
from langgraph.types import Send

from agents.state import OverallState


def supervisor_node(state: OverallState) -> dict:
    """
    Supervisor 노드: 이메일 목록을 확인하고 로깅합니다.
    (실제 분배는 distribute_emails 엣지 함수에서 수행)
    """
    emails = state.get("emails", [])

    if not emails:
        print("[SUPERVISOR] 처리할 이메일이 없습니다.")
        return {}

    print(f"[SUPERVISOR] {len(emails)}개의 이메일을 에이전트에게 분배합니다.")

    for i, email in enumerate(emails):
        print(
            f"  📧 [{i+1}/{len(emails)}] "
            f"From: {email.get('from', 'N/A')[:30]} | "
            f"Subject: {email.get('subject', 'N/A')[:40]}"
        )

    return {}


def distribute_emails(state: OverallState) -> list[Send]:
    """
    Conditional Edge 라우팅 함수: 이메일을 개별 워커에게 분배합니다.
    """
    emails = state.get("emails", [])
    sends = []
    
    for email in emails:
        sends.append(
            Send("process_email", {"email": email})
        )

    return sends

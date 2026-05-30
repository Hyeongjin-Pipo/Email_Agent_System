"""
agents/state.py — LangGraph 공유 상태 정의

멀티에이전트 시스템의 모든 노드가 공유하는 상태를 정의합니다.
Annotated + operator.add를 사용하여 병렬 노드의 결과를 안전하게 취합합니다.
"""
import operator
from typing import Annotated, TypedDict


class EmailProcessingResult(TypedDict):
    """개별 이메일 처리 결과"""
    email_id: str
    subject: str
    sender: str
    category: str           # SPAM, NO_RESPONSE_NEEDED, DECISION_REQUIRED, NO_DECISION_NEEDED, AUTO_REPLY
    reason: str             # 분류 이유
    action_taken: str       # 수행한 액션 설명
    action_result: str      # 액션 실행 결과


class OverallState(TypedDict):
    """
    메인 그래프의 전역 상태

    - emails: 처리할 이메일 목록 (fetch 노드에서 설정)
    - results: 각 에이전트의 처리 결과 (병렬 취합을 위해 operator.add 사용)
    """
    emails: list[dict]
    results: Annotated[list[EmailProcessingResult], operator.add]


class EmailWorkerState(TypedDict):
    """
    개별 이메일 처리 워커의 상태

    Send API로 Fan-out 시 각 워커에게 전달되는 상태입니다.
    """
    email: dict                     # 처리할 개별 이메일
    result: EmailProcessingResult   # 처리 결과

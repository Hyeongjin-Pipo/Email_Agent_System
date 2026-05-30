"""
agents/graph.py — LangGraph 워크플로우 정의

전체 이메일 처리 파이프라인을 LangGraph로 구성합니다.

워크플로우:
  START → supervisor (이메일 분배) → process_email × N (병렬) → aggregator (결과 수집) → END

핵심:
  - Supervisor 노드가 Send API로 이메일을 Fan-out
  - 각 process_email 워커가 독립적으로 분류 + 액션 실행
  - 결과는 Annotated[list, operator.add]로 안전하게 취합
"""
from langgraph.graph import StateGraph, START, END

from agents.state import OverallState, EmailWorkerState
from agents.supervisor import supervisor_node, distribute_emails
from agents.email_processor import process_email


def _aggregator(state: OverallState) -> dict:
    """
    결과 수집 노드: 병렬 처리 결과를 정리하고 요약 리포트를 출력합니다.

    Note: 실제 결과 취합은 operator.add로 자동 처리됩니다.
          이 노드는 결과 출력 및 최종 검증을 수행합니다.
    """
    results = state.get("results", [])

    print(f"\n{'='*60}")
    print(f"[AGGREGATOR] 총 {len(results)}개의 이메일 처리 완료")
    print(f"{'='*60}")

    # 카테고리별 통계
    category_counts = {}
    for result in results:
        cat = result.get("category", "UNKNOWN")
        category_counts[cat] = category_counts.get(cat, 0) + 1

    print("\n📊 분류 통계:")
    category_labels = {
        "SPAM": "🚫 스팸",
        "NO_RESPONSE_NEEDED": "📭 응답 불필요",
        "DECISION_REQUIRED": "⚠️ 의사결정 필요",
        "NO_DECISION_NEEDED": "📝 의사결정 불필요",
        "AUTO_REPLY": "✉️ 자동 답장",
    }
    for cat, count in category_counts.items():
        label = category_labels.get(cat, cat)
        print(f"  {label}: {count}건")

    print(f"\n{'='*60}")
    for i, result in enumerate(results):
        cat_emoji = {
            "SPAM": "🚫", "NO_RESPONSE_NEEDED": "📭",
            "DECISION_REQUIRED": "⚠️", "NO_DECISION_NEEDED": "📝",
            "AUTO_REPLY": "✉️",
        }
        emoji = cat_emoji.get(result.get("category", ""), "❓")
        print(
            f"  [{i+1}] {emoji} {result.get('subject', 'N/A')[:40]}\n"
            f"      분류: {result.get('category', 'N/A')} | "
            f"액션: {result.get('action_taken', 'N/A')}"
        )
    print(f"{'='*60}\n")

    # state는 이미 자동으로 병합되므로 추가 반환 불필요
    return {}


def build_email_processing_graph() -> StateGraph:
    """
    이메일 처리 LangGraph 워크플로우를 빌드합니다.

    그래프 구조:
        START → supervisor → process_email (×N, 병렬) → aggregator → END

    Returns:
        컴파일된 LangGraph (실행 가능)
    """
    # 그래프 빌더 생성
    graph_builder = StateGraph(OverallState)

    # ── 노드 등록 ──
    graph_builder.add_node("supervisor", supervisor_node)
    graph_builder.add_node("process_email", process_email)
    graph_builder.add_node("aggregator", _aggregator)

    # ── 엣지 연결 ──
    # START → supervisor
    graph_builder.add_edge(START, "supervisor")

    # supervisor → process_email (Send API로 Fan-out, conditional_edges로 연결)
    graph_builder.add_conditional_edges("supervisor", distribute_emails, ["process_email"])

    # process_email → aggregator (각 워커 완료 후 aggregator로 수렴)
    graph_builder.add_edge("process_email", "aggregator")

    # aggregator → END
    graph_builder.add_edge("aggregator", END)

    # 그래프 컴파일
    compiled_graph = graph_builder.compile()

    print("[GRAPH] 이메일 처리 워크플로우가 빌드되었습니다.")
    return compiled_graph

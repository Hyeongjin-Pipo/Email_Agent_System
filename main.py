"""
main.py -- AI 기반 이메일 관리 멀티에이전트 시스템 진입점

실행 흐름:
  1. Gmail OAuth 인증
  2. 최근 이메일 가져오기 -> JSON 변환
  3. LangGraph 워크플로우 실행 (병렬 처리)
  4. 결과 리포트 출력 및 저장

사용법:
  python main.py                    # 기본 실행 (최근 10개 이메일)
  python main.py --max-emails 5     # 최근 5개 이메일만 처리
  python main.py --query "is:unread"  # 읽지 않은 이메일만 처리
"""
import argparse
import json
import sys
import io
import os
from datetime import datetime

# Windows 콘솔 UTF-8 출력 강제 설정
if os.name == "nt":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")

from config import (
    GOOGLE_API_KEY,
    MAX_EMAILS_TO_FETCH,
    PROCESSED_EMAILS_FILE,
    DATA_DIR,
)


def print_banner():
    """프로그램 배너를 출력합니다."""
    banner = """
================================================================
      AI Email Management Multi-Agent System
      ----------------------------------------
      Gmail OAuth + LangGraph + Gemini LLM
================================================================
    """
    print(banner)


def check_prerequisites():
    """실행 전 필수 조건을 확인합니다."""
    print("[SETUP] 필수 조건 확인 중...")

    # Gemini API 키 확인
    if not GOOGLE_API_KEY or GOOGLE_API_KEY == "your-gemini-api-key-here":
        print("❌ GOOGLE_API_KEY가 설정되지 않았습니다.")
        print("   .env 파일에 Gemini API 키를 입력해 주세요:")
        print("   GOOGLE_API_KEY=your-actual-api-key")
        print("   (https://aistudio.google.com/ 에서 발급)")
        sys.exit(1)

    # 데이터 디렉토리 확인
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    print("  ✅ Gemini API 키 확인 완료")
    print("  ✅ 데이터 디렉토리 확인 완료")


def save_final_report(results: list[dict]):
    """최종 처리 결과를 JSON 파일로 저장합니다."""
    report = {
        "run_timestamp": datetime.now().isoformat(),
        "total_processed": len(results),
        "categories": {},
        "results": results,
    }

    # 카테고리별 통계
    for result in results:
        cat = result.get("category", "UNKNOWN")
        report["categories"][cat] = report["categories"].get(cat, 0) + 1

    # 기존 처리 로그에 추가
    try:
        with open(PROCESSED_EMAILS_FILE, "r", encoding="utf-8") as f:
            existing = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        existing = {"processed": [], "updated_at": None}

    existing["updated_at"] = datetime.now().isoformat()

    with open(PROCESSED_EMAILS_FILE, "w", encoding="utf-8") as f:
        json.dump(existing, f, ensure_ascii=False, indent=2)

    # 별도 리포트 파일 저장
    report_file = DATA_DIR / f"report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    with open(report_file, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)

    print(f"\n📄 리포트 저장 완료: {report_file}")


def main():
    """메인 실행 함수"""
    # ── 명령줄 인자 파싱 ──
    parser = argparse.ArgumentParser(
        description="AI 기반 이메일 관리 멀티에이전트 시스템"
    )
    parser.add_argument(
        "--max-emails",
        type=int,
        default=MAX_EMAILS_TO_FETCH,
        help=f"처리할 최대 이메일 수 (기본값: {MAX_EMAILS_TO_FETCH})",
    )
    parser.add_argument(
        "--query",
        type=str,
        default="",
        help='Gmail 검색 쿼리 (예: "is:unread", "from:example@gmail.com")',
    )
    args = parser.parse_args()

    # ── 시작 ──
    print_banner()
    check_prerequisites()

    # ── 1단계: Gmail OAuth 인증 ──
    print("\n" + "=" * 60)
    print("📧 1단계: Gmail 인증")
    print("=" * 60)

    from gmail.auth import get_gmail_service
    from gmail.client import GmailClient

    service = get_gmail_service()
    gmail_client = GmailClient(service)

    # 도구에 Gmail 클라이언트 주입
    from tools.reply_tool import set_gmail_client as set_reply_client
    from tools.spam_tool import set_gmail_client as set_spam_client

    set_reply_client(gmail_client)
    set_spam_client(gmail_client)

    # ── 2단계: 이메일 가져오기 ──
    print("\n" + "=" * 60)
    print("📥 2단계: 이메일 가져오기")
    print("=" * 60)

    emails = gmail_client.fetch_emails(
        max_results=args.max_emails,
        query=args.query,
    )

    if not emails:
        print("처리할 이메일이 없습니다. 프로그램을 종료합니다.")
        sys.exit(0)

    # 가져온 이메일 미리보기
    print(f"\n📋 가져온 이메일 ({len(emails)}건):")
    for i, email in enumerate(emails):
        read_status = "📖" if email.get("is_read") else "📩"
        print(
            f"  {read_status} [{i+1}] {email.get('from', 'N/A')[:35]}\n"
            f"        제목: {email.get('subject', 'N/A')[:50]}"
        )

    # ── 3단계: LangGraph 워크플로우 실행 ──
    print("\n" + "=" * 60)
    print("🤖 3단계: 멀티에이전트 병렬 처리")
    print("=" * 60)

    from agents.graph import build_email_processing_graph

    graph = build_email_processing_graph()

    # 워크플로우 실행
    initial_state = {
        "emails": emails,
        "results": [],
    }

    final_state = graph.invoke(initial_state)

    # ── 4단계: 결과 리포트 ──
    print("\n" + "=" * 60)
    print("📊 4단계: 최종 리포트")
    print("=" * 60)

    results = final_state.get("results", [])

    # 카테고리별 상세 결과
    category_groups = {}
    for result in results:
        cat = result.get("category", "UNKNOWN")
        if cat not in category_groups:
            category_groups[cat] = []
        category_groups[cat].append(result)

    category_labels = {
        "SPAM": "🚫 스팸 메일",
        "NO_RESPONSE_NEEDED": "📭 응답 불필요",
        "DECISION_REQUIRED": "⚠️ 의사결정 필요",
        "NO_DECISION_NEEDED": "📝 의사결정 불필요",
        "AUTO_REPLY": "✉️ 자동 답장",
    }

    for cat, group in category_groups.items():
        label = category_labels.get(cat, cat)
        print(f"\n{label} ({len(group)}건):")
        for result in group:
            print(f"  • {result.get('subject', 'N/A')[:50]}")
            print(f"    발신자: {result.get('sender', 'N/A')[:40]}")
            print(f"    사유: {result.get('reason', 'N/A')[:60]}")
            print(f"    액션: {result.get('action_taken', 'N/A')}")

    # 리포트 저장
    save_final_report(results)

    # ── 의사결정 필요 메일 강조 ──
    decision_required = category_groups.get("DECISION_REQUIRED", [])
    if decision_required:
        print(f"\n{'⚠️' * 20}")
        print(f"  ⚠️ 의사결정이 필요한 메일이 {len(decision_required)}건 있습니다!")
        for result in decision_required:
            print(f"    • {result.get('subject', 'N/A')}")
            print(f"      발신자: {result.get('sender', 'N/A')}")
        print(f"{'⚠️' * 20}")

    print(f"\n✅ 전체 처리 완료! 총 {len(results)}개의 이메일이 처리되었습니다.")


if __name__ == "__main__":
    main()

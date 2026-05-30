"""
agents/email_processor.py — 이메일 처리 에이전트

Gemini LLM을 사용하여 이메일을 5가지 카테고리로 분류하고,
분류 결과에 따라 적절한 도구(답장, 스팸등록, 스케줄업데이트)를 실행합니다.
"""
import json
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import SystemMessage, HumanMessage

from config import GOOGLE_API_KEY, GEMINI_MODEL, GEMINI_TEMPERATURE, EMAIL_CATEGORIES
from agents.state import EmailWorkerState, OverallState, EmailProcessingResult
from tools.spam_tool import is_known_spam_sender, get_spam_keywords


# ── LLM 초기화 ──
def _get_llm():
    """Gemini LLM 인스턴스를 반환합니다."""
    return ChatGoogleGenerativeAI(
        model=GEMINI_MODEL,
        google_api_key=GOOGLE_API_KEY,
        temperature=GEMINI_TEMPERATURE,
    )


# ── 분류 프롬프트 ──
CLASSIFICATION_SYSTEM_PROMPT = """당신은 이메일 분류 전문가 AI입니다.
주어진 이메일을 분석하여 아래 5가지 카테고리 중 하나로 분류해야 합니다.

## 카테고리 정의:
1. **SPAM** — 스팸 메일: 광고, 피싱, 사기, 무단 발송 메일. 
   신뢰할 수 없는 발신자, 의심스러운 링크, 과장된 제안 등이 포함됨.
2. **NO_RESPONSE_NEEDED** — 응답 불필요한 메일: 
   자동 알림, 뉴스레터, 시스템 공지, 영수증, 배송 추적 등.
   읽기만 하면 되는 정보성 메일.
3. **DECISION_REQUIRED** — 의사 결정이 필요한 메일:
   승인/거절, 선택, 우선순위 결정 등 사용자의 판단이 필요한 메일.
   예: 휴가 승인 요청, 제안서 검토 요청, 일정 변경 확인 등.
4. **NO_DECISION_NEEDED** — 의사 결정이 필요하지 않은 메일:
   단순 정보 공유, 참고용 메일, CC로 받은 메일 등.
   읽고 이해하면 되지만 답장이나 결정은 불필요.
5. **AUTO_REPLY** — 자동 답장이 가능한 메일:
   간단한 확인 응답으로 처리 가능한 메일. 
   예: 일정 확인, 참석 여부, 간단한 문의 답변, 감사 인사 등.

## 알려진 스팸 키워드:
{spam_keywords}

## 알려진 스팸 발신자:
{spam_senders_note}

## 응답 형식 (반드시 JSON):
{{
    "category": "카테고리명",
    "reason": "분류 이유 (한국어로 간결하게)",
    "has_schedule_info": true/false,
    "schedule_info": {{
        "title": "일정 제목",
        "date": "YYYY-MM-DD",
        "time": "HH:MM",
        "location": "장소",
        "participants": "참석자"
    }},
    "auto_reply_draft": "자동 답장 초안 (AUTO_REPLY인 경우에만)"
}}

만약 일정 정보가 없으면 has_schedule_info를 false로 설정하고 schedule_info를 빈 객체로 두세요.
auto_reply_draft는 AUTO_REPLY 카테고리인 경우에만 작성하세요.
"""

AUTO_REPLY_SYSTEM_PROMPT = """당신은 전문적이고 정중한 이메일 답장 작성 AI입니다.
주어진 이메일에 대해 적절한 자동 답장을 작성해 주세요.

규칙:
1. 한국어로 작성 (원본이 영어면 영어로)
2. 정중하고 전문적인 톤
3. 간결하면서도 핵심을 담은 답변
4. 3-5문장 이내로 작성
"""


def process_email(state: EmailWorkerState) -> dict:
    """
    개별 이메일을 처리하는 워커 노드.

    1단계: Gemini LLM으로 이메일 분류
    2단계: 분류 결과에 따라 적절한 액션 실행
    3단계: 결과를 OverallState.results에 추가

    Args:
        state: 개별 워커 상태 (처리할 이메일 포함)

    Returns:
        {"results": [처리 결과]} — OverallState에 병합됨
    """
    email = state["email"]
    email_id = email.get("id", "unknown")
    sender = email.get("from", "unknown")
    subject = email.get("subject", "(제목 없음)")

    print(f"\n{'='*60}")
    print(f"[AGENT] 이메일 처리 시작")
    print(f"  📧 From: {sender}")
    print(f"  📋 Subject: {subject}")
    print(f"{'='*60}")

    # ── 1단계: 스팸 사전 검사 (기존 DB 활용) ──
    is_known_spam = is_known_spam_sender(sender)
    spam_keywords = get_spam_keywords()

    # ── 2단계: LLM 분류 ──
    llm = _get_llm()

    spam_senders_note = "이 발신자는 이미 스팸으로 등록되어 있습니다." if is_known_spam else "없음"

    classification_prompt = CLASSIFICATION_SYSTEM_PROMPT.format(
        spam_keywords=", ".join(spam_keywords),
        spam_senders_note=spam_senders_note,
    )

    email_content = (
        f"발신자: {sender}\n"
        f"수신자: {email.get('to', 'N/A')}\n"
        f"제목: {subject}\n"
        f"날짜: {email.get('date', 'N/A')}\n"
        f"라벨: {', '.join(email.get('labels', []))}\n"
        f"첨부파일: {len(email.get('attachments', []))}개\n"
        f"\n--- 본문 ---\n"
        f"{email.get('body', '(본문 없음)')}"
    )

    messages = [
        SystemMessage(content=classification_prompt),
        HumanMessage(content=f"아래 이메일을 분류해 주세요:\n\n{email_content}"),
    ]

    response = llm.invoke(messages)
    
    # LLM 응답 파싱
    classification = _parse_classification(response.content)
    category = classification.get("category", "NO_DECISION_NEEDED")
    reason = classification.get("reason", "분류 이유를 파악할 수 없습니다.")

    print(f"  🏷️ 분류 결과: {category}")
    print(f"  💬 사유: {reason}")

    # ── 3단계: 분류에 따른 액션 실행 ──
    action_taken, action_result = _execute_action(
        email=email,
        category=category,
        classification=classification,
        llm=llm,
    )

    print(f"  ⚡ 액션: {action_taken}")

    # ── 결과 반환 ──
    result: EmailProcessingResult = {
        "email_id": email_id,
        "subject": subject,
        "sender": sender,
        "category": category,
        "reason": reason,
        "action_taken": action_taken,
        "action_result": action_result,
    }

    return {"results": [result]}


def _parse_classification(response_text: str) -> dict:
    """LLM 응답에서 JSON을 추출하여 파싱합니다."""
    try:
        # markdown 코드블록 제거
        text = response_text.strip()
        if text.startswith("```"):
            lines = text.split("\n")
            # 첫 줄(```json)과 마지막 줄(```) 제거
            lines = [l for l in lines if not l.strip().startswith("```")]
            text = "\n".join(lines)
        
        return json.loads(text)
    except json.JSONDecodeError:
        # JSON 파싱 실패 시 텍스트에서 카테고리 추출 시도
        for cat in EMAIL_CATEGORIES.keys():
            if cat in response_text.upper():
                return {"category": cat, "reason": response_text[:200]}
        return {"category": "NO_DECISION_NEEDED", "reason": "분류 파싱 실패"}


def _execute_action(
    email: dict,
    category: str,
    classification: dict,
    llm: ChatGoogleGenerativeAI,
) -> tuple[str, str]:
    """
    분류 결과에 따라 적절한 액션을 실행합니다.

    Returns:
        (액션 설명, 액션 결과) 튜플
    """
    email_id = email.get("id", "unknown")
    sender = email.get("from", "unknown")

    # ── SPAM: 스팸 등록 ──
    if category == "SPAM":
        from tools.spam_tool import register_spam
        result = register_spam.invoke({
            "email_id": email_id,
            "sender": sender,
            "reason": classification.get("reason", "LLM에 의해 스팸으로 분류"),
        })
        return "스팸 DB 등록 + Gmail 스팸 라벨 적용", result

    # ── AUTO_REPLY: 자동 답장 ──
    elif category == "AUTO_REPLY":
        # LLM이 미리 작성한 답장 초안 사용, 없으면 새로 생성
        draft = classification.get("auto_reply_draft", "")
        
        if not draft:
            reply_messages = [
                SystemMessage(content=AUTO_REPLY_SYSTEM_PROMPT),
                HumanMessage(
                    content=(
                        f"다음 이메일에 대한 답장을 작성해 주세요:\n\n"
                        f"발신자: {sender}\n"
                        f"제목: {email.get('subject', '')}\n"
                        f"본문: {email.get('body', '')[:1000]}"
                    )
                ),
            ]
            reply_response = llm.invoke(reply_messages)
            draft = reply_response.content

        from tools.reply_tool import reply_to_email
        result = reply_to_email.invoke({
            "to": sender,
            "subject": f"Re: {email.get('subject', '')}",
            "body": draft,
            "original_email_id": email_id,
            "thread_id": email.get("thread_id", ""),
            "message_id_header": email.get("message_id_header", ""),
        })
        return "자동 답장 생성 및 발송", result

    # ── DECISION_REQUIRED: 의사결정 필요 → 알림 + 스케줄 체크 ──
    elif category == "DECISION_REQUIRED":
        action_desc = "의사결정 필요 — 사용자 알림 등록"
        result = f"⚠️ 의사결정 필요: {email.get('subject', '')}\n발신자: {sender}"

        # 일정 정보가 있으면 스케줄에 등록
        if classification.get("has_schedule_info"):
            schedule_result = _register_schedule(email_id, classification)
            result += f"\n{schedule_result}"
            action_desc += " + 스케줄 등록"

        return action_desc, result

    # ── NO_RESPONSE_NEEDED: 응답 불필요 → 읽음 처리 ──
    elif category == "NO_RESPONSE_NEEDED":
        action_desc = "응답 불필요 — 읽음 처리"
        result = f"ℹ️ 응답 불필요: {email.get('subject', '')}"

        # 일정 정보가 있으면 스케줄에 등록
        if classification.get("has_schedule_info"):
            schedule_result = _register_schedule(email_id, classification)
            result += f"\n{schedule_result}"
            action_desc += " + 스케줄 등록"

        return action_desc, result

    # ── NO_DECISION_NEEDED: 의사결정 불필요 → 로그만 기록 ──
    else:  # NO_DECISION_NEEDED
        action_desc = "의사결정 불필요 — 로그 기록"
        result = f"📝 참고용: {email.get('subject', '')}"

        # 일정 정보가 있으면 스케줄에 등록
        if classification.get("has_schedule_info"):
            schedule_result = _register_schedule(email_id, classification)
            result += f"\n{schedule_result}"
            action_desc += " + 스케줄 등록"

        return action_desc, result


def _register_schedule(email_id: str, classification: dict) -> str:
    """분류 결과에서 일정 정보를 추출하여 스케줄에 등록합니다."""
    schedule_info = classification.get("schedule_info", {})
    if not schedule_info or not schedule_info.get("title"):
        return ""

    from tools.schedule_tool import update_schedule
    result = update_schedule.invoke({
        "email_id": email_id,
        "event_title": schedule_info.get("title", ""),
        "event_date": schedule_info.get("date", ""),
        "event_time": schedule_info.get("time", ""),
        "event_location": schedule_info.get("location", ""),
        "event_description": "",
        "participants": schedule_info.get("participants", ""),
    })
    return result

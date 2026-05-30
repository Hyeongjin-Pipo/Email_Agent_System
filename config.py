"""
config.py — 프로젝트 전역 설정
"""
import os
from pathlib import Path
from dotenv import load_dotenv

# .env 파일 로딩
load_dotenv()

# ── 경로 설정 ──
PROJECT_ROOT = Path(__file__).parent
DATA_DIR = PROJECT_ROOT / "data"
CREDENTIALS_FILE = PROJECT_ROOT / "credentials.json"
TOKEN_FILE = PROJECT_ROOT / "token.json"

# ── Gemini LLM 설정 ──
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY", "")
GEMINI_MODEL = "gemini-2.5-flash"  # Gemini 모델명
GEMINI_TEMPERATURE = 0.1  # 분류 작업에 적합한 낮은 temperature

# ── Gmail API 설정 ──
GMAIL_SCOPES = [
    "https://www.googleapis.com/auth/gmail.readonly",
    "https://www.googleapis.com/auth/gmail.send",
    "https://www.googleapis.com/auth/gmail.modify",
]
MAX_EMAILS_TO_FETCH = 10  # 한 번에 가져올 최대 이메일 수

# ── 에이전트 설정 ──
MAX_PARALLEL_AGENTS = 5  # 동시 처리 에이전트 수

# ── 이메일 분류 카테고리 ──
EMAIL_CATEGORIES = {
    "SPAM": "스팸 메일 (광고, 피싱 등)",
    "NO_RESPONSE_NEEDED": "응답 불필요한 메일 (알림, 뉴스레터 등)",
    "DECISION_REQUIRED": "의사 결정이 필요한 메일 (승인 요청, 선택 필요 등)",
    "NO_DECISION_NEEDED": "의사 결정이 필요하지 않은 메일 (정보 공유, 참고용 등)",
    "AUTO_REPLY": "자동 답장이 가능한 메일 (일정 확인, 간단한 문의 등)",
}

# ── 데이터 파일 경로 ──
SPAM_LIST_FILE = DATA_DIR / "spam_list.json"
SCHEDULE_FILE = DATA_DIR / "schedule.json"
PROCESSED_EMAILS_FILE = DATA_DIR / "processed_emails.json"

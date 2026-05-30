"""
gmail/auth.py — Gmail OAuth2 인증 모듈

Google Cloud Console에서 발급받은 credentials.json을 사용하여
OAuth2 인증을 수행하고 Gmail API 서비스 객체를 반환합니다.

사전 준비:
  1. Google Cloud Console → 프로젝트 생성
  2. Gmail API 활성화
  3. OAuth 동의 화면 설정 (테스트 사용자 추가)
  4. OAuth 클라이언트 ID 생성 (데스크톱 앱)
  5. credentials.json 다운로드 → 프로젝트 루트에 배치
"""
import os
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

from config import GMAIL_SCOPES, CREDENTIALS_FILE, TOKEN_FILE


def get_gmail_service():
    """
    Gmail API 서비스 객체를 생성하여 반환합니다.

    - 최초 실행 시 브라우저가 열리며 Google 계정 인증을 요청합니다.
    - 인증 완료 후 token.json이 생성되어 이후 재인증 없이 사용 가능합니다.

    Returns:
        googleapiclient.discovery.Resource: Gmail API 서비스 객체
    
    Raises:
        FileNotFoundError: credentials.json 파일이 없을 경우
    """
    if not os.path.exists(CREDENTIALS_FILE):
        raise FileNotFoundError(
            f"credentials.json 파일을 찾을 수 없습니다: {CREDENTIALS_FILE}\n"
            "Google Cloud Console에서 OAuth 클라이언트 ID를 생성한 뒤 "
            "credentials.json을 프로젝트 루트에 배치해 주세요."
        )

    creds = None

    # 기존 토큰이 있으면 로드
    if os.path.exists(TOKEN_FILE):
        creds = Credentials.from_authorized_user_file(str(TOKEN_FILE), GMAIL_SCOPES)

    # 토큰이 없거나 만료된 경우 갱신 또는 재인증
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            print("[AUTH] 토큰 갱신 중...")
            creds.refresh(Request())
        else:
            print("[AUTH] 브라우저에서 Google 계정 인증을 진행해 주세요...")
            flow = InstalledAppFlow.from_client_secrets_file(
                str(CREDENTIALS_FILE), GMAIL_SCOPES
            )
            creds = flow.run_local_server(port=0)

        # 토큰 저장
        with open(TOKEN_FILE, "w") as token_file:
            token_file.write(creds.to_json())
        print("[AUTH] 인증 완료! 토큰이 저장되었습니다.")

    service = build("gmail", "v1", credentials=creds)
    print("[AUTH] Gmail API 서비스 연결 성공")
    return service

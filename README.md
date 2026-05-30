# AI 이메일 관리 멀티에이전트 시스템 (Email Agent System)

이 프로젝트는 Gmail API, **LangGraph**, 그리고 **Gemini LLM**을 사용하여 이메일을 자동으로 분류하고 처리하는 멀티에이전트 시스템입니다. 리터러시 과제 4주차의 요구사항을 모두 충족하도록 설계되었습니다.

## 🌟 주요 기능

1. **자동 의사결정 (Decision Making)**
   - LLM이 메일의 맥락을 분석하여 중요한 메일은 `의사결정 필요`로 분류하고 사용자에게 알림을 제공합니다.
2. **단순 메일 자동 답장 (Auto-Reply)**
   - 중요하지 않거나 단순 정보성 메일인 경우, 에이전트가 문맥에 맞는 3~5줄 분량의 자동 답장을 생성하여 전송합니다.
3. **스팸 자동 처리 및 DB 추가 (Spam Handling)**
   - 스팸성 이메일을 자동으로 식별하여 Gmail 라벨을 부착하고, 발신자를 로컬 스팸 목록(`spam_list.json`)에 영구적으로 추가합니다.
4. **실제 데이터 사용 (Real Gmail Data)**
   - 더미 데이터가 아닌, 실제 사용자 Gmail 계정을 OAuth로 연동하여 라이브 이메일 데이터를 기반으로 작동합니다.
5. **멀티에이전트 병렬 처리 (Parallel Processing with LangGraph)**
   - LangGraph의 `Send` API(Fan-out 패턴)를 활용하여 다수의 에이전트가 여러 이메일을 **동시에 병렬로 처리**합니다.

## 🛠 기술 스택

- **언어:** Python 3.10+
- **프레임워크:** LangChain, LangGraph
- **LLM:** Google Gemini 2.5 Flash
- **API 연동:** Gmail API (OAuth 2.0)

## 🚀 설치 및 실행 방법

### 1. 패키지 설치
```bash
pip install -r requirements.txt
```

### 2. 설정 파일 준비
1. 구글 클라우드 콘솔에서 발급받은 OAuth 2.0 클라이언트 JSON 파일을 프로젝트 최상단에 `credentials.json`으로 저장합니다.
2. Google AI Studio에서 Gemini API 키를 발급받아 `.env` 파일에 저장합니다.
```env
GOOGLE_API_KEY=your_api_key_here
```

### 3. 프로그램 실행
```bash
# 기본 실행 (최근 10개 메일)
python main.py

# 최근 5개 메일만 처리
python main.py --max-emails 5
```
최초 실행 시 브라우저가 열리며 Google 계정 인증이 진행됩니다.

## 📂 프로젝트 구조
- `main.py`: 프로그램 진입점 및 실행 흐름 제어
- `agents/`: LangGraph 상태 정의, 그래프 라우팅, 에이전트 로직 구현
- `gmail/`: Gmail API 인증 및 메일 송수신 관련 기능
- `tools/`: 스팸 처리, 답장 전송 등 에이전트가 사용하는 도구 모음
- `utils/`: 이메일 데이터 파싱 및 텍스트 전처리
- `data/`: 처리 결과 로그 및 스팸 리스트 저장

## 📌 보안 주의사항
`.env`, `credentials.json`, `token.json` 파일은 절대 Github에 업로드되지 않도록 `.gitignore`에 등록되어 있습니다.

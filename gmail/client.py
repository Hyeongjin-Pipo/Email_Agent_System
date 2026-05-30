"""
gmail/client.py — Gmail API 클라이언트

이메일 읽기, 보내기, 라벨 수정 등의 Gmail 작업을 수행합니다.
"""
import base64
from email.mime.text import MIMEText
from typing import Optional

from utils.email_parser import parse_gmail_message


class GmailClient:
    """Gmail API를 래핑하는 클라이언트 클래스"""

    def __init__(self, service):
        """
        Args:
            service: Gmail API 서비스 객체 (get_gmail_service()로 생성)
        """
        self.service = service
        self.user_id = "me"

    def fetch_emails(self, max_results: int = 10, query: str = "") -> list[dict]:
        """
        받은편지함에서 이메일을 가져와 JSON 형식으로 반환합니다.

        Args:
            max_results: 가져올 최대 이메일 수
            query: Gmail 검색 쿼리 (예: "is:unread", "from:example@gmail.com")

        Returns:
            정규화된 이메일 딕셔너리 리스트
        """
        print(f"[GMAIL] 이메일 {max_results}개 가져오는 중...")

        # 메시지 ID 목록 조회
        request_params = {
            "userId": self.user_id,
            "maxResults": max_results,
        }
        if query:
            request_params["q"] = query

        results = self.service.users().messages().list(**request_params).execute()
        messages = results.get("messages", [])

        if not messages:
            print("[GMAIL] 가져올 이메일이 없습니다.")
            return []

        # 각 메시지의 상세 내용 가져오기
        emails = []
        for msg_ref in messages:
            msg = (
                self.service.users()
                .messages()
                .get(userId=self.user_id, id=msg_ref["id"], format="full")
                .execute()
            )
            parsed = parse_gmail_message(msg)
            emails.append(parsed)

        print(f"[GMAIL] {len(emails)}개의 이메일을 가져왔습니다.")
        return emails

    def send_reply(
        self,
        to: str,
        subject: str,
        body: str,
        thread_id: Optional[str] = None,
        in_reply_to: Optional[str] = None,
    ) -> dict:
        """
        이메일 답장을 보냅니다.

        Args:
            to: 수신자 이메일 주소
            subject: 이메일 제목
            body: 이메일 본문
            thread_id: 답장할 스레드 ID (스레드 연결용)
            in_reply_to: 답장 대상 메시지 ID (References 헤더용)

        Returns:
            발송 결과 딕셔너리
        """
        message = MIMEText(body, "plain", "utf-8")
        message["to"] = to
        message["subject"] = subject

        if in_reply_to:
            message["In-Reply-To"] = in_reply_to
            message["References"] = in_reply_to

        raw_message = base64.urlsafe_b64encode(message.as_bytes()).decode("utf-8")

        send_body = {"raw": raw_message}
        if thread_id:
            send_body["threadId"] = thread_id

        result = (
            self.service.users()
            .messages()
            .send(userId=self.user_id, body=send_body)
            .execute()
        )

        print(f"[GMAIL] 답장 발송 완료 → {to} (ID: {result.get('id', 'N/A')})")
        return {
            "status": "sent",
            "message_id": result.get("id"),
            "thread_id": result.get("threadId"),
            "to": to,
            "subject": subject,
        }

    def modify_labels(
        self,
        message_id: str,
        add_labels: Optional[list[str]] = None,
        remove_labels: Optional[list[str]] = None,
    ) -> dict:
        """
        이메일의 라벨을 수정합니다.

        Args:
            message_id: 대상 메시지 ID
            add_labels: 추가할 라벨 리스트 (예: ["SPAM"])
            remove_labels: 제거할 라벨 리스트 (예: ["INBOX"])

        Returns:
            수정 결과 딕셔너리
        """
        body = {}
        if add_labels:
            body["addLabelIds"] = add_labels
        if remove_labels:
            body["removeLabelIds"] = remove_labels

        result = (
            self.service.users()
            .messages()
            .modify(userId=self.user_id, id=message_id, body=body)
            .execute()
        )

        print(
            f"[GMAIL] 라벨 수정 완료 (ID: {message_id}) "
            f"추가: {add_labels}, 제거: {remove_labels}"
        )
        return {
            "status": "modified",
            "message_id": message_id,
            "labels": result.get("labelIds", []),
        }

    def mark_as_spam(self, message_id: str) -> dict:
        """
        이메일을 스팸으로 표시합니다.

        Args:
            message_id: 대상 메시지 ID

        Returns:
            수정 결과 딕셔너리
        """
        return self.modify_labels(
            message_id, add_labels=["SPAM"], remove_labels=["INBOX"]
        )

    def mark_as_read(self, message_id: str) -> dict:
        """
        이메일을 읽음으로 표시합니다.

        Args:
            message_id: 대상 메시지 ID

        Returns:
            수정 결과 딕셔너리
        """
        return self.modify_labels(message_id, remove_labels=["UNREAD"])


import requests
import json
import random

import imaplib
import ssl
import email
from email.header import decode_header, make_header


with open('./api.txt', 'r') as f:
    MAILCOW_HOST = f.readline().strip()
    MAILCOW_DOMAIN = f.readline().strip()
    API_KEY = f.readline().strip()
    PASSWORD = f.readline().strip()

with open('./words.txt', 'r') as f:
    words = f.readlines()
def generateID():
    while True:
        validid = random.sample(words, 1)[0].strip() + "%04d"%(random.randint(0, 9999))
        url = f"https://{MAILCOW_HOST}/api/v1/get/mailbox/{validid}@{MAILCOW_HOST}"
        try:
            headers = {"X-API-Key": API_KEY}
            response = requests.get(url, headers=headers, verify=False)
            if response.status_code == 200:
                response_data = response.json()
                if response_data and isinstance(response_data, dict) and 'username' in response_data:
                    pass
                else:
                    break
            else:
                break
        except:
            break
    
    create_url = f"https://{MAILCOW_HOST}/api/v1/add/mailbox"
    new_account_payload = {
        "active": "1",
        "domain": MAILCOW_DOMAIN,         # 계정을 생성할 도메인
        "local_part": validid,             # 아이디 (이메일 @ 앞부분)
        "name": validid,                  # 표시될 이름
        "password": PASSWORD,           # 초기 비밀번호
        "password2": PASSWORD,          # 비밀번호 확인
        "quota": "256"                       # 메일박스 용량 (MB)
    }
    HEADERS = {
        "Content-Type": "application/json",
        "X-API-Key": API_KEY
    }
    response = requests.post(create_url, headers=HEADERS, data=json.dumps(new_account_payload), verify=False)
    print(f'{validid}@{MAILCOW_HOST} : {response.status_code}')
    with open('./accounts.txt', 'a') as f:
        f.write(validid+'\n')

    return f'{validid}@{MAILCOW_HOST}'

def decode_mime_header(header):
    """
    MIME 인코딩된 헤더를 디코딩하여 사람이 읽을 수 있는 문자열로 변환합니다.
    헤더가 None일 경우 빈 문자열을 반환합니다.
    """
    if header is None:
        return ""
    try:
        decoded_parts = decode_header(header)
        # make_header를 사용하여 디코딩된 파트들을 올바른 문자열로 조합합니다.
        return str(make_header(decoded_parts))
    except Exception:
        # 디코딩 실패 시 원본 문자열 반환 (또는 빈 문자열)
        return str(header)

def readNmails(username, password, n):
    """
    특정 계정의 최근 n개 메일을 가져와 딕셔너리 리스트로 반환합니다.
    반환 형식: [{'제목':str, '발신인':str, '수신인':str, '참조':str, '내용':str}, ...]
    """
    result_list = []
    
    # SSL 컨텍스트 생성 (제공해주신 코드와 동일 설정)
    context = ssl.create_default_context()
    context.check_hostname = False
    context.verify_mode = ssl.CERT_NONE

    try:
        # MAILCOW_HOST는 외부 스코프(파일 읽기 부분)에 정의된 전역 변수를 사용합니다.
        with imaplib.IMAP4_SSL(MAILCOW_HOST, 993, ssl_context=context) as imap:
            
            # 로그인
            imap.login(username, password)
            
            # 'INBOX' 선택
            status, messages = imap.select("INBOX")
            if status != 'OK':
                # 메일함 접근 실패 시 빈 리스트 반환 혹은 예외 처리
                return []
            
            total_emails = int(messages[0])
            
            if total_emails > 0:
                # 최근 n개 범위 계산 (ID는 1부터 시작)
                range_start = max(1, total_emails - n + 1)
                email_ids_range = f"{range_start}:{total_emails}"
                
                # 메일 데이터 가져오기
                status, email_data = imap.fetch(email_ids_range, "(RFC822)")
                if status != 'OK':
                    return []

                # 가져온 데이터 역순 순회 (최신 메일이 먼저 오도록)
                # imap.fetch 응답은 (메일정보, 바이트데이터) 튜플과 닫는 괄호 ')' 바이트가 섞여 있음
                # 따라서 리스트를 거꾸로 돌면서 튜플인 것만 처리
                for i in range(len(email_data) - 1, -1, -1):
                    item = email_data[i]
                    
                    if isinstance(item, tuple):
                        raw_email = item[1]
                        msg = email.message_from_bytes(raw_email)

                        # 헤더 파싱 (제공해주신 decode_mime_header 사용)
                        subject = decode_mime_header(msg["Subject"])
                        sender = decode_mime_header(msg["From"])
                        receiver = decode_mime_header(msg["To"]) # 수신인 추가
                        cc = decode_mime_header(msg["Cc"])       # 참조 추가

                        # 본문 추출 로직
                        body_content = ""
                        if msg.is_multipart():
                            for part in msg.walk():
                                content_type = part.get_content_type()
                                content_disposition = str(part.get("Content-Disposition"))

                                # 첨부파일 제외, text/plain 우선
                                if content_type == "text/plain" and "attachment" not in content_disposition:
                                    try:
                                        charset = part.get_content_charset() or 'utf-8'
                                        body_content = part.get_payload(decode=True).decode(charset, errors='replace')
                                        break # text/plain 찾으면 루프 종료
                                    except (UnicodeDecodeError, AttributeError):
                                        continue
                            
                            # text/plain이 없어서 본문이 비어있고, text/html이 있다면 그것이라도 가져오기 (선택사항)
                            if not body_content:
                                for part in msg.walk():
                                    if part.get_content_type() == "text/html" and "attachment" not in str(part.get("Content-Disposition")):
                                        try:
                                            charset = part.get_content_charset() or 'utf-8'
                                            body_content = part.get_payload(decode=True).decode(charset, errors='replace')
                                            # HTML 태그 제거가 필요하다면 추가 로직 필요, 여기선 원본 그대로
                                            break
                                        except: continue

                        else:
                            # 멀티파트 아님
                            try:
                                charset = msg.get_content_charset() or 'utf-8'
                                body_content = msg.get_payload(decode=True).decode(charset, errors='replace')
                            except (UnicodeDecodeError, AttributeError):
                                body_content = "[본문 디코딩 실패]"

                        # 딕셔너리 생성
                        mail_dict = {
                            '제목': subject,
                            '발신인': sender,
                            '수신인': receiver,
                            '참조': cc,
                            '내용': body_content.strip()
                        }
                        
                        result_list.append(mail_dict)

        return result_list

    except Exception as e:
        print(f"[readNmails 오류] {e}")
        return []

if __name__ == "__main__":
    target_id = 'breast3259@happy.sucre.life' # 위에서 생성한 ID
    print(readNmails(target_id, PASSWORD, 5)[2])
import imaplib
import ssl
import email
from email.header import decode_header, make_header

# --- 가져올 최근 메일 개수 설정 ---
N = 5
with open('./api.txt', 'r') as f:
    MAILCOW_HOST = f.readline().strip()
    MAILCOW_DOMAIN = f.readline().strip()
    API_KEY = f.readline().strip()
    PASSWORD = f.readline().strip()
EMAIL_ADDRESS = 'breast3259@happy.sucre.life'
# ------------------------------------

def decode_mime_header(header):
    """MIME 인코딩된 헤더(제목, 보낸 사람 등)를 디코딩하여 사람이 읽을 수 있는 문자열로 변환합니다."""
    decoded_parts = decode_header(header)
    # make_header를 사용하여 디코딩된 파트들을 올바른 문자열로 조합합니다.
    return str(make_header(decoded_parts))

try:
    # 1단계: SSL 컨텍스트 생성
    # (이전 단계에서 사용한 것과 동일)
    context = ssl.create_default_context()
    context.check_hostname = False
    context.verify_mode = ssl.CERT_NONE

    # 2단계: IMAP4_SSL을 사용하여 보안 연결 및 로그인
    print(f"1. '{MAILCOW_HOST}:993'(으)로 보안 IMAP 연결을 시도합니다...")
    with imaplib.IMAP4_SSL(MAILCOW_HOST, 993, ssl_context=context) as imap:
        print("2. 보안 연결에 성공했습니다.")
        
        print("3. 로그인을 시도합니다...")
        imap.login(EMAIL_ADDRESS, PASSWORD)
        print("   -> 로그인 성공!")

        # 4단계: 'INBOX' 메일함 선택
        status, messages = imap.select("INBOX")
        if status != 'OK':
            raise Exception(f"메일함(INBOX)을 열 수 없습니다: {messages}")
        
        # 'messages'는 메일함의 총 메일 개수를 담고 있습니다.
        total_emails = int(messages[0])
        print(f"4. INBOX를 선택했습니다. (총 {total_emails}개의 메일)")

        if total_emails == 0:
            print("\n받은 편지함이 비어있습니다.")
        else:
            # 5단계: 가장 최근 N개의 이메일 ID 가져오기
            print(f"\n가장 최근 {N}개의 이메일을 가져옵니다...")
            
            # 메일 ID는 1부터 시작합니다. 가장 최근 메일은 가장 큰 ID를 가집니다.
            # 예를 들어 총 메일이 10개이고 N=3이면, 8, 9, 10번 메일을 가져옵니다.
            range_start = max(1, total_emails - N + 1)
            # imap.fetch()에 전달할 ID 범위를 문자열로 만듭니다. ex: "8:10"
            email_ids_range = f"{range_start}:{total_emails}"
            
            # 6단계: 지정된 범위의 메일 데이터 가져오기 (RFC822는 메일 전체를 의미)
            status, email_data = imap.fetch(email_ids_range, "(RFC822)")
            if status != 'OK':
                raise Exception("메일 데이터를 가져오는데 실패했습니다.")

            # 가져온 메일은 최신순으로 정렬되어 있지 않으므로, 역순으로 처리합니다.
            print("-" * 50)
            for i in range(len(email_data) -1, -1, -1):
                item = email_data[i]
                # email_data 리스트의 짝수 인덱스는 메타데이터, 홀수 인덱스는 메일 본문 데이터입니다.
                if isinstance(item, tuple):
                    # item[1]에 메일의 전체 원본 데이터가 bytes 형태로 들어있습니다.
                    raw_email = item[1]
                    
                    # bytes를 파싱 가능한 email.message.Message 객체로 변환합니다.
                    msg = email.message_from_bytes(raw_email)

                    # 7단계: 메일 정보 파싱 및 출력
                    subject = decode_mime_header(msg["Subject"])
                    sender = decode_mime_header(msg["From"])
                    date = decode_mime_header(msg["Date"])

                    print(f"보낸 사람: {sender}")
                    print(f"제목: {subject}")
                    print(f"날짜: {date}")
                    
                    # 메일 본문 내용 찾기
                    if msg.is_multipart():
                        # 멀티파트 메일일 경우, 텍스트 파트를 찾습니다.
                        for part in msg.walk():
                            content_type = part.get_content_type()
                            content_disposition = str(part.get("Content-Disposition"))

                            if content_type == "text/plain" and "attachment" not in content_disposition:
                                try:
                                    # charset을 가져와 디코딩 시도, 없으면 utf-8로 기본 설정
                                    charset = part.get_content_charset() or 'utf-8'
                                    body = part.get_payload(decode=True).decode(charset, errors='replace')
                                    print("\n--- 본문 (일부) ---")
                                    print(body.strip()[:300] + "...") # 본문을 300자까지만 표시
                                    break
                                except (UnicodeDecodeError, AttributeError):
                                    continue
                    else:
                        # 멀티파트가 아닌 경우, 바로 본문을 가져옵니다.
                        try:
                            charset = msg.get_content_charset() or 'utf-8'
                            body = msg.get_payload(decode=True).decode(charset, errors='replace')
                            print("\n--- 본문 (일부) ---")
                            print(body.strip()[:300] + "...") # 본문을 300자까지만 표시
                        except (UnicodeDecodeError, AttributeError):
                            print("\n[본문을 표시할 수 없습니다]")

                    print("-" * 50)

except Exception as e:
    print(f"\n[오류 발생] {e}")
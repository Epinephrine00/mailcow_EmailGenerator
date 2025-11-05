
import requests
import json
import random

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

generateID()
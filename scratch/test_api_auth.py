import urllib.request
import json
import ssl

ctx = ssl.create_default_context()
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE

# 1. Login
login_req = urllib.request.Request(
    'http://127.0.0.1:5000/auth/login',
    data=json.dumps({"email": "alex@nova.com", "password": "password123"}).encode('utf-8'),
    headers={'Content-Type': 'application/json'}
)
try:
    login_res = urllib.request.urlopen(login_req, context=ctx)
    token = json.loads(login_res.read())['token']
    print(f"Got token: {token[:10]}...")
except Exception as e:
    print("Login failed:", e)
    if hasattr(e, 'read'): print(e.read())
    exit(1)

# 2. Chatbot
chat_req = urllib.request.Request(
    'http://127.0.0.1:5000/chatbot',
    data=json.dumps({"message": "hello"}).encode('utf-8'),
    headers={'Content-Type': 'application/json', 'Authorization': f'Bearer {token}'}
)
try:
    chat_res = urllib.request.urlopen(chat_req, context=ctx)
    print("Chatbot Success:", chat_res.read())
except Exception as e:
    print("Chatbot Error:", e)
    if hasattr(e, 'read'): print(e.read())

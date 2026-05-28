import urllib.request
import json
import ssl

ctx = ssl.create_default_context()
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE

req = urllib.request.Request(
    'http://127.0.0.1:5000/chatbot',
    data=json.dumps({"message": "hello"}).encode('utf-8'),
    headers={'Content-Type': 'application/json'}
)
try:
    res = urllib.request.urlopen(req, context=ctx)
    print(res.read())
except Exception as e:
    print(e)
    if hasattr(e, 'read'):
        print(e.read())

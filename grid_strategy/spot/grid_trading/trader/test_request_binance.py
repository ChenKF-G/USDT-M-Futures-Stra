from binance.spot import Spot
import requests

# API密钥
API_KEY = '3axe2IyUbJos1WgJPU4qhUHCAlMR6l6JdvCnxDbOfJG4fGV3QAxwA0pMenXrGsIV'
TEST_API_KEY = 'niUPITDJQv8ivGOH4ykkMDIhBExSRoRs1La0mPebRTnY8IO98rYKNC4Q8dSHP24K'

# 密钥
API_SECRET = 'S9DVsK2A95SKqtzWAWPPgAr3wzEyOQhCRReXGacWxg2GoERK35pTeRzmL1CrGRTA'

# client = Spot(
#     api_key=API_KEY,
#     api_secret=API_SECRET,
#     base_url="https://api.binance.com",
#     proxies={
#         "http": "http://127.0.0.1:7897",
#         "https": "http://127.0.0.1:7897"
#     }
# )
# print(client.time())
# print(client.new_listen_key())

url = "https://api.binance.com/api/v3/userDataStream"

headers = {
    "X-MBX-APIKEY": API_KEY
}

res = requests.post(url, headers=headers)

print(res.status_code)
print(res.text)

import requests

def get_public_ip():
    try:
        # 多个备用 API
        urls = [
            'https://api.ipify.org',
            'https://icanhazip.com',
            'https://ifconfig.me/ip'
        ]
        for url in urls:
            resp = requests.get(url, timeout=5)
            if resp.status_code == 200:
                return resp.text.strip()
    except Exception as e:
        print(f"获取 IP 失败: {e}")
    return None

ip = get_public_ip()
print(f"你的公网 IP 是: {ip}")
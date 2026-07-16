"""
Общий клиент OpenAI для summarize.py (применение промта к транскрибации).

trust_env=False специально отключает автоматическое чтение системных
HTTP(S)_PROXY / реестровых прокси-настроек ОС — на машинах с локальным
SOCKS-прокси (VPN/Shadowsocks-клиенты вроде Clash, часто встречается на
Windows) httpx иначе падает с "Unknown scheme for proxy URL", даже если
сам прокси для OpenAI не нужен. В облаке (Amvera) это тоже безопасно —
там просто не должно быть посторонних прокси-переменных.
"""

import httpx
from openai import OpenAI

import config

client = OpenAI(
    api_key=config.OPENAI_API_KEY,
    http_client=httpx.Client(trust_env=False),
)

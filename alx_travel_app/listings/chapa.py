import os
import requests
from django.conf import settings

CHAPA_BASE = "https://api.chapa.co/v1"

def headers():
    return {
        "Authorization": f"Bearer {settings.CHAPA_SECRET_KEY}",
        "Content-Type": "application/json"
    }

def initialize_transaction(payload: dict):

    url = f"{CHAPA_BASE}/transaction/initialize"

    resp = requests.post(url, json=payload, headers=headers(), timeout=15)
    resp.raise_for_status
    return resp.json()

def verify_transaction(tx_ref: str):
    url = f"{CHAPA_BASE}/ transaction/verify/{tx_ref}"
    resp = requests.get(url, headers=headers(), timeout=15)
    resp.raise_for_status()
    return resp.json()

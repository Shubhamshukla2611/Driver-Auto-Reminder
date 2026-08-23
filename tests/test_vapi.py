import os

import requests
from dotenv import load_dotenv


VAPI_ASSISTANT_ID = "f72ab51b-fe01-456a-b5e8-06c6aec69432"


load_dotenv()

try:
    api_key = os.getenv("VAPI_API_KEY")
    phone_number_id = os.getenv("VAPI_PHONE_NUMBER_ID")
    test_phone_number = os.getenv("TEST_PHONE_NUMBER")

    missing = [
        name
        for name, value in {
            "VAPI_API_KEY": api_key,
            "VAPI_PHONE_NUMBER_ID": phone_number_id,
            "TEST_PHONE_NUMBER": test_phone_number,
        }.items()
        if value is None or value == ""
    ]

    if missing:
        raise ValueError(f"Missing environment variables: {', '.join(missing)}")

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }

    payload = {
        "assistantId": VAPI_ASSISTANT_ID,
        "phoneNumberId": phone_number_id,
        "customer": {
            "number": test_phone_number,
        },
    }

    response = requests.post(
        "https://api.vapi.ai/call",
        headers=headers,
        json=payload,
        timeout=30,
    )

    if response.status_code < 200 or response.status_code >= 300:
        print(f"Vapi HTTP status code: {response.status_code}")
        print(f"Vapi response body: {response.text}")
        raise RuntimeError(f"Vapi call failed with status {response.status_code}")

    data = response.json()
    print(f"Call ID: {data.get('id', 'unknown')}")

except Exception as e:
    print(f"Error making Vapi call: {e}")

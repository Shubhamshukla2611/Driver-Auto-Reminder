import os

from dotenv import load_dotenv
from twilio.rest import Client


# Load values from the local .env file
load_dotenv()


try:
    account_sid = os.getenv("TWILIO_ACCOUNT_SID")
    auth_token = os.getenv("TWILIO_AUTH_TOKEN")
    twilio_phone_number = os.getenv("TWILIO_PHONE_NUMBER")
    test_phone_number = os.getenv("TEST_PHONE_NUMBER")

    # Stop early if anything is missing
    missing = [
        name
        for name, value in {
            "TWILIO_ACCOUNT_SID": account_sid,
            "TWILIO_AUTH_TOKEN": auth_token,
            "TWILIO_PHONE_NUMBER": twilio_phone_number,
            "TEST_PHONE_NUMBER": test_phone_number,
        }.items()
        if value is None or value == ""
    ]

    if missing:
        raise ValueError(f"Missing environment variables: {', '.join(missing)}")

    # Create the Twilio client using your account SID and auth token
    client = Client(account_sid, auth_token)

    # Start one outbound call
    call = client.calls.create(
        to=test_phone_number,
        from_=twilio_phone_number,
        url="https://webhooks.twilio.com/v1/Voice/Template/voice_text_to_speech",
    )

    print(f"Call SID: {call.sid}")

except Exception as e:
    print(f"Error making Twilio call: {e}")

import os
import time
from datetime import datetime, timedelta
from pathlib import Path
from urllib.parse import urlencode

from dotenv import load_dotenv
import gspread
from google.oauth2.service_account import Credentials
from twilio.rest import Client


PROJECT_ROOT = Path(__file__).resolve().parents[1]
TWILIO_TRIAL_TEMPLATE_URL = "https://webhooks.twilio.com/v1/Voice/Template/voice_text_to_speech"


def load_project_env():
    load_dotenv(PROJECT_ROOT / ".env")


def build_voice_webhook_url(driver_name, pickup_location, pickup_time):
    load_project_env()
    webhook_url = os.getenv("TWILIO_VOICE_WEBHOOK_URL")
    if not webhook_url:
        raise ValueError("Missing TWILIO_VOICE_WEBHOOK_URL in .env")

    params = {
        "driver_name": driver_name,
        "pickup_location": pickup_location,
        "pickup_time": pickup_time,
    }
    return f"{webhook_url.rstrip('/')}?{urlencode(params)}"


def parse_scheduled_pickup_time(time_string):
    for fmt in ("%d/%m/%Y %H:%M:%S", "%d/%m/%Y %H:%M"):
        try:
            return datetime.strptime(time_string.strip(), fmt)
        except ValueError:
            pass
    raise ValueError(f"Invalid scheduled pickup time: {time_string!r}. Use formats like '21/08/2026 12:00:00' or '21/08/2026 09:00'.")


def build_reminder_message(driver_name, pickup_location, scheduled_pickup_time):
    scheduled_dt = parse_scheduled_pickup_time(scheduled_pickup_time)
    formatted_time = scheduled_dt.strftime("%I:%M %p").lstrip("0")
    return (
        f"Hello {driver_name}. This is a reminder for your scheduled pickup at "
        f"{formatted_time} from {pickup_location}. Please contact the customer to confirm the pickup and head to the pickup location on time."
    )


def normalize_phone_number(phone_value):
    if phone_value is None:
        return None

    phone = str(phone_value).strip()

    if phone.startswith("+"):
        return phone

    if phone.isdigit() and len(phone) == 12 and phone.startswith("91"):
        return "+" + phone

    return phone


def load_google_sheet():
    load_project_env()

    google_sheet_id = os.getenv("GOOGLE_SHEET_ID")
    google_credentials_file = os.getenv("GOOGLE_CREDENTIALS_FILE")

    if not google_sheet_id or not google_credentials_file:
        raise ValueError("Missing GOOGLE_SHEET_ID or GOOGLE_CREDENTIALS_FILE in .env")

    credentials_path = (PROJECT_ROOT / google_credentials_file).resolve()

    scopes = [
        "https://www.googleapis.com/auth/spreadsheets",
        "https://www.googleapis.com/auth/drive",
    ]

    credentials = Credentials.from_service_account_file(credentials_path, scopes=scopes)
    client = gspread.authorize(credentials)
    sheet = client.open_by_key(google_sheet_id)
    return sheet.get_worksheet(0)


def load_twilio_client():
    load_project_env()

    account_sid = os.getenv("TWILIO_ACCOUNT_SID")
    auth_token = os.getenv("TWILIO_AUTH_TOKEN")
    twilio_phone_number = os.getenv("TWILIO_PHONE_NUMBER")

    missing = [
        name
        for name, value in {
            "TWILIO_ACCOUNT_SID": account_sid,
            "TWILIO_AUTH_TOKEN": auth_token,
            "TWILIO_PHONE_NUMBER": twilio_phone_number,
        }.items()
        if value is None or value == ""
    ]

    if missing:
        raise ValueError(f"Missing Twilio environment variables: {', '.join(missing)}")

    return Client(account_sid, auth_token), twilio_phone_number


def main():
    while True:
        worksheet = load_google_sheet()
        rows = worksheet.get_all_records()
        header_row = worksheet.row_values(1)
        call_status_col = header_row.index("Call Status") + 1 if "Call Status" in header_row else None
        call_sid_col = header_row.index("Call SID") + 1 if "Call SID" in header_row else None

        now = datetime.now()
        print(f"Current time: {now.strftime('%Y-%m-%d %H:%M:%S')}")

        for row_number, row in enumerate(rows, start=2):
            driver_name = (row.get("Driver Name") or "").strip()
            driver_phone = normalize_phone_number(row.get("Driver Phone"))
            pickup_location = (row.get("Pickup Location") or "").strip()
            scheduled_pickup_text = (row.get("Pickup Time") or "").strip()
            call_status = str(row.get("Call Status") or "").strip()

            if call_status == "Called":
                print(f"Skipping driver {driver_name}: Call Status is already Called")
                continue

            if not driver_name or not driver_phone or not pickup_location or not scheduled_pickup_text:
                continue

            try:
                scheduled_pickup = parse_scheduled_pickup_time(scheduled_pickup_text)
            except ValueError as e:
                print(f"Skipping driver {driver_name}: {e}")
                continue

            reminder_datetime = scheduled_pickup - timedelta(minutes=30)
            reminder_time = reminder_datetime.time()

            print(f"Driver: {driver_name}")
            print(f"Pickup Location: {pickup_location}")
            print(f"Scheduled Pickup Time: {scheduled_pickup_text}")
            print(f"Reminder Time: {reminder_time.strftime('%H:%M:%S')}")
            print(f"Current Time: {now.strftime('%H:%M:%S')}")

            difference_seconds = abs((now - reminder_datetime).total_seconds())
            trigger_call = difference_seconds <= 60

            if trigger_call:
                print("Call triggered: YES")
                dynamic_message = build_reminder_message(driver_name, pickup_location, scheduled_pickup_text)
                print(f"Dynamic reminder message: {dynamic_message}")

                call = None
                try:
                    client, twilio_phone_number = load_twilio_client()
                    webhook_url = build_voice_webhook_url(driver_name, pickup_location, scheduled_pickup_text)
                    print(f"Dynamic reminder webhook URL: {webhook_url}")
                    print(f"DEBUG driver_phone = {driver_phone!r}")

                    call = client.calls.create(
                        to=driver_phone,
                        from_=twilio_phone_number,
                        url=webhook_url,
                        method="POST",
                    )
                    print(f"Twilio Call SID: {call.sid}")
                except Exception as e:
                    print(f"Dynamic webhook call failed before creation: {e}")
                    print("Falling back to the existing Twilio trial template call.")
                    try:
                        client, twilio_phone_number = load_twilio_client()
                        fallback_call = client.calls.create(
                            to=driver_phone,
                            from_=twilio_phone_number,
                            url=TWILIO_TRIAL_TEMPLATE_URL,
                        )
                        print(f"Fallback Twilio Call SID: {fallback_call.sid}")
                        call = fallback_call
                    except Exception as fallback_error:
                        print(f"Twilio fallback error: {fallback_error}")
                        if call_status_col is not None:
                            worksheet.update_cell(row_number, call_status_col, "")
                        print(f"Call failed for row {row_number}; status left blank for retry")
                        continue

                try:
                    if call_status_col is not None:
                        worksheet.update_cell(row_number, call_status_col, "Called")
                    if call_sid_col is not None:
                        worksheet.update_cell(row_number, call_sid_col, call.sid)
                    print(f"Updated row {row_number} Call Status to Called")
                except Exception as sheet_error:
                    print(f"Google Sheets update failed after call creation: {sheet_error}")
                    print("Do not retry with the fallback because the outbound call already succeeded.")
                    raise
            else:
                print("Call triggered: NO")

            print("-" * 40)

        print("Waiting 2 minutes before next check...")
        time.sleep(120)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("Agent stopped.")
    except Exception as e:
        print(f"Error: {e}")

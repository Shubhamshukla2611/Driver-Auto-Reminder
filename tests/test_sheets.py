import os

from dotenv import load_dotenv
import gspread
from google.oauth2.service_account import Credentials


# 1) Load environment variables from the .env file
load_dotenv()


try:
    # 2) Read required values from .env
    google_sheet_id = os.getenv("GOOGLE_SHEET_ID")
    google_credentials_file = os.getenv("GOOGLE_CREDENTIALS_FILE")

    # 3) Stop early if anything is missing
    missing = [
        name
        for name, value in {
            "GOOGLE_SHEET_ID": google_sheet_id,
            "GOOGLE_CREDENTIALS_FILE": google_credentials_file,
        }.items()
        if value is None or value == ""
    ]

    if missing:
        raise ValueError(f"Missing environment variables: {', '.join(missing)}")

    # 4) Tell Google which permissions this service account should use
    scopes = [
        "https://www.googleapis.com/auth/spreadsheets",
        "https://www.googleapis.com/auth/drive",
    ]

    # 5) Load the service-account JSON file and create credentials
    credentials = Credentials.from_service_account_file(
        google_credentials_file,
        scopes=scopes,
    )

    # 6) Connect to Google Sheets using gspread
    client = gspread.authorize(credentials)

    # 7) Open the spreadsheet by its ID
    sheet = client.open_by_key(google_sheet_id)

    # 8) Open the first worksheet in that spreadsheet
    worksheet = sheet.get_worksheet(0)

    # 9) Read all rows and print them
    rows = worksheet.get_all_records()
    print(rows)

except Exception as e:
    print(f"Error reading Google Sheet: {e}")

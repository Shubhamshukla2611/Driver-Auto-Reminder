# Driver Pickup Reminder Agent

A Python-based automated driver pickup reminder system that reads scheduled pickup information from Google Sheets, monitors pickup times, detects when a reminder is due 30 minutes before pickup, and triggers a Twilio voice call to the driver. The system is designed to reduce manual follow-up by automating reminder calls for drivers who have upcoming pickups.

---

## Project Overview

This project solves a practical operational problem: drivers often need a reminder before they reach a pickup location, but doing this manually is repetitive and easy to miss. The application addresses this by reading a live Google Sheet containing driver and pickup data, continuously checking whether any reminder is due, and creating a Twilio outbound call when the schedule reaches the configured reminder window.

The automated reminder process is useful for operations teams, dispatch tracking, transportation workflows, and time-sensitive driver coordination. In this implementation, Google Sheets acts as the data source and scheduling record, while Python acts as the monitor and decision engine. The agent reads rows, extracts the driver name, phone number, pickup location, and pickup time, and then compares the current time with the calculated reminder time.

The reminder logic is based on a 30-minute lead time. For each pickup record, the system calculates:

scheduled pickup time - 30 minutes = reminder time

If the current time falls within a small monitoring window around that reminder time, the application triggers a Twilio call. Twilio is used to place the outbound voice reminder, while the Google Sheet is updated to reflect the call status and capture the Twilio Call SID. Duplicate reminders are prevented by checking whether a row is already marked as Called before creating a new call.

This is a simple but useful automation project designed to demonstrate Python integration with spreadsheets, cloud communication APIs, and scheduled decision logic in an internship setting.

---

## Key Features

The following features are implemented in the current project and match the actual codebase:

- Google Sheets integration using gspread
- Driver data retrieval from worksheet rows
- Scheduled pickup time parsing using Python datetime logic
- Reminder calculation based on pickup time minus 30 minutes
- Periodic monitoring of rows in the sheet
- Automatic Twilio outbound call triggering
- Indian phone-number normalization before call creation
- Duplicate-call prevention using Call Status
- Capture and storage of Twilio Call SID
- Dynamic reminder-message generation
- Flask-based webhook server for TwiML voice response
- ngrok-based manual webhook testing flow
- Error handling for missing environment variables, invalid data, and call failures
- Twilio Trial fallback behavior for calls that cannot use the personalized webhook flow

The system does not claim a full production-grade call platform; it demonstrates the working automation logic and the practical Trial limitation that currently affects personalized webhook-based outbound voice delivery.

---

## System Architecture

### Main reminder flow

```text
Google Sheets
      |
      v
Python Reminder Agent
      |
      v
Read Driver + Pickup Data
      |
      v
Parse Pickup Date/Time
      |
      v
Pickup Time - 30 Minutes
      |
      v
Reminder Window Reached?
      |
     YES
      |
      v
Twilio Voice API
      |
      v
Driver Phone Call
      |
      v
Update Google Sheet
      |
      v
Call Status / Call SID
```

### Flask webhook flow

```text
Twilio
   |
   v
Public ngrok URL
   |
   v
Flask /voice endpoint
   |
   v
Dynamic TwiML
   |
   v
<Response>
   <Say>...</Say>
   </Response>
```

The webhook endpoint was tested independently using curl through ngrok. This confirms that the Flask application and TwiML response generation work separately from the live Twilio Trial account restriction affecting the actual outbound call configuration.

---

## Complete Project Workflow

The application operates in the following sequence:

1. Driver pickup information is stored in a Google Sheet.
2. The script in src/reminder_agent.py reads the worksheet and loads the active rows.
3. It retrieves the driver name, driver phone number, pickup location, pickup time, and any existing Call Status.
4. It parses the pickup time into a Python datetime object.
5. It calculates the reminder time as pickup time minus 30 minutes.
6. It compares the current time to the reminder time using a small monitoring window.
7. When the reminder window is reached, the application attempts to create a Twilio outbound call.
8. The Twilio Call SID is captured if the call is created successfully.
9. The row is updated with Call Status = Called and the Call SID value.
10. Future monitoring cycles skip rows already marked as Called.
11. The agent continues running and re-checks the sheet every 2 minutes.

The current monitoring interval is 2 minutes, which means the process checks the sheet and evaluates reminder conditions on that cadence.

---

## Google Sheets Data Schema

The application currently reads the following data from the sheet and uses it in the reminder logic.

| Column | Purpose | Example |
|---|---|---|
| Driver Name | Driver name used in the reminder message | Example Driver |
| Driver Phone | Phone number to call | +91XXXXXXXXXX |
| Pickup Location | Pickup location included in the reminder | Dwarka Delhi |
| Pickup Time | Scheduled pickup date and time | 23/08/2026 23:20:00 |
| Call Status | Tracks whether a reminder has already been processed | Called |
| Call SID | Twilio call identifier saved after outbound call creation | CA... |

The code currently reads and uses:

- Driver Name
- Driver Phone
- Pickup Location
- Pickup Time
- Call Status

It optionally records Call SID if the column exists in the sheet. The code does not require Call SID to exist for the reminder logic to run, but it will write to it when present.

---

## Reminder Logic

The implemented reminder algorithm is straightforward and intentionally lightweight.

```text
scheduled pickup
       ↓
scheduled pickup - 30 minutes
       ↓
reminder time
       ↓
compare with current time
       ↓
trigger when inside the configured reminder window
```

The project calculates the reminder time by subtracting 30 minutes from the scheduled pickup time. It then compares the current time to that target. The implementation does not use a long range or a complex scheduler; instead, it checks the sheet every 2 minutes and triggers a reminder when the current time is within a small time window around the reminder time.

This works in combination with the 2-minute polling loop: the sheet is checked often enough to catch the reminder window without requiring a complex event-driven scheduler. The reminder logic is designed to be simple and reliable for an internship-level automation project.

---

## Phone Number Normalization

The application normalizes Indian mobile numbers before making the Twilio call. The current behavior is intentionally simple and matches the actual code:

```text
918130390911
      ↓
+918130390911
```

Numbers that already begin with `+` are kept as-is. The code does not add more complex validation rules beyond this behavior. This is a practical normalization step to make the number suitable for Twilio outbound calling.

---

## Twilio Voice Integration

The project uses Twilio to trigger outbound voice reminders. The environment variables used by the runtime are:

- TWILIO_ACCOUNT_SID
- TWILIO_AUTH_TOKEN
- TWILIO_PHONE_NUMBER

The script creates a Twilio client using the account SID and auth token, then calls the Twilio Calls API to place an outbound call using the configured number as the sender. When a call is created, Twilio returns a Call SID, which is captured and written back to the Google Sheet. The row is then marked in the Call Status column to prevent duplicate calls on subsequent monitoring cycles.

The system is designed to store a record of the call outcome in the spreadsheet so that the reminder process can be audited and repeated calls can be prevented.

---

## Twilio Trial Account Limitation

## Twilio Trial Account Limitation

This is a critical point for the project and must be documented accurately.

The current Twilio Trial account does allow the application to create outbound calls to permitted and verified destination numbers, and the project successfully generated Twilio Call SIDs during development. However, the custom outbound webhook call configuration used by the personalized dynamic reminder flow was rejected by the current Trial account because the parameters associated with that voice configuration are restricted on Trial accounts.

Because of that account restriction, the application falls back to the existing Twilio Trial voice template when the custom webhook call cannot be created. In other words:

- Actual Trial outbound call: Twilio Trial template call → WORKING
- Independent custom webhook: Flask + TwiML + ngrok → TESTED SUCCESSFULLY
- Personalized webhook used by actual Trial outbound call: BLOCKED BY CURRENT TWILIO TRIAL ACCOUNT RESTRICTION

This distinction is important. The personalized dynamic TwiML endpoint exists and functions independently, but it is not currently used for the actual outbound Trial call because the current account does not permit that configuration. A production or non-trial Twilio setup would be needed to use the personalized webhook-based outbound voice flow for real driver calls.

The project also respects the standard Trial limitation on recipient verification: Trial accounts restrict which destination numbers can receive calls. This is an account-level limitation rather than a bug in the reminder logic.

---

## Flask + TwiML Webhook

The project includes a Flask application in src/voice_server.py that exposes the /voice route.

### Endpoint

- Method: GET and POST
- Route: /voice

### Request parameters

The endpoint reads the following values from the incoming request:

- driver_name
- pickup_location
- pickup_time

It then builds a dynamic reminder sentence and returns a TwiML VoiceResponse containing a `<Say>` element. The generated XML response is returned with the MIME type application/xml.

Example logic:

```python
response = VoiceResponse()
response.say(dynamic_message)
return Response(str(response), mimetype="application/xml")
```

This is the mechanism the application uses to generate a personalized spoken message based on the driver name, pickup location, and scheduled pickup time.

### Manual tested flow

The webhook was manually tested independently using curl and ngrok. The flow is:

```text
curl
  ↓
ngrok
  ↓
Flask /voice
  ↓
dynamic TwiML
  ↓
<Response><Say>...</Say></Response>
```

Example command with placeholder values only:

```bash
curl -X POST "https://your-ngrok-url/voice" \
  -d "driver_name=John" \
  -d "pickup_location=Dwarka Delhi" \
  -d "pickup_time=10:51 PM"
```

This does not include a real ngrok URL or any real secrets.

---

## Google Sheets Integration

The script relies on gspread and a Google service account to access the spreadsheet. The app loads a JSON service-account file from the project environment and uses it to authenticate with Google. Once authenticated, the project opens the spreadsheet using its Google Sheet ID and reads the first worksheet.

The integration supports:

- reading rows from the sheet
- identifying the correct columns for schedule tracking
- detecting rows that require a reminder
- updating Call Status after a call attempt
- writing Call SID if the call is created successfully

The Google Sheet must be shared with the Google service account email so the service account has permission to read and write the spreadsheet. The service-account file is sensitive and should never be committed or exposed in documentation.

---

## Environment Variables

The runtime expects the following environment variables in a local .env file.

```env
GOOGLE_SHEET_ID=
GOOGLE_CREDENTIALS_FILE=
TWILIO_ACCOUNT_SID=
TWILIO_AUTH_TOKEN=
TWILIO_PHONE_NUMBER=
TWILIO_VOICE_WEBHOOK_URL=
```

### Variable purposes

- GOOGLE_SHEET_ID: ID of the Google Sheet to read and update
- GOOGLE_CREDENTIALS_FILE: path to the Google service-account JSON file
- TWILIO_ACCOUNT_SID: Twilio account identifier
- TWILIO_AUTH_TOKEN: Twilio API secret token
- TWILIO_PHONE_NUMBER: Twilio phone number used for outbound calls
- TWILIO_VOICE_WEBHOOK_URL: public URL used by the dynamic TwiML reminder flow

NEVER commit .env to GitHub.

---

## Installation / Setup

### Clone repository

```bash
git clone https://github.com/your-username/driver-reminder.git
cd driver-reminder
```

### Create virtual environment

On Windows PowerShell:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

### Install dependencies

The project uses the standard dependency file name requirements.txt.

```bash
pip install -r requirements.txt
```

### Configure .env

Create a local .env file in the project root and set the required variables listed above. Do not store real secrets in version control.

### Configure Google Sheets

- Create or select a Google Cloud project
- Create a service account
- Download the JSON key file
- Save it in the project directory or configure the path in GOOGLE_CREDENTIALS_FILE
- Share the spreadsheet with the service account email

### Configure Twilio

- Add the Twilio Account SID and Auth Token
- Set the Twilio phone number used for outbound calls
- Use a verified destination number if testing with a Trial account

### Configure webhook testing

The Flask endpoint in src/voice_server.py can be run locally for testing and exposed using ngrok so that the public URL can be tested by Twilio or curl. This is a development/test setup and is not treated as a production deployment configuration.

---

## Running the Application

The current source files are inside the src directory. To run the reminder agent:

```bash
python src/reminder_agent.py
```

To run the local webhook server for manual TwiML testing:

```bash
python src/voice_server.py
```

The reminder agent is a continuous monitoring process and checks the sheet every 2 minutes. It is not intended to be run as a one-off script for a single call unless manually triggered for testing.

---

## Testing

The repository contains exploratory and validation scripts under tests/ rather than a formal automated test suite. The actual files present in the repository include:

- test_sheets.py
- test_time.py
- test_twilio.py
- test_vapi.py

### test_sheets.py

Checks Google Sheet access and reads the worksheet using gspread and the service account.

### test_time.py

This file is present but currently empty. It does not contain a running test implementation.

### test_twilio.py

This script attempts to create a Twilio call using the configured environment variables and the Twilio Trial template.

### test_vapi.py

This script was exploratory and is not part of the final reminder application flow. It was used to test a separate Vapi integration concept and is not part of the production workflow described here.

### Manual webhook validation

The Flask endpoint was validated with curl using example values only:

```bash
curl -X POST "https://your-ngrok-url/voice" \
  -d "driver_name=John" \
  -d "pickup_location=Dwarka Delhi" \
  -d "pickup_time=10:51 PM"
```

This is a safe example and does not expose any real credentials or real ngrok addresses.

---

## Error Handling

The current code handles several real runtime conditions in a practical way:

- Missing environment variables: raises a ValueError and stops startup for invalid configuration
- Invalid pickup time format: logs the driver row as skipped and continues
- Missing required row data: skips incomplete rows without failing the whole sheet scan
- Twilio call failure before a call is created: logs the issue and tries the Trial template fallback
- Google Sheets update failure after call creation: logs the issue and raises an exception rather than retrying with a second fallback call
- Duplicate-call prevention: if Call Status is already set to Called, the row is skipped

The fallback behavior is intentionally limited so that it is used only when the initial Twilio client.calls.create() call itself fails before a call is created. This prevents duplicate call attempts after a successful outbound call has already been placed.

---

## Project Structure

The final directory structure is as follows:

```text
Driver Reminder/
│
├── .venv/
├── .env
├── .gitignore
├── .python-version
├── pyproject.toml
├── requirements.txt
├── README.md
├── service-account.json
├── src/
│   ├── main.py
│   ├── reminder_agent.py
│   └── voice_server.py
├── tests/
│   ├── test_sheets.py
│   ├── test_time.py
│   ├── test_twilio.py
│   └── test_vapi.py
├── uv.lock
├── __pycache__/
└── .git/
```

### Important files and folders

- src/: Application source code
- tests/: Local exploratory and verification scripts
- .env: Local environment configuration; must never be committed
- service-account.json: Google service-account credentials; sensitive and excluded from Git
- README.md: Project documentation
- requirements.txt: Python dependencies used by the project
- .gitignore: Protects secrets, local config, and generated artifacts
- pyproject.toml: Python project metadata and dependency configuration

---

## Security

This project works with credentials, API tokens, and service-account access, so security is a priority.

- .env must never be committed to GitHub
- Twilio Auth Token must remain private
- Google service-account JSON files must remain private
- Credentials should never be hardcoded into the source code
- Real phone numbers should not be placed in documentation
- Real ngrok URLs should not be treated as permanent production endpoints
- Sensitive files should be protected using .gitignore and local-only configuration

---

## Current Project Status

| Component | Status |
|---|---|
| Google Sheets integration | Working |
| Driver data reading | Working |
| Pickup time parsing | Working |
| 30-minute reminder detection | Working |
| 2-minute monitoring loop | Working |
| Phone normalization | Working |
| Twilio outbound call creation | Working within Trial restrictions |
| Call SID tracking | Working |
| Call Status update | Working |
| Duplicate-call prevention | Working |
| Flask /voice endpoint | Working |
| Dynamic TwiML generation | Tested independently |
| Personalized outbound Trial voice | Blocked by current Trial restriction |
| Production deployment | Not configured unless actually present |

---

## Known Limitations

The project has several important limitations that should be clearly understood:

1. Twilio Trial restrictions still apply to the personalized dynamic webhook call path.
2. Trial destination numbers must be verified and permitted by Twilio.
3. Personalized outbound voice requires an appropriate non-trial or production Twilio configuration.
4. The current reminder agent uses polling every 2 minutes rather than a true event-driven scheduler.
5. The local Flask development server and ngrok flow are intended for testing, not production deployment.
6. The reminder agent depends on the host machine/process staying active unless deployed to a reliable environment.

These limitations do not invalidate the project; they simply reflect the current implementation and the constraints of the current Twilio account.

---

## Future Improvements

The following are realistic future improvements for this project, but they are not implemented features of the current codebase:

- production Twilio account with full voice customization
- personalized outbound voice workflow for all calls
- cloud deployment for the reminder agent
- event-driven scheduling instead of polling
- configurable retry strategy with retry limits
- call logs and operational analytics
- admin dashboard for dispatcher visibility
- notification alerts when calls fail
- timezone-aware scheduling for multi-region operations
- database-backed ride management
- production WSGI server for Flask
- health checks and monitoring for the reminder service

These are future capability enhancements rather than existing features.

---

## Internship / Project Summary

This project demonstrates the practical use of Python automation, API integration, spreadsheet-driven workflows, and cloud communication tools in a single internship-ready application. It integrates Google Sheets as a scheduling source, uses Python to monitor time-based events, creates outbound voice calls via Twilio, records the call result back to the sheet, and exposes a Flask-based webhook to generate dynamic TwiML content.

The project also highlights important engineering practices such as time-based logic, environment configuration, secure credential management, and honest handling of account-level platform restrictions. While the personalized outbound voice flow is currently limited by the Twilio Trial account, the project still demonstrates a functioning reminder automation workflow, a strong API integration pattern, and a clear understanding of real-world operational constraints.

---

## Final Note

This project is an internship-friendly automation prototype built to show real-world problem solving with Python, Google Sheets, Twilio, and Flask. It is effective as a demonstration of scheduling logic, API integration, and secure configuration handling, but it is not presented as a full production deployment system.

from flask import Flask, Response, request
from twilio.twiml.voice_response import VoiceResponse


app = Flask(__name__)


@app.route("/voice", methods=["GET", "POST"])
def voice():
    driver_name = request.values.get("driver_name", "Driver")
    pickup_location = request.values.get("pickup_location", "the pickup location")
    pickup_time = request.values.get("pickup_time", "your scheduled time")

    dynamic_message = (
        f"Hello {driver_name}. This is your driver pickup reminder. "
        f"Your pickup is scheduled at {pickup_time} from {pickup_location}. "
        "Please be ready for the pickup and proceed to the location on time."
    )

    response = VoiceResponse()
    response.say(dynamic_message)
    return Response(str(response), mimetype="application/xml")


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)

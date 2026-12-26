import os
import re
import html
import requests


VOICE_MESSAGES = {
    "en": (
        "Hello. This is Dellivery calling about your delivery. "
        "We could not reach you earlier. Please contact our delivery "
        "team to arrange another attempt. Thank you."
    ),
    "hinglish": (
        "Namaste. Dellivery se aapki delivery ke baare mein call hai. "
        "Hum aapse pehle connect nahi kar paaye. Kripya delivery team "
        "se sampark karein. Dhanyavaad."
    ),
    "hi": (
        "नमस्ते। डिलीवरी के संबंध में डेलिवरी की ओर से कॉल है। "
        "हम पहले आपसे संपर्क नहीं कर पाए। कृपया दोबारा डिलीवरी "
        "की व्यवस्था के लिए हमारी टीम से संपर्क करें। धन्यवाद।"
    ),
    "ta": (
        "வணக்கம். உங்கள் விநியோகம் தொடர்பாக டெல்வரியிலிருந்து "
        "அழைக்கிறோம். முன்பு உங்களைத் தொடர்புகொள்ள முடியவில்லை. "
        "மீண்டும் விநியோகத்தை ஏற்பாடு செய்ய எங்கள் குழுவைத் "
        "தொடர்புகொள்ளவும். நன்றி."
    )
}


def place_delivery_voice_call(phone, language="en"):
    if os.getenv("TWILIO_ENABLED", "false").lower() != "true":
        return {"status": "skipped_disabled"}

    account_sid = os.getenv("TWILIO_ACCOUNT_SID")
    auth_token = os.getenv("TWILIO_AUTH_TOKEN")
    from_number = os.getenv("TWILIO_FROM_NUMBER")

    if not all([account_sid, auth_token, from_number]):
        return {"status": "skipped_missing_config"}

    if not phone or not re.fullmatch(r"\+[1-9]\d{7,14}", str(phone)):
        return {"status": "skipped_invalid_number"}

    message = VOICE_MESSAGES.get(language, VOICE_MESSAGES["en"])
    safe_message = html.escape(message, quote=True)

    language_codes = {
        "en": "en-IN",
        "hinglish": "hi-IN",
        "hi": "hi-IN",
        "ta": "ta-IN"
    }
    voice_language = language_codes.get(language, "en-IN")

    twiml = (
        '<Response><Say language="'
        + voice_language
        + '">'
        + safe_message
        + '</Say><Hangup/></Response>'
    )

    url = (
        "https://api.twilio.com/2010-04-01/Accounts/"
        + account_sid
        + "/Calls.json"
    )

    try:
        response = requests.post(
            url,
            data={
                "To": phone,
                "From": from_number,
                "Twiml": twiml
            },
            auth=(account_sid, auth_token),
            timeout=15
        )
        response.raise_for_status()
        call_data = response.json()

        return {
            "status": "submitted",
            "call_sid": call_data.get("sid")
        }

    except requests.RequestException:
        return {"status": "failed"}

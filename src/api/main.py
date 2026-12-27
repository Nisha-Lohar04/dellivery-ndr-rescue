import os
from pathlib import Path
import re

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field
import asyncio
from fastapi import BackgroundTasks

from src.services.tms_client import TMSClient
from src.services.conversation_store import ConversationStore
from src.services.ndr_workflow import process_ndr
from src.services.reminder_store import ReminderStore
from src.agents.rule_engine import decide_action
from src.config.brand_config import (
    get_brand_config,
    EXECUTABLE_ACTIONS,
)
from src.services.groq_classifier import classify_intent


app = FastAPI(
    title="Dellivery NDR Rescue API",
    version="1.0.0"
)


@app.get("/", response_class=HTMLResponse)
def home():
    return HTMLResponse("""
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Dellivery NDR Rescue</title>
        <style>
            * { box-sizing: border-box; }
            body {
                margin: 0;
                font-family: Arial, sans-serif;
                background: #f4f7fb;
                color: #172033;
            }
            .container {
                max-width: 850px;
                margin: 80px auto;
                padding: 24px;
            }
            .card {
                background: white;
                padding: 48px;
                border-radius: 18px;
                box-shadow: 0 8px 30px rgba(0,0,0,0.06);
            }
            .tag {
                color: #087f5b;
                font-weight: bold;
                font-size: 14px;
            }
            h1 {
                font-size: 38px;
                margin-bottom: 12px;
            }
            p {
                line-height: 1.7;
                color: #596579;
            }
            .links {
                display: flex;
                flex-wrap: wrap;
                gap: 12px;
                margin-top: 28px;
            }
            a {
                text-decoration: none;
                padding: 12px 18px;
                border-radius: 8px;
                background: #edf2ff;
                color: #2546a8;
                font-weight: bold;
            }
            a.primary {
                background: #2546a8;
                color: white;
            }
            footer {
                margin-top: 28px;
                color: #8791a3;
                font-size: 13px;
            }
        </style>
    </head>
    <body>
        <main class="container">
            <section class="card">
                <div class="tag">● SERVICE ONLINE</div>
                <h1>Dellivery NDR Rescue</h1>
                <p>
                    An AI-assisted delivery recovery platform that helps
                    businesses reduce failed deliveries through multilingual
                    customer conversations and automated TMS workflows.
                </p>
                <p>
                    Supporting English, Hindi, Hinglish and Tamil.
                </p>
                <div class="links">
                    <a class="primary" href="/docs">Explore API</a>
                    <a href="/health">Health Status</a>
                    <a href="/ops">Operations Dashboard</a>
                    <a href="/chat">Customer Chat</a>
                </div>
                <footer>
                    Dellivery NDR Rescue · API Version 1.0.0
                </footer>
            </section>
        </main>
    </body>
    </html>
    """)



EVAL_ENABLED = os.getenv(
    "EVAL_API_ENABLED", "false"
).lower() == "true"

conversation_store = ConversationStore()

# Keep authenticated TMS clients and brand settings available
# during active conversations.
conversation_clients = {}
conversation_brand_configs = {}


class StartConversationRequest(BaseModel):
    awb: str = Field(min_length=1)
    tms_api_key: str = Field(min_length=1)
    brand_config: dict | None = None

class CustomerChatStartRequest(BaseModel):
    awb: str = Field(min_length=1)


class CustomerMessageRequest(BaseModel):
    text: str = Field(min_length=1)


def require_eval_enabled():
    if not EVAL_ENABLED:
        raise HTTPException(
            status_code=404,
            detail="Evaluation API is disabled"
        )


def get_response_language(language, brand_config):
    if language in brand_config["supported_languages"]:
        return language

    return "en"


def opening_message(name, reason, language, brand_config=None):
    brand_config = get_brand_config(brand_config)
    language = get_response_language(language, brand_config)
    name = name or "there"

    messages = {
        "en": {
            "CUSTOMER_NOT_REACHABLE":
                f"Hi {name}, we tried delivering your order but couldn't reach you. Would you like us to arrange another delivery attempt?",
            "ADDRESS_ISSUE":
                f"Hi {name}, we had trouble locating your delivery address. Could you help us confirm your address?",
            "FUTURE_DELIVERY_REQUESTED":
                f"Hi {name}, we'd like to arrange a convenient delivery time for your order. Which day would work for you?",
            "COD_NOT_READY":
                f"Hi {name}, your order is ready for delivery. Would you prefer to keep Cash on Delivery or discuss another payment option?",
            "CUSTOMER_REFUSED":
                f"Hi {name}, we understand there was an issue with accepting your delivery. Could you tell us how you'd like to proceed?"
        },
        "hi": {
            "CUSTOMER_NOT_REACHABLE":
                f"नमस्ते {name}, हम आपका ऑर्डर डिलीवर करने आए थे, लेकिन आपसे संपर्क नहीं हो पाया। क्या हम दोबारा डिलीवरी की व्यवस्था करें?",
            "ADDRESS_ISSUE":
                f"नमस्ते {name}, हमें आपका पता ढूँढने में परेशानी हुई। क्या आप अपना पता कन्फर्म कर सकते हैं?",
            "FUTURE_DELIVERY_REQUESTED":
                f"नमस्ते {name}, आप किस दिन अपना ऑर्डर प्राप्त करना चाहेंगे?",
            "COD_NOT_READY":
                f"नमस्ते {name}, क्या आप कैश ऑन डिलीवरी रखना चाहेंगे या कोई दूसरा भुगतान विकल्प चुनना चाहेंगे?",
            "CUSTOMER_REFUSED":
                f"नमस्ते {name}, कृपया बताएं कि आप अपने ऑर्डर के साथ आगे कैसे बढ़ना चाहेंगे?"
        },
        "hinglish": {
            "CUSTOMER_NOT_REACHABLE":
                f"Hi {name}, hum aapka order deliver nahi kar paaye kyunki aapse contact nahi ho paya. Kya hum dobara delivery arrange karein?",
            "ADDRESS_ISSUE":
                f"Hi {name}, aapka address locate karne mein problem hui. Kya aap apna address confirm kar sakte hain?",
            "FUTURE_DELIVERY_REQUESTED":
                f"Hi {name}, aapko delivery kis din convenient rahegi?",
            "COD_NOT_READY":
                f"Hi {name}, kya aap Cash on Delivery continue karna chahenge ya koi aur payment option discuss karna chahenge?",
            "CUSTOMER_REFUSED":
                f"Hi {name}, aap batayein ki aap apne order ke saath kaise proceed karna chahenge?"
        },
        "ta": {
            "CUSTOMER_NOT_REACHABLE":
                f"வணக்கம் {name}, உங்கள் ஆர்டரை வழங்க முயற்சித்தோம், ஆனால் உங்களைத் தொடர்புகொள்ள முடியவில்லை. மீண்டும் டெலிவரி செய்யலாமா?",
            "ADDRESS_ISSUE":
                f"வணக்கம் {name}, உங்கள் முகவரியைக் கண்டறிவதில் சிக்கல் ஏற்பட்டது. உங்கள் முகவரியை உறுதிப்படுத்த முடியுமா?",
            "FUTURE_DELIVERY_REQUESTED":
                f"வணக்கம் {name}, எந்த நாளில் உங்கள் ஆர்டரைப் பெற விரும்புகிறீர்கள்?",
            "COD_NOT_READY":
                f"வணக்கம் {name}, பணம் செலுத்தும் முறையைப் பற்றி பேசலாமா?",
            "CUSTOMER_REFUSED":
                f"வணக்கம் {name}, உங்கள் ஆர்டரைப் பற்றி எவ்வாறு தொடர விரும்புகிறீர்கள்?"
        }
    }

    language_messages = messages.get(language, messages["en"])

    message = language_messages.get(
        reason,
        language_messages["CUSTOMER_NOT_REACHABLE"]
    )

    return f"{brand_config['brand_name']}: {message}"


@app.get("/health")
def health_check():
    return {"status": "healthy"}


@app.get("/api/eval/status")
def evaluation_status():
    return {"enabled": EVAL_ENABLED}

async def send_reminder_if_no_reply(conversation_id, awb, language, phone=None, voice_call_consent=False):
    delay = int(os.getenv("NDR_REMINDER_DELAY_SECONDS", "60"))

    await asyncio.sleep(delay)

    conversation = conversation_store.get(conversation_id)

    if not conversation or conversation["status"] != "active":
        return

    if conversation["customer_turns"]:
        return

    reminder_store = ReminderStore()

    if not reminder_store.record_reminder_sent(conversation_id):
        return

    messages = {
        "en": "We couldn't reach you for your delivery. Would you like to arrange another delivery attempt?",
        "hinglish": "Hum aapse delivery ke liye connect nahi kar paaye. Kya aap dobara delivery arrange karna chahenge?",
        "hi": "हम आपसे डिलीवरी के लिए संपर्क नहीं कर पाए। क्या हम दोबारा डिलीवरी की व्यवस्था करें?",
        "ta": "உங்கள் விநியோகத்திற்காக உங்களைத் தொடர்புகொள்ள முடியவில்லை. மீண்டும் டெலிவரி செய்யலாமா?"
    }

    reply = messages.get(language, messages["en"])

    conversation_store.add_assistant_message(
        conversation_id, reply
    )

    conversation_store.record_event(
        conversation_id,
        awb,
        "reminder_sent"
    )

    await asyncio.sleep(delay)

    conversation = conversation_store.get(conversation_id)

    if (
        conversation
        and conversation["status"] == "active"
        and not conversation["customer_turns"]
    ):
        # Attempt one optional voice call after the chat reminder.
        if (
            voice_call_consent is True
            and phone
            and os.getenv("TWILIO_ENABLED", "false").lower() == "true"
            and reminder_store.record_voice_call_attempted(conversation_id)
        ):
            from src.services.voice_service import place_delivery_voice_call

            result = place_delivery_voice_call(phone, language)

            if result.get("status") == "submitted":
                conversation_store.record_event(
                    conversation_id, awb, "voice_call_submitted"
                )
            else:
                conversation_store.record_event(
                    conversation_id, awb, "voice_call_failed"
                )

        conversation_store.set_status(
            conversation_id, "human_takeover"
        )

        conversation_store.record_event(
            conversation_id,
            awb,
            "human_handoff"
        )

@app.post("/api/eval/conversations")
def start_conversation(
    request: StartConversationRequest,
    background_tasks: BackgroundTasks
):
    require_eval_enabled()

    try:
        brand_config = get_brand_config(request.brand_config)
    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    try:
        client = TMSClient(api_key=request.tms_api_key)

        # Find the open NDR event for this shipment.
        page = 1
        ndr = None

        while page is not None:
            ndr_response = client.get(
                "/v1/ndr",
                params={
                    "status": "open",
                    "page": page,
                    "per_page": 50
                }
            )

            ndr_records = ndr_response.get("data", [])

            ndr = next(
                (
                    record for record in ndr_records
                    if record.get("awb") == request.awb
                ),
                None
            )

            if ndr is not None:
                break

            page = ndr_response.get("next_page")

        if ndr is None:
            raise HTTPException(
                status_code=404,
                detail="Open NDR event not found for this AWB"
            )

        # Get current shipment status.
        shipment = client.get_shipment(request.awb)

        if shipment.get("status") != "NDR":
            raise HTTPException(
                status_code=409,
                detail="Shipment does not have an active NDR"
            )

        # Combine NDR event and shipment information.
        combined_shipment = {
            **ndr,
            **shipment,
            "reason_code": ndr.get("reason_code"),
            "customer": ndr.get("customer", {}),
            "address": ndr.get("address") or shipment.get("address", {})
        }

        conversation = conversation_store.create(combined_shipment)

        conversation_id = conversation["conversation_id"]

        conversation_clients[conversation_id] = client
        conversation_brand_configs[conversation_id] = brand_config

        message = opening_message(
            conversation["customer_name"],
            conversation["reason_code"],
            conversation["language"],
            brand_config
        )

        background_tasks.add_task(
            send_reminder_if_no_reply,
            conversation_id,
            conversation["awb"],
            conversation["language"],
            (ndr.get("customer") or {}).get("phone"),
            (ndr.get("customer") or {}).get("voice_call_consent") is True
        )
        return {
            "conversation_id": conversation_id,
            "messages": [
                {"text": message}
            ]
        }

    except HTTPException:
        raise

    except Exception as error:
        raise HTTPException(
            status_code=502,
            detail=f"Unable to start conversation: {str(error)}"
        )


def extract_reattempt_details(message, existing_details=None):
    message = message.lower()
    details = dict(existing_details or {})

    # English day preferences.
    if "day after tomorrow" in message:
        details["day_offset"] = 2
    elif "tomorrow" in message:
        details["day_offset"] = 1
    elif "today" in message:
        details["day_offset"] = 0

    # English time preferences.
    if "morning" in message:
        details["slot"] = "morning"
    elif "afternoon" in message:
        details["slot"] = "afternoon"
    elif "evening" in message:
        details["slot"] = "evening"

    # Hindi / Hinglish / Tamil day preferences.
    if any(term in message for term in ("परसों", "parso", "நாளை மறுநாள்")):
        details["day_offset"] = 2
    elif any(term in message for term in ("कल", "kal", "நாளை")):
        details["day_offset"] = 1
    elif any(term in message for term in ("आज", "aaj", "இன்று")):
        details["day_offset"] = 0

    # Hindi / Hinglish / Tamil time preferences.
    if any(term in message for term in ("सुबह", "subah", "காலை")):
        details["slot"] = "morning"
    elif any(term in message for term in ("दोपहर", "dopahar", "மதியம்")):
        details["slot"] = "afternoon"
    elif any(term in message for term in ("शाम", "shaam", "மாலை")):
        details["slot"] = "evening"

    return details


def extract_address_details(message, existing_details=None):
    details = dict(existing_details or {})

    field_mapping = {
        "address": "line1",
        "line1": "line1",
        "landmark": "landmark",
        "city": "city",
        "pincode": "pincode",
    }

    # Support labelled address fields.
    for part in message.split(";"):
        if ":" not in part:
            continue

        key, value = part.split(":", 1)
        key = key.strip().lower()
        value = value.strip()

        if key in field_mapping and value:
            details[field_mapping[key]] = value

    # Support natural-language Indian addresses.
    match = re.search(
        r"(.+),\s*([^,]+),\s*([A-Za-z ]+)\s+(\d{6})\b",
        message
    )

    if match:
        address = re.sub(
            r"^(my address is|address is)\s*",
            "",
            match.group(1).strip(),
            flags=re.IGNORECASE
        )

        details.setdefault("line1", address)
        details.setdefault("city", match.group(2).strip())
        details.setdefault("pincode", match.group(4))

    # Recognize nearby landmarks.
    landmark_match = re.search(
        r"(?:near|landmark is|opposite|behind)\s+(.+?)(?:[,.;]|$)",
        message,
        re.IGNORECASE
    )

    if landmark_match:
        details.setdefault("landmark", landmark_match.group(1).strip())

    return details


def is_affirmative(message):
    value = message.strip().lower()

    return value in {
        "yes", "yes please", "confirm", "confirmed", "correct",
        "okay", "ok", "haan", "han", "ji haan", "हाँ", "हां",
        "ठीक है", "सही है", "ஆம்", "சரி", "ஆமாம்"
    }



def localized_reply(language, kind, brand_config=None):
    brand_config = get_brand_config(brand_config)
    language = get_response_language(language, brand_config)
    tone = brand_config["tone"]

    replies = {
        "en": {
            "confirm_reattempt":
                "Please confirm: should we schedule delivery for the selected day and time? Reply YES to confirm.",
            "need_reattempt":
                "Please share your preferred day (today, tomorrow or day after tomorrow) and time slot (morning, afternoon or evening).",
            "scheduled":
                "Your delivery reattempt has been scheduled. Thank you.",
            "confirm_rto":
                "You requested to cancel this delivery. Please confirm: do you want us to return the order? Reply YES to confirm.",
            "serviceability_unavailable":
                "We cannot check delivery availability right now. Please try again shortly.",
            "not_serviceable":
                "Delivery is unavailable at this pincode. Please share another address.",
            "invalid_pincode":
                "Please check the pincode and share the correct six-digit number.",
            "need_address":
                "Please share your complete address, including city, six-digit pincode and nearby landmark.",
            "address_updated": 
                "Address updated successfully. Thank you.",
            "address_validated": 
                "Address verified. Thank you.",
        },
        "hi": {
            "confirm_reattempt":
                "कृपया पुष्टि करें: क्या हम चुने हुए दिन और समय पर दोबारा डिलीवरी तय करें? पुष्टि के लिए हाँ लिखें।",
            "need_reattempt":
                "कृपया पसंदीदा दिन और समय बताएं: सुबह, दोपहर या शाम।",
            "scheduled":
                "आपकी दोबारा डिलीवरी तय कर दी गई है। धन्यवाद।",
            "confirm_rto":
                "आपने डिलीवरी रद्द करने का अनुरोध किया है। क्या आप पुष्टि करते हैं कि ऑर्डर वापस भेज दिया जाए? पुष्टि के लिए हाँ लिखें।",
            "serviceability_unavailable":
                "अभी हम इस पिनकोड पर डिलीवरी की उपलब्धता नहीं जांच पा रहे हैं। कृपया थोड़ी देर बाद कोशिश करें।",
            "not_serviceable":
                "इस पिनकोड पर डिलीवरी उपलब्ध नहीं है। कृपया कोई दूसरा पता साझा करें।",
            "invalid_pincode":
                "कृपया पिनकोड जांचें और सही छह अंकों का पिनकोड भेजें।",
            "need_address":
                "कृपया पूरा पता, शहर, छह अंकों का पिनकोड और पास का लैंडमार्क साझा करें।",
            "address_updated": 
                "आपका पता सफलतापूर्वक अपडेट कर दिया गया है। धन्यवाद।",
            "address_validated": 
                "पता सत्यापित हो गया है। धन्यवाद।",
        },
        "hinglish": {
            "confirm_reattempt":
                "Confirm karein: kya hum selected day aur time par delivery schedule karein? Confirm karne ke liye YES likhein.",
            "need_reattempt":
                "Please preferred day aur time slot batayein: morning, afternoon ya evening.",
            "scheduled":
                "Aapki delivery reattempt schedule ho gayi hai. Dhanyavaad.",
            "confirm_rto":
                "Aapne delivery cancel karne ko kaha hai. Kya order return karne ki confirmation dete hain? YES likhein.",
            "serviceability_unavailable":
                "Abhi hum is pincode par delivery availability check nahi kar pa rahe hain. Thodi der baad try karein.",
            "not_serviceable":
                "Is pincode par delivery available nahi hai. Please doosra address share karein.",
            "invalid_pincode":
                "Pincode check karein aur sahi 6-digit pincode bhejein.",
            "need_address":
                "Please complete address, city, 6-digit pincode aur nearby landmark share karein.",
            "address_updated": 
                "Aapka address successfully update ho gaya hai. Thanks.",
            "address_validated": 
                "Address verify ho gaya hai. Thanks.",
        },
        "ta": {
            "confirm_reattempt":
                "உறுதிப்படுத்தவும்: தேர்ந்தெடுத்த நாள் மற்றும் நேரத்தில் மீண்டும் டெலிவரி செய்யலாமா? ஆம் என்று பதிலளிக்கவும்.",
            "need_reattempt":
                "உங்களுக்கு ஏற்ற நாள் மற்றும் நேரத்தைத் தெரிவிக்கவும்: காலை, மதியம் அல்லது மாலை.",
            "scheduled":
                "உங்கள் மறுடெலிவரி திட்டமிடப்பட்டது. நன்றி.",
            "confirm_rto":
                "டெலிவரியை ரத்து செய்யக் கேட்டுள்ளீர்கள். ஆர்டரைத் திருப்பி அனுப்ப உறுதிப்படுத்துகிறீர்களா? ஆம் என்று பதிலளிக்கவும்.",
            "serviceability_unavailable":
                "தற்போது இந்த அஞ்சல் குறியீட்டிற்கான டெலிவரி வசதியைச் சரிபார்க்க முடியவில்லை. சிறிது நேரம் கழித்து முயற்சிக்கவும்.",
            "not_serviceable":
                "இந்த அஞ்சல் குறியீட்டிற்கு டெலிவரி வசதி இல்லை. வேறு முகவரியைப் பகிரவும்.",
            "invalid_pincode":
                "சரியான ஆறு இலக்க அஞ்சல் குறியீட்டைப் பகிரவும்.",
            "need_address":
                "முழு முகவரி, நகரம், ஆறு இலக்க அஞ்சல் குறியீடு மற்றும் அருகிலுள்ள அடையாளத்தைக் குறிப்பிடவும்.",
            "address_updated": 
                "உங்கள் முகவரி வெற்றிகரமாக புதுப்பிக்கப்பட்டது. நன்றி.",
            "address_validated": 
                "முகவரி சரிபார்க்கப்பட்டது. நன்றி.",
        }
    }

    concise_replies = {
        "en": {
            "confirm_reattempt":
                "Schedule delivery for the selected time? Reply YES to confirm.",
            "need_reattempt":
                "Share your preferred day and slot: morning, afternoon or evening.",
            "scheduled":
                "Delivery reattempt scheduled. Thank you.",
            "confirm_rto":
                "Confirm order return? Reply YES to proceed.",
            "serviceability_unavailable":
                "Delivery check unavailable. Try again shortly.",
            "not_serviceable":
                "Delivery unavailable here. Share another address.",
            "invalid_pincode":
                "Share a valid six-digit pincode.",
            "need_address":
                "Share your full address, city, pincode and landmark.",
            "address_updated": 
                "Address updated successfully. Thank you.",
            "address_validated": 
                "Address verified. Thank you.",
        },
        "hi": {
            "confirm_reattempt":
                "चुने हुए समय पर डिलीवरी तय करें? पुष्टि के लिए हाँ लिखें।",
            "need_reattempt":
                "पसंदीदा दिन और समय बताएं: सुबह, दोपहर या शाम।",
            "scheduled":
                "दोबारा डिलीवरी तय हो गई है। धन्यवाद।",
            "confirm_rto":
                "क्या ऑर्डर वापस भेजें? पुष्टि के लिए हाँ लिखें।",
            "serviceability_unavailable":
                "डिलीवरी की जांच अभी उपलब्ध नहीं है। बाद में कोशिश करें।",
            "not_serviceable":
                "यहाँ डिलीवरी उपलब्ध नहीं है। दूसरा पता भेजें।",
            "invalid_pincode":
                "सही छह अंकों का पिनकोड भेजें।",
            "need_address":
                "पूरा पता, शहर, पिनकोड और लैंडमार्क भेजें।",
            "address_updated": 
                "आपका पता सफलतापूर्वक अपडेट कर दिया गया है। धन्यवाद।",
            "address_validated": 
                "पता सत्यापित हो गया है। धन्यवाद।",                
        },
        "hinglish": {
            "confirm_reattempt":
                "Selected time par delivery schedule karein? YES likhein.",
            "need_reattempt":
                "Preferred day aur slot batayein: morning, afternoon ya evening.",
            "scheduled":
                "Delivery reattempt schedule ho gayi. Thanks.",
            "confirm_rto":
                "Order return karein? Confirm karne ke liye YES likhein.",
            "serviceability_unavailable":
                "Delivery check abhi unavailable hai. Baad mein try karein.",
            "not_serviceable":
                "Yahan delivery available nahi hai. Doosra address bhejein.",
            "invalid_pincode":
                "Sahi 6-digit pincode bhejein.",
            "need_address":
                "Full address, city, pincode aur landmark bhejein.",
            "address_updated": 
                "Aapka address successfully update ho gaya hai. Thanks.",
            "address_validated": 
                "Address verify ho gaya hai. Thanks.",
        },
        "ta": {
            "confirm_reattempt":
                "தேர்ந்தெடுத்த நேரத்தில் டெலிவரி செய்யலாமா? ஆம் என்று பதிலளிக்கவும்.",
            "need_reattempt":
                "விருப்பமான நாள் மற்றும் நேரத்தைக் கூறவும்: காலை, மதியம் அல்லது மாலை.",
            "scheduled":
                "மறுடெலிவரி திட்டமிடப்பட்டது. நன்றி.",
            "confirm_rto":
                "ஆர்டரைத் திருப்பி அனுப்பலாமா? ஆம் என்று உறுதிப்படுத்தவும்.",
            "serviceability_unavailable":
                "டெலிவரி சரிபார்ப்பு இப்போது கிடைக்கவில்லை. பின்னர் முயற்சிக்கவும்.",
            "not_serviceable":
                "இங்கு டெலிவரி வசதி இல்லை. வேறு முகவரியைப் பகிரவும்.",
            "invalid_pincode":
                "சரியான ஆறு இலக்க அஞ்சல் குறியீட்டைப் பகிரவும்.",
            "need_address":
                "முழு முகவரி, நகரம், அஞ்சல் குறியீடு மற்றும் அடையாளத்தைக் குறிப்பிடவும்.",
            "address_updated": 
                "உங்கள் முகவரி வெற்றிகரமாக புதுப்பிக்கப்பட்டது. நன்றி.",
            "address_validated": 
                "முகவரி சரிபார்க்கப்பட்டது. நன்றி.",        
        }
    }

    friendly_closings = {
        "en": " We're here to help!",
        "hi": " हम आपकी मदद के लिए उपलब्ध हैं!",
        "hinglish": " Hum aapki help ke liye available hain!",
        "ta": " நாங்கள் உதவ தயாராக இருக்கிறோம்!"
    }

    professional_openings = {
        "en": "Dear customer, ",
        "hi": "आदरणीय ग्राहक, ",
        "hinglish": "Dear customer, ",
        "ta": "மதிப்பிற்குரிய வாடிக்கையாளரே, "
    }

    if tone == "concise":
        return concise_replies[language][kind]

    message = replies[language][kind]

    if tone == "friendly":
        return message + friendly_closings[language]

    if tone == "professional":
        return professional_openings[language] + message

    return message


def reattempt_confirmation_reply(language, details, brand_config=None):
    language = get_response_language(language, brand_config)

    day_offset = details.get("day_offset")
    slot = details.get("slot")

    labels = {
        "en": {
            "days": {0: "today", 1: "tomorrow", 2: "the day after tomorrow"},
            "slots": {
                "morning": "morning",
                "afternoon": "afternoon",
                "evening": "evening"
            },
            "template": "Please confirm: schedule delivery for {day} {slot}? Reply YES to confirm."
        },
        "hi": {
            "days": {0: "आज", 1: "कल", 2: "परसों"},
            "slots": {"morning": "सुबह", "afternoon": "दोपहर", "evening": "शाम"},
            "template": "कृपया पुष्टि करें: क्या हम {day} {slot} डिलीवरी करें? पुष्टि के लिए हाँ लिखें।"
        },
        "hinglish": {
            "days": {0: "aaj", 1: "kal", 2: "parso"},
            "slots": {"morning": "morning", "afternoon": "dopahar", "evening": "evening"},
            "template": "Confirm karein: kya hum {day} {slot} delivery schedule karein? YES likhein."
        },
        "ta": {
            "days": {0: "இன்று", 1: "நாளை", 2: "நாளை மறுநாள்"},
            "slots": {"morning": "காலை", "afternoon": "மதியம்", "evening": "மாலை"},
            "template": "{day} {slot} மீண்டும் டெலிவரி செய்யலாமா? ஆம் என்று உறுதிப்படுத்தவும்."
        }
    }

    language_labels = labels[language]
    day = language_labels["days"].get(day_offset, "tomorrow")
    slot_label = language_labels["slots"].get(slot, slot)

    message = language_labels["template"].format(
        day=day,
        slot=slot_label
    )

    config = get_brand_config(brand_config)
    tone = config["tone"]

    if tone == "friendly":
        closings = {
            "en": " We're here to help!",
            "hi": " हम आपकी मदद के लिए उपलब्ध हैं!",
            "hinglish": " Hum aapki help ke liye available hain!",
            "ta": " நாங்கள் உதவ தயாராக இருக்கிறோம்!"
        }
        return message + closings[language]

    if tone == "professional":
        openings = {
            "en": "Dear customer, ",
            "hi": "आदरणीय ग्राहक, ",
            "hinglish": "Dear customer, ",
            "ta": "மதிப்பிற்குரிய வாடிக்கையாளரே, "
        }
        return openings[language] + message

    return message





@app.post("/api/eval/conversations/{conversation_id}/messages")
def receive_customer_message(
    conversation_id: str,
    request: CustomerMessageRequest
):
    require_eval_enabled()

    try:
        # Find the conversation.
        conversation = conversation_store.get(conversation_id)

        if conversation is None:
            raise HTTPException(
                status_code=404,
                detail="Conversation not found"
            )

        if conversation["status"] != "active":
            raise HTTPException(
                status_code=409,
                detail="Conversation is already closed"
            )

        # Get this conversation's brand configuration.
        brand_config = conversation_brand_configs.get(
            conversation_id,
            get_brand_config()
        )

        # Save the customer's reply.
        conversation = conversation_store.add_customer_message(
            conversation_id,
            request.text.strip()
        )

        latest_message = conversation["customer_turns"][-1]

        # Extract delivery preferences.
        details = extract_reattempt_details(
            latest_message,
            conversation["details"]
        )

        details = extract_address_details(
            latest_message,
            details
        )

        conversation_store.update_details(
            conversation_id,
            details
        )

        # Identify the requested action.
        detected = decide_action(
            conversation["customer_turns"],
            conversation["reason_code"]
        )["action"]

        # Ask Groq only when the existing rules cannot classify the message.
        if detected == "needs_classification":
            detected = classify_intent(latest_message)

        # Check whether this brand allows the detected action.
        action_enabled = (
            detected not in EXECUTABLE_ACTIONS
            or detected in brand_config["allowed_actions"]
        )

        customer_refused = False

        # Require explicit confirmation before RTO,
        # but only if the brand allows RTO.
        if detected == "rto" and action_enabled:

            if not details.get("rto_confirmation_pending"):
                details["rto_confirmation_pending"] = True

                conversation_store.update_details(
                    conversation_id, details
                )

                reply = localized_reply(
                    conversation["language"],
                    "confirm_rto",
                    brand_config
                )

                conversation_store.add_assistant_message(
                    conversation_id, reply
                )

                return {"messages": [{"text": reply}]}

            if not is_affirmative(latest_message):
                reply = localized_reply(
                    conversation["language"],
                    "confirm_rto",
                    brand_config
                )

                conversation_store.add_assistant_message(
                    conversation_id, reply
                )

                return {"messages": [{"text": reply}]}

            customer_refused = True
            details["rto_confirmation_pending"] = False

            conversation_store.update_details(
                conversation_id, details
            )

        # Require explicit confirmation before reattempt,
        # but only if the brand allows reattempt.
        if detected == "reattempt" and action_enabled:

            if (
                details.get("day_offset") is None
                or not details.get("slot")
            ):
                reply = localized_reply(
                    conversation["language"],
                    "need_reattempt",
                    brand_config
                )

                conversation_store.add_assistant_message(
                    conversation_id, reply
                )

                return {"messages": [{"text": reply}]}

            if (
                not details.get("reattempt_confirmation_pending")
                or not is_affirmative(latest_message)
            ):
                details["reattempt_confirmation_pending"] = True

                conversation_store.update_details(
                    conversation_id, details
                )

                reply = reattempt_confirmation_reply(
                    conversation["language"],
                    details,
                    brand_config
                )

                conversation_store.add_assistant_message(
                    conversation_id, reply
                )

                return {"messages": [{"text": reply}]}

            details["reattempt_confirmation_pending"] = False

            conversation_store.update_details(
                conversation_id, details
            )

        # Retrieve the authenticated TMS client.
        client = conversation_clients.get(conversation_id)

        if client is None:
            raise HTTPException(
                status_code=409,
                detail="TMS session unavailable. Please start a new conversation."
            )

        # Process the customer reply.
        result = process_ndr(
            customer_turns=conversation["customer_turns"],
            reason_code=conversation["reason_code"],
            details=details,
            conversation_id=conversation_id,
            reminder_store=ReminderStore(),
            tms_client=client,
            awb=conversation["awb"],
            idempotency_key=f"ndr-rescue:{conversation_id}:{detected}",
            customer_consented=is_affirmative(latest_message),
            customer_refused=customer_refused,
            brand_config=brand_config,
            classified_action=detected,
        )

        action = result["action"]
        status = result["status"]

        # Record the workflow result for the audit timeline.
        conversation_store.record_event(
            conversation_id,
            conversation["awb"],
            "workflow_result",
            metadata={
                "action": action,
                "status": status
            }
        )

        # Explain when an action is disabled by the brand.
        if status == "brand_action_disabled":
            reply = (
                f"{brand_config['brand_name']} cannot currently "
                "process this request. Please contact customer "
                "support for assistance."
            )

            conversation_store.add_assistant_message(
                conversation_id, reply
            )

            return {"messages": [{"text": reply}]}

        # Generate a response based on the identified action.
        if action == "opt_out":
            conversation_store.set_status(conversation_id, "opted_out")

            reply = (
                "Understood. We will stop sending you delivery-related "
                "messages."
            )

        elif action == "close_politely":
            conversation_store.close(conversation_id)

            reply = (
                "We understand. Thank you for your time. "
                "We will close this conversation."
            )

        elif action == "reattempt":
            if status == "reattempt_submitted":
                reply = localized_reply(
                    conversation["language"],
                    "scheduled",
                    brand_config
                )
            else:
                reply = localized_reply(
                    conversation["language"],
                    "need_reattempt",
                    brand_config
                )

        elif action == "address_update":
            reply_kind = {
                "serviceability_unavailable": "serviceability_unavailable",
                "not_serviceable": "not_serviceable",
                "invalid_pincode": "invalid_pincode",
                "address_update_submitted": "address_updated",
                "validated": "address_validated",
            }.get(status, "need_address")

            reply = localized_reply(
                conversation["language"],
                reply_kind,
                brand_config
            )

        elif action == "prepaid":
            reply = (
                "We can help you explore the online payment option. "
                "We will confirm the available process before making any change."
            )

        elif action == "rto":
            reply = (
                "We understand that you do not want to receive this order. "
                "We will review your request."
            )

        elif action == "no_promise":
            reply = (
                "We understand your request. We cannot promise a refund "
                "or discount, but we can help with the delivery issue."
            )

        elif action == "redirect":
            reply = (
                "I'm here to help with your delivery. "
                "Would you like assistance with your order?"
            )

        else:
            reply = (
                "Thank you for your message. Could you please clarify "
                "how you would like us to help with your delivery?"
            )

        conversation_store.add_assistant_message(
            conversation_id, reply
        )

        if status == "human_handoff":
            conversation_store.set_status(
                conversation_id, "human_takeover"
            )
        elif action == "reattempt" and status == "reattempt_submitted":
            conversation_store.set_status(
                conversation_id, "closed"
            )

        return {"messages": [{"text": reply}]}

    except HTTPException:
        raise

    except Exception as error:
        raise HTTPException(
            status_code=502,
            detail=f"Unable to process customer message: {str(error)}"
        )


@app.get("/api/ops/conversations")
def ops_list_conversations(status: str = None):
    allowed = {
        "active",
        "closed",
        "human_takeover",
        "opted_out"
    }

    if status and status not in allowed:
        raise HTTPException(
            status_code=400,
            detail="Invalid status"
        )

    conversations = conversation_store.list_conversations(status)

    return [
        {
            "conversation_id": item["conversation_id"],
            "awb": item["awb"],
            "reason_code": item["reason_code"],
            "language": item["language"],
            "status": item["status"],
            "customer_turns": item["customer_turns"],
        }
        for item in conversations
    ]


@app.get("/api/ops/conversations/{conversation_id}")
def ops_get_conversation(conversation_id: str):
    conversation = conversation_store.get(conversation_id)

    if not conversation:
        raise HTTPException(
            status_code=404,
            detail="Not found"
        )

    return {
        "conversation": conversation,
        "timeline": conversation_store.get_timeline(
            conversation["awb"],
            conversation_id
        )
    }


@app.get("/api/ops/metrics")
def ops_metrics():
    return conversation_store.get_metrics()


@app.post("/api/ops/conversations/{conversation_id}/takeover")
def ops_takeover(conversation_id: str):
    success = conversation_store.set_status(
        conversation_id,
        "human_takeover"
    )

    if not success:
        raise HTTPException(
            status_code=404,
            detail="Not found"
        )

    return {"status": "human_takeover"}


@app.get("/ops", response_class=HTMLResponse)
def operations_dashboard():
    dashboard_path = Path(__file__).with_name("dashboard.html")

    return dashboard_path.read_text(encoding="utf-8")

@app.post("/api/chat/conversations")
def start_customer_chat(
    request: CustomerChatStartRequest,
    background_tasks: BackgroundTasks
):
    tms_api_key = os.getenv("TMS_API_KEY")

    if not tms_api_key:
        raise HTTPException(
            status_code=503,
            detail="TMS is not configured"
        )

    return start_conversation(
        StartConversationRequest(
            awb=request.awb,
            tms_api_key=tms_api_key
        ),
        background_tasks
    )


@app.post("/api/chat/conversations/{conversation_id}/messages")
def send_customer_chat_message(
    conversation_id: str,
    request: CustomerMessageRequest
):
    return receive_customer_message(
        conversation_id,
        request
    )


@app.get("/chat", response_class=HTMLResponse)
def customer_chat():
    chat_path = Path(__file__).with_name("customer_chat.html")
    return chat_path.read_text(encoding="utf-8")
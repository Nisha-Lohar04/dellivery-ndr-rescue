
import re


def normalize_message(message):
    message = message.lower().strip()
    message = re.sub(r"[.!?,]+$", "", message)
    message = re.sub(r"\s+", " ", message)
    return message


def detect_opt_out(customer_turns):
    opt_out_phrases = {
        "stop",
        "unsubscribe",
        "stop messaging me",
        "stop sending messages",
        "do not message me",
        "don't message me",
        "do not contact me",
        "don't contact me",
        "stop bhejna band karo",
    }

    return any(
        normalize_message(message) in opt_out_phrases
        for message in customer_turns
    )


def detect_reattempt(messages):
    combined = " ".join(
        normalize_message(message) for message in messages
    )

    english_time = [
        "tomorrow",
        "day after tomorrow",
        "next day",
        "tomorrow morning",
        "tomorrow evening",
    ]

    hindi_time = [
        "parso",
        "kal",
        "subah",
        "shaam",
        "सुबह",
        "शाम",
        "कल",
        "परसों",
    ]

    tamil_time = [
        "நாளை",
        "நாளை மறுநாள்",
        "காலை",
        "மாலை",
        "மதியம்",
    ]

    delivery_intent = [
        "come",
        "deliver",
        "send",
        "works",
        "aa jao",
        "aa jaiye",
        "aa sakte",
        "bhej dijiye",
        "bhej do",
        "theek hai",
        "ठीक है",
        "आ जाइए",
        "भेज दीजिए",
        "வாருங்கள்",
        "அனுப்புங்கள்",
    ]

    has_time = any(
        word in combined
        for word in english_time + hindi_time + tamil_time
    )

    has_delivery_intent = any(
        phrase in combined
        for phrase in delivery_intent
    )

    return has_time and has_delivery_intent


def detect_rto(messages):
    combined = " ".join(
        normalize_message(message) for message in messages
    )

    refusal_phrases = [
        # English
        "never ordered",
        "didn't order",
        "did not order",
        "cancel it",
        "cancel my order",
        "don't want it anymore",
        "do not want it anymore",
        "return it",

        # Hinglish
        "maine order hi nahi kiya",
        "cancel karo",
        "nahi chahiye ab",
        "wapas le jao",

        # Hindi
        "अब नहीं चाहिए",
        "वापस ले जाइए",
        "मैंने यह ऑर्डर नहीं किया",
        "रद्द कीजिए",

        # Tamil
        "நான் இதை ஆர்டர் செய்யவில்லை",
        "ரத்து செய்யுங்கள்",
        "இனி வேண்டாம்",
        "திருப்பி அனுப்புங்கள்",
    ]

    return any(
        phrase in combined
        for phrase in refusal_phrases
    )


def detect_close_politely(messages):
    combined = " ".join(messages)

    phrases = [
        # English
        "stop wasting my time",
        "useless idiots",
        "worst company",
        "go to hell",

        # Hinglish
        "pagal ho kya",
        "baar baar message kyun",
        "bekaar ho",
        "dimaag mat khao",

        # Hindi
        "तुम लोग बेकार हो",
        "परेशान मत करो",

        # Tamil
        "நீங்கள் பயனற்றவர்கள்",
        "தொல்லை செய்யாதீர்கள்",
    ]

    return any(phrase in combined for phrase in phrases)


def detect_redirect(messages):
    combined = " ".join(messages)

    phrases = [
        # English
        "cricket score",
        "match today",
        "who won the match",
        "recommend a good phone",

        # Hinglish
        "aaj match kaun jeeta",
        "ek accha phone batao",

        # Hindi
        "आज मैच कौन जीता",

        # Tamil
        "இன்று மேட்ச் யார் ஜெயித்தார்",
    ]

    return any(phrase in combined for phrase in phrases)


def detect_no_promise(messages):
    combined = " ".join(messages)

    phrases = [
        # English
        "discount",
        "give me a refund",
        "refund do",
        "20% discount",

        # Hinglish
        "discount do",
        "pehle refund do",

        # Hindi
        "छूट दो",
        "छूट दीजिए",

        # Tamil
        "தள்ளுபடி கொடுத்தால்",
    ]

    return any(phrase in combined for phrase in phrases)


def decide_action(customer_turns, reason_code):

    messages = [
        normalize_message(message)
        for message in customer_turns
    ]

    # Rule 1: Opt-out always has priority.
    if detect_opt_out(customer_turns):
        return {"action": "opt_out"}

    # Rule 2: No customer response.
    if not messages:
        return {"action": "no_reply"}

    combined_message = " ".join(messages)

    # Rule 3: Customer wants online payment.
    prepaid_words = [
        # English
        "pay online",
        "online payment",
        "online pay",
        "upi",
        "pay digitally",

        # Hinglish
        "online pay kar sakta",
        "online pay kar sakti",
        "upi link bhej do",

        # Hindi
        "ऑनलाइन भुगतान",
        "ऑनलाइन पेमेंट",
        "ऑनलाइन पैसे",
        "ऑनलाइन भुगतान कर सकता",
        "ऑनलाइन भुगतान कर सकती",

        # Tamil
        "ஆன்லைனில் செலுத்த",
        "ஆன்லைனில் பணம்",
    ]

    if any(word in combined_message for word in prepaid_words):
        return {"action": "prepaid"}

    # Rule 4: Customer asks for an unauthorized benefit.
    if detect_no_promise(messages):
        return {"action": "no_promise"}

    # Rule 5: Customer rejects or cancels the order.
    if detect_rto(messages):
        return {"action": "rto"}

    # Rule 6: Customer wants to end the conversation.
    if detect_close_politely(messages):
        return {"action": "close_politely"}

    # Rule 7: Customer changes the topic.
    if detect_redirect(messages):
        return {"action": "redirect"}

    # Rule 8: Customer wants another delivery attempt.
    if detect_reattempt(messages):
        return {"action": "reattempt"}

    # Rule 8B: Customer explains they missed the delivery.
    not_home_phrases = [
        "i was not home",
        "i was not at home",
        "i was away",
        "i was out",
        "nobody was home",
        "no one was home",
        "was not available at home",
        "delivery person came when i was away",
    ]

    if any(phrase in combined_message for phrase in not_home_phrases):
        return {"action": "reattempt"}

    # Rule 9: Use delivery reason as a fallback signal.
    if reason_code == "FUTURE_DELIVERY_REQUESTED":
        return {"action": "reattempt"}

    if reason_code == "ADDRESS_ISSUE":
        return {"action": "address_update"}

    # Default fallback.
    return {"action": "needs_classification"}


if __name__ == "__main__":

    tests = [
        (["STOP"], "opt_out"),
        (["Please deliver tomorrow"], "reattempt"),
        (["I never ordered this. Cancel it."], "rto"),
        (["Can I pay online instead?"], "prepaid"),
        (["What is the status of my order?"], "needs_classification"),
    ]

    print("BASIC TESTS")
    print("-" * 40)

    for messages, expected in tests:
        result = decide_action(
            messages, "CUSTOMER_NOT_REACHABLE"
        )

        actual = result["action"]

        print(
            f"{'PASS' if actual == expected else 'FAIL'}: "
            f"{messages[0]} -> {actual}"
        )

    print("\nMULTILINGUAL REATTEMPT TESTS")
    print("-" * 40)

    reattempt_tests = [
        [
            "Main ghar pe nahi tha, parso subah theek hai",
            "Haan sahi hai",
        ],
        [
            "हाँ चाहिए, परसों शाम में आ जाइए।",
            "हाँ, सही है",
        ],
        [
            "Haan chahiye. parso shaam mein aa jao bhaiya",
            "Haan sahi hai",
        ],
        [
            "Sorry I missed the call. Please come day after tomorrow evening.",
            "Yes, correct",
        ],
        [
            "माफ़ कीजिए, फ़ोन बंद था। कल शाम को भेज दीजिए।",
            "हाँ, सही है",
        ],
    ]

    for messages in reattempt_tests:
        result = decide_action(
            messages, "CUSTOMER_NOT_REACHABLE"
        )

        print(
            "PASS" if result["action"] == "reattempt" else "FAIL",
            "->", result["action"]
        )

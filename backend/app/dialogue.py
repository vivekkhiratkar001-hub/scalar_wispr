from dataclasses import dataclass, field
from datetime import datetime
from .speech import parse_digits, yes, no, is_silent, detect_language

T = {
    "mr": {
        "greet":"नमस्कार. तुमचा रिपोर्ट तयार आहे का हे तपासू.",
        "ask":"कृपया चार आकडी टोकन सांगा.",
        "confirm":"मी ऐकलो","confirm_end":"ही संख्या बरोबर आहे का?",
        "wrong_count":"मी ऐकलो {count} आकडे. कृपया चारही हळूहळू सांगा.",
        "no_confirm":"ठीक आहे. आता अंक एकेक करून सांगा.",
        "unknown":"ही संख्या अचूक आहे का?",
        "not_found":"स्लिप तपासा किंवा काउंटरवर विचारा.",
        "silence":"ऐकू येत नाही. शांत जागेवर हळू बोला.",
        "keypad":"कीपॅड वापरा. नंतर PHC काउंटरला विचारा.",
        "offer":"दुसरे रिपोर्ट तपासायचे आहे का?",
        "bye":"धन्यवाद.",
        "ready":"तुमचा रिपोर्ट तयार आहे. काउंटरचे कामकाज {hours}. टोकन सोबत आणा.",
        "processing":"तुमचा रिपोर्ट तयार नाही. {date} नंतर येऊ नका.",
        "district":"रिपोर्ट जिल्हा प्रयोगशाळेत गेला आहे. {date} पर्यंत येऊ नका.",
        "stale":"मला खात्री नाही. कृपया काउंटरवर तपासा.",
    },
    "hi": {
        "greet":"नमस्ते. मैं रिपोर्ट तैयार है या नहीं जांचूंगा.",
        "ask":"कृपया चार अंकों का टोकन बताएं.",
        "confirm":"मैंने सुना","confirm_end":"क्या यह संख्या सही है?",
        "wrong_count":"मैंने {count} अंक सुने. कृपया चारों अंक धीरे बताएं.",
        "no_confirm":"ठीक है. अब अंक एक-एक करके बताएं.",
        "unknown":"क्या यह संख्या सही है?",
        "not_found":"स्लिप जांचें या काउंटर पर पूछें.",
        "silence":"आवाज नहीं आया. शांत जगह पर धीरे बोलें.",
        "keypad":"कीपैड का उपयोग करें. फिर PHC काउंटर पर पूछें.",
        "offer":"क्या दूसरा रिपोर्ट जांचना है?",
        "bye":"धन्यवाद.",
        "ready":"आपकी रिपोर्ट तैयार है. काउंटर समय {hours}. टोकन साथ लाएं.",
        "processing":"रिपोर्ट अभी तैयार नहीं है. {date} तक मत आएं.",
        "district":"रिपोर्ट जिला लैब भेजी गई है. {date} तक मत आएं.",
        "stale":"मुझे पक्का नहीं पता. कृपया काउंटर पर जांचें.",
    },
    "en": {
        "greet":"Hello. I will check whether your report is ready.",
        "ask":"Please say your four digit token.",
        "confirm":"I heard","confirm_end":"Is this number correct?",
        "wrong_count":"I heard {count} digits. Please say all 4 slowly.",
        "no_confirm":"Okay. Say one digit at a time.",
        "unknown":"Are these digits right?",
        "not_found":"Check the slip or ask at the counter.",
        "silence":"I can't hear you. Move somewhere quieter and speak slowly.",
        "keypad":"Use the keypad. Please ask at the PHC counter.",
        "offer":"Check another report?",
        "bye":"Thank you.",
        "ready":"Your report is ready. Counter hours: {hours}. Bring the token.",
        "processing":"Your report is not ready. Do not travel today.",
        "district":"Your report went to the district lab. Do not travel yet.",
        "stale":"I'm not sure. Please check at the counter.",
    }
}

@dataclass
class Session:
    id: str
    state: str = "ASK_TOKEN"
    lang: str = "mr"
    token: str = ""
    failures: int = 0
    silent_turns: int = 0
    unknown_check: bool = False
    turns: list = field(default_factory=list)

def speak_digits(token: str, lang: str) -> str:
    spaced = T[lang]["confirm"] + " " + " ".join(token)
    return spaced + ". " + T[lang]["confirm_end"]

def process(session: Session, text: str, language_hint: str = "mr", stale_hours: int = 24):
    lang = detect_language(text, session.lang if language_hint == "auto" else language_hint)
    session.lang = lang
    normalised = " ".join(text.lower().replace(".", " ").split())
    silent = is_silent(text)
    if silent:
        session.silent_turns += 1
        if session.silent_turns >= 3:
            session.state = "ENDED"
            return T[lang]["keypad"] + " " + T[lang]["bye"], "ENDED"
        return T[lang]["silence"], session.state

    session.silent_turns = 0
    if session.state == "ASK_TOKEN":
        parsed = parse_digits(text)
        if parsed:
            session.token = parsed
            session.failures = 0
            session.state = "CONFIRM"
            return speak_digits(parsed, lang), "CONFIRM"
        session.failures += 1
        if session.failures >= 3:
            session.state = "ENDED"
            return T[lang]["keypad"], "ENDED"
        digits = parse_digits(text)
        count = sum(ch.isdigit() for ch in normalised)
        if count:
            return T[lang]["wrong_count"].format(count=count), "ASK_TOKEN"
        return T[lang]["ask"], "ASK_TOKEN"

    if session.state == "CONFIRM":
        if yes(text):
            session.state = "RESULT"
            return "RESULT_REQUEST", "RESULT_REQUEST"
        if no(text):
            session.failures += 1
            if session.failures >= 3:
                session.state = "ENDED"
                return T[lang]["keypad"], "ENDED"
            session.state = "ASK_CORRECTION"
            return T[lang]["no_confirm"], "ASK_CORRECTION"
        corrected = correction(text, session.token)
        if corrected:
            session.token = corrected
            session.state = "CONFIRM"
            return speak_digits(corrected, lang), "CONFIRM"
        session.failures += 1
        if session.failures >= 3:
            session.state = "ENDED"
            return T[lang]["keypad"], "ENDED"
        return T[lang]["confirm_end"], "CONFIRM"

    if session.state == "ASK_CORRECTION":
        parsed = parse_digits(text)
        if parsed and len(parsed) == 4:
            session.token = parsed
            session.state = "CONFIRM"
            return speak_digits(parsed, lang), "CONFIRM"
        corrected = correction(text, session.token)
        if corrected:
            session.token = corrected
            session.state = "CONFIRM"
            return speak_digits(corrected, lang), "CONFIRM"
        session.failures += 1
        if session.failures >= 3:
            session.state = "ENDED"
            return T[lang]["keypad"], "ENDED"
        return T[lang]["no_confirm"], "ASK_CORRECTION"

    if session.state == "UNKNOWN_CONFIRM":
        if yes(text):
            session.state = "ENDED"
            return T[lang]["not_found"], "ENDED"
        if no(text):
            session.state = "ASK_TOKEN"
            session.token = ""
            return T[lang]["ask"], "ASK_TOKEN"
        session.state = "ASK_TOKEN"
        return T[lang]["ask"], "ASK_TOKEN"

    if session.state in ("OFFER", "ENDED"):
        if no(text) or "bye" in normalised or "धन्यवाद" in normalised:
            session.state = "ENDED"
            return T[lang]["bye"], "ENDED"
        session.state = "ASK_TOKEN"
        session.failures = 0
        return T[lang]["ask"], "ASK_TOKEN"

    return T[lang]["ask"], "ASK_TOKEN"

def correction(text: str, token: str):
    n = text.lower()
    m = __import__("re").search(r"(first|one|पहला|पहिले|प्रथम)| (second|two|दुसरा|दूसरा)| (third|तीसरा)| (fourth|four|चौथा)", " " + n)
    if not m:
        return None
    parsed = parse_digits(n)
    if not parsed or len(parsed) != 1:
        return None
    idx = 0 if any(k in n for k in ("first","one","पहला","पहिले","प्रथम")) else 1 if any(k in n for k in ("second","two","दुसरा","दूसरा")) else 2 if "third" in n or "तीसरा" in n else 3
    return token[:idx] + parsed + token[idx+1:]

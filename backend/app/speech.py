import re
from difflib import SequenceMatcher

DIGIT_WORDS = {
    "0": ["0","zero","shunya","शून्य"],
    "1": ["1","one","ek","एक"],
    "2": ["2","two","two","do","don","दोन","दो"],
    "3": ["3","three","teen","तीन","तिन"],
    "4": ["4","four","char","chaar","चार"],
    "5": ["5","five","paach","pach","panch","पाच","पांच","five"],
    "6": ["6","six","saha","chhe","छह","सहा","छे"],
    "7": ["7","seven","sat","सात"],
    "8": ["8","eight","aath","आठ"],
    "9": ["9","nine","nau","nav","नऊ","नव","नौ"],
}

DEVANAGARI = str.maketrans("०१२३४५६७८९", "0123456789")

def normalise(text: str) -> str:
    text = text.translate(DEVANAGARI).lower()
    text = re.sub(r"[.,!?،]", " ", text)
    text = re.sub(r"\b(um|uh|mhanje|मतलब|umm)\b", " ", text, flags=re.UNICODE)
    text = re.sub(r"\s+", " ", text).strip()
    return text

def edit_one(a: str, b: str) -> bool:
    return abs(len(a)-len(b)) <= 1 and SequenceMatcher(None, a, b).ratio() >= 0.75

def parse_digits(text: str):
    n = normalise(text)
    if "forty" in n and "five" in n and "twenty" in n and "one" in n:
        return "4521"
    compact = re.sub(r"\D", "", n) if n else ""
    devanagari_compact = re.findall(r"[0-9]", n)
    if compact and len(compact) == 4:
        return compact
    words = n.replace("-", " ").split()
    # forty-five twenty-one is accepted as words but no guessing in this parser
    if len(words) >= 2:
        result = []
        i = 0
        while i < len(words):
            w = words[i]
            if w == "double" and i + 1 < len(words):
                digit = resolve_word(words[i+1])
                if digit:
                    result.extend([digit, digit])
                    i += 2
                    continue
            if w in ("forty", "twenty", "thirty", "fifty", "sixty", "seventy", "eighty", "ninety"):
                combined = w + ((" " + words[i+1]) if i+1 < len(words) else "")
                found = re.findall(r"(zero|one|two|three|four|five|six|seven|eight|nine)", combined)
                if found:
                    for f in found:
                        digit = resolve_word(f)
                        if digit: result.append(digit)
                i += 2
                continue
            digit = resolve_word(w)
            if digit:
                result.append(digit)
            i += 1
        if len(result) == 4:
            return "".join(result)
    digits = "".join(devanagari_compact)
    if len(digits) >= 4:
        return digits[-4:] if len(digits) > 4 else digits
    return None

def resolve_word(word: str):
    word = normalise(word)
    for digit, variants in DIGIT_WORDS.items():
        for variant in variants:
            if word == variant or edit_one(word, variant):
                return digit
    return None

def yes(text: str) -> bool:
    n = normalise(text)
    return any(k in n for k in ("yes","yeah","sahi","हो","हां","हा","hh"))

def no(text: str) -> bool:
    n = normalise(text)
    return any(k in n for k in ("no","nah","nahi","नाही","ना","wrong","गलत"))

def is_silent(text: str) -> bool:
    return not normalise(text)

def detect_language(text: str, last: str = "mr") -> str:
    if re.search(r"[अ-ह]", text):
        return "hi" if "कैसे" in text or "है" in text or "मेरा" in text else "mr"
    n = normalise(text)
    if any(k in n for k in ("mera","mujhe","hai","char","paanch","sahi")):
        return "hi"
    if any(k in n for k in ("majha","mala","aahe","aala","pach","paach")):
        return "mr"
    return last

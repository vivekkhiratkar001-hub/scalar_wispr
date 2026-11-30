from app.speech import parse_digits, yes, no, normalise, detect_language

def test_token_formats():
    for text in ("4521.","4,521","4 5 2 1","४५२१","Four five two one.","चार पाच दोन एक","char paanch do ek","Mera token char paanch two one hai"):
        assert parse_digits(text) == "4521", text

def test_forty_five_twenty_one():
    assert parse_digits("forty-five twenty-one") == "4521"

def test_variant_and_mixed():
    assert parse_digits("pach paach four char") == "5544"
    assert yes("Yes. हो.") or yes("sahi hai")
    assert no("नाही!") or no("No.")
    assert detect_language("Mera blood test report taiyar hai?") == "hi"
    assert detect_language("Is my blood test report ready?") == "en"
    assert detect_language("Mera token char paanch two one hai") == "hi"

def test_normalise_fillers():
    assert normalise("Um, mhanje 4 5 2 1!") == "4 5 2 1"

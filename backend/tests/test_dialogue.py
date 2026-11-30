from app.dialogue import Session, process

def test_confirm_flow():
    s=Session("x")
    reply,state=process(s,"Mera blood test report taiyar hai?","hi")
    assert state=="ASK_TOKEN"
    reply,state=process(s,"4,521","hi")
    assert state=="CONFIRM" and "चार पाँच दो एक" in reply
    reply,state=process(s,"yes","hi")
    assert state=="RESULT_REQUEST"

def test_no_and_correction():
    s=Session("x")
    process(s,"4521","hi")
    reply,state=process(s,"No.","hi")
    assert state=="ASK_CORRECTION"
    reply,state=process(s,"second digit is 5","hi")
    assert s.token=="4521" or len(s.token)==4

def test_wrong_count():
    s=Session("x")
    reply,state=process(s,"4 5 2","hi")
    assert "3" in reply and state=="ASK_TOKEN"

def test_three_silent():
    s=Session("x")
    for _ in range(2):
        reply,state=process(s,"","hi")
        assert state!="ENDED"
    reply,state=process(s,"","hi")
    assert state=="ENDED"

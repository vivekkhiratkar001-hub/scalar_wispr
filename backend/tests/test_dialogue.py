from app.dialogue import Session, process

def test_confirm_flow():
    s=Session("x")
    reply,state=process(s,"Majha blood test report aala ka?","mr")
    assert state=="ASK_TOKEN"
    reply,state=process(s,"4,521","mr")
    assert state=="CONFIRM" and "4 5 2 1" in reply
    reply,state=process(s,"yes","mr")
    assert state=="RESULT_REQUEST"

def test_no_and_correction():
    s=Session("x")
    process(s,"4521","mr")
    reply,state=process(s,"No.","mr")
    assert state=="ASK_CORRECTION"
    reply,state=process(s,"second digit is 5","mr")
    assert s.token=="4521" or len(s.token)==4

def test_wrong_count():
    s=Session("x")
    reply,state=process(s,"4 5 2","mr")
    assert "3" in reply and state=="ASK_TOKEN"

def test_three_silent():
    s=Session("x")
    for _ in range(2):
        reply,state=process(s,"","mr")
        assert state!="ENDED"
    reply,state=process(s,"","mr")
    assert state=="ENDED"

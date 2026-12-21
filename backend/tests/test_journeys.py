import json
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import pytest
from fastapi.testclient import TestClient
from investorpulse.api import create_app
from investorpulse.config import Settings


@pytest.fixture
def system(tmp_path):
    research = tmp_path / "fixture-research"
    research.mkdir()
    funds, expenses = [], []
    for index, house in enumerate(("HDFC", "Groww")):
        identity = "fixture-" + str(index)
        funds.append(dict(identity=identity, scheme_name=house+" Example Fund Direct Growth",
                          isin="FIXTURE"+str(index), search_id=house.lower()+"-example",
                          nav=10.25, nav_date="18-Dec-2026", checked_at="2026-12-20",
                          source_id=identity, source_url="https://groww.in/mutual-funds/example",
                          expense_effective_date="2026-12-17", exit_load="Exit load of 1% within 30 days."))
        expenses.append(dict(identity=identity, expense_basis_verified=True, ber_percent="0.50",ter_percent="0.75",
                             amfi_source_id="fixture-expense",amfi_citation_url="https://www.amfiindia.com/ter-of-mf-schemes",
                             expense_date="2026-12-17"))
    (research/"funds.json").write_text(json.dumps(funds))
    (research/"fund-expenses.json").write_text(json.dumps({"records":expenses}))
    (research/"help-articles-final.json").write_text(json.dumps([{
        "source_id":"fixture-faq","url":"https://groww.in/help/example","title":"How can I find a statement?",
        "text":"Open the statement section in the app.","topic":"Statements","last_checked":"2026-12-20",
        "release1_eligible":True
    }]))
    (research/"home-insights.json").write_text(json.dumps({"sources":[{"source_id":"fixture-insight-src","status":"fetched"}],"records":[
        dict(id="insight-fixture",type="myth_fact",source_id="fixture-insight-src",url="https://www.amfiindia.com/example",
             checked_at="2026-12-20T00:00:00+00:00",myth="A fixture myth.",fact="A fixture fact.",ask="What is a fixture?",
             source_quote=["fixture quote"],quote_verified=True),
        dict(id="insight-unverified",type="did_you_know",source_id="fixture-insight-src",url="https://www.amfiindia.com/example",
             checked_at="2026-12-20T00:00:00+00:00",headline="Unverified.",fact="Quote missing.",ask="?",
             source_quote=[],quote_verified=False)]}))
    settings=Settings(tmp_path/"fixture.sqlite",research,"fixture-proxy-"+str(uuid.uuid4()))
    app=create_app(settings,worker=False)
    headers={"Authorization":"Bearer "+settings.proxy_token,"X-Owner":str(uuid.uuid4())}
    reviewer={**headers,"X-Role":"reviewer"}
    with TestClient(app) as client:
        yield app,client,headers,reviewer,settings


def admit(client,headers,id):
    review=client.get("/internal/knowledge/"+id,headers=headers).json()
    response=client.post("/internal/knowledge/"+id+"/admission",headers=headers,
                         json={"source_hash":review["source_hash"],"reviewed":True})
    assert response.status_code==200


def ask(client,headers,text="What is the TER?",fund="hdfc-example",key=None):
    response=client.post("/questions",headers=headers,json={"text":text,"fund_id":fund,"key":key or str(uuid.uuid4())})
    assert response.status_code==202
    return response.json()


def test_automatic_answer_persisted_once_and_survives_restart(system):
    app,client,h,reviewer,settings=system
    admit(client,reviewer,"hdfc-example")
    key=str(uuid.uuid4());q=ask(client,h,key=key)
    assert ask(client,h,key=key)["id"]==q["id"]
    assert app.state.questions.work_once()
    answer=client.get("/questions/"+q["id"],headers=h).json()
    assert answer["reply"]["method"]=="automatic"
    assert "0.75%" in answer["reply"]["text"]
    with app.state.store.connection() as db:
        assert db.execute("SELECT COUNT(*) FROM questions").fetchone()[0]==1
        assert db.execute("SELECT COUNT(*) FROM publications").fetchone()[0]==1
    restarted=create_app(settings,worker=False)
    assert restarted.state.questions.get(q["id"],h["X-Owner"]).reply is not None


def test_unadmitted_evidence_is_not_released(system):
    app,client,h,reviewer,_=system
    q=ask(client,h)
    app.state.questions.work_once()
    result=client.get("/questions/"+q["id"],headers=h).json()
    assert result["status"]=="needs_review" and result["reply"] is None
    assert client.get("/knowledge",headers=h).json()==[]


def test_insight_cards_need_admission_and_never_answer_questions(system):
    app,client,h,reviewer,_=system
    assert [i["id"] for i in client.get("/knowledge",headers=h).json()]==[]
    assert client.get("/internal/knowledge/insight-unverified",headers=reviewer).status_code>=400
    admit(client,reviewer,"insight-fixture")
    served=client.get("/knowledge",headers=h).json()
    assert [(i["id"],i["kind"],i["facts"]["ask"],i["source"]["date_basis"]) for i in served]==[("insight-fixture","insight","What is a fixture?","snapshot")]
    response=client.post("/questions",headers=h,json={"text":"What is a fixture?","fund_id":"insight-fixture","key":str(uuid.uuid4())})
    assert response.status_code>=400


def test_owner_scope_and_reviewer_boundary(system):
    app,client,h,reviewer,_=system
    q=ask(client,h)
    other={**h,"X-Owner":str(uuid.uuid4())}
    assert client.get("/questions/"+q["id"],headers=other).status_code==404
    assert client.get("/questions",headers=other).json()==[]
    assert client.get("/internal/dashboard",headers=h).status_code==403
    assert client.get("/internal/dashboard").status_code==401
    assert client.get("/internal/dashboard",headers=reviewer).status_code==200


def test_sensitive_input_never_persists_or_appears_in_errors(system):
    app,client,h,_,_=system
    private="ABCDE"+str(1234)+"F"
    response=client.post("/questions",headers=h,json={"text":"My PAN is "+private,"key":str(uuid.uuid4())})
    assert response.status_code==422 and private not in response.text
    with app.state.store.connection() as db:
        assert db.execute("SELECT COUNT(*) FROM questions").fetchone()[0]==0
    assert client.post("/questions",headers=h,json={"text":private}).status_code==422


def test_removed_handoff_is_unavailable_and_preserves_saved_answer(system):
    app,client,h,reviewer,_=system
    admit(client,reviewer,"fixture-faq")
    for _ in range(3): assert client.get("/knowledge",headers=h).status_code==200
    q=ask(client,h,"How can I find a statement?",None)
    app.state.questions.work_once()
    before=client.get("/questions/"+q["id"],headers=h).json()
    for _ in range(2): assert client.post("/questions/"+q["id"]+"/handoff",headers=h).status_code==404
    assert "/questions/{id}/handoff" not in app.openapi()["paths"]
    result=client.get("/questions/"+q["id"],headers=h).json()
    assert result["reply"] == before["reply"] and result["evidence"] == before["evidence"]
    assert result["human_status"] is None
    with app.state.store.connection() as db:
        assert db.execute("SELECT COUNT(*) FROM questions").fetchone()[0]==1
        assert db.execute("SELECT COUNT(*) FROM jobs").fetchone()[0]==1
        assert db.execute("SELECT COUNT(*) FROM events WHERE kind='human_requested'").fetchone()[0]==0


def test_human_edit_stays_private_and_target_specific(system):
    app,client,h,reviewer,_=system
    admit(client,reviewer,"hdfc-example")
    q1=ask(client,h);q2=ask(client,h)
    app.state.questions.work_once();app.state.questions.work_once()
    original=client.get("/questions/"+q1["id"],headers=h).json()
    other=client.get("/questions/"+q2["id"],headers=h).json()
    edit=client.patch("/internal/drafts/"+q1["id"],headers=reviewer,json={
        "version":1,"text":"The total expense ratio is 0.75%.",
        "source_id":original["reply"]["source"]["id"],"verified_claims":True})
    assert edit.status_code==200
    assert client.get("/questions/"+q1["id"],headers=h).json()["reply"]["text"]==original["reply"]["text"]
    assert client.post("/internal/drafts/"+q1["id"]+"/decisions",headers=reviewer,json={"version":1,"decision":"approve"}).status_code==409
    approved=client.post("/internal/drafts/"+q1["id"]+"/decisions",headers=reviewer,json={"version":2,"decision":"approve"})
    assert approved.json()["reply"]["method"]=="human"
    assert client.get("/questions/"+q2["id"],headers=h).json()==other


def test_partial_sources_and_conflicting_identity(system):
    app,client,h,reviewer,_=system
    admit(client,reviewer,"hdfc-example");admit(client,reviewer,"groww-example")
    q=ask(client,h,"What are the NAV and TER?")
    app.state.questions.work_once()
    result=client.get("/questions/"+q["id"],headers=h).json()
    assert result["coverage"]=="partial" and result["reply"]
    assert result["unresolved_scopes"]==["ter"]
    q=ask(client,h,"What is the TER of Groww Example Fund?")
    app.state.questions.work_once()
    assert client.get("/questions/"+q["id"],headers=h).json()["status"]=="clarification_required"


def test_public_pulse_is_an_explicit_whitelisted_publication(system):
    app,client,h,reviewer,_=system
    text="The payment status remains confusing and the application needs clearer payment guidance for users."
    csv="date,rating,text\n2026-12-08,2,"+text+"\n2026-12-09,5,Great\n"
    request={"csv":csv,"privacy_reviewed":True,"reuse_reviewed":True}
    first=client.post("/internal/review-imports",headers=reviewer,json=request)
    assert first.status_code==200 and first.json()["accepted"]==2
    assert client.post("/internal/review-imports",headers=reviewer,json=request).json()==first.json()
    run=client.post("/internal/weekly-runs",headers=reviewer,json={"week":"2026-12-07"}).json()
    app.state.weekly_workflow.work_once()
    pulse=client.get("/internal/pulses/"+run["id"],headers=reviewer).json()
    assert pulse["total"]==2 and pulse["partial"]
    assert client.get("/pulses/"+pulse["id"],headers=h).status_code==404
    payload={"version":pulse["version"],"payload_hash":pulse["payload_hash"],
             "public_reuse_reviewed":True,"quotes_reviewed":True}
    assert client.post("/internal/pulses/"+pulse["id"]+"/publication",headers=reviewer,json=payload).status_code==200
    public=client.get("/pulses/"+pulse["id"],headers=h).json()
    assert public["quotes"]==[text]
    assert not any(key in public for key in ("payload_hash","analysis_method","review_id"))
    assert client.get("/pulses",headers=h).json()[0]["id"]==pulse["id"]


def test_import_rejects_identity_columns_and_excludes_sensitive_text(system):
    _,client,_,reviewer,_=system
    request={"csv":"date,rating,text,name\n2026-12-08,2,Example,A person\n","privacy_reviewed":True,"reuse_reviewed":True}
    assert client.post("/internal/review-imports",headers=reviewer,json=request).status_code==422
    private="ABCDE"+str(1234)+"F"
    request["csv"]="date,rating,text\n2026-12-08,2,My PAN is "+private+"\n"
    receipt=client.post("/internal/review-imports",headers=reviewer,json=request).json()
    assert receipt["accepted"]==0 and receipt["excluded"]==1


def test_concurrent_same_key_creates_one_record(system):
    app,client,h,_,_=system
    key=str(uuid.uuid4())
    with ThreadPoolExecutor(max_workers=2) as pool:
        results=list(pool.map(lambda _:ask(client,h,key=key),range(2)))
    assert results[0]["id"]==results[1]["id"]
    with app.state.store.connection() as db:
        assert db.execute("SELECT COUNT(*) FROM questions").fetchone()[0]==1


@pytest.mark.parametrize("kind",["spaced_pan","separated_aadhaar","phone"])
def test_rephrased_identifiers_are_withheld(system,kind):
    app,client,h,_,_=system
    values={"spaced_pan":" ".join("ABCDE"+str(1234)+"F"),
            "separated_aadhaar":"1234.5678."+str(9123),
            "phone":"+91 (98765) "+str(43210)}
    response=client.post("/questions",headers=h,json={"text":"My details: "+values[kind],"key":str(uuid.uuid4())})
    assert response.status_code==422
    with app.state.store.connection() as db:
        assert db.execute("SELECT COUNT(*) FROM questions").fetchone()[0]==0


def test_numeric_human_edit_cannot_override_source_values(system):
    app,client,h,reviewer,_=system
    admit(client,reviewer,"hdfc-example")
    q=ask(client,h);app.state.questions.work_once()
    result=client.get("/questions/"+q["id"],headers=h).json()
    response=client.patch("/internal/drafts/"+q["id"],headers=reviewer,json={
        "version":1,"text":"The total expense ratio is 99%.",
        "source_id":result["reply"]["source"]["id"],"verified_claims":True})
    assert response.status_code==422
    assert client.get("/questions/"+q["id"],headers=h).json()["version"]==1


def test_changed_review_keeps_immutable_context_and_latest_count(system):
    app,client,h,reviewer,_=system
    for text in ["The payment status needs clearer guidance for users trying to understand debit confirmations.",
                 "The payment status still needs clearer guidance for users waiting for debit confirmations."]:
        request={"csv":"date,rating,text,review_id\n2026-12-08,2,"+text+",fixture-review\n",
                 "privacy_reviewed":True,"reuse_reviewed":True}
        assert client.post("/internal/review-imports",headers=reviewer,json=request).status_code==200
        run=client.post("/internal/weekly-runs",headers=reviewer,json={"week":"2026-12-07"}).json()
        app.state.weekly_workflow.work_once()
        pulse=client.get("/internal/pulses/"+run["id"],headers=reviewer).json()
        assert pulse["total"]==1
        evidence=client.get("/internal/weekly-runs/"+pulse["id"]+"/evidence",headers=reviewer)
        assert evidence.status_code==200 and evidence.json()[0]["text"]==text
        assert client.get("/internal/weekly-runs/"+pulse["id"]+"/evidence",headers=h).status_code==403


def test_private_identifier_cannot_be_used_as_submission_metadata(system):
    app,client,h,_,_=system
    private="ABCDE"+str(1234)+"F"
    response=client.post("/questions",headers=h,json={"text":"What is TER?","key":private})
    assert response.status_code==422 and private not in response.text
    with app.state.store.connection() as db:
        assert db.execute("SELECT COUNT(*) FROM questions").fetchone()[0]==0


def test_expense_source_cannot_authorize_a_nav_claim(system):
    app,client,h,reviewer,_=system
    admit(client,reviewer,"hdfc-example")
    q=ask(client,h);app.state.questions.work_once()
    reply=client.get("/questions/"+q["id"],headers=h).json()["reply"]
    result=client.patch("/internal/drafts/"+q["id"],headers=reviewer,json={
        "version":1,"text":"The NAV is 0.75.","source_id":reply["source"]["id"],"verified_claims":True})
    assert result.status_code==422

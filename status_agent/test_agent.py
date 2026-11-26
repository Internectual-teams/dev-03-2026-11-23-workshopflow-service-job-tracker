
from status_agent.agent import handle_message
from status_agent import agent


def setup_function():
    pass


def mock_job(reg_no, phone_last4):
    if phone_last4 != "4321":
        return {"error": "not_verified"}

    return {
        "job_id": "JOB-001",
        "status": "IN_BAY"
    }


def mock_estimate(job_id):
    return {
        "job_id": job_id,
        "estimated_hours": 3.5,
        "estimated_ready_at": "2026-11-24T16:30:00+05:30"
    }


def mock_status(status):
    return "Your vehicle is being serviced."


def prepare_tools(monkeypatch):
    monkeypatch.setattr(agent, "find_job", mock_job)
    monkeypatch.setattr(agent, "job_estimate", mock_estimate)
    monkeypatch.setattr(agent, "status_text", mock_status)


def failing_llm(*args, **kwargs):
    raise RuntimeError("AI unavailable")


def test_happy_path(monkeypatch):
    prepare_tools(monkeypatch)

    def fake_llm(*args, **kwargs):
        return (
            "Hi, Your vehicle is being serviced. "
            "Estimated ready time: Tue 24 Nov, 4:30 PM."
        )

    result = handle_message(
        "Status of TN38AB1234",
        phone_last4="4321",
        llm=fake_llm
    )

    assert result.startswith("Hi,")
    assert "Tue 24 Nov, 4:30 PM" in result


def test_missing_last4():
    result = handle_message(
        "Status of TN38AB1234",
        llm=failing_llm
    )

    assert "last four digits" in result.lower()


def test_wrong_last4(monkeypatch):
    prepare_tools(monkeypatch)

    result = handle_message(
        "Status of TN38AB1234",
        phone_last4="9999",
        llm=failing_llm
    )

    assert "could not verify" in result.lower()
    assert "being serviced" not in result.lower()
    assert "4:30 PM" not in result


def test_no_registration():
    def fake_llm(*args, **kwargs):
        return {"reg_no": None}

    result = handle_message(
        "When will my vehicle be ready?",
        phone_last4="4321",
        llm=fake_llm
    )

    assert "registration number" in result.lower()


def test_template_fallback(monkeypatch):
    prepare_tools(monkeypatch)

    result = handle_message(
        "Status of TN38AB1234",
        phone_last4="4321",
        llm=failing_llm
    )

    assert "being serviced" in result.lower()
    assert "Tue 24 Nov, 4:30 PM" in result


def test_empty_ai_reply(monkeypatch):
    prepare_tools(monkeypatch)

    result = handle_message(
        "Status of TN38AB1234",
        phone_last4="4321",
        llm=lambda *args, **kwargs: ""
    )

    assert "being serviced" in result.lower()


def test_ai_registration_extraction(monkeypatch):
    prepare_tools(monkeypatch)

    def fake_llm(*args, **kwargs):
        if kwargs.get("json"):
            return {"reg_no": "TN38AB1234"}

        return ""

    result = handle_message(
        "Check my vehicle status",
        phone_last4="4321",
        llm=fake_llm
    )

    assert "being serviced" in result.lower()


def test_reject_invented_information(monkeypatch):
    prepare_tools(monkeypatch)

    result = handle_message(
        "Status of TN38AB1234",
        phone_last4="4321",
        llm=lambda *args, **kwargs: "Your vehicle is ready."
    )

    assert "being serviced" in result.lower()

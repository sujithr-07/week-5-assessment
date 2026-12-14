from app.memory.conversation import Conversation


def test_early_fact_survives_summarisation():
    conv = Conversation("s1", "You are helpful.", history_budget=200)
    conv.add_user("My name is Ada and my order is A1001.")
    conv.add_assistant("Noted.")

    for i in range(14):
        conv.add_user(f"filler {i} " + "x" * 120)
        conv.add_assistant("ok " + "y" * 120)

    messages = conv.build_messages()
    blob = "\n".join(m["content"] or "" for m in messages)
    assert "Ada" in blob
    assert "A1001" in blob
    assert conv.history_tokens() <= 200


def test_full_history_is_resent_when_under_budget():
    conv = Conversation("s2", "sys", history_budget=5000)
    conv.add_user("hello")
    conv.add_assistant("hi")
    messages = conv.build_messages()
    assert messages[0]["role"] == "system"
    assert [m["role"] for m in messages[1:]] == ["user", "assistant"]
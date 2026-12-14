from app.tokens import count_text, count_tokens, over_budget


def test_count_text_positive():
    assert count_text("hello world") > 0
    assert count_text("") == 0


def test_count_tokens_adds_message_overhead():
    single = count_tokens([{"role": "user", "content": "hello"}])
    plain = count_text("hello") + count_text("user")
    assert single == plain + 4


def test_over_budget():
    messages = [{"role": "user", "content": "a" * 400}]
    assert over_budget(messages, limit=10)
    assert not over_budget(messages, limit=10_000)
from app.memory.conversation import Conversation
from app.tokens import count_tokens

SYSTEM = "You are a support agent for an online shop. Remember every fact the user gives you."


def main() -> None:
    conv = Conversation("demo", SYSTEM, history_budget=1200)
    conv.add_user("Important: my name is Ada and my order id is A1001.")
    conv.add_assistant("Noted, Ada. Order A1001.")

    peak = 0
    for turn in range(2, 16):
        conv.add_user(f"Turn {turn}: " + "please tell me more about shipping " * 12)
        conv.add_assistant("Here is more detail about our shipping policy. " * 10)
        peak = max(peak, conv.history_tokens())

    before = conv.history_tokens()
    messages = conv.build_messages()
    after = conv.history_tokens()
    blob = "\n".join(m["content"] or "" for m in messages)

    print(f"Peak history {peak} tokens -> {after} after summarising (before build: {before})")
    print(f"Total prompt tokens: {count_tokens(messages)}")
    print(f"Early fact survives: {'A1001' in blob and 'Ada' in blob}")


if __name__ == "__main__":
    main()
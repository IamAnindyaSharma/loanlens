"""The effective-date rule reaches the model that writes the final text. Fake model only: no cost."""
from test_agents import Fake, go, plan_of, reply, text, where  # noqa: F401  (fixture)

RULE = ("The system appends a note after your text that states when the policy documents took effect. "
        "Never say the effective dates are unknown and never ask for them as an open question. Do not ask "
        "whether loans issued before that date met a rule that took effect later.")


def one_step(**handlers):
    return Fake(plan=plan_of(("s1", "sql_analyst", "a task")),
                sql=lambda k, n: reply(text("A finding.\nSTATUS: done")), **handlers)


def test_rule_is_in_the_writers_system_prompt_in_a_goal_run(where):
    fake = one_step(memo=lambda k, n: reply(text("Memo.")))
    out = go(where, fake, mode="goal", auto_approve=True)
    assert out["status"] == "done"
    calls = fake.role_calls("memo")
    assert len(calls) == 1 and calls[0]["system"].count(RULE) == 1


def test_rule_is_in_the_orchestrators_answer_prompt_in_an_ask_run(where):
    fake = one_step(answer=lambda k, n: reply(text("Answer.")))
    out = go(where, fake, mode="ask")
    assert out["status"] == "done"
    calls = fake.role_calls("answer")
    assert len(calls) == 1 and calls[0]["system"].count(RULE) == 1

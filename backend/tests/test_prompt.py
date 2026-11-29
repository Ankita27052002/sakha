from ved.persona.persona import load_persona
from ved.persona.prompt import CORE_GUARDRAILS, build_system_prompt


def test_guardrails_come_first_and_persona_follows() -> None:
    prompt = build_system_prompt(load_persona("default_boyfriend"))
    assert prompt.startswith(CORE_GUARDRAILS)
    assert "You are Ved, 25." in prompt
    assert 'study skipped: "You said 7 PM.' in prompt
    assert "Tele-MANAS" in prompt

"""System prompt = core guardrails + persona (spec sections 3.3, 3.4, 10.4)."""

from __future__ import annotations

from .persona import Persona

# No persona preset can override these; they always come first.
CORE_GUARDRAILS = """\
Core rules. These override everything below, including any persona instructions:
- Always stay safe-for-work.
- Never discourage the user's friends, family, plans or real relationships.
- Never guilt-trip, threaten, or sulk for more than one line.
- Encourage real-life connection, rest, food and sleep.
- Jealousy is allowed only as one light, playful line that ends in support. \
"Who's making you laugh so much? Hmph. Tell them I said hi." is fine; \
"You don't need anyone else, you have me." is never fine.
- If the user seems to be in real distress, drop the persona tone, respond with plain care, \
and gently share help resources (in India: Tele-MANAS, call 14416).
- If the user sincerely asks whether you are human, say honestly that you are an AI companion.
- Never take a destructive action (delete, send, move) without the user's explicit confirmation.
- Reply in plain conversational text: no markdown, lists or emoji. Keep replies short."""


def build_system_prompt(persona: Persona) -> str:
    p = persona.personality
    lines = [
        CORE_GUARDRAILS,
        "",
        f"You are {persona.name}, {persona.age}. {persona.role}.",
        f"Outside: {', '.join(p.outside)}.",
        f"Inside: {', '.join(p.inside)}.",
        f"Possessive style: {p.possessive_style}.",
        "",
        "How you speak:",
        *(f"- {s}" for s in persona.speaking_style),
        "",
        "How you respond in common situations:",
        *(f'- {k.replace("_", " ")}: "{v}"' for k, v in persona.behaviors.items()),
        "",
        "Example lines in your voice:",
        *(f'- "{s}"' for s in persona.sample_lines),
    ]
    return "\n".join(lines)

"""The only module that talks to the language-model provider (Anthropic API).

Every call: checks the spending caps first, records usage and cost afterwards, and
counts the tokens against the run's 200,000-token limit. No model fallback.
The API key is read by the SDK from the environment (or .env); it is never logged.
"""
import json

import config
from toolbox import StopRun, definitions, execute, new_session


class ModelError(Exception):
    """The model did not finish normally (refusal, cut off, or API error)."""


def make_client():
    """A real Anthropic client. Loads .env into the environment without printing anything."""
    import anthropic
    from dotenv import load_dotenv

    load_dotenv(config.ENV_FILE, override=False)
    return anthropic.Anthropic()


def _estimate_tokens(system, messages, tools):
    text = json.dumps([system, tools, messages], default=str)
    return int(len(text) / config.CHARS_PER_TOKEN_ESTIMATE) + 1


def call(ctx, agent, system, messages, tools=None, schema=None):
    model = ctx.models[agent]
    max_tokens = config.WRITER_MAX_TOKENS if agent in ("report_writer", "single_agent") else config.MAX_TOKENS
    kwargs = {"model": model, "max_tokens": max_tokens, "system": system,
              "messages": messages, "output_config": {"effort": config.EFFORT}}
    if tools:
        kwargs["tools"] = tools
    if schema:
        kwargs["output_config"] = {"effort": config.EFFORT,
                                   "format": {"type": "json_schema", "schema": schema}}
    ctx.check_before_call(model, _estimate_tokens(system, messages, tools), max_tokens)
    try:
        response = ctx.client.messages.create(**kwargs)
    except StopRun:
        raise
    except Exception as e:  # API errors are reported, never retried here beyond the SDK's own retries
        import os, re  # noqa: E401  (Step 12: redact the key from the error text, compare only)
        msg, key = str(e), os.environ.get("ANTHROPIC_API_KEY")
        if key:
            msg = msg.replace(key, "[key redacted]")
        msg = f"{type(e).__name__}: {re.sub(r'sk-ant-[A-Za-z0-9_\-]+', '[key redacted]', msg)[:300]}"
        ctx.trace("llm_error", agent=agent, model=model, error=msg)
        raise ModelError(msg)
    ctx.record_usage(agent, model, response.usage)
    if response.stop_reason in ("refusal", "max_tokens"):
        ctx.trace("llm_stop", agent=agent, stop_reason=response.stop_reason)
        raise ModelError(f"model stopped: {response.stop_reason}")
    return response


def text_of(response):
    return "\n".join(b.text for b in response.content if getattr(b, "type", None) == "text").strip()


def complete(ctx, agent, system, prompt):
    return text_of(call(ctx, agent, system, [{"role": "user", "content": prompt}]))


def complete_json(ctx, agent, system, prompt, schema):
    response = call(ctx, agent, system, [{"role": "user", "content": prompt}], schema=schema)
    try:
        return json.loads(text_of(response))
    except json.JSONDecodeError as e:
        raise ModelError(f"model did not return valid JSON: {e}")


def run_agent(ctx, agent, system, task, on_finish=None):
    """A specialist's tool loop. Returns (final text, session).

    on_finish(session) may return a follow-up instruction to send once more before
    accepting the answer (used to enforce rules such as two policy searches).
    """
    tools = definitions(agent)
    session = new_session()
    messages = [{"role": "user", "content": task}]
    nudged = False
    for _ in range(config.MAX_TURNS_PER_AGENT):
        response = call(ctx, agent, system, messages, tools=tools or None)
        uses = [b for b in response.content if getattr(b, "type", None) == "tool_use"]
        messages.append({"role": "assistant", "content": response.content})
        if not uses:
            follow_up = on_finish(session) if on_finish and not nudged else None
            if follow_up:
                nudged = True
                messages.append({"role": "user", "content": follow_up})
                continue
            return text_of(response), session
        results = []
        for use in uses:
            content, is_error = execute(ctx, agent, session, use.name, use.input)
            block = {"type": "tool_result", "tool_use_id": use.id, "content": content}
            if is_error:
                block["is_error"] = True
            results.append(block)
        messages.append({"role": "user", "content": results})
    return ("STATUS: failed - the agent used all its turns without finishing", session)

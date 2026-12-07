from __future__ import annotations

import json
from typing import Any

from sqlalchemy.orm import Session

from app.models.entities import Employee, Task
from app.providers.base import ChatMessage, ChatResult, LLMProvider
from app.tools.registry import registry


MAX_TOOL_ITERATIONS = 8


def _tool_name_from_call(name: str) -> str:
    return name.replace("_", ".") if "." not in name else name


async def run_agent_with_tools(
    db: Session,
    *,
    provider: LLMProvider,
    employee: Employee,
    task: Task,
    model: str,
    messages: list[ChatMessage],
    job_id: int | None = None,
) -> tuple[ChatResult, list[dict[str, Any]]]:
    """Agenten-Schleife: LLM ↔ Tools bis fertig oder Limit."""
    tools_schema = registry.openai_tools_schema(employee)
    tool_trace: list[dict[str, Any]] = []
    total_prompt = 0
    total_completion = 0
    total_cost = 0.0
    final = ChatResult(content="")

    # Tool-Hinweise auch für Provider ohne natives function-calling
    tool_names = ", ".join(t["name"] for t in registry.list_tools(employee))
    messages = list(messages)
    messages.insert(
        1,
        ChatMessage(
            role="system",
            content=(
                "Dir stehen echte Werkzeuge zur Verfügung: "
                f"{tool_names}. "
                "Nutze function/tool calls wenn verfügbar. "
                "Erfinde keine Ergebnisse – arbeite mit echten Tool-Rückgaben."
            ),
        ),
    )

    for _ in range(MAX_TOOL_ITERATIONS):
        kwargs: dict[str, Any] = {}
        if tools_schema:
            kwargs["tools"] = tools_schema
        result = await provider.chat(messages, model=model, **kwargs)
        total_prompt += result.prompt_tokens
        total_completion += result.completion_tokens
        total_cost += result.real_cost_usd
        final = result

        # Fallback: JSON-Toolblock im Text, falls keine nativen tool_calls
        tool_calls = list(result.tool_calls or [])
        if not tool_calls and result.content:
            tool_calls.extend(_parse_text_tool_calls(result.content))

        if not tool_calls:
            break

        messages.append(
            ChatMessage(
                role="assistant",
                content=result.content or None,
                tool_calls=result.tool_calls or None,
            )
        )

        for call in tool_calls:
            if "function" in call:
                fn = call["function"]
                name = _tool_name_from_call(fn.get("name") or "")
                raw_args = fn.get("arguments") or "{}"
                call_id = call.get("id") or f"call_{name}"
            else:
                name = _tool_name_from_call(str(call.get("name") or ""))
                raw_args = call.get("arguments") or "{}"
                call_id = str(call.get("id") or f"call_{name}")
            try:
                arguments = json.loads(raw_args) if isinstance(raw_args, str) else dict(raw_args)
            except json.JSONDecodeError:
                arguments = {}

            tool_result = await registry.invoke(
                db,
                employee=employee,
                tool_name=name,
                arguments=arguments,
                task=task,
                job_id=job_id,
            )
            payload = {
                "ok": tool_result.ok,
                "data": tool_result.data,
                "error": tool_result.error,
                "requires_approval": tool_result.requires_approval,
                "approval_id": tool_result.approval_id,
            }
            tool_trace.append({"tool": name, "arguments": arguments, "result": payload})
            messages.append(
                ChatMessage(
                    role="tool",
                    content=json.dumps(payload, ensure_ascii=False),
                    tool_call_id=call_id,
                    name=name.replace(".", "_"),
                )
            )
            if tool_result.requires_approval:
                final = ChatResult(
                    content=(
                        f"Arbeit pausiert: Freigabe für Tool '{name}' erforderlich "
                        f"(approval_id={tool_result.approval_id})."
                    ),
                    prompt_tokens=total_prompt,
                    completion_tokens=total_completion,
                    real_cost_usd=total_cost,
                    model=model,
                    tool_calls=result.tool_calls,
                )
                return final, tool_trace

    final.prompt_tokens = total_prompt
    final.completion_tokens = total_completion
    final.real_cost_usd = total_cost
    return final, tool_trace


def _parse_text_tool_calls(content: str) -> list[dict[str, Any]]:
    """Erkennt ```tool ...``` Blöcke als Fallback-Protokoll."""
    marker = "```tool"
    if marker not in content:
        return []
    calls = []
    parts = content.split(marker)[1:]
    for part in parts:
        body = part.split("```", 1)[0].strip()
        try:
            data = json.loads(body)
        except json.JSONDecodeError:
            continue
        name = data.get("name")
        if not name:
            continue
        calls.append(
            {
                "id": f"text_{name}_{len(calls)}",
                "function": {
                    "name": str(name).replace(".", "_"),
                    "arguments": json.dumps(data.get("arguments") or {}),
                },
            }
        )
    return calls
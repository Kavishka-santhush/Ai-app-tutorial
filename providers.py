"""Provider adapters: the agent core talks to ONE interface, any backend.

Each provider exposes:
    stream_turn(system_prompt, history, user_input, tools) -> generator of:
        {"type": "token", "text": str}   ... as many as arrive
        {"type": "done", "text": str, "tool_calls": [{"name","args"}, ...]}

Adding OpenAI/Anthropic/Ollama later = one more class + one env var.
"""

import json
import os

from google import genai
from google.genai import types


class GeminiProvider:
    """Uses google-genai's automatic function calling: pass Python callables
    and the SDK runs the tool loop for us."""

    name = "gemini"

    def __init__(self) -> None:
        self.client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
        self.model = os.getenv("GEMINI_MODEL")

    def stream_turn(self, system_prompt, history, user_input, tools):
        contents = [
            {
                "role": "user" if m["role"] == "user" else "model",
                "parts": [{"text": m["content"]}],
            }
            for m in history
        ] + [{"role": "user", "parts": [{"text": user_input}]}]

        stream = self.client.models.generate_content_stream(
            model=self.model,
            contents=contents,
            config=types.GenerateContentConfig(
                system_instruction=system_prompt,
                tools=[t["func"] for t in tools],
            ),
        )

        pieces = []
        tool_calls = []
        for chunk in stream:
            if chunk.candidates:
                for part in chunk.candidates[0].content.parts or []:
                    text = getattr(part, "text", None)
                    if text:
                        pieces.append(text)
                        yield {"type": "token", "text": text}
            afc = getattr(chunk, "automatic_function_calling_history", None)
            if afc:
                tool_calls = []
                for turn in afc:
                    for part in turn.parts or []:
                        call = getattr(part, "function_call", None)
                        if call and call.name:
                            tool_calls.append(
                                {"name": call.name, "args": dict(call.args or {})}
                            )

        yield {"type": "done", "text": "".join(pieces), "tool_calls": tool_calls}


class OpenRouterProvider:
    """OpenRouter exposes an OpenAI-COMPATIBLE API: the `openai` SDK works
    against it just by changing base_url. Free models carry a ":free" suffix.

    No auto function calling here — WE write the agentic loop:
    ask -> model requests tools -> we execute -> send results back -> repeat.
    """

    name = "openrouter"

    def __init__(self) -> None:
        from openai import OpenAI  # lazy: only needed when this provider is picked

        self.client = OpenAI(
            base_url="https://openrouter.ai/api/v1",
            api_key=os.getenv("OPENROUTER_API_KEY"),
        )
        self.model = os.getenv("OPENROUTER_MODEL")

    def stream_turn(self, system_prompt, history, user_input, tools):
        tool_map = {t["name"]: t["func"] for t in tools}
        schemas = [
            {
                "type": "function",
                "function": {
                    "name": t["name"],
                    "description": t["description"],
                    "parameters": t["parameters"],
                },
            }
            for t in tools
        ]

        messages = [{"role": "system", "content": system_prompt}]
        for m in history:
            messages.append(
                {
                    "role": "user" if m["role"] == "user" else "assistant",
                    "content": m["content"],
                }
            )
        messages.append({"role": "user", "content": user_input})

        all_tool_calls = []
        final_text = ""

        # The agentic loop, by hand. The cap guards against a model that
        # keeps requesting tools forever (a real failure mode).
        for _round in range(5):
            stream = self.client.chat.completions.create(
                model=self.model, messages=messages, tools=schemas, stream=True
            )

            text_parts = []
            calls: dict[int, dict] = {}  # streamed tool calls arrive in fragments
            for chunk in stream:
                if not chunk.choices:
                    continue
                delta = chunk.choices[0].delta
                if delta is None:
                    continue
                if delta.content:
                    text_parts.append(delta.content)
                    yield {"type": "token", "text": delta.content}
                for tc in delta.tool_calls or []:
                    slot = calls.setdefault(
                        tc.index, {"id": "", "name": "", "args": ""}
                    )
                    if tc.id:
                        slot["id"] = tc.id
                    if tc.function:
                        # name/arguments stream in pieces — accumulate strings
                        if tc.function.name:
                            slot["name"] += tc.function.name
                        if tc.function.arguments:
                            slot["args"] += tc.function.arguments

            if not calls:  # no tool request -> this round IS the answer
                final_text = "".join(text_parts)
                break

            # Echo the assistant's tool request, then run the tools OURSELVES
            # and append each result as a "tool" role message.
            messages.append(
                {
                    "role": "assistant",
                    "content": "".join(text_parts) or None,
                    "tool_calls": [
                        {
                            "id": c["id"],
                            "type": "function",
                            "function": {"name": c["name"], "arguments": c["args"]},
                        }
                        for c in calls.values()
                    ],
                }
            )
            for c in calls.values():
                try:
                    args = json.loads(c["args"] or "{}")
                except json.JSONDecodeError:
                    args = {}  # malformed JSON from a weak model -> let tool error out
                fn = tool_map.get(c["name"])
                if fn is None:
                    result = {"error": f"unknown tool '{c['name']}'"}
                else:
                    try:
                        result = fn(**args)
                    except TypeError as exc:  # wrong argument names/count
                        result = {"error": f"bad arguments: {exc}"}
                all_tool_calls.append({"name": c["name"], "args": args})
                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": c["id"],
                        "content": json.dumps(result, ensure_ascii=False, default=str),
                    }
                )

        yield {"type": "done", "text": final_text, "tool_calls": all_tool_calls}


def build_provider():
    """Factory: env var picks the implementation. Code never does."""
    name = (os.getenv("LLM_PROVIDER") or "gemini").strip().lower()
    if name == "gemini":
        return GeminiProvider()
    if name == "openrouter":
        return OpenRouterProvider()
    raise ValueError(f"Unknown LLM_PROVIDER '{name}' (use gemini|openrouter)")

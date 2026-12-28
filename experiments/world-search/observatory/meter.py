"""A per-attempt inference ceiling. Scheduling remains in the caller's Lain network."""
from dataclasses import asdict, dataclass
import http.client
import json
from pathlib import Path
import threading
import time

MODEL = "qwen3.8-flash-next"
TEMPLATE = {"enable_thinking": True, "reasoning_effort": "xhigh"}
COMPACTION_TOOL = "t_10_compaction__submit"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def natural(n):
    return type(n) is int and n >= 0


@dataclass(frozen=True)
class Limits:
    # The experiment supplies the total explicitly. There is no unlimited fallback.
    tokens: int
    calls: int = 512
    slots: int = 4
    context: int = 131072
    output: int = 12288

    def __post_init__(self):
        require(all(natural(n) and n for n in asdict(self).values()) and
                self.output < self.context <= 131072 and self.slots <= 4, "Invalid ceiling")

    def permits(self, output):
        return natural(output) and output == self.output


@dataclass(frozen=True)
class TurnLimits(Limits):
    """Explicit opt-in. The ordinary comparison profile still requires an exact cap."""
    minimum_output: int = 1

    def __post_init__(self):
        super().__post_init__()
        require(self.minimum_output <= self.output, "Invalid generation range")

    def permits(self, output):
        return natural(output) and self.minimum_output <= output <= self.output


def decode_limits(fields):
    return (TurnLimits if "minimum_output" in fields else Limits)(**fields)


def packet(raw, limits):
    """Both clients keep the launcher's sampling settings and generation bounds."""
    allowed = {"model", "stream", "messages", "tools", "tool_choice", "stream_options",
               "chat_template_kwargs", "temperature", "max_tokens", "max_completion_tokens"}
    require(isinstance(raw, dict) and raw.keys() <= allowed and raw.get("model") == MODEL
            and raw.get("stream") is True and raw.get("stream_options") == {"include_usage": True}
            and raw["stream_options"]["include_usage"] is True, "Unexpected model request")
    choice = raw.get("tool_choice")
    compacting = isinstance(limits, TurnLimits) and choice == {
        "type":"function", "function":{"name":COMPACTION_TOOL}}
    caps = [raw[k] for k in ("max_tokens", "max_completion_tokens") if k in raw]
    # Native compaction omits the ordinary output setting. It still spends a
    # metered turn, with the same ceiling and exact context check as the solve.
    if compacting and not caps:
        caps = [limits.output]
    require(len(caps) == 1 and limits.permits(caps[0]),
            "Client generation limit mismatch")
    temp = raw.get("temperature", 1.0)
    template = raw.get("chat_template_kwargs", TEMPLATE)
    require(type(temp) in (float, int) and temp == 1.0 and template == TEMPLATE
            and template["enable_thinking"] is True, "Sampling mismatch")
    messages = raw.get("messages")
    require(isinstance(messages, list) and messages, "No messages")
    for item in messages:
        require(isinstance(item, dict) and item.get("role") in ("system", "user", "assistant", "tool")
                and item.keys() <= {"role", "content", "tool_calls", "tool_call_id", "reasoning",
                                    "reasoning_content", "name"}, "Invalid message")
        content = item.get("content")
        require(isinstance(content, str) or (content is None and item.get("tool_calls")) or
                (isinstance(content, list) and all(isinstance(part, dict) and
                 part.get("type") == "text" and isinstance(part.get("text"), str)
                 for part in content)), "Only text inputs are permitted")
    result = dict(model=MODEL, stream=True, temperature=1.0, max_tokens=caps[0],
                  stream_options=dict(include_usage=True), chat_template_kwargs=dict(TEMPLATE),
                  messages=messages)
    if "tools" in raw or "tool_choice" in raw:
        tools = raw.get("tools")
        require(isinstance(tools, list) and tools and (choice == "auto" or compacting) and
                all(isinstance(t, dict) and t.get("type") == "function" for t in tools),
                "Unsupported tools")
        if compacting:
            require(sum(isinstance(t.get("function"), dict) and
                        t["function"].get("name") == COMPACTION_TOOL for t in tools) == 1,
                    "Missing or ambiguous compaction tool")
        result.update(tools=tools, tool_choice=choice)
    return result


def token_input(body):
    # vLLM chat_completion/protocol.py translates this alias. TokenizeChatRequest
    # does not. Mirror chat preprocessing only on the count copy, including tools.
    messages = []
    for msg in body["messages"]:
        copy = dict(msg)
        alias = copy.get("reasoning_content")
        if alias is not None and copy.get("reasoning") is None:
            copy["reasoning"] = alias
        messages.append(copy)
    result = dict(model=body["model"], messages=messages, add_generation_prompt=True,
                  add_special_tokens=False, chat_template_kwargs=body["chat_template_kwargs"])
    if "tools" in body:
        result["tools"] = body["tools"]
    return result


def count(body, timeout=30):
    conn = http.client.HTTPConnection("127.0.0.1", 18320, timeout=timeout)
    try:
        conn.request("POST", "/tokenize", json.dumps(token_input(body)).encode(),
                     {"Content-Type": "application/json"})
        with conn.getresponse() as response:
            require(response.status == 200, "Tokenizer failed")
            row = json.loads(response.read())
            n = row.get("count")
            require(natural(n) and n and n == len(row["tokens"]), "Invalid tokenizer receipt")
            return n
    finally:
        conn.close()


class Refused(ValueError):
    """No provider call was made for this request."""


def valid_usage(prompt, output, usage, finish, *, withdrawn=False):
    n = usage.get("completion_tokens") if isinstance(usage, dict) else None
    return (natural(n) and n <= output and natural(usage.get("prompt_tokens"))
            and usage["prompt_tokens"] == prompt and natural(usage.get("total_tokens"))
            and usage["total_tokens"] == prompt + n
            and (finish in ("stop", "length", "tool_calls", "content_filter")
                 or (withdrawn and finish=="abort")))


class Meter:
    """Atomic reservations. A cancel request does not settle a dispatched call."""

    def __init__(self, path, limits, *, supply=None):
        require(supply is None or supply.slots == limits.slots, "Provider ceiling mismatch")
        self.supply = supply
        self.path = Path(path)
        self.path.touch(mode=0o600, exist_ok=False)
        self.limits = limits
        self.lock = threading.RLock()
        self.start = time.monotonic()
        self.seen, self.pending, self.cancelled, self.unresolved = set(), {}, set(), set()
        self.preparing = set()
        self.used = self.calls = self.seq = 0
        self.closed = False
        self.stopped = False
        self.log("open", None, limits=asdict(limits))

    def status(self):
        with self.lock:
            held = sum(n + cap for n, cap in self.pending.values())
            return dict(calls=self.calls, used=self.used, held=held,
                        free=self.limits.tokens - self.used - held, active=len(self.pending),
                        preparing=len(self.preparing), unresolved=len(self.unresolved), closed=self.closed)

    def observe(self, facts):
        s = self.status()
        # A fixed ceiling is observable without enabling variable grants.
        facts = {k:v for k,v in facts.items() if k not in ("output-min","output-max","output-fixed")}
        if isinstance(self.limits, TurnLimits):
            facts = dict(facts, **{"output-min":self.limits.minimum_output, "output-max":self.limits.output})
        else:
            facts["output-fixed"] = self.limits.output
        return {**facts, "tokens-free": 0 if s["closed"] else s["free"],
                "tokens-held": s["held"], "tokens-spent": s["used"],
                "calls-free": 0 if s["closed"] else self.limits.calls - s["calls"]}

    def log(self, event, uid, **details):
        with self.lock:
            row = dict(seq=self.seq, seconds=time.monotonic()-self.start, event=event,
                       id=uid, **details, **self.status())
            with self.path.open("a") as out:
                out.write(json.dumps(row, allow_nan=False) + "\n")
            self.seq += 1

    def begin(self, uid):
        with self.lock:
            reason = ("duplicate" if uid in self.seen else "closed" if self.closed else
                      "calls" if self.calls >= self.limits.calls else None)
            if reason:
                self.log("refuse", uid, reason=reason)
                raise Refused(reason)
            self.seen.add(uid)
            self.preparing.add(uid)
            # Even calls that fail local validation spend a turn.
            self.calls += 1
            self.log("request", uid)

    def reject(self, uid, reason, *, phase=None):
        with self.lock:
            self.preparing.remove(uid)
            self.log("refuse", uid, reason=reason, phase=phase)

    def reserve(self, uid, prompt, output=None):
        with self.lock:
            require(uid in self.preparing, "Unknown or active request")
            require(natural(prompt) and prompt > 0, "Invalid prompt count")
            cap = self.limits.output if output is None else output
            require(self.limits.permits(cap), "Invalid grant output limit")
            size = prompt + cap
            reason = ("closed" if self.closed else "cancelled" if uid in self.cancelled else
                      "context" if size > self.limits.context else
                      "slots" if len(self.pending) >= self.limits.slots else
                      "tokens" if size > self.status()["free"] else None)
            if not reason and self.supply is not None:
                # Commit before the gateway forwards any bytes upstream.
                reason = self.supply.reserve(uid, prompt, cap)
            self.preparing.remove(uid)
            if reason:
                self.log("refuse", uid, reason=reason, prompt=prompt)
                raise Refused(reason)
            self.pending[uid] = (prompt,cap)
            self.log("reserve", uid, prompt=prompt,
                     **({"cap":cap} if isinstance(self.limits, TurnLimits) else {}))

    def cancel(self, uid):
        with self.lock:
            if (uid in self.pending or uid in self.preparing) and uid not in self.cancelled:
                self.cancelled.add(uid)
                self.log("cancel", uid)

    def stop(self):
        with self.lock:
            if self.stopped:
                return
            self.stopped = True
            self.closed = True
            for uid in self.pending.keys() | self.preparing:
                self.cancel(uid)
            self.log("close", None)

    def uncertain(self, uid, reason):
        # No new work can use this attempt. Preserve the entire reservation
        # and distinguish observed spend from the outstanding upper bound.
        with self.lock:
            require(uid in self.pending, "No reservation")
            self.closed = True
            self.unresolved.add(uid)
            self.log("unconfirmed", uid, reason=reason)

    def settle(self, uid, usage, finish, *, withdrawn=False):
        with self.lock:
            require(uid in self.pending and uid not in self.unresolved, "No active reservation")
            prompt,cap = self.pending[uid]
            if not valid_usage(prompt,cap,usage,finish,withdrawn=withdrawn):
                self.uncertain(uid, "usage")
                raise ValueError("Invalid terminal evidence")
            n = usage["completion_tokens"]
            if self.supply is not None:
                self.supply.settle(uid, usage, finish)
            del self.pending[uid]
            self.used += prompt + n
            cancelled = uid in self.cancelled
            self.log("settle", uid, prompt=prompt, completion=n, finish=finish, cancelled=cancelled)
            return not cancelled

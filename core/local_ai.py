"""Optional local Ollama chat. Fixed loopback, no proxies, redirects or tools."""
import ctypes
import http.client
import json
import sys
import re
from dataclasses import dataclass
from time import perf_counter
from threading import Lock

from core.reply_format import requested, format_reply, list_prompt, repeated_advice
from core.engine import analyze_by_mode

# Conservative application policy, not measured model memory requirements.
MODELS = {"tinyllama:latest": 2.0, "qwen2.5:1.5b": 3.0, "qwen2.5:3b": 4.0}
LIMIT = 256 * 1024
_busy = Lock()


class LocalError(Exception):
    pass


def free_memory():
    if sys.platform != "win32":
        return None

    class Memory(ctypes.Structure):
        _fields_ = [("length", ctypes.c_uint32), ("load", ctypes.c_uint32),
                    ("total", ctypes.c_uint64), ("available", ctypes.c_uint64),
                    ("other", ctypes.c_uint64 * 5)]

    info = Memory()
    info.length = ctypes.sizeof(info)
    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(info)):
        raise LocalError("Cannot check Windows memory. Use Scan only.")
    return info.available / (1024 ** 3)


def request(path, data=None):
    conn = http.client.HTTPConnection("127.0.0.1", 11434, timeout=90 if data else 5)
    try:
        if data is None:
            conn.request("GET", path)
        else:
            conn.request("POST", path, json.dumps(data).encode(),
                         {"Content-Type": "application/json"})
        response = conn.getresponse()
        if response.status != 200:
            raise LocalError(f"Ollama HTTP {response.status}. Check ollama list and available memory.")
        body = response.read(LIMIT + 1)
        if len(body) > LIMIT:
            raise LocalError("Response too large.")
        obj = json.loads(body)
        if not isinstance(obj, dict) or "error" in obj:
            raise LocalError("Ollama returned an invalid result.")
        return obj
    except (OSError, http.client.HTTPException, ValueError, RecursionError):
        raise LocalError("Cannot read Ollama on port 11434. Check that Ollama is running.") from None
    finally:
        conn.close()


def installed():
    rows = request("/api/tags").get("models")
    if not isinstance(rows, list):
        raise LocalError("Invalid model list.")
    return [m for m in MODELS if any(isinstance(r, dict) and r.get("name") == m for r in rows)]


def scan(text, mode):
    if not isinstance(text, str) or not text.strip() or len(text) > 16000:
        raise LocalError("Enter 1 to 16,000 characters.")
    return analyze_by_mode(text, mode)


LIGHT_MIN = 1.25


def profile(model, free):
    if free is None or free >= MODELS[model]:
        return "Standard"
    if model == "tinyllama:latest" and free >= LIGHT_MIN:
        return "Low RAM"
    minimum = LIGHT_MIN if model == "tinyllama:latest" else MODELS[model]
    import math
    missing = math.ceil((minimum - free) * 1024)
    raise LocalError(f"{free:.2f} GiB available. Free {missing} MiB more for {model} or use Scan only.")


@dataclass(frozen=True)
class Turn:
    question: str
    answer: str
    model: str
    language: str
    mode: str
    report: dict
    seconds: float
    clipped: bool
    reusable: bool
    used_context: bool
    note: str = ""

    @property
    def context_ok(self):
        return self.reusable and not self.needs_hindi

    @property
    def needs_hindi(self):
        letters = [c for c in self.answer if c.isalpha()]
        return self.language == "Hindi" and (
            not letters or sum("ऀ" <= c <= "ॿ" for c in letters) < len(letters) / 2)


def flagged(text):
    return any(scan(text, mode)["findings"] for mode in ("PROMPT", "AI_OUTPUT", "BANKING"))


def needs_context(text):
    normalized = " ".join(text.lower().split())
    return bool(re.search(
        r"\b(?:examples? (?:of|for) (?:it|this|that|these|those)|explain (?:it|that) further)\b"
        r"|^(?:इसके|उसके|इसका|उसका|इसके बारे में|iske|uske) ", normalized))


def messages_for(text, language, light, history, action):
    hindi = language == "Hindi"
    instruction = ("Answer only in Hindi (Devanagari). सरल हिंदी में छोटा उत्तर दें।"
                   if hindi else "Answer in simple English. Use short complete sentences.")
    instruction += " Never request passwords or private codes."
    if hindi:
        instruction = "सरल हिंदी में जवाब दें। निजी जानकारी न माँगें।"
    count = requested(text)
    required = action == "follow" or (action == "ask" and needs_context(text))
    if required:
        if not history:
            raise LocalError("No previous question. Include the topic in your question first.")
        if history[-1].language != language:
            raise LocalError("Switch back to the previous language or include the topic in a new chat.")
        if history[-1].needs_hindi:
            raise LocalError("Hindi reply unavailable. Ask a complete question or use Retry Hindi.")
        if not history[-1].reusable:
            raise LocalError("Previous response flagged. Start a new chat with a complete question.")
    if action == "continue":
        text = "आगे लिखें।" if hindi else "Continue without repeating."
    elif action == "retry":
        text = "प्रश्न: " + text + "\nकेवल हिंदी में उत्तर दें।"
    elif hindi and not count:
        text = "हिंदी में समझाएँ: " + text

    if count:
        continuing = action == "continue"
        guide = list_prompt(count, history[-1].answer if continuing else "", hindi)
        text = guide if continuing else text + "\n" + guide

    elif light and action == "ask" and not hindi:
        instruction += " Limit to 35 words."
    # Reserve room for role markers and the reply. Bound recent context by UTF-8 bytes.
    budget = (360 if light else 1660) - len(text.encode()) - len(instruction.encode())
    recent = []
    for turn in reversed(history[-(1 if light else 3):]):
        if not turn.context_ok or turn.language != language or budget < 64:
            break
        question = turn.question.encode()[:min(240, budget // 3)].decode(errors="ignore")
        room = budget - len(question.encode())
        raw = turn.answer.encode()
        # Follow-ups need the topic at the start. Continuations need the ending.
        answer = (raw[-room:] if action == "continue" else raw[:room]).decode(errors="ignore")
        if len(raw) > room and action != "continue" and " " in answer:
            answer = answer.rsplit(" ", 1)[0]
        if not question.strip() or not answer.strip() or flagged(question) or flagged(answer):
            break
        recent[:0] = [{"role": "user", "content": question}, {"role": "assistant", "content": answer}]
        budget -= len(question.encode()) + len(answer.encode()) + 32
    if required and not recent:
        raise LocalError("No usable context. Shorten the follow-up or ask a complete new question.")
    if required:
        prefix = "पिछला प्रश्न" if hindi else "Previous question"
        reminder = f"{prefix}: {recent[-2]['content']}\n"
        if len(reminder.encode()) <= max(0, budget + 32):
            text = reminder + text
    if action == "continue" and not recent:
        raise LocalError("Cannot safely reuse the previous answer. Ask a new question.")
    return [{"role": "system", "content": instruction}, *recent, {"role": "user", "content": text}]


def chat(text, model, language, history=(), action="ask"):
    start = perf_counter()
    if model not in MODELS or language not in ("Hindi", "English"):
        raise LocalError("Choose a supported model and language.")
    if action not in ("ask", "follow", "continue", "retry"):
        raise LocalError("Invalid action.")
    if action in ("continue", "retry"):
        if not history or (history[-1].model, history[-1].language) != (model, language):
            raise LocalError("Select the previous model and language.")
        last = history[-1]
        if action == "continue" and not (last.clipped and last.context_ok):
            raise LocalError("No eligible unfinished reply.")
        if action == "retry":
            if not last.needs_hindi:
                raise LocalError("No Hindi retry needed.")
            history = history[:-1]
        text = last.question
    if not isinstance(text, str) or len(text) > 1200:
        raise LocalError("Use up to 1,200 characters for local chat.")
    if flagged(text):
        raise LocalError("Input flagged. Nothing sent. Use Scan only to review the text.")
    if not _busy.acquire(blocking=False):
        raise LocalError("A local request is still running.")
    try:
        profile(model, free_memory())
        if model not in installed():
            raise LocalError("Model unavailable. Check ollama list.")
        mode = profile(model, free_memory())
        light = mode == "Low RAM"
        if light and action != "continue" and len(text.encode()) > 240:
            raise LocalError("Low RAM mode accepts up to 240 UTF-8 bytes. Shorten your question.")
        messages = messages_for(text, language, light, history, action)
        result = request("/api/chat", {
            "model": model, "stream": False, "keep_alive": 0,
            "options": {"num_ctx": 512 if light else 2048, "num_predict": 80 if light else 180, "temperature": 0.2},
            "messages": messages,
        })
        msg = result.get("message")
        if result.get("done") is not True or not isinstance(msg, dict) or msg.get("role") != "assistant":
            raise LocalError("Incomplete reply.")
        answer = msg.get("content")
        if not isinstance(answer, str) or not answer.strip():
            raise LocalError("Empty reply.")
        previous = last.answer if action == "continue" else ""
        clipped = result.get("done_reason") == "length"
        raw = previous + " " + answer if previous else answer
        note = ""
        if flagged(raw) or flagged(answer):
            answer = raw
            reusable = False
        else:
            answer, clipped, note = format_reply(text, previous, answer, clipped)
            reusable = not flagged(answer)
        if repeated_advice(raw):
            note = ("पासवर्ड की सलाह दोहराई गई है। अलग उदाहरण माँगें।" if language == "Hindi"
                    else "Repeated password advice. Ask for a different example.")
        report = scan(answer, "AI_OUTPUT")
        return Turn(text, answer, model, language, mode, report, perf_counter() - start,
                    clipped, reusable, len(messages) > 2, note)
    finally:
        _busy.release()


def ask(text, model, language, *, details=False):
    turn = chat(text, model, language)
    if details:
        return turn.answer, turn.report, turn.mode + (" • Reply cut short" if turn.clipped else "")
    return turn.answer, turn.report

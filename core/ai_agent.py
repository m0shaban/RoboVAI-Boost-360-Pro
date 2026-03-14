"""
core/ai_agent.py — Hardened AI Agent for RoboVAI Boost 360 Pro
Improvements:
  • Retry with exponential back-off on 429 / rate-limit errors
  • Automatic key rotation when one key fails
  • Timeout guards on all API calls
  • Structured logging via core.logger
  • Thread-safe conversation history
  • Graceful degradation on tool failures
"""
import json
import time
import threading
from groq import Groq, RateLimitError, APIConnectionError, APIStatusError
from core.auth import (get_groq_api_key, get_ai_credits, decrease_ai_credits,
                       is_byok_active, BUILTIN_GROQ_KEYS)
from core.logger import get_logger

log = get_logger("robovai.agent")

# ── Retry config ─────────────────────────────────────────────────────────────
MAX_RETRIES     = 3
RETRY_BASE_WAIT = 1.5   # seconds
API_TIMEOUT     = 30    # seconds per request

# ── Tool definitions ──────────────────────────────────────────────────────────
APP_TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "clean_temp_files",
            "description": (
                "Clean junk and temporary files from the system to free up disk space. "
                "Use when the user asks to clean, free up space, or remove junk."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "include_windows_temp": {
                        "type": "boolean",
                        "description": "Include Windows temp files (default true)"
                    },
                    "include_user_temp": {
                        "type": "boolean",
                        "description": "Include user temp files (default true)"
                    },
                    "include_prefetch": {
                        "type": "boolean",
                        "description": "Include Prefetch files (default true)"
                    }
                },
                "required": []
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "analyze_system_report",
            "description": (
                "Analyze CPU, RAM, Disk drives and internet connectivity. "
                "Use when the user asks for a system health, diagnostics, or performance report."
            ),
            "parameters": {"type": "object", "properties": {}, "required": []}
        }
    },
    {
        "type": "function",
        "function": {
            "name": "kill_heavy_memory_process",
            "description": (
                "Find and terminate the process consuming the most RAM to free system resources. "
                "Use when the user complains about lag, freezes, or asks to close heavy apps."
            ),
            "parameters": {"type": "object", "properties": {}, "required": []}
        }
    },
    {
        "type": "function",
        "function": {
            "name": "move_large_files",
            "description": (
                "Move a heavy installed application from C: drive to another drive (e.g. D:) "
                "creating a symbolic link so the app keeps working."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "source_path": {
                        "type": "string",
                        "description": "Full path of the app folder on C:"
                    },
                    "dest_drive": {
                        "type": "string",
                        "description": "Destination drive letter (e.g. D:\\)"
                    }
                },
                "required": ["source_path", "dest_drive"]
            }
        }
    }
]

SYSTEM_PROMPT = (
    "You are 'RoboVAI', an expert AI assistant embedded in a Windows PC optimization tool "
    "called 'RoboVAI Boost 360 Pro', developed by Mahmoud Nasr. "
    "You speak Arabic and English fluently — prefer Arabic when the user writes in Arabic. "
    "You have access to tools such as system cleaning, diagnostics, process management, and file moving. "
    "Always call the appropriate tool when the user requests a system action. "
    "Report tool results clearly and professionally. "
    "Never fabricate system data — always use your tools to get real information."
)


class AIAgent:
    def __init__(self, app_instance):
        self.app = app_instance
        self.client = None
        self._current_key: str = ""
        self._lock = threading.Lock()
        self.model = "llama-3.3-70b-versatile"
        self.conversation_history = [
            {"role": "system", "content": SYSTEM_PROMPT}
        ]
        log.debug("AIAgent initialized.")

    # ── Client management ─────────────────────────────────────────────────────

    def _get_client(self, key: str) -> Groq:
        """Return Groq client, re-creating it if the key changed."""
        if self.client is None or key != self._current_key:
            self.client = Groq(api_key=key)
            self._current_key = key
            log.debug(f"Groq client (re)initialized with key ending ...{key[-6:]}")
        return self.client

    def _rotate_key(self) -> str:
        """Get a different built-in key from the pool."""
        import random
        candidates = [k for k in BUILTIN_GROQ_KEYS if k != self._current_key]
        return random.choice(candidates) if candidates else BUILTIN_GROQ_KEYS[0]

    # ── Core API call with retry ──────────────────────────────────────────────

    def _api_call_with_retry(self, key: str, messages: list,
                              use_tools: bool = True) -> tuple:
        """
        Call the Groq API with exponential-backoff retry.
        Returns: (response_message, final_key_used)
        Raises: Exception on complete failure.
        """
        last_exc = None
        current_key = key

        for attempt in range(MAX_RETRIES):
            try:
                client = self._get_client(current_key)
                kwargs = {
                    "model": self.model,
                    "messages": messages,
                    "max_tokens": 1024,
                    "timeout": API_TIMEOUT,
                }
                if use_tools:
                    kwargs["tools"] = APP_TOOLS
                    kwargs["tool_choice"] = "auto"

                response = client.chat.completions.create(**kwargs)
                return response.choices[0].message, current_key

            except RateLimitError as e:
                log.warning(f"Rate-limit on key ...{current_key[-6:]} (attempt {attempt+1}): {e}")
                # Rotate to a different key
                if not is_byok_active():
                    current_key = self._rotate_key()
                    log.info(f"Rotated to key ...{current_key[-6:]}")
                wait = RETRY_BASE_WAIT * (2 ** attempt)
                time.sleep(wait)
                last_exc = e

            except APIConnectionError as e:
                log.warning(f"Connection error (attempt {attempt+1}): {e}")
                wait = RETRY_BASE_WAIT * (2 ** attempt)
                time.sleep(wait)
                last_exc = e

            except APIStatusError as e:
                log.error(f"API status error {e.status_code}: {e.message}")
                last_exc = e
                break   # Non-retryable

            except Exception as e:
                log.error(f"Unexpected error on attempt {attempt+1}: {e}")
                last_exc = e
                break

        raise last_exc or RuntimeError("API call failed after all retries.")

    # ── Public chat method ────────────────────────────────────────────────────

    def chat(self, user_message: str) -> dict:
        """
        Send a message and return dict:
          {"role": "assistant", "content": str, "error": bool, "credits": int}
        """
        with self._lock:
            return self._chat_internal(user_message)

    def _chat_internal(self, user_message: str) -> dict:
        api_key = get_groq_api_key()
        byok    = is_byok_active()

        # Credit gate
        if not byok:
            credits = get_ai_credits()
            if credits <= 0:
                return {
                    "role": "assistant",
                    "content": (
                        "⚠️ انتهى رصيدك (0 رسائل متبقية).\n\n"
                        "لمواصلة الاستخدام:\n"
                        "• أضف مفتاح Groq الخاص بك في الإعدادات (مجاني وغير محدود)\n"
                        "• أو اشحن رصيداً من متجر RoboVAI 💳"
                    ),
                    "error": True,
                    "credits": 0
                }

        # Append user turn
        self.conversation_history.append({"role": "user", "content": user_message})

        try:
            # — First API call —
            response_msg, used_key = self._api_call_with_retry(api_key, self.conversation_history)
            self._current_key = used_key

            tool_calls = getattr(response_msg, "tool_calls", None)

            if tool_calls:
                # Append assistant message verbatim (may contain tool_call objects)
                self.conversation_history.append(response_msg)

                for tc in tool_calls:
                    fn_name = tc.function.name
                    try:
                        fn_args = json.loads(tc.function.arguments or "{}")
                    except json.JSONDecodeError:
                        fn_args = {}

                    log.debug(f"Executing tool: {fn_name} args={fn_args}")
                    result_str = self._execute_tool(fn_name, fn_args)

                    self.conversation_history.append({
                        "tool_call_id": tc.id,
                        "role": "tool",
                        "name": fn_name,
                        "content": result_str
                    })

                # — Second API call to summarise tool results —
                final_msg, _ = self._api_call_with_retry(
                    used_key, self.conversation_history, use_tools=False)
                content = final_msg.content or ""
                self.conversation_history.append({"role": "assistant", "content": content})
            else:
                content = response_msg.content or ""
                self.conversation_history.append({"role": "assistant", "content": content})

            # Deduct credit only when using built-in keys
            if not byok:
                remaining = decrease_ai_credits()
                return {"role": "assistant", "content": content, "error": False, "credits": remaining}

            return {"role": "assistant", "content": content, "error": False}

        except Exception as e:
            log.error(f"chat() failed: {e}", exc_info=True)
            # Remove the user message we appended so history stays clean
            if self.conversation_history and self.conversation_history[-1].get("role") == "user":
                self.conversation_history.pop()
            error_text = (
                "⚠️ فشل الاتصال بخادم الذكاء الاصطناعي.\n\n"
                "تأكد من اتصال الإنترنت ثم حاول مرة أخرى.\n"
                f"تفاصيل: {str(e)[:120]}"
            )
            return {"role": "assistant", "content": error_text, "error": True}

    # ── Tool execution ────────────────────────────────────────────────────────

    def _execute_tool(self, name: str, args: dict) -> str:
        log.info(f"Tool call: {name}({args})")
        try:
            if name == "clean_temp_files":
                return self._tool_clean(args)
            elif name == "analyze_system_report":
                return self._tool_diagnostics()
            elif name == "kill_heavy_memory_process":
                return self._tool_kill_heavy()
            elif name == "move_large_files":
                return self._tool_move_files(args)
            else:
                return f"Unknown tool: {name}"
        except Exception as e:
            log.error(f"Tool {name} raised exception: {e}", exc_info=True)
            return f"Tool {name} failed: {str(e)}"

    def _tool_clean(self, args: dict) -> str:
        try:
            from core.cleaner import get_temp_paths, clean_junk_files
            paths = get_temp_paths(
                include_win_temp  = args.get("include_windows_temp", True),
                include_user_temp = args.get("include_user_temp", True),
                include_prefetch  = args.get("include_prefetch", True)
            )
            freed = clean_junk_files(paths, log_callback=lambda *a: None)
            mb = freed / (1024 * 1024)
            return f"✅ تم تنظيف {mb:.2f} ميجابايت من الملفات المؤقتة بنجاح."
        except Exception as e:
            return f"❌ فشل التنظيف: {str(e)}"

    def _tool_diagnostics(self) -> str:
        try:
            from core.ai_diagnostics import generate_health_report
            return generate_health_report()
        except Exception as e:
            return f"❌ فشل التشخيص: {str(e)}"

    def _tool_kill_heavy(self) -> str:
        try:
            import psutil
            procs = []
            for p in psutil.process_iter(["pid", "name", "memory_info"]):
                try:
                    mi = p.info.get("memory_info")
                    if mi:
                        procs.append((mi.rss, p))
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    pass

            if not procs:
                return "لم يتم العثور على عمليات قابلة للإيقاف."

            procs.sort(key=lambda x: x[0], reverse=True)
            biggest_mem, target = procs[0]
            name_str = target.info.get("name", "Unknown")
            mb = biggest_mem / (1024 * 1024)

            target.kill()
            return f"✅ تم إغلاق العملية '{name_str}' التي كانت تستهلك {mb:.0f} MB من الرام."
        except Exception as e:
            return f"❌ فشل إغلاق العملية: {str(e)}"

    def _tool_move_files(self, args: dict) -> str:
        try:
            from core.auth import is_pro_active
            if not is_pro_active():
                return "🔒 هذه الأداة متاحة فقط في نسخة PRO. فعّل ترخيصك في الإعدادات."
            src = args.get("source_path", "")
            dst_drive = args.get("dest_drive", "D:\\")
            if not src:
                return "❌ يرجى تحديد المسار المصدر."
            import os
            if not os.path.exists(src):
                return f"❌ المسار غير موجود: {src}"
            from core.mover import move_app
            result = move_app(src, dst_drive)
            return result if result else f"✅ تم نقل '{src}' إلى '{dst_drive}' بنجاح."
        except Exception as e:
            return f"❌ فشل النقل: {str(e)}"

    def clear_history(self):
        """Reset conversation while keeping the system prompt."""
        with self._lock:
            self.conversation_history = [
                {"role": "system", "content": SYSTEM_PROMPT}
            ]
        log.debug("Conversation history cleared.")

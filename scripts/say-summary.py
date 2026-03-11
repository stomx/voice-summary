#!/usr/bin/env python3
"""
Stop hook: Summarizes and speaks the last Claude response using Supertonic TTS.

- Extracts the last assistant message from transcript
- Uses Claude Agent SDK (Haiku) to summarize in 10 words or less
- Speaks with Supertonic TTS (configurable voice), falls back to macOS say
"""

import asyncio
import json
import os
import subprocess
import tempfile
from datetime import datetime
from pathlib import Path

from claude_agent_sdk import (AssistantMessage, ClaudeAgentOptions, TextBlock,
                              query)

SCRIPT_DIR = Path(__file__).parent
CONFIG_PATH = SCRIPT_DIR / "config.json"
LOG_FILE = Path("/tmp/voice-summary.log")


def load_config() -> dict:
    """Load voice configuration."""
    try:
        with open(CONFIG_PATH) as f:
            return json.load(f)
    except Exception:
        return {"voice": "F3", "speed": 1.05, "fallback": "system"}


def log(message: str) -> None:
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with open(LOG_FILE, "a") as f:
        f.write(f"[{timestamp}] {message}\n")


def get_project_dir() -> Path | None:
    cwd = os.getcwd()
    project_dir_name = cwd.replace("/", "-")
    claude_project_dir = Path.home() / ".claude" / "projects" / project_dir_name
    if claude_project_dir.is_dir():
        return claude_project_dir
    return None


def get_latest_transcript(project_dir: Path) -> Path | None:
    jsonl_files = list(project_dir.glob("*.jsonl"))
    if not jsonl_files:
        return None
    return max(jsonl_files, key=lambda f: f.stat().st_mtime)


def extract_last_assistant_message(transcript_path: Path) -> str | None:
    try:
        with open(transcript_path, "r") as f:
            lines = f.readlines()

        for line in reversed(lines):
            try:
                data = json.loads(line)
                message = data.get("message", {})
                if message and message.get("role") == "assistant":
                    content = message.get("content", [])
                    text_parts = [
                        item.get("text", "")
                        for item in content
                        if isinstance(item, dict) and item.get("type") == "text"
                    ]
                    full_text = "".join(text_parts)
                    if full_text:
                        return full_text
            except json.JSONDecodeError:
                continue
    except Exception as e:
        log(f"Error reading transcript: {e}")
    return None


async def summarize_with_haiku(text: str) -> str:
    if len(text.split()) <= 10:
        return text.strip()

    truncated = text[:500] if len(text) > 500 else text

    config = load_config()
    lang = config.get("summary_lang", "ko")
    lang_instructions = {
        "ko": (
            "반드시 한국어로만 작성하라. 영어 단어를 절대 사용하지 마라. "
            "영어 고유명사나 기술 용어도 한글 발음으로 표기하라. "
            "예: coffee→커피, document→도큐먼트, deploy→디플로이, build→빌드, commit→커밋."
        ),
        "en": "Write only in English.",
    }
    system_prompt = (
        "You are a headline writer. Output ONLY a 3-10 word headline. "
        "No questions. No commentary. No offers to help. Just the headline. "
        f"{lang_instructions.get(lang, lang_instructions['ko'])}"
    )

    options = ClaudeAgentOptions(
        model="haiku",
        system_prompt=system_prompt,
        allowed_tools=[],
        max_turns=1,
    )

    response_text = ""
    try:
        async for message in query(prompt=f"요약할 텍스트: {truncated}", options=options):
            if isinstance(message, AssistantMessage):
                for block in message.content:
                    if isinstance(block, TextBlock):
                        response_text += block.text
                        return response_text.strip()
    except Exception as e:
        log(f"Haiku summarization failed: {e}")
        return text[:50].strip()

    return response_text.strip() if response_text else text[:50].strip()


def detect_korean(text: str) -> bool:
    for char in text:
        if "\uac00" <= char <= "\ud7a3":
            return True
        if "\u1100" <= char <= "\u11ff":
            return True
    return False


def speak_with_supertonic(text: str, lang: str, config: dict) -> bool:
    """Try Supertonic TTS. Returns True on success."""
    try:
        from supertonic import TTS

        tts = TTS(auto_download=True)
        voice = config.get("voice", "F3")
        speed = config.get("speed", 1.05)
        style = tts.get_voice_style(voice_name=voice)
        wav, _ = tts.synthesize(text, voice_style=style, lang=lang, speed=speed)

        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
            tmp_path = f.name
            tts.save_audio(wav, tmp_path)

        subprocess.Popen(
            ["nohup", "afplay", tmp_path],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        )
        log(f"Supertonic TTS success (voice={voice})")
        return True
    except Exception as e:
        log(f"Supertonic TTS failed: {e}")
        return False


def speak_with_say(text: str, korean: bool) -> None:
    """Fallback: macOS say command."""
    cmd = ["nohup", "say", "-r", "190"]
    cmd.extend(["-v", "Yuna"] if korean else ["-v", "Samantha"])
    cmd.append(text)
    subprocess.Popen(
        cmd,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        start_new_session=True,
    )
    log("Fallback to macOS say")


def speak(text: str) -> None:
    """Speak with Supertonic TTS, fallback to macOS say."""
    config = load_config()
    korean = detect_korean(text)
    lang = "ko" if korean else "en"

    if config.get("fallback") == "none":
        speak_with_supertonic(text, lang, config)
    elif not speak_with_supertonic(text, lang, config):
        speak_with_say(text, korean)


async def async_main() -> None:
    log("=== HOOK START ===")

    project_dir = get_project_dir()
    if not project_dir:
        log("Project dir not found")
        return

    transcript_path = get_latest_transcript(project_dir)
    if not transcript_path:
        log("No transcript file found")
        return

    last_message = extract_last_assistant_message(transcript_path)
    if not last_message:
        log("No assistant message found")
        return
    log(f"Found message ({len(last_message)} chars)")

    summary = await summarize_with_haiku(last_message)
    log(f"Summary: {summary}")

    speak(summary)
    log("=== HOOK END ===")


def main() -> None:
    asyncio.run(async_main())


if __name__ == "__main__":
    main()

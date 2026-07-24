from __future__ import annotations

import datetime
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Sequence

from openai import OpenAI


@dataclass(slots=True)
class LLMResponse:
    ok: bool
    content: str = ""
    error: str = ""
    raw: Any = None
    model: str = ""
    finish_reason: str | None = None


class LLMClient:
    """
    围绕 OpenAI 兼容的聊天 API 的轻量封装。

    这一层应该保持通用：
    - 规范化消息（判断消息是否有效，对于一些可能出现的错误进行判断并抛出异常）
    - 调用模型（发送消息到模型，获取响应）
    - 处理超时/重试
    - 返回原始文本 + 元数据

    它不应该知道如何解析代理领域的动作。
    """

    def __init__(
        self,
        *,
        base_url: str = "http://localhost:8000/v1",
        api_key: str = "local-api-key",
        default_model: str = "/mnt/e/study/Qwen2.5",
        timeout: float = 60.0,
        max_retries: int = 3,
    ) -> None:
        self.client = OpenAI(
            base_url=base_url,
            api_key=api_key,
            timeout=timeout,
        )
        self.default_model = default_model
        self.timeout = timeout
        self.max_retries = max_retries

    def build_messages(
        self,
        system_prompt: str,
        user_prompt: str,
    ) -> list[dict[str, str]]:
        return [
            {"role": "system", "content": system_prompt.strip()},
            {"role": "user", "content": user_prompt.strip()},
        ]
    # 判断消息是否有效，对于一些可能出现的错误进行判断并抛出异常
    # 例如：消息中缺少角色或内容
    def normalize_messages(
        self,
        messages: Sequence[dict[str, Any]],
    ) -> list[dict[str, str]]:
        normalized: list[dict[str, str]] = []
        for message in messages:
            if not isinstance(message, dict):
                raise TypeError(f"Invalid message type: {type(message)!r}")
            role = message.get("role")
            content = message.get("content")
            #主动抛出异常，避免后续处理中出错
            if not role:
                raise ValueError("Message role is required.")
            if content is None:
                raise ValueError(f"Message content is required for role {role!r}.")
            normalized.append(
                {
                    "role": str(role),
                    "content": str(content),
                }
            )

        if not normalized:
            raise ValueError("At least one message is required.")
        return normalized

    # 调用模型进行对话，这里核心就是调用模型的API，返回模型的回复
    def chat(
        self,
        messages: Sequence[dict[str, Any]],
        *,
        model: str | None = None,
        temperature: float = 0.6,
        timeout: float | None = None,
        max_retries: int | None = None,
    ) -> LLMResponse:
        normalized = self.normalize_messages(messages)
        model_name = model or self.default_model
        retry_count = self.max_retries if max_retries is None else max_retries
        request_timeout = self.timeout if timeout is None else timeout

        last_error = ""
        for attempt in range(retry_count + 1):
            try:
                response = self.client.chat.completions.create(
                    model=model_name,
                    messages=normalized,
                    temperature=temperature,
                    timeout=request_timeout,
                )
                choice = response.choices[0]
                content = choice.message.content or ""

                self.log_raw_response(content,normalized)

                return LLMResponse(
                    ok=True,
                    content=content,
                    raw=response,
                    model=model_name,
                    finish_reason=getattr(choice, "finish_reason", None),
                )
            except Exception as exc:  # network / timeout / server / parsing issues
                last_error = f"{type(exc).__name__}: {exc}"
                if attempt >= retry_count:
                    break

        return LLMResponse(ok=False, error=last_error, model=model_name)
    #真正调用chat函数。模型回答调用chat函数，返回模型的回复
    def llm_chat(
        self,
        message: str | Sequence[dict[str, Any]],
        temperature: float = 0.6,
        timeout: float | None = None,
        model: str | None = None,
    ) -> str:
        if isinstance(message, str):
            messages = [{"role": "user", "content": message}]
        else:
            messages = list(message)

        result = self.chat(
            messages,
            model=model,
            temperature=temperature,
            timeout=timeout,
            max_retries=self.max_retries,
        )
        print(result)
        if not result.ok:
            print(f"LLM call failed: {result.error}")
            return ""
        return self._postprocess_content(result.content)

    def _postprocess_content(self, content: str) -> str:
        text = content.strip()
        if text.startswith("```") and text.endswith("```"):
            lines = text.splitlines()
            if len(lines) >= 3:
                text = "\n".join(lines[1:-1]).strip()
        return text

    def log_raw_response(self, response: str, normalized):
        path = self._default_log_file()
        path.parent.mkdir(parents=True, exist_ok=True)

        with path.open("a",encoding="utf-8") as file:
            file.write(response)
            file.write("\n")

    def _default_log_file(self) -> Path:
        date_str = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d")
        return Path(f"E:/study/model_learning/coding_assiant/log/raw_output_{date_str}.jsonl")


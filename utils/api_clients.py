import os
import time
import yaml
from dotenv import load_dotenv

_config_cache = None


def load_config(force_reload: bool = False) -> dict:
    global _config_cache
    if _config_cache is None or force_reload:
        config_path = os.path.join(os.path.dirname(__file__), "..", "config.yaml")
        with open(config_path, "r", encoding="utf-8") as f:
            _config_cache = yaml.safe_load(f)
    return _config_cache


def load_env():
    env_path = os.path.join(os.path.dirname(__file__), "..", ".env")
    load_dotenv(dotenv_path=env_path)


def call_llm(config_key: str, prompt: str, system_prompt: str = None) -> str:
    load_env()
    config = load_config()
    model_cfg = config["models"][config_key]
    provider = model_cfg["provider"]

    last_error = None
    for attempt in range(3):
        try:
            if provider == "deepseek":
                return _call_openai_compat(model_cfg, prompt, system_prompt)
            elif provider == "anthropic":
                return _call_anthropic(model_cfg, prompt, system_prompt)
            else:
                raise ValueError(f"Unknown provider: {provider}")
        except Exception as e:
            last_error = e
            if attempt < 2:
                time.sleep(2)

    raise RuntimeError(f"LLM call failed after 3 attempts: {last_error}") from last_error


def _call_openai_compat(model_cfg: dict, prompt: str, system_prompt: str = None) -> str:
    from openai import OpenAI

    api_key = os.environ.get("DEEPSEEK_API_KEY")
    client = OpenAI(api_key=api_key, base_url=model_cfg["base_url"])

    messages = []
    if system_prompt:
        messages.append({"role": "system", "content": system_prompt})
    messages.append({"role": "user", "content": prompt})

    response = client.chat.completions.create(
        model=model_cfg["model"],
        messages=messages,
        max_tokens=model_cfg["max_tokens"],
        temperature=model_cfg["temperature"],
    )
    return response.choices[0].message.content


def _call_anthropic(model_cfg: dict, prompt: str, system_prompt: str = None) -> str:
    import anthropic

    api_key = os.environ.get("ANTHROPIC_API_KEY")
    client = anthropic.Anthropic(api_key=api_key)

    kwargs = {
        "model": model_cfg["model"],
        "max_tokens": model_cfg["max_tokens"],
        "messages": [{"role": "user", "content": prompt}],
    }
    if system_prompt:
        kwargs["system"] = system_prompt

    response = client.messages.create(**kwargs)
    return response.content[0].text

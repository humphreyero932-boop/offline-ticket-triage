"""Optional: write a draft with a small language model running in Ollama on this computer."""
import json
import urllib.error
import urllib.request

URL = "http://localhost:11434"


class ModelError(Exception):
    pass


def _call(path, body=None, timeout=5):
    data = json.dumps(body).encode() if body is not None else None
    request = urllib.request.Request(
        URL + path, data=data, headers={"Content-Type": "application/json"}
    )
    # The empty proxy setting keeps the request on this computer.
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        with opener.open(request, timeout=timeout) as response:
            return json.loads(response.read())
    except (OSError, ValueError) as error:
        raise ModelError(str(error)) from error


def installed_models():
    """Names of the models in Ollama, or an empty list if it is not running."""
    try:
        return sorted(m["name"] for m in _call("/api/tags").get("models", []))
    except ModelError:
        return []


def draft_checklist(model, group):
    prompt = (
        "You help an IT support team. Write a checklist of at most 6 short steps for this "
        "repeat problem. Use only the facts below and do not invent tools or settings.\n\n"
        "What users reported:\n- " + "\n- ".join(group["examples"])
        + "\n\nWhat fixed it:\n- " + "\n- ".join(group["fixes"][:3])
    )
    body = {"model": model, "prompt": prompt, "stream": False, "options": {"temperature": 0.2}}
    text = _call("/api/generate", body, timeout=180).get("response", "").strip()
    if not text:
        raise ModelError("The model returned an empty answer.")
    return text

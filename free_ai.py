"""Backup AI: jab Gemini na chale. Cloudflare (chaabi ho to) -> Kilo -> OVH (dono bina chaabi, free).
GitHub Models 30 July 2026 ko band ho gaya, isliye hata diya (1 Dec 2026)."""
import json
import os
import re

import requests

KILO = "https://ai-gateway.kilo.ai/api/v1"
OVH = "https://oai.endpoints.kepler.ai.cloud.ovh.net/v1"


def routes():
    """[(naam, url, headers, model)] isi kram mein aazmaaye jaate hain."""
    out = []
    acc, key = os.environ.get("CF_ACCOUNT_ID", "").strip(), os.environ.get("CF_API_TOKEN", "").strip()
    if acc and key:
        url = f"https://api.cloudflare.com/client/v4/accounts/{acc}/ai/v1/chat/completions"
        out += [("Cloudflare", url, {"Authorization": "Bearer " + key}, m)
                for m in ("@cf/meta/llama-3.3-70b-instruct-fp8-fast", "@cf/openai/gpt-oss-120b")]
    out.append(("Kilo", KILO + "/chat/completions", {}, "kilo-auto/free"))
    out += [("OVH", OVH + "/chat/completions", {}, m)
            for m in ("gpt-oss-120b", "Meta-Llama-3_3-70B-Instruct", "gpt-oss-20b")]
    return out


def fallback_json(prompt, ok=lambda d: True):
    """Returns the dict, or raises if none of the free routes worked."""
    last = None
    for name, url, head, model in routes():
        try:
            r = requests.post(url, headers=head, timeout=120,
                              json={"model": model, "temperature": 0.7, "max_tokens": 4000,
                                    "messages": [{"role": "user", "content": prompt}]})
            try:
                txt = r.json()["choices"][0]["message"]["content"]
                if not isinstance(txt, str):
                    txt = json.dumps(txt)
            except (KeyError, IndexError, TypeError, ValueError):
                raise RuntimeError(f"HTTP {r.status_code}")
            found = re.search(r"\{.*\}", txt, re.DOTALL)
            data = json.loads(found.group(0) if found else txt)
            if ok(data):
                print("Script generated using backup:", name, model)
                return data
            raise ValueError("JSON mein zaroori cheezein nahi")
        except Exception as e:
            last = e
            print(f"Backup {name} {model} nahi chala: {type(e).__name__}: {str(e)[:100]}")
    raise RuntimeError(f"Koi backup AI nahi chala: {last}")


if __name__ == "__main__":   # self-test: python free_ai.py (GitHub Actions mein)
    print(fallback_json('Return only this JSON: {"segments": ["jai shri ram"]}', lambda d: bool(d.get("segments"))))

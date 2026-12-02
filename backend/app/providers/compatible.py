"""Adapter for configurable HTTPS chat-completions compatible endpoints."""

import hashlib
import json
from urllib.parse import urlparse

import httpx
from app.domain.errors import StudyError


def validate_config(config):
    url = urlparse(config["base_url"])
    if (
        url.scheme != "https"
        or not url.hostname
        or url.username
        or url.password
        or url.query
        or url.fragment
    ):
        raise StudyError("Informe uma URL HTTPS sem credenciais, query ou fragmento.")
    if not config.get("model", "").strip():
        raise StudyError("Informe o modelo do provedor.")
    if config.get("retention_url") and urlparse(config["retention_url"]).scheme != "https":
        raise StudyError("A política de privacidade deve ter um endereço HTTPS.")


def credential_id(config):
    return hashlib.sha256(config["base_url"].encode()).hexdigest()


def save_secret(config, secret):
    if secret:
        try:
            # Refuse fallback file backends: Linux Secret Service only.
            from keyring.backends.SecretService import Keyring

            Keyring().set_password("obsia", credential_id(config), secret)
        except Exception:
            raise StudyError(
                "Cofre Secret Service indisponível. Desbloqueie o cofre do Linux e tente novamente; a chave não foi salva."
            )


def get_secret(config):
    try:
        from keyring.backends.SecretService import Keyring

        secret = Keyring().get_password("obsia", credential_id(config))
    except Exception:
        secret = None
    if not secret:
        raise StudyError(
            "Chave indisponível no cofre. Configure o provedor e desbloqueie o cofre do Linux."
        )
    return secret


class CompatibleProvider:
    def __init__(self, config):
        validate_config(config)
        self.config = config

    def request(self, system, payload):
        secret = get_secret(self.config)
        try:
            with httpx.Client(timeout=90, follow_redirects=False, trust_env=False) as client:
                response = client.post(
                    self.config["base_url"].rstrip("/") + "/chat/completions",
                    headers={"Authorization": f"Bearer {secret}"},
                    json={
                        "model": self.config["model"],
                        "temperature": 0.3,
                        "response_format": {"type": "json_object"},
                        "messages": [
                            {"role": "system", "content": system},
                            {
                                "role": "user",
                                "content": json.dumps(payload, ensure_ascii=False),
                            },
                        ],
                    },
                )
                response.raise_for_status()
                return json.loads(response.json()["choices"][0]["message"]["content"])
        except (httpx.HTTPError, KeyError, IndexError, ValueError):
            raise StudyError(
                "Não foi possível obter uma resposta válida da API. Verifique conexão, URL, modelo e credenciais. Seus dados locais foram preservados.",
                502,
            )

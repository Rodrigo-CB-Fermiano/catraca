"""Configuração lida do ambiente no momento do uso (facilita testes isolados)."""

import os

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def db_path():
    return os.environ.get("CATRACA_DB", os.path.join(_ROOT, "data", "catraca.db"))


def secret():
    return os.environ.get("CATRACA_SECRET", "catraca-dev-secret-2026").encode("utf-8")


def api_key():
    return os.environ.get("CATRACA_API_KEY", "catraca-parceiro-2026")


def fast_gateway():
    return os.environ.get("CATRACA_GATEWAY_FAST", "") == "1"


def port():
    return int(os.environ.get("CATRACA_PORT", "8080"))

"""Trusted public team service origin configured by the operator."""
from urllib.parse import urlsplit
import re


def origin(value):
    try:
        uri = urlsplit(value)
        if (uri.username or uri.password or uri.query or uri.path not in ("", "/", "/miniapp", "/miniapp/")
                or (uri.fragment and (uri.path not in ("/miniapp", "/miniapp/") or not re.fullmatch(r"team=JB-[A-F0-9-]{16,32}", uri.fragment, re.I)))
                or not uri.hostname or uri.port == 0 or any(c.isspace() for c in value) or "\\" in value):
            return ""
        if uri.scheme != "https" and not (uri.scheme == "http" and uri.hostname in ("localhost","127.0.0.1","::1")):
            return ""
        return f"{uri.scheme}://{uri.netloc}"
    except ValueError:
        return ""

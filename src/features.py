"""Pure lexical analysis. Never resolve or open a submitted address."""

import math
import re
from collections import Counter
from ipaddress import ip_address
from urllib.parse import urlsplit

import idna
import tldextract

PSL = tldextract.TLDExtract(
    suffix_list_urls=(), cache_dir=None, include_psl_private_domains=False
)
TERMS = re.compile(
    r"login|verify|account|secure|password|confirm|senha|atualizar|acesso", re.I
)
NAMES = (
    "length",
    "host_length",
    "subdomains",
    "ip_host",
    "at_sign",
    "hyphens",
    "tld_length",
    "entropy",
    "sensitive_terms",
    "punycode",
    "digits",
    "path_depth",
    "query_length",
    "percent_signs",
)


def extract(url: str):
    if not 1 <= len(url) <= 4096 or re.search(r"[\s\x00-\x1f\x7f\\]", url):
        raise ValueError("Invalid address")
    parts = urlsplit(url)
    if parts.scheme not in ("http", "https") or not parts.hostname or parts.port == 0:
        raise ValueError("Expected absolute HTTP(S) address")
    host = parts.hostname.removesuffix(".")
    if "%" in host or not host or host.endswith("."):
        raise ValueError("Invalid host")
    try:
        ip = ip_address(host)
    except ValueError:
        host = idna.encode(host, uts46=True, std3_rules=True).decode("ascii")
        if "." not in host or host.split(".")[-1].isdigit():
            raise ValueError("Invalid host")
        parsed = PSL(host)
        group = parsed.top_domain_under_public_suffix or ".".join(host.split(".")[-2:])
        depth = host.count(".") - group.count(".")
        tld = len(host.rsplit(".", 1)[1])
        numeric = 0
    else:
        group = str(ip.ipv4_mapped or ip) if ip.version == 6 else str(ip)
        numeric = 1
        depth = tld = 0
    entropy = -sum(
        (n / len(url)) * math.log2(n / len(url)) for n in Counter(url).values()
    )
    return group, (
        len(url),
        len(host),
        depth,
        numeric,
        int("@" in url),
        host.count("-"),
        tld,
        entropy,
        len(TERMS.findall(url)),
        int(any(x.startswith("xn--") for x in host.split("."))),
        sum(c.isdigit() for c in url),
        sum(bool(s) for s in parts.path.split("/")),
        len(parts.query),
        url.count("%"),
    )

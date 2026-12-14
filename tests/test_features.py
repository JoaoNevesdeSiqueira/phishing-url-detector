import pytest

from src.features import NAMES, extract


def test_signals():
    domain, row = extract("https://a.b.minha-loja.com.br/login/verify?id=15")
    assert domain == "minha-loja.com.br"
    attrs = dict(zip(NAMES, row, strict=True))
    assert attrs["subdomains"] == 2
    assert attrs["sensitive_terms"] == 2
    assert attrs["digits"] == 2
    assert attrs["hyphens"] == 1
    assert attrs["path_depth"] == 2
    assert attrs["entropy"] > 0


def test_idn():
    assert (
        extract("https://café.example")[0] == extract("https://xn--caf-dma.example.")[0]
    )
    assert extract("https://café.example")[1][9] == 1


def test_group():
    assert (
        extract("http://a.service.org")[0] == extract("https://B.SERVICE.org.:443/a")[0]
    )
    assert extract("http://first.github.io")[0] == extract("http://second.github.io")[0]


def test_ip():
    assert extract("http://[::ffff:192.0.2.1]")[0] == extract("https://192.0.2.1")[0]
    assert extract("https://name@192.0.2.1")[1][3:5] == (1, 1)


@pytest.mark.parametrize(
    "url",
    [
        "",
        "ftp://example.org",
        "https://",
        "example.org",
        "http://localhost",
        "https://a..org",
        "http://a.org:70000",
        "https://example.org/ a",
        "http://127.1",
        "http://ex%20.org",
        "https://a.org/" + "x" * 4096,
    ],
)
def test_invalid(url):
    with pytest.raises(ValueError):
        extract(url)

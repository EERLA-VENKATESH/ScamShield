from scamshield.urlfeat import url_signals


def test_ip_address_flagged():
    names = [n for n, _ in url_signals("http://192.168.1.5/login")]
    assert any("IP address" in n for n in names)


def test_shortener_flagged():
    assert any("shortener" in n for n, _ in url_signals("bit.ly/abc"))


def test_suspicious_tld_flagged():
    assert any(".xyz" in n for n, _ in url_signals("sbi-kyc-verify.xyz"))


def test_at_sign_flagged():
    assert any("'@'" in n for n, _ in url_signals("https://sbi.co.in@evil.xyz/x"))


def test_clean_bank_domain_not_flagged():
    assert url_signals("https://www.onlinesbi.sbi") == [] or all(
        w < 3 for _, w in url_signals("https://www.onlinesbi.sbi")
    )

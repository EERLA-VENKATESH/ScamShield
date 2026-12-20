from scamshield.text import categorise, find_triggers, normalize


def test_normalize_fullwidth_and_zero_width():
    assert normalize("ＯＴＰ\u200b") == "otp"


def test_split_letter_trick_is_undone():
    assert "kyc" in normalize("Your K.Y.C is due")


def test_bank_domain_not_mangled():
    assert "bit.ly/x" in normalize("go to bit.ly/x")


def test_leet_variant_detected():
    cats = {c for c, _ in find_triggers("your acc will be b1ocked")}
    assert "Urgency" in cats


def test_negation_is_not_secret_request():
    cats = {c for c, _ in find_triggers("Do not share this OTP with anyone.")}
    assert "Secret request" not in cats


def test_secret_request_detected():
    assert categorise(find_triggers("Send your OTP to claim the refund")) == "Secret request"


def test_plain_message_no_triggers():
    assert find_triggers("Thanks, see you at 5") == []

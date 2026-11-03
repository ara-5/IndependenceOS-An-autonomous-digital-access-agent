from voice import Voice, parse_yes_no


def test_parse_clear_answers():
    assert parse_yes_no("Yes, go ahead!") is True
    assert parse_yes_no("no") is False
    assert parse_yes_no("نعم") is True
    assert parse_yes_no("لا") is False


def test_unclear_and_mixed_answers_are_never_approval():
    assert parse_yes_no("hmm maybe") is None
    assert parse_yes_no("") is None
    assert parse_yes_no("yes... no wait") is False  # the cautious reading wins


def test_phrases_match_whole_words_only():
    assert parse_yes_no("undo it") is None
    assert parse_yes_no("do it") is True
    assert parse_yes_no("please do not") is False


def _voice(replies):
    it = iter(replies)
    return Voice(listen=lambda: next(it), speak=lambda t: None)


def test_approve_reasks_then_accepts():
    v = _voice(["uh", "sure"])
    assert v.approve("Submit?") is True


def test_approve_defaults_to_no_after_repeated_unclear():
    v = _voice(["uh", "hmm", "what"])
    assert v.approve("Submit?") is False
    assert v.transcript[-1][0] == "agent"

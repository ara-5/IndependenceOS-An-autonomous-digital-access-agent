from readback import is_final, readback


def test_final_actions_are_detected():
    assert is_final("Confirm and submit") and is_final("Place order") and is_final("Login")
    assert not is_final("Continue ›") and not is_final("I agree to the renewal terms")


def test_readback_lists_entered_values():
    s = readback({"Full name": "Amira Hassan", "Annual rent (AED)": "85000"})
    assert s == "This will send: Full name: Amira Hassan, Annual rent (AED): 85000."


def test_empty_values_and_nothing_entered():
    assert readback({}) == ""
    assert readback({"Notes": "  "}) == ""


def test_long_forms_are_trimmed_not_dropped_silently():
    s = readback({f"f{i}": str(i) for i in range(15)})
    assert "and 3 earlier items" in s


def test_unfilled_items_are_named_after_what_is_sent():
    s = readback({"Customer name": "Amira Hassan"}, [{"label": "Pizza Size", "required": False},
                                                     {"label": "Telephone:", "required": True}])
    assert s == "This will send: Customer name: Amira Hassan. Not filled in: Pizza Size, Telephone (required)."


def test_unfilled_items_are_named_even_when_nothing_was_typed():
    assert readback({}, ["Username", "Password"]) == "Not filled in: Username, Password."


def test_a_long_list_of_gaps_is_trimmed_with_a_count():
    s = readback({}, [f"g{i}" for i in range(11)])
    assert s.endswith("g7 and 3 more.")

from app.services.membership_gates import membership_gates


def test_gates_are_closed_and_do_not_state_amounts():
    gates = membership_gates()
    assert gates["refunds_open"] is False
    assert gates["developer_api_open"] is False
    assert gates["family_seats_open"] is False
    blob = " ".join(gates.values() if False else [gates["refund_note"], gates["developer_note"], gates["family_note"]])
    assert "未开放" in blob or "尚未配置" in blob
    assert not any(ch.isdigit() for ch in blob)


def test_open_switches_still_do_not_invent_a_count_or_price():
    gates = membership_gates(refund="1", developer_api="1", family_seats="1", english=True)
    assert gates["refunds_open"] and gates["developer_api_open"] and gates["family_seats_open"]
    blob = gates["refund_note"] + gates["developer_note"] + gates["family_note"]
    assert "not configured" in blob
    assert not any(ch.isdigit() for ch in blob)

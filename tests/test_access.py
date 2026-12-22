import json

from bot.access import Access


def test_first_user_claims_ownership(tmp_path):
    access = Access(tmp_path / "owner.json")
    assert access.owner is None
    assert access.can_use(111)  # open before anyone claims

    assert access.claim(111) is True
    assert access.owner == 111
    assert access.can_use(111)
    assert not access.can_use(222)


def test_second_claim_is_refused(tmp_path):
    access = Access(tmp_path / "owner.json")
    access.claim(111)
    assert access.claim(222) is False
    assert access.owner == 111


def test_owner_survives_restart(tmp_path):
    path = tmp_path / "owner.json"
    Access(path).claim(111)
    assert Access(path).owner == 111
    assert json.loads(path.read_text(encoding="utf-8"))["owner"] == 111


def test_add_and_remove_user(tmp_path):
    access = Access(tmp_path / "owner.json")
    access.claim(111)
    assert access.add(222) is True
    assert access.add(222) is False
    assert access.can_use(222)

    assert access.remove(222) is True
    assert not access.can_use(222)
    assert access.remove(999) is False


def test_extra_users_from_config(tmp_path):
    access = Access(tmp_path / "owner.json", extra_users=[333])
    access.claim(111)
    assert access.can_use(333)
    assert not access.can_use(444)


def test_broken_file_is_treated_as_empty(tmp_path):
    path = tmp_path / "owner.json"
    path.write_text("not json", encoding="utf-8")
    access = Access(path)
    assert access.owner is None
    assert access.claim(111) is True

import json

from bot.access import Access


def test_unconfigured_bot_refuses_everyone(tmp_path):
    access = Access(tmp_path / "owner.json")
    assert access.configured is False
    assert access.owner is None
    assert access.can_use(111) is False
    assert access.can_use(222) is False


def test_owner_id_from_config(tmp_path):
    access = Access(tmp_path / "owner.json", owner_id=111)
    assert access.configured is True
    assert access.owner == 111
    assert access.can_use(111) is True
    assert access.can_use(222) is False


def test_owner_id_beats_the_file(tmp_path):
    path = tmp_path / "owner.json"
    path.write_text(json.dumps({"owner": 999, "allowed": []}), encoding="utf-8")
    access = Access(path, owner_id=111)
    assert access.owner == 111
    assert access.can_use(999) is False


def test_legacy_owner_file_cannot_claim_the_bot(tmp_path):
    """A stored owner from an older install never grants access: fail closed."""
    path = tmp_path / "owner.json"
    path.write_text(json.dumps({"owner": 555, "allowed": []}), encoding="utf-8")
    access = Access(path)
    assert access.configured is False
    assert access.owner is None
    assert access.can_use(555) is False


def test_owner_id_wins_over_a_stale_file(tmp_path):
    path = tmp_path / "owner.json"
    path.write_text(json.dumps({"owner": 555, "allowed": []}), encoding="utf-8")
    access = Access(path, owner_id=777)
    assert access.owner == 777
    assert access.can_use(777) is True
    assert access.can_use(555) is False


def test_add_and_remove_user(tmp_path):
    access = Access(tmp_path / "owner.json", owner_id=111)
    assert access.add(222) is True
    assert access.add(222) is False
    assert access.can_use(222)

    assert access.remove(222) is True
    assert not access.can_use(222)
    assert access.remove(999) is False


def test_extra_users_from_config(tmp_path):
    access = Access(tmp_path / "owner.json", extra_users=[333], owner_id=111)
    assert access.can_use(333)
    assert not access.can_use(444)


def test_broken_file_fails_closed(tmp_path):
    path = tmp_path / "owner.json"
    path.write_text("not json", encoding="utf-8")
    access = Access(path)
    assert access.configured is False
    assert access.can_use(111) is False


def test_owner_file_is_private(tmp_path):
    path = tmp_path / "owner.json"
    access = Access(path, owner_id=111)
    access.add(222)
    assert oct(path.stat().st_mode)[-3:] == "600"

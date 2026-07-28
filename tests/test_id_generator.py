from api.utils.id_generator import generate_verification_id, generate_audit_id


def test_verification_id_prefix():
    vid = generate_verification_id()
    assert vid.startswith("ver_")
    assert len(vid) > 10


def test_audit_id_prefix():
    aid = generate_audit_id()
    assert aid.startswith("aud_")
    assert len(aid) > 10


def test_ids_are_unique():
    ids = [generate_verification_id() for _ in range(10)]
    assert len(set(ids)) == 10

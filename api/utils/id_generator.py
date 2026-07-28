import ulid


def generate_verification_id() -> str:
    return "ver_" + str(ulid.new())


def generate_audit_id() -> str:
    return "aud_" + str(ulid.new())


def generate_api_key_id() -> str:
    return "key_" + str(ulid.new())

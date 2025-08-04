import secrets
import string


def generate_custom_key(length=20):
    # Define the character pool
    alphabet = string.ascii_letters + string.digits + "_-"

    # Generate the key
    key = ''.join(secrets.choice(alphabet) for _ in range(length))

    return key
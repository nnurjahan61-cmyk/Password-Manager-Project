import base64
import hashlib
import json
import os
import secrets
import string
from getpass import getpass
from pathlib import Path

from cryptography.fernet import Fernet, InvalidToken

BASE_DIR = Path(__file__).resolve().parent
CONFIG_FILE = BASE_DIR / "vault_config.json"
VAULT_FILE = BASE_DIR / "vault.enc"
ITERATIONS = 600_000

def _derive_key(master_password: str, salt: bytes) -> bytes:
    raw_key = hashlib.pbkdf2_hmac(
        "sha256", master_password.encode("utf-8"), salt, ITERATIONS, dklen=32
    )
    return base64.urlsafe_b64encode(raw_key)

def _password_hash(master_password: str, salt: bytes) -> str:
    return hashlib.pbkdf2_hmac(
        "sha256", master_password.encode("utf-8"), salt, ITERATIONS
    ).hex()

def _read_config():
    if not CONFIG_FILE.exists():
        return None
    try:
        return json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        raise RuntimeError("Vault configuration is damaged. Restore a backup if available.")

def setup_or_login():
    config = _read_config()
    if config is None:
        print("\nFirst-time setup: create a master password.")
        print("Use at least 12 characters. Do not forget it; it cannot be recovered.")
        while True:
            first = getpass("Create master password: ")
            if len(first) < 12:
                print("Please use at least 12 characters.")
                continue
            second = getpass("Confirm master password: ")
            if first != second:
                print("Passwords do not match. Try again.")
                continue
            salt = os.urandom(16)
            config = {
                "salt": base64.b64encode(salt).decode("ascii"),
                "password_hash": _password_hash(first, salt),
                "iterations": ITERATIONS
            }
            CONFIG_FILE.write_text(json.dumps(config, indent=4), encoding="utf-8")
            key = _derive_key(first, salt)
            if not VAULT_FILE.exists():
                VAULT_FILE.write_bytes(Fernet(key).encrypt(b"{}"))
            print("Master password created successfully.")
            return _load_vault(key)

    salt = base64.b64decode(config["salt"])
    for attempt in range(3):
        master = getpass("Enter master password: ")
        if secrets.compare_digest(_password_hash(master, salt), config["password_hash"]):
            key = _derive_key(master, salt)
            try:
                return _load_vault(key)
            except InvalidToken:
                print("The encrypted vault could not be opened.")
                return None
        print(f"Incorrect master password. Attempts remaining: {2-attempt}")
    print("Too many failed attempts.")
    return None

def _load_vault(key):
    if not VAULT_FILE.exists():
        return {}
    encrypted = VAULT_FILE.read_bytes()
    try:
        data = json.loads(Fernet(key).decrypt(encrypted).decode("utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError):
        raise RuntimeError("Vault data is invalid.")
    if not isinstance(data, dict):
        raise RuntimeError("Vault format is invalid.")
    return data

def _save_vault(vault):
    config = _read_config()
    salt = base64.b64decode(config["salt"])
    # The key is retained only for this running process, never written to disk.
    key = _ACTIVE_KEY
    encrypted = Fernet(key).encrypt(json.dumps(vault, indent=2).encode("utf-8"))
    VAULT_FILE.write_bytes(encrypted)

_ACTIVE_KEY = None
_original_setup = setup_or_login
def setup_or_login():
    global _ACTIVE_KEY
    config = _read_config()
    if config is None:
        print("\nFirst-time setup: create a master password.")
        print("Use at least 12 characters. Do not forget it; it cannot be recovered.")
        while True:
            first = getpass("Create master password: ")
            if len(first) < 12:
                print("Please use at least 12 characters.")
                continue
            second = getpass("Confirm master password: ")
            if first != second:
                print("Passwords do not match. Try again.")
                continue
            salt = os.urandom(16)
            config = {"salt": base64.b64encode(salt).decode("ascii"),
                      "password_hash": _password_hash(first, salt),
                      "iterations": ITERATIONS}
            CONFIG_FILE.write_text(json.dumps(config, indent=4), encoding="utf-8")
            _ACTIVE_KEY = _derive_key(first, salt)
            if not VAULT_FILE.exists():
                VAULT_FILE.write_bytes(Fernet(_ACTIVE_KEY).encrypt(b"{}"))
            print("Master password created successfully.")
            return {}
    salt = base64.b64decode(config["salt"])
    for attempt in range(3):
        master = getpass("Enter master password: ")
        if secrets.compare_digest(_password_hash(master, salt), config["password_hash"]):
            _ACTIVE_KEY = _derive_key(master, salt)
            try:
                return _load_vault(_ACTIVE_KEY)
            except (InvalidToken, RuntimeError):
                print("Could not decrypt the vault. Check your backup.")
                return None
        print(f"Incorrect master password. Attempts remaining: {2-attempt}")
    print("Too many failed attempts.")
    return None

def _save(vault):
    if _ACTIVE_KEY is None:
        raise RuntimeError("Vault is locked.")
    encrypted = Fernet(_ACTIVE_KEY).encrypt(
        json.dumps(vault, indent=2).encode("utf-8")
    )
    VAULT_FILE.write_bytes(encrypted)

def add_password(vault):
    website = input("Website or app: ").strip()
    username = input("Username/email: ").strip()
    password = getpass("Password (input hidden): ")
    if not website or not username or not password:
        print("All fields are required.")
        return
    vault[website] = {"username": username, "password": password}
    _save(vault)
    print(f"Saved credentials for {website}.")

def view_passwords(vault):
    if not vault:
        print("No passwords saved yet.")
        return
    print("\n--- SAVED ACCOUNTS ---")
    for site in sorted(vault, key=str.lower):
        item = vault[site]
        print(f"\nWebsite: {site}\nUsername: {item['username']}")
        reveal = input("Show password? (y/N): ").strip().lower()
        if reveal == "y":
            print("Password:", item["password"])
        else:
            print("Password: ********")

def search_passwords(vault):
    term = input("Search website/app: ").strip().lower()
    matches = [site for site in vault if term in site.lower()]
    if not matches:
        print("No matching accounts found.")
        return
    for site in matches:
        item = vault[site]
        print(f"\nWebsite: {site}\nUsername: {item['username']}")
        if input("Show password? (y/N): ").strip().lower() == "y":
            print("Password:", item["password"])

def update_password(vault):
    site = input("Website/app to update: ").strip()
    if site not in vault:
        print("Account not found.")
        return
    username = input(f"New username/email [{vault[site]['username']}]: ").strip()
    password = getpass("New password (leave blank to keep current): ")
    if username:
        vault[site]["username"] = username
    if password:
        vault[site]["password"] = password
    _save(vault)
    print("Account updated.")

def delete_password(vault):
    site = input("Website/app to delete: ").strip()
    if site not in vault:
        print("Account not found.")
        return
    confirm = input(f"Delete credentials for {site}? (yes/no): ").strip().lower()
    if confirm == "yes":
        del vault[site]
        _save(vault)
        print("Account deleted.")
    else:
        print("Deletion cancelled.")

def generate_password():
    try:
        length = int(input("Password length (12-64): "))
    except ValueError:
        print("Enter a valid number.")
        return
    if not 12 <= length <= 64:
        print("Choose a length between 12 and 64.")
        return
    alphabet = string.ascii_letters + string.digits + string.punctuation
    # Ensure at least one character from each required group.
    chars = [secrets.choice(string.ascii_lowercase),
             secrets.choice(string.ascii_uppercase),
             secrets.choice(string.digits),
             secrets.choice(string.punctuation)]
    chars.extend(secrets.choice(alphabet) for _ in range(length - 4))
    secrets.SystemRandom().shuffle(chars)
    result = "".join(chars)
    print("\nGenerated password:", result)
    print("Copy it now and store it in your vault.")

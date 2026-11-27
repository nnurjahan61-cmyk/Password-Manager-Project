# Password Manager (Python)

A command-line password manager with a master-password login and an encrypted local vault.

## Features
- First-run master password setup and login
- Encrypted password vault using Fernet authenticated encryption
- Master-password key derivation using PBKDF2-HMAC-SHA256
- Add, view, search, update, and delete saved credentials
- Cryptographically secure password generator
- Password input hidden while typing

## Requirements
- Python 3.10 or newer
- `cryptography`

## Run in VS Code (Windows)
1. Extract the ZIP file.
2. Open the extracted `Password-Manager-Completed` folder in VS Code.
3. Open Terminal → New Terminal.
4. Create a virtual environment:
   ```powershell
   py -m venv .venv
   ```
5. Activate it:
   ```powershell
   .\.venv\Scripts\Activate.ps1
   ```
   If PowerShell blocks activation, run `py -m pip install -r requirements.txt` without activating.
6. Install dependencies:
   ```powershell
   py -m pip install -r requirements.txt
   ```
7. Start the program:
   ```powershell
   py main.py
   ```

## First use
On first run, create a master password of at least 12 characters and confirm it. On later runs, enter that master password to unlock the vault.

**Important:** There is no password-reset feature. If you forget the master password, the encrypted vault cannot be recovered. Keep a secure backup of `vault.enc` and `vault_config.json` together.

## Data files
- `vault.enc`: encrypted credentials
- `vault_config.json`: salt and master-password verifier; it does not contain the master password
- `passwords.json`: legacy file from the starter project. It is not imported automatically.

## Security notes
This is an educational local password manager, not a professionally audited product. Keep your computer protected, do not share your vault files, and do not commit `vault.enc`, `vault_config.json`, or real credentials to a public GitHub repository. The program does not sync to the cloud.

from password_manager import (
    setup_or_login, add_password, view_passwords, search_passwords,
    update_password, delete_password, generate_password
)

def main():
    print("=" * 42)
    print("          PASSWORD MANAGER")
    print("=" * 42)

    vault = setup_or_login()
    if vault is None:yy
        print("Goodbye!")
        return

    while True:
        print("\n========== MAIN MENU ==========")
        print("1. Add password")
        print("2. View all passwords")
        print("3. Search passwords")
        print("4. Update password")
        print("5. Delete password")
        print("6. Generate strong password")
        print("7. Lock and exit")

        choice = input("Choose an option (1-7): ").strip()

        if choice == "1":
            add_password(vault)
        elif choice == "2":
            view_passwords(vault)
        elif choice == "3":
            search_passwords(vault)
        elif choice == "4":
            update_password(vault)
        elif choice == "5":
            delete_password(vault)
        elif choice == "6":
            generate_password()
        elif choice == "7":
            print("Vault locked. Goodbye!")
            break
        else:
            print("Invalid choice. Please enter a number from 1 to 7.")

if __name__ == "__main__":
    main()

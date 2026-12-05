import argparse
import getpass

from app.user_repository import create_user


def main():
    parser = argparse.ArgumentParser(description="Create a Fruit Inventory user")
    parser.add_argument("username")
    parser.add_argument(
        "--role", choices=("admin", "manager", "operator"), default="operator"
    )
    args = parser.parse_args()

    password = getpass.getpass("Password: ")
    password_confirmation = getpass.getpass("Confirm password: ")
    if password != password_confirmation:
        parser.error("Passwords do not match")

    user = create_user(args.username, password, args.role)
    print(f"Created user #{user['id']}: {user['username']} ({user['role']})")


if __name__ == "__main__":
    main()

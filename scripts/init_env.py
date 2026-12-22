"""Generate local Docker credentials once, without printing or overwriting them."""
import argparse
import os
import secrets
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--test", action="store_true", help="Create separate credentials for compose.test.yaml.")
    args = parser.parse_args()
    filename = ".env.test" if args.test else ".env"
    path = Path(__file__).resolve().parents[1] / filename
    keys = ("TEST_SECRET_KEY", "TEST_MYSQL_PASSWORD") if args.test else (
        "SECRET_KEY", "MYSQL_PASSWORD", "MYSQL_ROOT_PASSWORD"
    )
    try:
        fd = os.open(path, os.O_CREAT | os.O_WRONLY | os.O_EXCL, 0o600)
    except FileExistsError:
        raise SystemExit(f"{filename} already exists. Existing credentials were left unchanged.")
    with os.fdopen(fd, "w", encoding="utf-8") as file:
        for key in keys:
            file.write(f"{key}={secrets.token_hex(40)}\n")
    print(f"Created {filename} for Docker Compose.")


if __name__ == "__main__":
    main()

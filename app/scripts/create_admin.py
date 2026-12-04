import asyncio
import getpass
import sys

from pydantic import ValidationError

from app.db.database import SessionLocal, engine
from app.models.enums import UserRole
from app.schemas.user import UserCreate
from app.services.users import EmailAlreadyRegistered, create_user


async def main() -> None:
    email = input("E-mailadres: ")
    full_name = input("Naam: ")
    password = getpass.getpass("Wachtwoord: ")

    try:
        data = UserCreate(email=email, full_name=full_name, password=password)
    except ValidationError as error:
        print(error)
        sys.exit(1)

    async with SessionLocal() as session:
        try:
            user = await create_user(session, data, role=UserRole.ADMIN)
        except EmailAlreadyRegistered:
            print("Dit e-mailadres is al geregistreerd")
            sys.exit(1)

    await engine.dispose()
    print(f"Admin aangemaakt: {user.email} (id={user.id})")


if __name__ == "__main__":
    asyncio.run(main())
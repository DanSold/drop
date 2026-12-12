import re

from pydantic import BaseModel, EmailStr, Field, ValidationInfo, field_validator

from app.models.enums import PaymentMethod, ShippingMethod

BANKS = ("ABN AMRO", "ASN Bank", "bunq", "ING", "Knab", "Rabobank", "Revolut", "SNS", "Triodos")

POSTCODE_RE = re.compile(r"^(\d{4})\s?([A-Za-z]{2})$")
PHONE_RE = re.compile(r"^\+?[0-9][0-9 ()-]{7,18}$")


class CheckoutForm(BaseModel):
    full_name: str = Field(max_length=100)
    email: EmailStr
    phone: str = Field(max_length=30)
    address: str = Field(max_length=255)
    postal_code: str
    city: str = Field(max_length=100)
    shipping_method: ShippingMethod
    payment_method: PaymentMethod
    bank: str | None = Field(default=None, validate_default=True)

    @field_validator("full_name", "phone", "address", "postal_code", "city", mode="before")
    @classmethod
    def required_text(cls, value: str) -> str:
        value = (value or "").strip()
        if not value:
            raise ValueError("Dit veld is verplicht")
        return value

    @field_validator("email", mode="before")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        return (value or "").strip().lower()

    @field_validator("phone")
    @classmethod
    def valid_phone(cls, value: str) -> str:
        if not PHONE_RE.match(value):
            raise ValueError("Voer een geldig telefoonnummer in, bijvoorbeeld 06 12345678")
        return value

    @field_validator("postal_code")
    @classmethod
    def valid_postal_code(cls, value: str) -> str:
        match = POSTCODE_RE.match(value)
        if not match:
            raise ValueError("Voer een geldige postcode in, bijvoorbeeld 1234 AB")
        digits, letters = match.groups()
        return f"{digits} {letters.upper()}"

    @field_validator("bank", mode="before")
    @classmethod
    def bank_for_ideal(cls, value: str | None, info: ValidationInfo) -> str | None:
        if info.data.get("payment_method") != PaymentMethod.IDEAL:
            return None
        if value not in BANKS:
            raise ValueError("Kies je bank")
        return value
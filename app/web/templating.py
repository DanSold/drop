from decimal import Decimal
from pathlib import Path

from fastapi.templating import Jinja2Templates

from app.models.enums import (
    Category,
    OrderStatus,
    PaymentMethod,
    ProductCondition,
    ShippingMethod,
    Size,
)

from datetime import datetime

BASE_DIR = Path(__file__).resolve().parent.parent

templates = Jinja2Templates(directory=BASE_DIR / "templates")

CATEGORY_LABELS = {
    Category.ACCESSOIRES: "Accessoires",
    Category.JASSEN: "Jassen",
    Category.OVERHEMDEN: "Overhemden",
    Category.JEANS: "Jeans",
    Category.SCHOENEN: "Schoenen",
    Category.SWEATERS: "Sweaters",
    Category.T_SHIRTS: "T-shirts",
    Category.SETS: "Sets",
}

# Volgorde = volgorde in de keuzelijst: van beste naar slechtste staat
CONDITION_LABELS = {
    ProductCondition.ALS_NIEUW: "Als nieuw",
    ProductCondition.UITSTEKEND: "Uitstekend",
    ProductCondition.GOED: "Goed",
    ProductCondition.SLECHT: "Slecht",
}

SHIPPING_LABELS = {
    ShippingMethod.POSTNL: "PostNL met tracking",
    ShippingMethod.OPHALEN: "Ophalen in store",
}

PAYMENT_LABELS = {
    PaymentMethod.IDEAL: "iDEAL",
    PaymentMethod.CREDITCARD: "Creditcard",
    PaymentMethod.PAYPAL: "PayPal",
}

STATUS_LABELS = {
    OrderStatus.BETAALD: "Betaald",
    OrderStatus.VERZONDEN: "Verzonden",
    OrderStatus.BEZORGD: "Bezorgd",
}


def format_euro(value: Decimal) -> str:
    if value == value.to_integral_value():
        return f"€ {int(value)}"
    return f"€ {value:.2f}".replace(".", ",")

MONTHS = (
    "januari", "februari", "maart", "april", "mei", "juni",
    "juli", "augustus", "september", "oktober", "november", "december",
)


def format_date(value: datetime) -> str:
    return f"{value.day} {MONTHS[value.month - 1]} {value.year}"

templates.env.filters["euro"] = format_euro
templates.env.filters["datum"] = format_date
templates.env.globals.update(
    category_labels=CATEGORY_LABELS,
    condition_labels=CONDITION_LABELS,
    size_labels={size: size.value for size in Size},
    shipping_labels=SHIPPING_LABELS,
    payment_labels=PAYMENT_LABELS,
    status_labels=STATUS_LABELS,
)
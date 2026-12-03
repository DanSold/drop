# description of permissible values for model fields

from enum import StrEnum

from sqlalchemy import Enum


class UserRole(StrEnum):
    USER = "user"
    ADMIN = "admin"


class Category(StrEnum):
    ACCESSOIRES = "accessoires"
    JASSEN = "jassen"
    OVERHEMDEN = "overhemden"
    JEANS = "jeans"
    SCHOENEN = "schoenen"
    SWEATERS = "sweaters"
    T_SHIRTS = "t-shirts"
    SETS = "sets"


class Size(StrEnum):
    XS = "XS"
    S = "S"
    M = "M"
    L = "L"
    XL = "XL"
    XXL = "XXL"
    ONE_SIZE = "OS"

class ProductCondition(StrEnum):
    SLECHT = "Slecht"
    GOED = "Goed"
    UITSTEKEND = "Uitstekend"
    ALS_NIEUW = "Als-Nieuw"

class ShippingMethod(StrEnum):
    POSTNL = "postnl"
    OPHALEN = "ophalen"


class PaymentMethod(StrEnum):
    IDEAL = "ideal"
    CREDITCARD = "creditcard"
    PAYPAL = "paypal"


class OrderStatus(StrEnum):
    BETAALD = "betaald"
    VERZONDEN = "verzonden"
    BEZORGD = "bezorgd"


def pg_enum(enum_class: type[StrEnum], name: str) -> Enum:
    return Enum(
        enum_class,
        name=name,
        values_callable=lambda members: [m.value for m in members],
    )
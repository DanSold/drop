from datetime import datetime, timedelta, timezone
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Numeric,
    SmallInteger,
    String,
    Text,
    false,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base
from app.models.enums import Category, Size, pg_enum

if TYPE_CHECKING:
    from app.models.order import Order

NEW_PERIOD = timedelta(days=14)


class Product(Base):
    __tablename__ = "products"
    __table_args__ = (
        CheckConstraint("condition BETWEEN 1 AND 5", name="ck_products_condition_1_5"),
        CheckConstraint("price >= 0", name="ck_products_price_not_negative"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120))
    description: Mapped[str] = mapped_column(Text, default="", server_default="")
    material: Mapped[str | None] = mapped_column(String(120))
    price: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    size: Mapped[Size] = mapped_column(pg_enum(Size, "product_size"))
    condition: Mapped[int] = mapped_column(SmallInteger)
    category: Mapped[Category] = mapped_column(
        pg_enum(Category, "product_category"), index=True
    )
    is_sold: Mapped[bool] = mapped_column(
        default=False, server_default=false(), index=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), index=True
    )

    images: Mapped[list["ProductImage"]] = relationship(
        back_populates="product",
        cascade="all, delete-orphan",
        order_by="ProductImage.position",
        lazy="selectin",
    )
    order: Mapped["Order | None"] = relationship(back_populates="product")

    @property
    def is_new(self) -> bool:
        return datetime.now(timezone.utc) - self.created_at < NEW_PERIOD

    @property
    def main_image(self) -> str | None:
        return self.images[0].url if self.images else None


class ProductImage(Base):
    __tablename__ = "product_images"

    id: Mapped[int] = mapped_column(primary_key=True)
    product_id: Mapped[int] = mapped_column(
        ForeignKey("products.id", ondelete="CASCADE"), index=True
    )
    url: Mapped[str] = mapped_column(String(500))
    position: Mapped[int] = mapped_column(SmallInteger, default=0, server_default="0")

    product: Mapped["Product"] = relationship(back_populates="images")
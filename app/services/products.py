from dataclasses import dataclass
from decimal import Decimal
from math import ceil
from urllib.parse import urlencode

from sqlalchemy import case, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Product, ProductImage
from app.models.enums import Category, ProductCondition, Size
from app.schemas.product import ProductCreate


async def create_product(
    session: AsyncSession, data: ProductCreate, image_urls: list[str]
) -> Product:
    product = Product(**data.model_dump())
    product.images = [
        ProductImage(url=url, position=position) for position, url in enumerate(image_urls)
    ]
    session.add(product)
    await session.commit()
    return product


async def list_all_products(session: AsyncSession) -> list[Product]:
    result = await session.scalars(
        select(Product).order_by(Product.created_at.desc(), Product.id.desc())
    )
    return list(result)

PAGE_SIZE = 6

SORT_OPTIONS = {
    "nieuw": "Nieuwste eerst",
    "prijs-laag": "Prijs: laag naar hoog",
    "prijs-hoog": "Prijs: hoog naar laag",
    "staat": "Staat: beste eerst",
}


CONDITION_RANK = case(
    {
        ProductCondition.ALS_NIEUW: 0,
        ProductCondition.UITSTEKEND: 1,
        ProductCondition.GOED: 2,
        ProductCondition.SLECHT: 3,
    },
    value=Product.condition,
)

SORT_ORDER = {
    "nieuw": (Product.created_at.desc(), Product.id.desc()),
    "prijs-laag": (Product.price.asc(), Product.id.desc()),
    "prijs-hoog": (Product.price.desc(), Product.id.desc()),
    "staat": (CONDITION_RANK, Product.created_at.desc(), Product.id.desc()),
}


@dataclass
class CatalogFilters:
    category: Category | None = None
    condition: ProductCondition | None = None
    size: Size | None = None
    min_price: Decimal | None = None
    max_price: Decimal | None = None
    sort: str = "nieuw"

    @property
    def active(self) -> bool:
        return any(
            value is not None
            for value in (self.category, self.condition, self.size, self.min_price, self.max_price)
        )

    def query_string(self) -> str:
        params = {
            "type": self.category,
            "staat": self.condition,
            "maat": self.size,
            "van": self.min_price,
            "tot": self.max_price,
            "sorteer": self.sort if self.sort != "nieuw" else None,
        }
        return urlencode({key: str(value) for key, value in params.items() if value is not None})


@dataclass
class CatalogPage:
    items: list[Product]
    total: int
    page: int
    pages: int


async def list_catalog(
    session: AsyncSession, page: int, filters: CatalogFilters | None = None
) -> CatalogPage:
    filters = filters or CatalogFilters()
    available = select(Product).where(Product.is_sold.is_(False))

    if filters.category is not None:
        available = available.where(Product.category == filters.category)
    if filters.condition is not None:
        available = available.where(Product.condition == filters.condition)
    if filters.size is not None:
        available = available.where(Product.size == filters.size)
    if filters.min_price is not None:
        available = available.where(Product.price >= filters.min_price)
    if filters.max_price is not None:
        available = available.where(Product.price <= filters.max_price)

    total = await session.scalar(
        select(func.count()).select_from(available.subquery())
    )
    pages = max(1, ceil(total / PAGE_SIZE))
    page = min(max(page, 1), pages)

    result = await session.scalars(
        available.order_by(*SORT_ORDER[filters.sort])
        .offset((page - 1) * PAGE_SIZE)
        .limit(PAGE_SIZE)
    )
    return CatalogPage(items=list(result), total=total, page=page, pages=pages)


async def get_product(session: AsyncSession, product_id: int) -> Product | None:
    return await session.get(Product, product_id)


async def update_product(
    session: AsyncSession,
    product: Product,
    data: ProductCreate,
    image_urls: list[str] | None,
) -> list[str]:
    for field, value in data.model_dump().items():
        setattr(product, field, value)

    old_urls: list[str] = []
    if image_urls is not None:
        old_urls = [image.url for image in product.images]
        product.images = [
            ProductImage(url=url, position=position)
            for position, url in enumerate(image_urls)
        ]

    await session.commit()
    return old_urls


async def delete_product(session: AsyncSession, product: Product) -> list[str]:
    urls = [image.url for image in product.images]
    await session.delete(product)
    await session.commit()
    return urls

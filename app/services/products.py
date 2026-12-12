from dataclasses import dataclass
from math import ceil

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Product, ProductImage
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


@dataclass
class CatalogPage:
    items: list[Product]
    total: int
    page: int
    pages: int


async def list_catalog(session: AsyncSession, page: int) -> CatalogPage:
    available = select(Product).where(Product.is_sold.is_(False))

    total = await session.scalar(
        select(func.count()).select_from(available.subquery())
    )
    pages = max(1, ceil(total / PAGE_SIZE))
    page = min(max(page, 1), pages)

    result = await session.scalars(
        available.order_by(Product.created_at.desc(), Product.id.desc())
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
    """Werkt het product bij. Geeft de URL's van vervangen foto's terug."""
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
    """Verwijdert het product en geeft de URL's van zijn foto's terug."""
    urls = [image.url for image in product.images]
    await session.delete(product)
    await session.commit()
    return urls

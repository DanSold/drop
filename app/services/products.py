from sqlalchemy import select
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
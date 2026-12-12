from urllib.parse import quote

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile, status
from fastapi.responses import RedirectResponse
from pydantic import ValidationError
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user_optional
from app.db.database import get_session
from app.models import Product, User
from app.models.enums import UserRole
from app.schemas.product import ProductCreate
from app.services.images import MAX_IMAGES, ImageError, delete_images, read_images, save_images
from app.services.products import (
    create_product,
    delete_product,
    get_product,
    list_all_products,
    update_product,
)
from app.web.forms import form_errors
from app.web.templating import templates

router = APIRouter(prefix="/beheer", include_in_schema=False)


async def require_admin_page(
    request: Request,
    user: User | None = Depends(get_current_user_optional),
) -> User:
    if user is None:
        login_url = f"/inloggen?next={quote(request.url.path)}"
        raise HTTPException(status.HTTP_303_SEE_OTHER, headers={"Location": login_url})
    if user.role != UserRole.ADMIN:
        raise HTTPException(status.HTTP_403_FORBIDDEN)
    return user


async def get_product_or_404(
    product_id: int, session: AsyncSession = Depends(get_session)
) -> Product:
    product = await get_product(session, product_id)
    if product is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND)
    return product


def render_form(request, user, form, errors, product=None, status_code=status.HTTP_200_OK):
    return templates.TemplateResponse(
        request,
        "admin/product_form.html",
        {
            "current_user": user,
            "form": form,
            "errors": errors,
            "max_images": MAX_IMAGES,
            "product": product,
        },
        status_code=status_code,
    )


def product_to_form(product: Product) -> dict:
    return {
        "name": product.name,
        "category": product.category,
        "size": product.size,
        "condition": product.condition,
        "price": f"{product.price:.2f}".replace(".", ","),
        "material": product.material or "",
        "description": product.description,
    }


@router.get("")
async def overview(
    request: Request,
    toegevoegd: int | None = None,
    bijgewerkt: int | None = None,
    verwijderd: str | None = None,
    user: User = Depends(require_admin_page),
    session: AsyncSession = Depends(get_session),
):
    products = await list_all_products(session)
    added = next((p for p in products if p.id == toegevoegd), None)
    updated = next((p for p in products if p.id == bijgewerkt), None)
    sold = sum(1 for p in products if p.is_sold)
    stats = {"total": len(products), "available": len(products) - sold, "sold": sold}
    return templates.TemplateResponse(
        request,
        "admin/overview.html",
        {
            "current_user": user,
            "products": products,
            "added": added,
            "updated": updated,
            "deleted": verwijderd,
            "stats": stats,
        },
    )


@router.get("/nieuw")
async def new_product_page(request: Request, user: User = Depends(require_admin_page)):
    return render_form(request, user, form={}, errors={})


@router.post("/nieuw")
async def new_product_submit(
    request: Request,
    name: str = Form(""),
    category: str = Form(""),
    size: str = Form(""),
    condition: str = Form(""),
    price: str = Form(""),
    material: str = Form(""),
    description: str = Form(""),
    photos: list[UploadFile] = File(default=[]),
    user: User = Depends(require_admin_page),
    session: AsyncSession = Depends(get_session),
):
    form = {
        "name": name,
        "category": category,
        "size": size,
        "condition": condition,
        "price": price,
        "material": material,
        "description": description,
    }
    errors: dict[str, str] = {}

    try:
        data = ProductCreate(**form)
    except ValidationError as error:
        errors = form_errors(error)

    try:
        images = await read_images(photos)
    except ImageError as error:
        errors["photos"] = str(error)

    if errors:
        return render_form(
            request, user, form, errors, status_code=status.HTTP_400_BAD_REQUEST
        )

    urls = save_images(images)
    try:
        product = await create_product(session, data, urls)
    except Exception:
        delete_images(urls)
        raise

    return RedirectResponse(
        f"/beheer?toegevoegd={product.id}", status_code=status.HTTP_303_SEE_OTHER
    )


@router.get("/{product_id:int}/bewerken")
async def edit_product_page(
    request: Request,
    user: User = Depends(require_admin_page),
    product: Product = Depends(get_product_or_404),
):
    return render_form(request, user, product_to_form(product), {}, product)


@router.post("/{product_id:int}/bewerken")
async def edit_product_submit(
    request: Request,
    name: str = Form(""),
    category: str = Form(""),
    size: str = Form(""),
    condition: str = Form(""),
    price: str = Form(""),
    material: str = Form(""),
    description: str = Form(""),
    photos: list[UploadFile] = File(default=[]),
    user: User = Depends(require_admin_page),
    product: Product = Depends(get_product_or_404),
    session: AsyncSession = Depends(get_session),
):
    form = {
        "name": name,
        "category": category,
        "size": size,
        "condition": condition,
        "price": price,
        "material": material,
        "description": description,
    }
    errors: dict[str, str] = {}

    try:
        data = ProductCreate(**form)
    except ValidationError as error:
        errors = form_errors(error)

    try:
        images = await read_images(photos, required=False)
    except ImageError as error:
        errors["photos"] = str(error)

    if errors:
        return render_form(
            request, user, form, errors, product, status_code=status.HTTP_400_BAD_REQUEST
        )

    new_urls = save_images(images) if images else None
    try:
        old_urls = await update_product(session, product, data, new_urls)
    except Exception:
        delete_images(new_urls or [])
        raise
    delete_images(old_urls)

    return RedirectResponse(
        f"/beheer?bijgewerkt={product.id}", status_code=status.HTTP_303_SEE_OTHER
    )


@router.get("/{product_id:int}/verwijderen")
async def delete_product_page(
    request: Request,
    user: User = Depends(require_admin_page),
    product: Product = Depends(get_product_or_404),
):
    return templates.TemplateResponse(
        request, "admin/delete.html", {"current_user": user, "product": product}
    )


@router.post("/{product_id:int}/verwijderen")
async def delete_product_submit(
    request: Request,
    user: User = Depends(require_admin_page),
    product: Product = Depends(get_product_or_404),
    session: AsyncSession = Depends(get_session),
):
    if product.is_sold:  # verkochte items horen bij een bestelling en blijven bewaard
        return templates.TemplateResponse(
            request,
            "admin/delete.html",
            {"current_user": user, "product": product},
            status_code=status.HTTP_409_CONFLICT,
        )

    name = product.name
    urls = await delete_product(session, product)
    delete_images(urls)

    return RedirectResponse(
        f"/beheer?verwijderd={quote(name)}", status_code=status.HTTP_303_SEE_OTHER
    )

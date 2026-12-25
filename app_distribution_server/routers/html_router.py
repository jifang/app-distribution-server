import random

from fastapi import APIRouter, Request, Response
from fastapi import HTTPException as FastApiHTTPException
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from starlette.exceptions import HTTPException as StarletteHTTPException

from app_distribution_server.build_info import (
    Platform,
)
from app_distribution_server.config import (
    APP_TITLE,
    LOGO_URL,
    QR_IMAGE_URLS,
    THEME_COLORS,
    get_absolute_url,
)
from app_distribution_server.harmony import get_install_url
from app_distribution_server.qrcode import get_qr_code_svg
from app_distribution_server.storage import (
    get_upload_asserted_platform,
    load_build_info,
)

router = APIRouter(tags=["HTML page handling"])

templates = Jinja2Templates(directory="templates")


@router.get(
    "/get/{upload_id}",
    response_class=HTMLResponse,
    summary="Render the HTML installation page for the specified item ID",
)
async def render_get_item_installation_page(
    request: Request,
    upload_id: str,
) -> HTMLResponse:
    platform = get_upload_asserted_platform(upload_id)

    if platform == Platform.ios:
        plist_url = get_absolute_url(f"/get/{upload_id}/app.plist")
        install_url = f"itms-services://?action=download-manifest&url={plist_url}"
    elif platform == Platform.harmony:
        install_url = get_install_url(upload_id)
    else:
        install_url = get_absolute_url(f"/get/{upload_id}/app.apk")

    # A scanner cannot open store://; the HarmonyOS QR leads to this page instead.
    qr_url = install_url
    if platform == Platform.harmony:
        qr_url = get_absolute_url(f"/get/{upload_id}")

    build_info = load_build_info(upload_id)

    return templates.TemplateResponse(
        request=request,
        name="download-page.jinja.html",
        context={
            "page_title": f"{build_info.app_title} @{build_info.bundle_version} - {APP_TITLE}",
            "build_info": build_info,
            "install_url": install_url,
            "qr_code_svg": get_qr_code_svg(qr_url),
            "qr_url": qr_url,
            "qr_image_url": random.choice(QR_IMAGE_URLS) if QR_IMAGE_URLS else "",  # noqa: S311
            "qr_script_url": get_absolute_url("/static/qr-code-styling.js"),
            "logo_url": LOGO_URL,
            "theme_colors": THEME_COLORS,
        },
    )


async def render_error_page(
    request: Request,
    user_error: FastApiHTTPException | StarletteHTTPException,
) -> Response:
    return templates.TemplateResponse(
        request=request,
        status_code=user_error.status_code,
        name="error.jinja.html",
        context={
            "page_title": user_error.detail,
            "error_message": f"{user_error.status_code} - {user_error.detail}",
        },
    )

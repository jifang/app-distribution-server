import json
from typing import Literal
from urllib.parse import quote

from fastapi import APIRouter, Request, Response
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from fastapi.templating import Jinja2Templates

from app_distribution_server.build_info import (
    Platform,
)
from app_distribution_server.config import (
    get_absolute_url,
)
from app_distribution_server.harmony import with_urls
from app_distribution_server.storage import (
    HARMONY_ICON_FILE_NAME,
    HARMONY_MANIFEST_FILE_NAME,
    get_upload_asserted_platform,
    get_upload_system_path,
    load_app_file,
    load_build_info,
    load_upload_file,
)

router = APIRouter(tags=["App files"])

templates = Jinja2Templates(directory="templates")


@router.get(
    "/get/{upload_id}/app.plist",
    response_class=HTMLResponse,
)
async def get_item_plist(
    request: Request,
    upload_id: str,
) -> HTMLResponse:
    get_upload_asserted_platform(
        upload_id,
        expected_platform=Platform.ios,
    )

    build_info = load_build_info(upload_id)

    return templates.TemplateResponse(
        request=request,
        name="plist.xml",
        media_type="application/xml",
        context={
            "ipa_file_url": get_absolute_url(f"/get/{upload_id}/{Platform.ios.app_file_name}"),
            "app_title": build_info.app_title,
            "bundle_id": build_info.bundle_id,
            "bundle_version": build_info.bundle_version,
        },
    )


# The HarmonyOS installer asks for sizes with HEAD and downloads in ranges. These
# routes come before app.{file_type}, which would otherwise reject "hap".
@router.api_route("/get/{upload_id}/manifest.json5", methods=["GET", "HEAD"])
async def get_harmony_manifest(upload_id: str) -> JSONResponse:
    get_upload_asserted_platform(upload_id, expected_platform=Platform.harmony)
    manifest = json.loads(load_upload_file(upload_id, HARMONY_MANIFEST_FILE_NAME))

    return JSONResponse(with_urls(manifest, upload_id))


@router.api_route("/get/{upload_id}/app.hap", methods=["GET", "HEAD"])
async def get_harmony_app(upload_id: str) -> FileResponse:
    get_upload_asserted_platform(upload_id, expected_platform=Platform.harmony)

    return FileResponse(
        get_upload_system_path(upload_id, Platform.harmony.app_file_name),
        media_type="application/octet-stream",
    )


@router.api_route("/get/{upload_id}/icon.png", methods=["GET", "HEAD"])
async def get_harmony_icon(upload_id: str) -> FileResponse:
    get_upload_asserted_platform(upload_id, expected_platform=Platform.harmony)

    return FileResponse(
        get_upload_system_path(upload_id, HARMONY_ICON_FILE_NAME),
        media_type="image/png",
    )


@router.get(
    "/get/{upload_id}/app.{file_type}",
    response_class=HTMLResponse,
)
async def get_app_file(
    upload_id: str,
    file_type: Literal["ipa", "apk"],
) -> Response:
    expected_platform = Platform.ios if file_type == "ipa" else Platform.android
    get_upload_asserted_platform(upload_id, expected_platform=expected_platform)

    build_info = load_build_info(upload_id)
    app_file_content = load_app_file(build_info)

    created_at_prefix = (
        build_info.created_at.strftime("%Y-%m-%d_%H-%M-%S") if build_info.created_at else ""
    )
    file_name = f"{build_info.app_title} {build_info.bundle_version}{created_at_prefix}"

    # Encode the filename for HTTP headers
    safe_filename = quote(file_name)
    content_disposition = f"attachment; filename*=UTF-8''{safe_filename}.{file_type}"

    return Response(
        content=app_file_content,
        media_type="application/octet-stream",
        headers={"Content-Disposition": content_disposition},
    )

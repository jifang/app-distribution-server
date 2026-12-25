"""HarmonyOS 指定设备发布 (internaltesting) installs.

The phone reads a manifest signed with the app's release key, so the uploader
signs it and the server never holds the key. The signature covers the bundle,
version and package hashes but not the URLs, which are filled in here.
https://developer.huawei.com/consumer/cn/doc/app/agc-help-internal-test-release-app-0000002260691994
"""

import hashlib
import json
from urllib.parse import quote, urlsplit

from app_distribution_server.config import get_absolute_url
from app_distribution_server.errors import InvalidFileTypeError
from app_distribution_server.logger import logger


def parse_signed_manifest(manifest_content: bytes, hap_content: bytes) -> dict:
    try:
        manifest = json.loads(manifest_content)
        module = manifest["app"]["modules"][0]
        matches = module["packageHash"] == hashlib.sha256(hap_content).hexdigest()

        if not manifest["sign"] or not matches:
            raise ValueError("unsigned manifest, or its packageHash is not this HAP's")

        return manifest
    except (KeyError, IndexError, TypeError, ValueError) as error:
        logger.error(f"Rejected HarmonyOS manifest: {error!r}")
        raise InvalidFileTypeError() from error


def with_urls(manifest: dict, upload_id: str) -> dict:
    icon_url = get_absolute_url(f"/get/{upload_id}/icon.png")
    app = manifest["app"]
    app["deployDomain"] = urlsplit(icon_url).hostname
    app["icons"] = {"normal": icon_url, "large": icon_url}
    app["modules"][0]["packageUrl"] = get_absolute_url(f"/get/{upload_id}/app.hap")
    return manifest


def get_install_url(upload_id: str) -> str:
    manifest_url = get_absolute_url(f"/get/{upload_id}/manifest.json5")
    return f"store://enterprise/manifest?url={quote(manifest_url, safe='')}"

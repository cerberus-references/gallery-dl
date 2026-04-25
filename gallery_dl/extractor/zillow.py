# -*- coding: utf-8 -*-

# Copyright 2022-2026 Mike Fährmann
#
# This program is free software; you can redistribute it and/or modify
# it under the terms of the GNU General Public License version 2 as
# published by the Free Software Foundation.

"""Extractor for Zillow"""

from .common import Extractor, Message
from .. import text, util

BASE_PATTERN = r"(?:https?://)?(?:www\.)?zillow\.com"


class ZillowExtractor(Extractor):
    """Base class for Zillow extractors"""
    category = "zillow"
    directory_fmt = ("{category}", "{city} {state}", "{address}")
    filename_fmt = "{num:>02}_{zpid}.{extension}"
    archive_fmt = "{zpid}_{num}"
    browser = "firefox"
    tls12 = False
    root = "https://www.zillow.com"

    def _init(self):
        headers = self.session.headers
        headers["Accept"] = (
            "text/html,application/xhtml+xml,application/xml;q=0.9,"
            "image/avif,image/webp,image/png,image/svg+xml,*/*;q=0.8"
        )
        headers["Sec-Fetch-Dest"] = "document"
        headers["Sec-Fetch-Mode"] = "navigate"
        headers["Sec-Fetch-Site"] = "none"
        headers["Cache-Control"] = "max-age=0"
        self.fallback_retries = self.config("fallback-retries", 2)

    def request_listing_page(self, url):
        response = self.request(url)

        if not response.url.startswith(self.root):
            raise self.exc.AuthRequired(
                message=(
                    "Redirected off-site to " + response.url +
                    " — Zillow may require authentication or is geo-blocking"
                )
            )

        if (b"captchaContent" in response.content or
                b"distil_r_captcha" in response.content):
            raise self.exc.AbortExtraction(
                "CAPTCHA wall encountered. "
                "Try providing cookies from a logged-in browser session."
            )

        return response

    def _extract_property(self, props):
        # Primary: componentProps.gdpClientCache (double-encoded JSON string)
        cache = (props.get("componentProps") or {}).get("gdpClientCache") \
             or props.get("gdpClientCache")

        if cache:
            if isinstance(cache, str):
                try:
                    cache = util.json_loads(cache)
                except ValueError:
                    return None
            for value in cache.values():
                if isinstance(value, dict) and "property" in value:
                    return value["property"]

        # Fallback for alternate Zillow URL formats
        initial = props.get("initialData") or {}
        return (
            initial.get("property") or
            initial.get("building") or
            (initial.get("hdpData") or {}).get("homeInfo")
        )

    def _extract_photos(self, prop):
        """Return list of (primary_url, fallback_tuple) for each photo."""
        photos = (
            prop.get("responsivePhotosOriginalRatio") or
            prop.get("responsivePhotos") or
            []
        )

        result = []
        for img in photos:
            try:
                base_url = (img.get("url") or "").replace("\\/", "/")
                jpegs = (img.get("mixedSources") or {}).get("jpeg") or []

                fallbacks = tuple(
                    entry["url"].replace("\\/", "/")
                    for entry in reversed(jpegs)
                    if entry.get("url")
                )
                if base_url and base_url not in fallbacks:
                    fallbacks = fallbacks + (base_url,)

                # Derive full-resolution variant: -p_d.jpg → -p_f.jpg
                if base_url.endswith("-p_d.jpg"):
                    hires = base_url[:-8] + "-p_f.jpg"
                    result.append((hires, fallbacks))
                elif fallbacks:
                    result.append((fallbacks[0], fallbacks[1:]))

            except Exception as exc:
                self.log.traceback(exc)
                self.log.warning("Error extracting photo URL (%s: %s)",
                                 exc.__class__.__name__, exc)

        return result

class ZillowListingExtractor(ZillowExtractor):
    """Extractor for photos of a single Zillow listing"""
    subcategory = "listing"
    pattern = BASE_PATTERN + r"/homedetails/[^/?#]+/(\d+)_zpid"
    example = "https://www.zillow.com/homedetails/ADDRESS/12345_zpid/"

    def __init__(self, match):
        ZillowExtractor.__init__(self, match)
        self.zpid = match[1]
        self.prop = None

    def items(self):
        page = self.request_listing_page(self.url).text
        props = self._extract_nextdata(page)["props"]["pageProps"]
        prop = self._extract_property(props)
        if not prop:
            raise self.exc.NotFoundError("listing")

        address = prop.get("address") or {}
        data = {
            "zpid"   : str(prop.get("zpid", self.zpid)),
            "address": prop.get("streetAddress") or address.get("streetAddress"),
            "city"   : prop.get("city") or address.get("city"),
            "state"  : prop.get("state") or address.get("state"),
            "zipcode": prop.get("zipcode") or address.get("zipcode"),
        }

        photos = self._extract_photos(prop)
        data["count"] = len(photos)
        yield Message.Directory, "", data

        for data["num"], (url, fallbacks) in enumerate(photos, 1):
            text.nameext_from_url(url, data)
            data["_fallback"] = fallbacks
            yield Message.Url, url, data

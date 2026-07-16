# -*- coding: utf-8 -*-

# This program is free software; you can redistribute it and/or modify
# it under the terms of the GNU General Public License version 2 as
# published by the Free Software Foundation.

"""Extractors for https://public.fotki.com/"""

from .common import Extractor, GalleryExtractor, Message
from .. import text
from .. import util
import re


class FotkiFolderExtractor(Extractor):
    """Extractor for fotki folder/user pages with sub-albums"""
    category = "fotki"
    subcategory = "folder"
    root = "https://public.fotki.com"
    pattern = r"https?://public\.fotki\.com(/[^/?#]+(?:/[^/?#]+)*)/?$"
    useragent = util.USERAGENT_GALLERYDL
    request_interval = (1.0, 2.0)
    request_interval_min = 0.5

    def __init__(self, match):
        Extractor.__init__(self, match)
        self.path = match.group(1)
        self.page_url = f"{self.root}{self.path}/"

    def items(self):
        page = self.request(self.page_url).text

        if self._is_album_page(page):
            yield Message.Queue, self.page_url, {
                "_extractor": FotkiAlbumExtractor,
            }
            return

        # Folder page — queue each direct child
        # Include _extractor to bypass DownloadJob's _extractor_filter
        # (which blocks same-category extractors by default)
        for url in self._extract_folder_urls(page):
            yield Message.Queue, url, {
                "_extractor": FotkiFolderExtractor,
            }

    def _is_album_page(self, page):
        """Check if page is an album with image page links"""
        for match in re.finditer(r'<a\s[^>]*href="([^"]+\.html)"', page):
            href = match.group(1)
            # Skip pagination (page2.html) and viewcomments
            if re.match(r'page\d+\.html$', href):
                continue
            if href.endswith("/viewcomments.html") or href == "viewcomments.html":
                continue
            # A simple .html filename (no sub-path) is an image page
            if "/" not in href:
                return True
        return False

    def _extract_folder_urls(self, page):
        """Extract direct child album/folder URLs"""
        urls = set()
        base_url = self.page_url.rstrip("/")

        for match in re.finditer(r'href="([^"]+)"', page):
            href = match.group(1)
            if href.startswith("#") or href.startswith("javascript"):
                continue

            # Resolve to absolute URL
            full_url = self._resolve_url(href)

            # Must be a public.fotki.com URL
            if not full_url or "public.fotki.com" not in full_url:
                continue

            # Must be a direct child of the current folder's URL path
            if not full_url.startswith(base_url + "/"):
                continue

            # Skip ?view=roll variants and .html/image pages
            if "?" in full_url:
                continue
            if full_url.endswith(".html"):
                continue

            # Skip self-reference
            if full_url.rstrip("/") == base_url:
                continue

            # Ensure it's exactly one level deeper (direct child)
            suffix = full_url[len(base_url) + 1:]
            if "/" in suffix.rstrip("/"):
                continue

            urls.add(full_url.rstrip("/"))

        return urls

    def _resolve_url(self, href):
        """Resolve a potentially relative URL to absolute"""
        if href.startswith("//"):
            return "https:" + href
        if href.startswith("/"):
            return self.root + href
        if not href.startswith("http"):
            return self.page_url.rstrip("/") + "/" + href
        return href


class FotkiAlbumExtractor(GalleryExtractor):
    """Extractor for public.fotki.com albums"""
    category = "fotki"
    root = "https://public.fotki.com"
    pattern = (r"https?://public\.fotki\.com/(?P<user>[^/]+)/(?P<album>"
               r"[^/?#]+(?:/[^/?#]+)*)/?(?:page\d+\.html)?$")
    example = ("https://public.fotki.com/kostic/world_trade_center/"
               "windows_on_the_world-4/view_from_restauran-1/")
    request_interval = (1.0, 2.0)
    request_interval_min = 0.5
    useragent = util.USERAGENT_GALLERYDL
    filename_fmt = "{filename}.{extension}"
    archive_fmt = "{user}_{gallery_id}_{filename}"

    def __init__(self, match):
        GalleryExtractor.__init__(self, match)
        self.user = match.group("user")
        self.album_path = match.group("album")
        self.page_url = f"{self.root}/{self.user}/{self.album_path}/"

        # Build directory hierarchy from URL path segments
        self.album_parts = self.album_path.split("/")
        self.directory_fmt = (
            "{category}",
            "{user}",
        ) + tuple("{" + f"album_part_{i}" + "}"
                 for i in range(len(self.album_parts)))

    def metadata(self, page):
        """Extract album metadata"""
        # Use <h1 id="albumname"> for shorter, cleaner directory names
        title = ""
        name_start = page.find('id="albumname"')
        if name_start >= 0:
            # Find the opening > of this h1 tag
            h1_open = page.rfind("<h1", 0, name_start)
            if h1_open >= 0:
                h1_tag_end = page.find(">", h1_open)
                if h1_tag_end > h1_open:
                    h1_close = page.find("</h1>", h1_tag_end)
                    if h1_close > h1_tag_end:
                        title = text.unescape(
                            page[h1_tag_end+1:h1_close]).strip()

        if not title:
            # Fallback: use <title> tag
            extr = text.extract_from(page)
            title = extr("<title>", "</title>").strip()
            if title.endswith(" - Fotki.com"):
                title = title[:-12].strip()

        description = ""
        desc = text.extract(page, 'class="album-description">', "</")
        if desc and desc[0]:
            description = text.unescape(desc[0].strip())

        ret = {
            "user": self.user,
            "title": title,
            "album_path": self.album_path,
            "gallery_id": self.album_path.replace("/", "_"),
            "description": description,
        }

        # Add individual path segments for directory hierarchy
        for i, part in enumerate(self.album_parts):
            ret[f"album_part_{i}"] = part

        return ret

    def images(self, page):
        """Extract all images from the album, handling pagination.
        Returns a list of (image-url, metadata)-tuples.
        """
        result = []
        pagenum = 1
        current_page = page
        seen_urls = set()

        while True:
            self.log.debug("Processing page %d", pagenum)
            found_any = False

            for href in self._extract_links(current_page):
                if not href.endswith(".html"):
                    continue
                if href in seen_urls:
                    continue
                if href.startswith("page") and href.endswith(".html"):
                    continue
                if "#" in href:
                    continue
                if href.startswith("http") or href.startswith("//"):
                    continue
                if href in ("viewcomments.html",):
                    continue
                seen_urls.add(href)

                # Build the full image page URL
                img_page_url = self.page_url + href
                self.log.debug("Found image page: %s", img_page_url)

                try:
                    img_page = self.request(img_page_url).text
                except Exception:
                    continue

                orig_url = self._extract_original_url(img_page)
                vi_url = self._extract_vi_url(img_page)

                if not orig_url and not vi_url:
                    self.log.debug("No image URLs found for %s", img_page_url)
                    continue

                # Use vi URL as the download source if original is unavailable
                download_url = orig_url or vi_url
                fallback = () if orig_url else ()
                if vi_url and orig_url:
                    fallback = (vi_url,)
                elif vi_url and not orig_url:
                    download_url = vi_url

                # Use the meaningful filename from the vi URL basename
                # (original URL is often a meaningless hash like "2vqyc4rixAQYm.jpg")
                source_url = vi_url or orig_url
                filename = source_url.rsplit("/", 1)[-1]    # e.g. "1995gst001-vi.jpg"
                name, ext = filename.rsplit(".", 1)
                if ext.lower() == "jpg":
                    # Strip "-vi" suffix if present
                    if name.endswith("-vi"):
                        name = name[:-3]
                    filename = name                         # e.g. "1995gst001"

                metadata = {
                    "filename": filename,
                    "extension": "jpg",
                    "image_page_url": img_page_url,
                }

                if fallback:
                    metadata["_fallback"] = fallback

                result.append((download_url, metadata))
                found_any = True

            self.log.debug("Page %d: found %d images, %d total unique links",
                           pagenum, len(result), len(seen_urls))

            if not found_any:
                break

            pagenum += 1
            next_page_url = f"{self.page_url}page{pagenum}.html"
            try:
                response = self.request(next_page_url, notfound="gallery")
                if response.status_code == 404:
                    self.log.debug("Page %d not found (404)", pagenum)
                    break
                current_page = response.text
                self.log.debug("Fetched page %d", pagenum)
            except Exception:
                break

        return result

    @staticmethod
    def _extract_links(page):
        """Extract href values of all <a> tags in page"""
        for match in re.finditer(r'<a\s[^>]*href="([^"]+)"', page):
            yield match.group(1)

    def _extract_original_url(self, page):
        """Extract the original image URL from image page"""
        # Primary: media.fotki.com (full resolution)
        for m in re.finditer(
                r'["\'](https?://media\.fotki\.com/[^"\']+\.(?:jpg|jpeg|png))["\']',
                page, re.IGNORECASE):
            return m.group(1)
        # Secondary: images*.fotki.net/filekZGz/ (alternative original)
        for m in re.finditer(
                r'["\'](https?://images\d*\.fotki\.net/[^"\']+\.'
                r'(?:jpg|jpeg|png))["\']',
                page, re.IGNORECASE):
            url = m.group(1)
            if "/filekZGz/" in url:
                return url
        return None

    def _extract_vi_url(self, page):
        """Extract the medium (vi) image URL from image page"""
        for m in re.finditer(
                r'["\'](https?://images\d*\.fotki\.com/'
                r'[^"\']+?-vi\.(?:jpg|jpeg|png))["\']',
                page, re.IGNORECASE):
            return m.group(1)
        return None
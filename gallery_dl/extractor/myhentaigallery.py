# -*- coding: utf-8 -*-

# This program is free software; you can redistribute it and/or modify
# it under the terms of the GNU General Public License version 2 as
# published by the Free Software Foundation.

"""Extractors for https://myhentaigallery.com/"""

from .common import Extractor, GalleryExtractor, Message
from .. import text

BASE_PATTERN = r"(?:https?://)?myhentaigallery\.com"


class MyhentaigalleryBase():
    category = "myhentaigallery"
    root = "https://myhentaigallery.com"


class MyhentaigalleryGalleryExtractor(MyhentaigalleryBase, GalleryExtractor):
    """Extractor for single image galleries"""
    directory_fmt = ("{category}", "{gallery_id} {artist:?[/] /J, }{title}")
    pattern = BASE_PATTERN + r"/(?:a|g(?:allery/(?:thumbnails|show))?)/(\d+)"
    example = "https://myhentaigallery.com/a/12345"

    def __init__(self, match):
        GalleryExtractor.__init__(self, match)
        self.gallery_id = match[1]
        self.page_url = f"{self.root}/a/{self.gallery_id}"

    def _init(self):
        self.session.headers["Referer"] = self.page_url

    def metadata(self, page):
        extr = text.extract_from(page)
        split = text.split_html

        title = extr('<div class="comic-description">\n', '</h1>').lstrip()
        if title.startswith("<h1>"):
            title = title[4:]

        if not title:
            raise self.exc.NotFoundError("gallery")

        return {
            "title"     : text.unescape(title),
            "gallery_id": text.parse_int(self.gallery_id),
            "tags"      : split(extr("        Categories:", "</div>")),
            "artist"    : split(extr("        Artists:"   , "</div>")),
            "group"     : split(extr("        Groups:"    , "</div>")),
            "parodies"  : split(extr("        Parodies:"  , "</div>")),
        }

    def images(self, page):
        return [
            (text.unescape(text.extr(url, 'src="', '"'))
             .replace("/thumbnail/", "/original/"), None)
            for url in text.extract_iter(page, 'class="comic-thumb"', '</div>')
        ]


class MyhentaigalleryTagExtractor(MyhentaigalleryBase, Extractor):
    """Extractor for artist / category / group / parody pages"""
    subcategory = "tag"
    pattern = BASE_PATTERN + r"/[ag]/((?:artist|category|group|parody)/[^/?#]+)"
    example = "https://myhentaigallery.com/a/artist/514"

    def items(self):
        data = {"_extractor": MyhentaigalleryGalleryExtractor}
        for url in self.galleries():
            yield Message.Queue, url, data

    def galleries(self):
        root = self.root
        base_path = self.groups[0]
        page_num = 1
        url = f"{root}/a/{base_path}"

        while url:
            page = self.request(url).text

            for inner in text.extract_iter(page, '<div class="comic-inner">', "<div"):
                href = text.extr(inner, 'href="', '"')
                if href and href.startswith('/a/'):
                    yield root + href

            page_num += 1
            next_url = f"/a/{base_path}/{page_num}"

            # Check if next page link actually exists
            if f'href="{next_url}"' not in page and f'href="/a/{base_path}/{page_num}"' not in page:
                break

            url = root + next_url
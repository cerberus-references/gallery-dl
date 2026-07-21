# -*- coding: utf-8 -*-

# Copyright 2026 Mike Fährmann
#
# This program is free software; you can redistribute it and/or modify
# it under the terms of the GNU General Public License version 2 as
# published by the Free Software Foundation.

"""Extractors for https://erome.fan/"""

from .common import Extractor, Message
from .. import text, util
import itertools

BASE_PATTERN = r"(?:https?://)?(?:www\.)?erome\.fan"
ALBUM_ID_PATTERN = text.re(
    r'href="(?:https?://(?:www\.)?erome\.fan)?/a/(\d+)"')


class EromefanExtractor(Extractor):
    """Base class for erome.fan extractors"""
    category = "eromefan"
    directory_fmt = ("{category}", "{user}")
    filename_fmt = "{album_id} {title} {num:>02}.{extension}"
    archive_fmt = "{album_id}_{num}"
    root = "https://erome.fan"

    def items(self):
        data = {"_extractor": EromefanAlbumExtractor}
        for album_url in self.albums():
            yield Message.Queue, album_url, data

    def albums(self):
        return ()

    def _pagination(self, url_fmt, start=1):
        """Yield album URLs from WordPress-style listing pages.

        ``url_fmt`` is a callable that receives the 1-based page number and
        returns the absolute URL to request.
        """
        for num in itertools.count(text.parse_int(start, 1)):
            page = self.request(url_fmt(num)).text

            album_ids = list(dict.fromkeys(ALBUM_ID_PATTERN.findall(page)))
            if not album_ids:
                return

            for album_id in album_ids:
                yield f"{self.root}/a/{album_id}"

            if f"/page/{num + 1}" not in page:
                return
            if len(album_ids) < 20:
                return


class EromefanAlbumExtractor(EromefanExtractor):
    """Extractor for albums on erome.fan"""
    subcategory = "album"
    pattern = BASE_PATTERN + r"/a/(\d+)"
    example = "https://erome.fan/a/12345678901234567"

    def items(self):
        album_id = self.groups[0]
        url = f"{self.root}/a/{album_id}"
        page = self.request(url, notfound="album").text

        title = text.unescape(text.extr(
            page, 'property="og:title" content="', '"'))
        if title.endswith(" - EroMe"):
            title = title[:-8]

        user = text.extr(page, 'property="article:section" content="', '"')
        if not user:
            user = text.unquote(text.extr(page, "/a/category/", '"'))

        tags = [
            text.unescape(t)
            for t in text.extract_iter(
                page, 'property="article:tag" content="', '"')
        ]

        date = self.parse_datetime_iso(text.extr(
            page, '"datePublished":"', '"'))

        urls = []
        for group in util.advance(page.split('<div class="media-group'), 1):
            # video-lg and .video share the same <source>; take the first only
            media = text.extr(group, '<source src="', '"')
            if not media:
                # full-size image is on the outer div.img data-src
                media = text.extr(group, 'class="img" data-src="', '"')
            if not media:
                media = text.extr(
                    group, 'itemprop="contentUrl" content="', '"')
            if media and media.startswith(("http://", "https://")):
                urls.append(media)

        data = {
            "album_id": album_id,
            "title"   : title,
            "user"    : user,
            "count"   : len(urls),
            "date"    : date,
            "tags"    : tags,
            "_http_headers": {"Referer": url},
        }

        yield Message.Directory, "", data
        for data["num"], media_url in enumerate(urls, 1):
            yield Message.Url, media_url, text.nameext_from_url(
                media_url, data)


class EromefanUserExtractor(EromefanExtractor):
    """Extractor for user/category pages on erome.fan"""
    subcategory = "user"
    pattern = (BASE_PATTERN +
               r"/a/category/([^/?#]+)(?:/page/(\d+))?/?$")
    example = "https://erome.fan/a/category/USER"

    def albums(self):
        user, start = self.groups
        self.kwdict["user"] = text.unquote(user)
        base = f"{self.root}/a/category/{user}"

        def url_fmt(num):
            return base if num <= 1 else f"{base}/page/{num}"

        return self._pagination(url_fmt, start)


class EromefanSearchExtractor(EromefanExtractor):
    """Extractor for search results on erome.fan"""
    subcategory = "search"
    pattern = (BASE_PATTERN +
               r"(?:/page/(\d+)/\?s=([^&#]+)"
               r"|/\?s=([^&#]+)"
               r"|/search/([^/?#]+))")
    example = "https://erome.fan/?s=QUERY"

    def albums(self):
        page_num, page_query, query_s, query_path = self.groups

        if query_path is not None:
            # /search/QUERY — single results page, no WP pagination
            query = text.unquote(query_path.replace("+", " "))
            self.kwdict["search_tags"] = query
            page = self.request(f"{self.root}/search/{query_path}").text
            for album_id in dict.fromkeys(ALBUM_ID_PATTERN.findall(page)):
                yield f"{self.root}/a/{album_id}"
            return

        if page_query is not None:
            query = page_query
            start = page_num
        else:
            query = query_s
            start = 1

        query = text.unquote(query.replace("+", " "))
        self.kwdict["search_tags"] = query
        qs = text.quote(query)

        def url_fmt(num):
            if num <= 1:
                return f"{self.root}/?s={qs}"
            return f"{self.root}/page/{num}/?s={qs}"

        yield from self._pagination(url_fmt, start)

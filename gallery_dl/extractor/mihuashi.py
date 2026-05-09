# -*- coding: utf-8 -*-

# Copyright 2018-2026 Mike Fährmann
#
# This program is free software; you can redistribute it and/or modify
# it under the terms of the GNU General Public License version 2 as
# published by the Free Software Foundation.

"""Extractors for https://www.mihuashi.com/"""

from .common import Extractor, Message
from .. import text
import itertools

BASE_PATTERN = r"(?:https?://)?(?:www\.)?mihuashi\.com"


class MihuashiExtractor(Extractor):
    """Base class for mihuashi extractors"""
    category = "mihuashi"
    root = "https://www.mihuashi.com"
    cookies_domain = "www.mihuashi.com"
    filename_fmt = "{id}.{extension}"
    directory_fmt = ("{category}", "{user[id]} {user[name]}")
    archive_fmt = "{id}"

    def __init__(self, match):
        Extractor.__init__(self, match)
        self.user_id = None
        self.user_name = None
        self.user_info = None

    def _init(self):
        self.api = MihuashiAPI(self)
        self.max_posts = self.config("max-posts")

        session_cookie_name = "aliyungf_tc"
        response = self.api.get_session_cookie()
        self.cookies_update({session_cookie_name: response.cookies.get(session_cookie_name)})

    def _parse_user_metadata(self, data):
        if data["about"]:
            data["about"] = text.unescape(data["about"])
        for section in data["user_about"]:
            if data["user_about"][section]:
                data["user_about"][section] = text.unescape(data["user_about"][section])
        return {"user": data}

    def _get_user_metadata(self):
        if self.user_info:
            data = self.user_info
        elif self.user_id:
            data = self.api.user_info(self.user_id)
        elif self.user_name:
            data = self.api.user_info_from_name(self.user_name)
        else:
            return None
        return self._parse_user_metadata(data)

    def _get_artwork_user_metadata(self, user_id):
        data = self.api.user_info(user_id)
        return self._parse_user_metadata(data)

    def _get_parsed_artworks(self):
        artworks = self.artworks()
        user_info = self._get_user_metadata()
        if self.max_posts:
            artworks = itertools.islice(artworks, self.max_posts)
        for artwork in artworks:
            if not artwork.get("author"):
                artwork["author"] = {
                    "id": self.user_id,
                    "name": self.user_name
                }
            artwork["date"] = self.parse_datetime_iso(artwork["created_at"])
            if user_info is None:
                user_info = self._get_artwork_user_metadata(artwork["author"]["id"])
            artwork.update(user_info)
            yield artwork, artwork["url"]

    def items(self):
        for artwork, url in self._get_parsed_artworks():
            yield Message.Directory, "", artwork
            text.nameext_from_url(url, artwork)
            yield Message.Url, url, artwork

    def artworks(self):
        """Return an iterable containing all relevant artworks as dicts"""


class MihuashiUserExtractor(MihuashiExtractor):
    """Extractor for all artworks of a mihuashi user"""
    subcategory = "user"
    pattern = BASE_PATTERN + r"/(?:(profiles)/(\d+)|(users)/([^/?#]+))"
    example = "https://www.mihuashi.com/profiles/12345"

    def __init__(self, match):
        MihuashiExtractor.__init__(self, match)
        self.user_id = match[2]
        self.user_name = match[4]

    def artworks(self):
        if not self.user_id:
            self.user_info = self.api.user_info_from_name(self.user_name)
            self.user_id = self.user_info["id"]
        return self.api.user_artworks(self.user_id)


class MihuashiArtworkExtractor(MihuashiExtractor):
    """Extractor for a single mihuashi artwork"""
    subcategory = "artwork"
    pattern = BASE_PATTERN + r"/artworks/(\d+)"
    example = "https://www.mihuashi.com/artworks/12345"

    def artworks(self):
        artwork = self.api.artwork(self.groups[0])
        self.user_id = artwork["author"]["id"]
        return [artwork]


class MihuashiAPI():
    def __init__(self, extractor):
        self.extractor = extractor
        self.root = extractor.root + "/api"
        extractor.headers_web = extractor.session.headers.copy()

    def get_session_cookie(self):
        endpoint = "/v1/configure/vacation"
        return self.extractor.request(self.root + endpoint, fatal=False)

    def user_info(self, user_id):
        endpoint = f"/v1/users/{user_id}/"
        params = {"role": "painter"}
        return self._call(endpoint, params)["user"]

    def user_info_from_name(self, username):
        endpoint = f"/v1/users/{username}/"
        params = {"role": "painter", "by": "name"}
        return self._call(endpoint, params)["user"]

    def user_artworks(self, user_id):
        endpoint = f"/v1/users/{user_id}/artworks/"
        return self._call(endpoint)["artworks"]

    def artwork(self, artwork_id):
        endpoint = f"/v1/artworks/{artwork_id}/"
        return self._call(endpoint)["artwork"]

    def _call(self, endpoint, params=None, headers=None, fatal=True):
        return self.extractor.request_json(
            self.root + endpoint, params=params, headers=headers,
            encoding="utf-8", fatal=fatal)

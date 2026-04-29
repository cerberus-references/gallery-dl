# -*- coding: utf-8 -*-

# Copyright 2026 Mike Fährmann
#
# This program is free software; you can redistribute it and/or modify
# it under the terms of the GNU General Public License version 2 as
# published by the Free Software Foundation.

"""Extractors for Grok by xAI - https://grok.com/"""

import re

from .common import Extractor, Message
from .. import text

BASE_PATTERN = r"(?:https?://)?grok\.com"
UUID_PATTERN = (r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}"
                r"-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}")

# Generated/attached files in shared conversations are served from this CDN.
# The API returns relative paths like
# "users/<uid>/generated/<fileid>/image.jpg".
ASSETS_BASE = "https://assets.grok.com/"

# 'mediaType' enum values returned by the Imagine API
MEDIA_KIND = {
    "MEDIA_POST_TYPE_IMAGE": "image",
    "MEDIA_POST_TYPE_VIDEO": "video",
    "MEDIA_POST_TYPE_AUDIO": "audio",
}

_GENERATED_ID_RE = re.compile(r"/generated/([^/?#]+)")


def _id_from_url(url):
    """Extract a stable identifier from a Grok asset URL.

    Generated images carry the file ID in the path segment after
    '/generated/'. Imagine post URLs put the ID in the filename.
    Falls back to the bare filename for anything else.
    """
    if not url:
        return ""
    if match := _GENERATED_ID_RE.search(url):
        return match[1]
    name = url.rsplit("/", 1)[-1].split("?", 1)[0]
    return name.rpartition(".")[0] or name


def _absolute_url(url):
    """Resolve a Grok asset reference to an absolute URL."""
    if not url:
        return url
    if url.startswith("//"):
        return "https:" + url
    if url.startswith(("http://", "https://", "data:")):
        return url
    return ASSETS_BASE + url.lstrip("/")


class GrokExtractor(Extractor):
    """Base class for grok.com extractors"""
    category = "grok"
    root = "https://grok.com"
    cookies_domain = ".grok.com"
    request_interval = (0.5, 1.5)


class GrokConversationExtractor(GrokExtractor):
    """Extractor for shared conversations on grok.com"""
    subcategory = "conversation"
    directory_fmt = ("{category}", "conversations",
                     "{conversation_id} {title[:80]}")
    filename_fmt = ("{response_index:>03}_{media_index:>02}_"
                    "{file_id|filename}.{extension}")
    archive_fmt = "{conversation_id}_{response_id}_{file_id}"
    pattern = BASE_PATTERN + r"/share/([^/?#]+)(?:\?([^#]+))?"
    example = ("https://grok.com/share/"
               "c2hhcmQtMi1jb3B5_b7294ff1-2967-4524-bf79-523d9bb03b0e")

    def items(self):
        share_id = text.unquote(self.groups[0])
        params = text.parse_query(self.groups[1] or "")
        response_filter = params.get("rid")

        api_url = f"{self.root}/rest/app-chat/share_links/{share_id}"
        data = self.request_json(api_url, notfound="share")

        conversation = data.get("conversation") or {}
        meta = {
            "share_id"       : share_id,
            "conversation_id": conversation.get("conversationId", ""),
            "title"          : conversation.get("title") or "untitled",
            "starred"        : conversation.get("starred", False),
            "x_user_id"      : conversation.get("xUserId", ""),
            "system_prompt"  : conversation.get("systemPromptName", ""),
            "create_time"    : conversation.get("createTime", ""),
            "modify_time"    : conversation.get("modifyTime", ""),
        }
        if create_time := conversation.get("createTime"):
            meta["date"] = self.parse_datetime_iso(create_time)

        yield Message.Directory, "", meta

        responses = data.get("responses") or ()
        matched_filter = False
        for response_index, response in enumerate(responses, 1):
            if response_filter:
                if response.get("responseId") != response_filter:
                    continue
                matched_filter = True

            entries = self._extract_response_files(response)
            if not entries:
                continue

            base = dict(meta)
            base["response_index"] = response_index
            base["response_id"] = response.get("responseId", "")
            base["sender"] = (response.get("sender") or "").lower()
            base["prompt"] = response.get("message", "")
            if rt := response.get("createTime"):
                base["response_create_time"] = rt
                base["response_date"] = self.parse_datetime_iso(rt)

            for media_index, (kind, raw_url) in enumerate(entries, 1):
                file_url = _absolute_url(raw_url)
                file_data = dict(base)
                file_data["media_index"] = media_index
                file_data["media_kind"] = kind
                file_data["file_id"] = _id_from_url(raw_url)
                file_data["url"] = file_url
                text.nameext_from_url(file_url, file_data)
                yield Message.Url, file_url, file_data

        if response_filter and not matched_filter:
            self.log.warning(
                "response %r not found in conversation %s",
                response_filter, meta["conversation_id"])

    @staticmethod
    def _extract_response_files(response):
        """Collect every downloadable URL from a single response object.

        'generatedImageUrls' lists output images for this turn, while
        'imageAttachments' / 'imageEditUris' contain user-supplied
        references. 'fileUris' / 'fileAttachments' duplicate the
        same IDs without a resolvable path and are intentionally skipped.
        """
        entries = []
        for url in response.get("generatedImageUrls") or ():
            entries.append(("generated_image", url))
        for url in response.get("imageAttachments") or ():
            entries.append(("image_attachment", url))
        for url in response.get("imageEditUris") or ():
            entries.append(("image_edit", url))
        return entries


class GrokImagineExtractor(GrokExtractor):
    """Extractor for individual Grok Imagine posts"""
    subcategory = "imagine"
    directory_fmt = ("{category}", "imagine", "{user_id|category}")
    filename_fmt = "{post_id}_{media_index:>02}_{file_id}.{extension}"
    archive_fmt = "{post_id}_{file_id}_{media_kind}"
    pattern = BASE_PATTERN + r"/imagine/post/(" + UUID_PATTERN + r")"
    example = ("https://grok.com/imagine/post/"
               "1b56e16d-6b71-4463-9bae-e3afc41ed310")

    def items(self):
        post_id = self.groups[0].lower()
        api_url = f"{self.root}/rest/media/post/get"
        data = self.request_json(
            api_url, method="POST", json={"id": post_id}, notfound="post")

        post = data.get("post") or {}
        post_meta = self._post_metadata(post)
        post_meta["post_id"] = post_id

        # Warn (once) if the API hands us a media kind we don't understand
        if (mt := post.get("mediaType")) and mt not in MEDIA_KIND:
            self.log.warning("unknown media type %r", mt)

        yield Message.Directory, "", post_meta

        for media_index, file in enumerate(self._iter_post_files(post), 1):
            file_data = dict(post_meta)
            file_data.update(file["meta"])
            file_data["media_index"] = media_index
            file_data["file_id"] = file["id"] or _id_from_url(file["url"])
            file_data["media_kind"] = file["kind"]
            file_data["url"] = file["url"]
            text.nameext_from_url(file["url"], file_data)
            yield Message.Url, file["url"], file_data

    def _post_metadata(self, post):
        meta = {
            "title"     : post.get("prompt") or "untitled",
            "prompt"    : post.get("prompt", ""),
            "user_id"   : post.get("userId", ""),
            "media_type": post.get("mediaType", ""),
            "model"     : post.get("modelName", ""),
            "mode"      : post.get("mode", ""),
            "duration"  : post.get("videoDuration"),
            "r_rated"   : post.get("rRated", False),
        }
        if rt := post.get("createTime"):
            meta["create_time"] = rt
            meta["date"] = self.parse_datetime_iso(rt)
        resolution = post.get("resolution") or {}
        meta["width"] = resolution.get("width")
        meta["height"] = resolution.get("height")
        return meta

    @staticmethod
    def _iter_post_files(post):
        seen = set()

        def _emit(url, kind, file_id, file_meta):
            if not url:
                return
            url = _absolute_url(url)
            if url in seen:
                return
            seen.add(url)
            return {
                "url" : url,
                "kind": kind,
                "id"  : file_id,
                "meta": file_meta,
            }

        kind = MEDIA_KIND.get(post.get("mediaType"), "media")

        if entry := _emit(
                post.get("hdMediaUrl") or post.get("mediaUrl"),
                kind, post.get("id", ""), {}):
            yield entry

        # Source image used to generate a video carries its own metadata
        original = post.get("originalPost") or {}
        if entry := _emit(
                original.get("mediaUrl"), "source", original.get("id", ""), {
                    "prompt"    : original.get("prompt", ""),
                    "media_type": original.get("mediaType", ""),
                    "model"     : original.get("modelName", ""),
                    "width"     : (original.get("resolution") or {})
                                  .get("width"),
                    "height"    : (original.get("resolution") or {})
                                  .get("height"),
                }):
            yield entry

        for url in post.get("audioUrls") or ():
            if entry := _emit(url, "audio", _id_from_url(url), {}):
                yield entry

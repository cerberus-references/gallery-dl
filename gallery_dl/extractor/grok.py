# -*- coding: utf-8 -*-

# Copyright 2025-2026 Mike Fährmann
#
# This program is free software; you can redistribute it and/or modify
# it under the terms of the GNU General Public License version 2 as
# published by the Free Software Foundation.

"""Extractors for https://grok.com/"""

import re

from .common import Extractor, Message
from .. import text

BASE_PATTERN = r"(?:https?://)?grok\.com"
UUID_PATTERN = (r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}"
                r"-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}")

# Relative paths come back from chat JSON; prepend this for fetch.
ASSETS_BASE = "https://assets.grok.com/"

MEDIA_KIND = {
    "MEDIA_POST_TYPE_IMAGE": "image",
    "MEDIA_POST_TYPE_VIDEO": "video",
    "MEDIA_POST_TYPE_AUDIO": "audio",
}

_GEN_ID = re.compile(r"/generated/([^/?#]+)")


def _id_from_url(url):
    if not url:
        return ""
    m = _GEN_ID.search(url)
    if m:
        return m[1]
    name = url.rsplit("/", 1)[-1].split("?", 1)[0]
    return name.rpartition(".")[0] or name


def _absolute_url(url):
    if not url:
        return url
    if url.startswith("//"):
        return "https:" + url
    if url.startswith(("http://", "https://", "data:")):
        return url
    return ASSETS_BASE + url.lstrip("/")


def _uniq_imagine_piece(seen, url, kind, file_id, file_meta=None):
    if not url:
        return None
    url = _absolute_url(url)
    if url in seen:
        return None
    seen.add(url)
    return {
        "url": url,
        "kind": kind,
        "id": file_id,
        "meta": file_meta if file_meta is not None else {},
    }


class GrokExtractor(Extractor):
    """Base class for Grok extractors"""
    category = "grok"
    root = "https://grok.com"
    cookies_domain = ".grok.com"
    request_interval = (0.5, 1.5)


class GrokConversationExtractor(GrokExtractor):
    """Extractor for grok conversation share links"""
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
        rid = text.parse_query(self.groups[1] or "").get("rid")

        data = self.request_json(
            f"{self.root}/rest/app-chat/share_links/{share_id}",
            notfound="share",
        )

        conversation = data.get("conversation") or {}
        meta = {
            "share_id": share_id,
            "conversation_id": conversation.get("conversationId", ""),
            "title": conversation.get("title") or "untitled",
            "starred": conversation.get("starred", False),
            "x_user_id": conversation.get("xUserId", ""),
            "system_prompt": conversation.get("systemPromptName", ""),
            "create_time": conversation.get("createTime", ""),
            "modify_time": conversation.get("modifyTime", ""),
        }
        ct = conversation.get("createTime")
        if ct:
            meta["date"] = self.parse_datetime_iso(ct)

        yield Message.Directory, "", meta

        responses = data.get("responses") or ()
        saw_rid = False
        for response_index, response in enumerate(responses, 1):
            if rid and response.get("responseId") != rid:
                continue
            if rid:
                saw_rid = True

            entries = self._urls_from_response(response)
            if not entries:
                continue

            row = dict(meta)
            row["response_index"] = response_index
            row["response_id"] = response.get("responseId", "")
            row["sender"] = (response.get("sender") or "").lower()
            row["prompt"] = response.get("message", "")
            rtc = response.get("createTime")
            if rtc:
                row["response_create_time"] = rtc
                row["response_date"] = self.parse_datetime_iso(rtc)

            for media_index, (kind, raw_url) in enumerate(entries, 1):
                file_url = _absolute_url(raw_url)
                file_kwd = dict(row)
                file_kwd["media_index"] = media_index
                file_kwd["media_kind"] = kind
                file_kwd["file_id"] = _id_from_url(raw_url)
                file_kwd["url"] = file_url
                text.nameext_from_url(file_url, file_kwd)
                yield Message.Url, file_url, file_kwd

        if rid and not saw_rid:
            self.log.warning(
                "response %r not found in conversation %s",
                rid, meta["conversation_id"])

    @staticmethod
    def _urls_from_response(response):
        # fileAttachments / fileUris are IDs only — no downloadable path.
        out = []
        for url in response.get("generatedImageUrls") or ():
            out.append(("generated_image", url))
        for url in response.get("imageAttachments") or ():
            out.append(("image_attachment", url))
        for url in response.get("imageEditUris") or ():
            out.append(("image_edit", url))
        return out


class GrokImagineExtractor(GrokExtractor):
    """Extractor for grok Imagine post pages"""
    subcategory = "imagine"
    directory_fmt = ("{category}", "imagine", "{user_id|category}")
    filename_fmt = "{post_id}_{media_index:>02}_{file_id}.{extension}"
    archive_fmt = "{post_id}_{file_id}_{media_kind}"
    pattern = BASE_PATTERN + r"/imagine/post/(" + UUID_PATTERN + r")"
    example = ("https://grok.com/imagine/post/"
               "1b56e16d-6b71-4463-9bae-e3afc41ed310")

    def items(self):
        post_id = self.groups[0].lower()
        data = self.request_json(
            f"{self.root}/rest/media/post/get",
            method="POST",
            json={"id": post_id},
            notfound="post",
        )

        post = data.get("post") or {}
        props = self._properties(post)
        props["post_id"] = post_id

        mt = post.get("mediaType")
        if mt and mt not in MEDIA_KIND:
            self.log.warning("unknown media type %r", mt)

        yield Message.Directory, "", props

        for media_index, piece in enumerate(_iterate_imagine_assets(post), 1):
            kwd = dict(props)
            kwd.update(piece["meta"])
            kwd["media_index"] = media_index
            kwd["file_id"] = piece["id"] or _id_from_url(piece["url"])
            kwd["media_kind"] = piece["kind"]
            kwd["url"] = piece["url"]
            text.nameext_from_url(piece["url"], kwd)
            yield Message.Url, piece["url"], kwd

    def _properties(self, post):
        res = post.get("resolution") or {}
        meta = {
            "title": post.get("prompt") or "untitled",
            "prompt": post.get("prompt", ""),
            "user_id": post.get("userId", ""),
            "media_type": post.get("mediaType", ""),
            "model": post.get("modelName", ""),
            "mode": post.get("mode", ""),
            "duration": post.get("videoDuration"),
            "r_rated": post.get("rRated", False),
            "width": res.get("width"),
            "height": res.get("height"),
        }
        rt = post.get("createTime")
        if rt:
            meta["create_time"] = rt
            meta["date"] = self.parse_datetime_iso(rt)
        return meta


def _iterate_imagine_assets(post):
    seen = set()
    kind = MEDIA_KIND.get(post.get("mediaType"), "media")

    piece = _uniq_imagine_piece(
        seen,
        post.get("hdMediaUrl") or post.get("mediaUrl"),
        kind, post.get("id", ""),
    )
    if piece:
        yield piece

    origin = post.get("originalPost") or {}
    resolution = origin.get("resolution") or {}
    piece = _uniq_imagine_piece(
        seen,
        origin.get("mediaUrl"),
        "source",
        origin.get("id", ""),
        {
            "prompt": origin.get("prompt", ""),
            "media_type": origin.get("mediaType", ""),
            "model": origin.get("modelName", ""),
            "width": resolution.get("width"),
            "height": resolution.get("height"),
        },
    )
    if piece:
        yield piece

    for au in post.get("audioUrls") or ():
        piece = _uniq_imagine_piece(
            seen, au, "audio", _id_from_url(au), {})
        if piece:
            yield piece

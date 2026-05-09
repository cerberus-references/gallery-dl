# -*- coding: utf-8 -*-

# This program is free software; you can redistribute it and/or modify
# it under the terms of the GNU General Public License version 2 as
# published by the Free Software Foundation.

"""Extractors for https://onlycomix.net/"""

import itertools
import json
from collections.abc import Iterable
from typing import Any, Literal

from gallery_dl import text
from gallery_dl.extractor.common import GalleryExtractor, Message


class OnlycomixExtractor(GalleryExtractor):
    category = "onlycomix"
    directory_fmt = ("{category}", "{author}", "{gallery_id} {title}")
    filename_fmt = "{category}_{gallery_id}_{num:>03}_{language}.{extension}"
    root = "https://onlycomix.net"

class OnlycomixGalleryExtractor(OnlycomixExtractor):
    subcategory = "comics"
    pattern = r"(?:https?://)?onlycomix\.net/([0-9a-z-]+)/?$"
    example = "https://onlycomix.net/comic-slug/"

    def _init(self):
        lang_mode_options = {'first', 'all', 'best'}

        self.lang_mode: Literal['first', 'all', 'best'] = self.config("lang_mode", 'first') # type: ignore
        self.lang_prefs: list[str] = self.config("lang_prefs", []) # type: ignore

        if self.lang_mode not in lang_mode_options:
            raise ValueError(f"Setting onlycomix.lang_mode must be one of: {lang_mode_options}")

    def items(self):
        comic_slug = self.match.group(1)
        url = f"https://onlycomix.net/{comic_slug}/"

        page_text: str = self.request(url).text

        extr = text.extract_from(page_text)

        readbadge = lambda badge: text.extr(extr(f'<li class="{badge}', '</li>'), '</span>', ' </a>')

        post_id = extr(' postid-', ' ')
        assert post_id

        title = extr('<h1>', '</h1>')

        descrption = extr('<section class="section comic-description">', '</section>')

        total_pages = int(extr('<li class="badges-nolink"><span class="comics-count"></span>', ' pages</li>'))

        tag_text = text.extr(page_text, '<div class="tags-list-wrapper"> <ul class="badges-list"> ', ' </ul></div>')
        tags = [*text.extract_iter(tag_text, '/"> ', ' </a>')]

        author = text.extr(page_text, '<span class="author-name-text">', '</span>')

        assert author

        color = readbadge("color-badge")

        char_text = text.extr(page_text, '<div class="badge-group"> <span class="taxonomy-label">Characters</span> <ul class="badges-list"> ', ' </ul></div>')
        characters = [*text.extract_iter(char_text, '<span class="badge-char"></span>', '</a></li>')]

        lang_text = text.extr(page_text, '<ul class="badges-list languages-list"> ', ' </ul>')
        langs = [*text.extract_iter(lang_text, 'data-lang="', '"')]

        status = 'Completed' if '<span class="status-completed"></span>Completed ' in page_text else readbadge("status-badge")

        meta = {
            "title": title,
            "source": self.match.group(0),
            "author": author,
            "status": status,
            "color": color,
            "post_id": post_id,
            "tags": tags,
            "languages": langs,
            "descrption": descrption,
            "characters": characters,
            "gallery_id": comic_slug
        }

        yield Message.Directory, "", meta

        for language in self.select_languages(langs):
            for gallery in itertools.chain(
                # (extr('<div class="gallery-flex"', '</div>'),),
                self._pagination(post_id, total_pages, lang=language)
            ):
                for textmatch in text.extract_iter(gallery, '<img', '>'):
                    imextr = text.extract_from(textmatch)

                    full_src = imextr('data-full-src="', '"')
                    num = imextr('data-page="', '"')

                    image_meta: dict[str, Any] = {
                        'num': num,
                        'language': language,
                        'src': full_src,
                        'extension': 'webp',
                    }

                    yield Message.Url, full_src, (meta | image_meta)

    def select_languages(self, langs) -> list[str]:
        lang_mode = self.lang_mode
        if lang_mode == 'best':
            for fav_lang in self.lang_prefs:
                if fav_lang in langs:
                    return [fav_lang]
            self.log.error(f"lang_mode wanted first choice from {self.lang_prefs}, but none are available in {langs}. Falling back to 'first'.")
            lang_mode = 'first'

        if lang_mode == 'first':
            return [langs[0]]
        elif lang_mode == 'all':
            return langs
        else:
            raise NotImplementedError(lang_mode)


    def _pagination(self, post_id, total_pages: int, lang: str) -> Iterable[str]:
        page = 0
        while ((page-1)*10) <= total_pages:
            yield self.request(f"https://onlycomix.net/wp-admin/admin-ajax.php?action=load_more_images&p={post_id}&shown={page*10}&lang={lang}").text
            page += 1


class OnlycomixArtistExtractor(OnlycomixExtractor):
    subcategory = "artist"
    pattern = r"(?:https?://)?onlycomix\.net/author/([a-z-]+)/?$"
    example = "https://onlycomix.net/author/author-name/"

    def items(self):
        url = self.match.group(0)

        page_text: str = self.request(url).text

        # Oneshot using embedded itemlist
        ld_head = '{"@context":"https://schema.org","@type":"ItemList","name":"Latest Comics'
        ld = ld_head + text.extr(page_text, '<script type="application/ld+json">' + ld_head, '</script>')
        ld = json.loads(ld)

        for item in ld['itemListElement']:
            self.log.info("Queueing %s", item['url'])
            yield (Message.Queue, item['url'], {"_extractor": OnlycomixGalleryExtractor})

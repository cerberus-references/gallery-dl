import re
from html import unescape
from urllib.parse import unquote, urljoin

from .common import Extractor, Message
from .. import text


class ArtfightExtractor(Extractor):
    category = "artfight"
    root = "https://artfight.net"
    cookies_domain = ".artfight.net"

    def _init_url(self, match):
        self.page_url = match.group(0)
        if not self.page_url.startswith("http"):
            self.page_url = "https://" + self.page_url

    def _init_user(self, match):
        self._init_url(match)
        self.username_url = match.group(1)
        self.username = unquote(self.username_url)

    def _absolute_url(self, url):
        return urljoin(self.root, unescape(url))

    def _dedupe(self, urls):
        seen = set()
        for url in urls:
            if url and url not in seen:
                seen.add(url)
                yield url

    def _next_page(self, page):
        patterns = (
            r'<a[^>]+href=["\']([^"\']+)["\'][^>]+rel=["\']next["\']',
            r'<a[^>]+rel=["\']next["\'][^>]+href=["\']([^"\']+)["\']',
        )

        for pattern in patterns:
            match = re.search(pattern, page)
            if match:
                return self._absolute_url(match.group(1))

        return None

    def _links(self, page, path):
        links = re.findall(
            r'href=["\']([^"\']*/' + path + r'/\d+(?:[./][^"\']*)?)["\']',
            page,
        )

        for link in self._dedupe(links):
            yield self._absolute_url(link)

    def _attack_links(self, page):
        return self._links(page, "attack")

    def _character_links(self, page):
        return self._links(page, "character")

    def _is_artwork_image(self, url):
        lower = url.lower()

        if not re.search(r"\.(?:jpg|jpeg|png|gif|webp)(?:\?|$)", lower):
            return False

        blocked = (
            "/avatar/",
            "/images/icon",
            "/images/logo",
            "/images/default_banner",
            "/css/emoticons/",
            "logo40",
            "wormston",
        )

        if any(part in lower for part in blocked):
            return False

        filename = lower.rsplit("/", 1)[-1]
        return not filename.startswith("th_")

    def _extract_attack_images(self, page):
        patterns = (
            r'<a[^>]+target=["\']_blank["\'][^>]+href=["\']([^"\']+)["\']',
            r'<a[^>]+href=["\']([^"\']+)["\'][^>]+target=["\']_blank["\']',
            r'<img[^>]+src=["\']([^"\']+)["\']',
        )

        urls = []
        for pattern in patterns:
            urls.extend(re.findall(pattern, page))

        urls = (self._absolute_url(url) for url in urls)

        for url in self._dedupe(urls):
            if self._is_artwork_image(url):
                yield url

    def _extract_character_image(self, page):
        urls = re.findall(r'<img[^>]+src=["\']([^"\']+)["\']', page)
        urls = (self._absolute_url(url) for url in urls)

        for url in self._dedupe(urls):
            if self._is_artwork_image(url):
                return url

        return None

    def _extract_attack_metadata(self, page, attack_url):
        match = re.search(r"/attack/(\d+)", attack_url)
        attack_id = match.group(1) if match else "unknown"

        title = text.extr(page, "<title>Art Fight -  Attack: ", "</title>")
        title = text.unescape(title.strip()) if title else attack_id

        artist = text.extr(page, '<span>Image by <strong><a href="/~', '"')
        if not artist:
            artist = text.extr(
                page,
                'Image by <strong><a href="https://artfight.net/~',
                '"',
            )

        artist = unquote(artist).strip() if artist else "unknown"

        return {
            "id": attack_id,
            "title": title,
            "artist": artist,
            "page_url": attack_url,
        }

    def _extract_character_metadata(self, page, character_url):
        match = re.search(r"/character/(\d+)", character_url)
        character_id = match.group(1) if match else "unknown"

        title = text.extr(page, "<title>Art Fight -  Character: ", "</title>")
        title = text.unescape(title.strip()) if title else character_id

        artist = text.extr(page, '<strong><a href="/~', '"')
        artist = unquote(artist).strip() if artist else "unknown"

        return {
            "id": character_id,
            "num": 1,
            "title": title,
            "artist": artist,
            "page_url": character_url,
        }

    def _attack_items_from_url(self, attack_url, extra_data=None):
        page = self.request(attack_url).text

        image_urls = list(self._extract_attack_images(page))
        if not image_urls:
            self.log.warning("no artwork images found at %s", attack_url)
            return

        base_data = self._extract_attack_metadata(page, attack_url)
        base_data["count"] = len(image_urls)

        if extra_data:
            base_data.update(extra_data)

        yield Message.Directory, "", base_data

        for num, image_url in enumerate(image_urls, 1):
            data = base_data.copy()
            data["num"] = num
            data["image_url"] = image_url
            data.update(text.nameext_from_url(image_url))

            yield Message.Url, image_url, data

    def _character_items_from_url(self, character_url, extra_data=None):
        page = self.request(character_url).text

        image_url = self._extract_character_image(page)
        if not image_url:
            self.log.warning("no character image found at %s", character_url)
            return

        data = self._extract_character_metadata(page, character_url)

        if extra_data:
            data.update(extra_data)

        data.update(text.nameext_from_url(image_url))

        yield Message.Directory, "", data
        yield Message.Url, image_url, data

    def _items_from_attack_listing(self, url, section, username_data):
        while url:
            page = self.request(url).text

            for attack_url in self._attack_links(page):
                data = username_data.copy()
                data["section"] = section

                try:
                    yield from self._attack_items_from_url(attack_url, data)
                except Exception as exc:
                    self.log.warning("skipping %s: %s", attack_url, exc)

            url = self._next_page(page)

    def _items_from_character_listing(self, url, username_data):
        while url:
            page = self.request(url).text

            for character_url in self._character_links(page):
                data = username_data.copy()
                data["section"] = "characters"

                try:
                    yield from self._character_items_from_url(character_url, data)
                except Exception as exc:
                    self.log.warning("skipping %s: %s", character_url, exc)

            url = self._next_page(page)


class ArtfightAttackExtractor(ArtfightExtractor):
    subcategory = "attack"
    directory_fmt = ("{category}", "{artist}")
    filename_fmt = "{id}_{num}_{title}.{extension}"
    archive_fmt = "{id}_{num}"
    pattern = r"(?:https?://)?(?:www\.)?artfight\.net/attack/(\d+)(?:[./][^/?#]+)?/?(?:\?.*)?$"
    example = "https://artfight.net/attack/9229969.misty"

    def __init__(self, match):
        super().__init__(match)
        self._init_url(match)

    def items(self):
        yield from self._attack_items_from_url(self.page_url)


class ArtfightCharacterExtractor(ArtfightExtractor):
    subcategory = "character"
    directory_fmt = ("{category}", "{artist}", "characters")
    filename_fmt = "{id}_{title}.{extension}"
    archive_fmt = "character_{id}"
    pattern = r"(?:https?://)?(?:www\.)?artfight\.net/character/(\d+)(?:[./][^/?#]+)?/?(?:\?.*)?$"
    example = "https://artfight.net/character/953920.zabba"

    def __init__(self, match):
        super().__init__(match)
        self._init_url(match)

    def items(self):
        yield from self._character_items_from_url(self.page_url)


class ArtfightUserExtractor(ArtfightExtractor):
    subcategory = "user"
    directory_fmt = ("{category}", "{username}", "{section}")
    filename_fmt = "{id}_{num}_{title}.{extension}"
    pattern = r"(?:https?://)?(?:www\.)?artfight\.net/~([^/?#]+)(?:/?(?:\?.*)?)?$"
    example = "https://artfight.net/~%EB%B0%94%EB%B3%B4"

    def __init__(self, match):
        super().__init__(match)
        self._init_user(match)

    def items(self):
        data = {
            "username": self.username,
            "username_url": self.username_url,
        }

        section_urls = {
            "attacks": "{}/~{}/attacks".format(self.root, self.username_url),
            "defenses": "{}/~{}/defenses".format(self.root, self.username_url),
            "characters": "{}/~{}/characters".format(self.root, self.username_url),
        }

        yield from self._items_from_attack_listing(
            section_urls["attacks"],
            "attacks",
            data,
        )
        yield from self._items_from_attack_listing(
            section_urls["defenses"],
            "defenses",
            data,
        )
        yield from self._items_from_character_listing(
            section_urls["characters"],
            data,
        )


class ArtfightUserAttackListingExtractor(ArtfightExtractor):
    filename_fmt = "{id}_{num}_{title}.{extension}"

    def __init__(self, match):
        super().__init__(match)
        self._init_user(match)

    def items(self):
        data = {
            "username": self.username,
            "username_url": self.username_url,
        }

        yield from self._items_from_attack_listing(
            self.page_url,
            self.section,
            data,
        )


class ArtfightUserAttacksExtractor(ArtfightUserAttackListingExtractor):
    subcategory = "user-attacks"
    section = "attacks"
    directory_fmt = ("{category}", "{username}", "attacks")
    pattern = r"(?:https?://)?(?:www\.)?artfight\.net/~([^/?#]+)/attacks(?:\?page=\d+)?/?$"
    example = "https://artfight.net/~%EB%B0%94%EB%B3%B4/attacks"


class ArtfightUserDefensesExtractor(ArtfightUserAttackListingExtractor):
    subcategory = "user-defenses"
    section = "defenses"
    directory_fmt = ("{category}", "{username}", "defenses")
    pattern = r"(?:https?://)?(?:www\.)?artfight\.net/~([^/?#]+)/defenses(?:\?page=\d+)?/?$"
    example = "https://artfight.net/~%EB%B0%94%EB%B3%B4/defenses"


class ArtfightUserCharactersExtractor(ArtfightExtractor):
    subcategory = "user-characters"
    directory_fmt = ("{category}", "{username}", "characters")
    filename_fmt = "{id}_{num}_{title}.{extension}"
    pattern = r"(?:https?://)?(?:www\.)?artfight\.net/~([^/?#]+)/characters(?:\?page=\d+)?/?$"
    example = "https://artfight.net/~%EB%B0%94%EB%B3%B4/characters"

    def __init__(self, match):
        super().__init__(match)
        self._init_user(match)

    def items(self):
        data = {
            "username": self.username,
            "username_url": self.username_url,
        }

        yield from self._items_from_character_listing(self.page_url, data)

class ArtfightArtAssetsExtractor(ArtfightExtractor):
    subcategory = "art-assets"
    directory_fmt = ("{category}", "art-assets")
    filename_fmt = "{num}_{filename}.{extension}"
    archive_fmt = "art_assets_{filename}"
    pattern = r"(?:https?://)?(?:www\.)?artfight\.net/info/art-assets/?(?:\?.*)?$"
    example = "https://artfight.net/info/art-assets"

    def __init__(self, match):
        super().__init__(match)
        self._init_url(match)

    def items(self):
        page = self.request(self.page_url).text

        title = text.extr(page, "<title>", "</title>")
        title = text.unescape(title.strip()) if title else "Art Assets"

        urls = re.findall(r'<img[^>]+src=["\']([^"\']+)["\']', page)
        urls = (self._absolute_url(url) for url in urls)

        image_urls = [
            url for url in self._dedupe(urls)
            if self._is_artwork_image(url)
        ]

        data = {
            "title": title,
            "page_url": self.page_url,
            "count": len(image_urls),
        }

        yield Message.Directory, "", data

        for num, image_url in enumerate(image_urls, 1):
            item = data.copy()
            item["num"] = num
            item["image_url"] = image_url
            item.update(text.nameext_from_url(image_url))

            yield Message.Url, image_url, item
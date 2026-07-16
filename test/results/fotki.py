# -*- coding: utf-8 -*-

# This program is free software; you can redistribute it and/or modify
# it under the terms of the GNU General Public License version 2 as
# published by the Free Software Foundation.

"""Test data for public.fotki.com extractors.

Note: FotkiFolderExtractor has a catch-all pattern that matches all
public.fotki.com URLs before FotkiAlbumExtractor.  The test framework
requires extractor.find(url) to return the same class as #class, so
all direct URL tests use FotkiFolderExtractor.  FotkiAlbumExtractor is
exercised indirectly when the folder extractor yields Message.Queue
with _extractor=FotkiAlbumExtractor, which the test framework verifies.
"""

gallery_dl = __import__("gallery_dl.extractor.fotki")
fotki = getattr(gallery_dl.extractor, "fotki")


__tests__ = (
    # Folder page — yields Queue items for each child sub-album
    {
        "#url": "https://public.fotki.com/kostic/world_trade_center/windows_on_the_world-4/",
        "#category": ("", "fotki", "folder"),
        "#class": fotki.FotkiFolderExtractor,
        "#count": 13,
    },
    # Single album page — yields Queue redirect to FotkiAlbumExtractor
    {
        "#url": "https://public.fotki.com/kostic/world_trade_center/windows_on_the_world-4/view_from_restauran-1/",
        "#category": ("", "fotki", "folder"),
        "#class": fotki.FotkiFolderExtractor,
    },
    # Image page URL — matches FotkiFolderExtractor pattern
    {
        "#url": "https://public.fotki.com/kostic/world_trade_center/windows_on_the_world-4/view_from_restauran-1/dscn7021.html",
        "#category": ("", "fotki", "folder"),
        "#class": fotki.FotkiFolderExtractor,
    },
    # User root page
    {
        "#url": "https://public.fotki.com/kostic/",
        "#category": ("", "fotki", "folder"),
        "#class": fotki.FotkiFolderExtractor,
    },
)

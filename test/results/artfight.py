# -*- coding: utf-8 -*-

# This program is free software; you can redistribute it and/or modify
# it under the terms of the GNU General Public License version 2 as
# published by the Free Software Foundation.

from gallery_dl.extractor import artfight


__tests__ = (
{
    "#url"     : "https://artfight.net/info/art-assets",
    "#category": ("", "artfight", "art-assets"),
    "#class"   : artfight.ArtfightArtAssetsExtractor,
    "#pattern" : r"https?://.+\.(?:jpg|jpeg|png|gif|webp)(?:\?.*)?",
    "#count"   : ">= 50",
    "title"   : "Art Fight -  Official Art Fight Art & Assets",
    "num"     : int,
    "filename": str,
    "extension": str,
},

{
    "#url"     : "https://artfight.net/attack/10970055.goobert",
    "#comment" : "requires authentication",
    "#category": ("", "artfight", "attack"),
    "#class"   : artfight.ArtfightAttackExtractor,
},

{
    "#url"     : "https://artfight.net/character/953920.zabba",
    "#comment" : "requires authentication",
    "#category": ("", "artfight", "character"),
    "#class"   : artfight.ArtfightCharacterExtractor,
},

{
    "#url"     : "https://artfight.net/~%EB%B0%94%EB%B3%B4",
    "#comment" : "requires authentication",
    "#category": ("", "artfight", "user"),
    "#class"   : artfight.ArtfightUserExtractor,
},

{
    "#url"     : "https://artfight.net/~%EB%B0%94%EB%B3%B4/attacks",
    "#comment" : "requires authentication",
    "#category": ("", "artfight", "user-attacks"),
    "#class"   : artfight.ArtfightUserAttacksExtractor,
},

{
    "#url"     : "https://artfight.net/~%EB%B0%94%EB%B3%B4/defenses",
    "#comment" : "requires authentication",
    "#category": ("", "artfight", "user-defenses"),
    "#class"   : artfight.ArtfightUserDefensesExtractor,
},

{
    "#url"     : "https://artfight.net/~%EB%B0%94%EB%B3%B4/characters",
    "#comment" : "requires authentication",
    "#category": ("", "artfight", "user-characters"),
    "#class"   : artfight.ArtfightUserCharactersExtractor,
},
)
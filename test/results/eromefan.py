# -*- coding: utf-8 -*-

# This program is free software; you can redistribute it and/or modify
# it under the terms of the GNU General Public License version 2 as
# published by the Free Software Foundation.

from gallery_dl.extractor import eromefan


__tests__ = (
{
    "#url"     : "https://erome.fan/a/00024320031998744",
    "#comment" : "multi-image album",
    "#category": ("", "eromefan", "album"),
    "#class"   : eromefan.EromefanAlbumExtractor,
    "#pattern" : r"https://cdn\.erome\.fan/wp-content/uploads/2025/03/\w[\w-]*\.(?:jpe?g|png)",
    "#count"   : 8,

    "album_id": "00024320031998744",
    "count"   : 8,
    "num"     : range(1, 8),
    "title"   : "Do you think my Ex GF was lucky?🤷‍♂️🪤",
    "user"    : "21CMATT",
    "date"    : "dt:2025-03-02 20:00:43",
    "tags"    : list,
},

{
    "#url"     : "https://erome.fan/a/38290923115521225",
    "#comment" : "mixed images + video",
    "#category": ("", "eromefan", "album"),
    "#class"   : eromefan.EromefanAlbumExtractor,
    "#pattern" : r"https://(?:cdn\.erome\.fan|v\d+\.erome\.tel)/.+\.(?:jpe?g|mp4)",
    "#count"   : 3,

    "album_id": "38290923115521225",
    "count"   : 3,
    "title"   : "Esposa foi confiar no corno e foi vazada",
    "user"    : "Erome_cornos",
    "date"    : "dt:2025-11-29 23:38:09",
},

{
    "#url"     : "https://erome.fan/a/01212507077554229",
    "#comment" : "single video album",
    "#category": ("", "eromefan", "album"),
    "#class"   : eromefan.EromefanAlbumExtractor,
    "#pattern" : r"https://(?:cdn\.erome\.fan|v\d+\.erome\.tel)/.+\.mp4",
    "#count"   : 1,

    "album_id": "01212507077554229",
    "count"   : 1,
    "num"     : 1,
    "title"   : "Lesbian",
    "user"    : "OnlyFansLover1983",
},

{
    "#url"     : "https://erome.fan/a/category/OnlyFansLover1983",
    "#category": ("", "eromefan", "user"),
    "#class"   : eromefan.EromefanUserExtractor,
    "#pattern" : eromefan.EromefanAlbumExtractor.pattern,
    "#range"   : "1-10",
    "#count"   : 10,
},

{
    "#url"     : "https://erome.fan/?s=cute",
    "#category": ("", "eromefan", "search"),
    "#class"   : eromefan.EromefanSearchExtractor,
    "#pattern" : eromefan.EromefanAlbumExtractor.pattern,
    "#range"   : "1-10",
    "#count"   : 10,
},

{
    "#url"     : "https://erome.fan/search/erome_porn",
    "#comment" : "/search/QUERY path (no multi-page)",
    "#class"   : eromefan.EromefanSearchExtractor,
    "#pattern" : eromefan.EromefanAlbumExtractor.pattern,
    "#count"   : ">= 1",
},

{
    "#url"     : "https://erome.fan/page/2/?s=cute",
    "#class"   : eromefan.EromefanSearchExtractor,
    "#pattern" : eromefan.EromefanAlbumExtractor.pattern,
    "#range"   : "1-5",
    "#count"   : 5,
},

)

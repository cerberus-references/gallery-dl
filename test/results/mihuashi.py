# -*- coding: utf-8 -*-

# This program is free software; you can redistribute it and/or modify
# it under the terms of the GNU General Public License version 2 as
# published by the Free Software Foundation.

from gallery_dl.extractor import mihuashi


__tests__ = (
{
    "#url"     : "https://www.mihuashi.com/profiles/1735415",
    "#class"   : mihuashi.MihuashiUserExtractor,
},

{
    "#url"     : "https://www.mihuashi.com/users/艾特一下某某人",
    "#class"   : mihuashi.MihuashiUserExtractor,
    "#comment" : "Alternate user URL format with UTF-8 Chinese characters",
},

{
    "#url"     : "https://www.mihuashi.com/users/%E8%89%BE%E7%89%B9%E4%B8%80%E4%B8%8B%E6%9F%90%E6%9F%90%E4%BA%BA",
    "#class"   : mihuashi.MihuashiUserExtractor,
    "#comment" : "Alternate user URL format with URL-encoded Chinese characters",
},

{
    "#url"     : "https://www.mihuashi.com/profiles/4823839",
    "#comment" : "User with no artworks",
    "#class"   : mihuashi.MihuashiUserExtractor,
    "#count"   : 0,
},

{
    "#url"     : "https://www.mihuashi.com/profiles/999999999",
    "#comment" : "Non-existent user",
    "#class"   : mihuashi.MihuashiUserExtractor,
    "#exception": "NotFoundError",
},

{
    "#url"     : "https://www.mihuashi.com/artworks/27092734",
    "#class"   : mihuashi.MihuashiArtworkExtractor,
},

{
    "#url"     : "https://www.mihuashi.com/artworks/999999999",
    "#comment" : "Non-existent artwork",
    "#class"   : mihuashi.MihuashiArtworkExtractor,
    "#exception": "NotFoundError",
},

)

# -*- coding: utf-8 -*-

# This program is free software; you can redistribute it and/or modify
# it under the terms of the GNU General Public License version 2 as
# published by the Free Software Foundation.

from gallery_dl.extractor import myhentaigallery


__tests__ = (
{
    "#url"     : "https://myhentaigallery.com/a/16247",
    "#category": ("", "myhentaigallery", "gallery"),
    "#class"   : myhentaigallery.MyhentaigalleryGalleryExtractor,
    "#pattern" : r"https://(cdn|images)\.myhentaicomics\.com/m\w\w/images/[^/]+/original/\d+\.jpg",

    "artist"    : list,
    "count"     : 11,
    "gallery_id": 16247,
    "group"     : list,
    "parodies"  : list,
    "title"     : "Attack Of The 50ft Woman 1",
    "tags": [
        "Breast Expansion",
        "Vore | Unbirth",
        "Giantess",
    ],
},

{
    "#url"     : "https://myhentaigallery.com/g/16247",
    "#category": ("", "myhentaigallery", "gallery"),
    "#class"   : myhentaigallery.MyhentaigalleryGalleryExtractor,
    "#pattern" : r"https://(cdn|images)\.myhentaicomics\.com/m\w\w/images/[^/]+/original/\d+\.jpg",

    "artist"    : list,
    "count"     : 11,
    "gallery_id": 16247,
    "group"     : list,
    "parodies"  : list,
    "title"     : "Attack Of The 50ft Woman 1",
    "tags": [
        "Breast Expansion",
        "Vore | Unbirth",
        "Giantess",
    ],
},

{
    "#url"     : "https://myhentaigallery.com/gallery/thumbnails/16247",
    "#category": ("", "myhentaigallery", "gallery"),
    "#class"   : myhentaigallery.MyhentaigalleryGalleryExtractor,
},

{
    "#url"     : "https://myhentaigallery.com/gallery/show/16247/1",
    "#category": ("", "myhentaigallery", "gallery"),
    "#class"   : myhentaigallery.MyhentaigalleryGalleryExtractor,
},

{
    "#url"     : "https://myhentaigallery.com/a/artist/514",
    "#class"   : myhentaigallery.MyhentaigalleryTagExtractor,
    "#pattern" : r"https://myhentaigallery\.com/a/\d+",
    "#count"   : ">= 20",
},

{
    "#url"     : "https://myhentaigallery.com/a/artist/8084?sorting=favorite",
    "#class"   : myhentaigallery.MyhentaigalleryTagExtractor,
    "#pattern" : r"https://myhentaigallery\.com/a/\d+",
    "#count"   : ">= 10",
},

{
    "#url"     : "https://myhentaigallery.com/g/group/2",
    "#class"   : myhentaigallery.MyhentaigalleryTagExtractor,
},

{
    "#url"     : "https://myhentaigallery.com/g/parody/8239",
    "#class"   : myhentaigallery.MyhentaigalleryTagExtractor,
},

{
    "#url"     : "https://myhentaigallery.com/g/category/59",
    "#class"   : myhentaigallery.MyhentaigalleryTagExtractor,
},

)

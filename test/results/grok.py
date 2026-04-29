# -*- coding: utf-8 -*-

# This program is free software; you can redistribute it and/or modify
# it under the terms of the GNU General Public License version 2 as
# published by the Free Software Foundation.

from gallery_dl.extractor import grok


__tests__ = (
{
    "#url"     : "https://grok.com/share/c2hhcmQtMi1jb3B5_b7294ff1-2967-4524-bf79-523d9bb03b0e",
    "#category": ("", "grok", "conversation"),
    "#class"   : grok.GrokConversationExtractor,
    "#pattern" : r"https://assets\.grok\.com/users/[0-9a-f-]+/generated/[0-9a-f-]+/image\.jpg",
    "#count"   : 8,

    "share_id"       : "c2hhcmQtMi1jb3B5_b7294ff1-2967-4524-bf79-523d9bb03b0e",
    "conversation_id": "40645a73-850b-4241-b89a-1834443383bc",
    "title"          : "Musk Duck Image Generation",
    "x_user_id"      : str,
    "extension"      : "jpg",
    "media_kind"     : "generated_image",
    "sender"         : r"re:assistant",
    "file_id"        : str,
    "response_id"    : str,
    "response_index" : int,
    "media_index"    : int,
},

{
    "#url"     : "https://grok.com/share/c2hhcmQtMi1jb3B5_b7294ff1-2967-4524-bf79-523d9bb03b0e?rid=59ff4741-3151-4c16-94d6-ef0469cedf42",
    "#comment" : "?rid= filter limits output to a single response",
    "#category": ("", "grok", "conversation"),
    "#class"   : grok.GrokConversationExtractor,
    "#count"   : 2,

    "response_id": "59ff4741-3151-4c16-94d6-ef0469cedf42",
    "media_kind" : "generated_image",
},

{
    "#url"     : "https://grok.com/share/c2hhcmQtMg==_99bbdbbf-fb90-490c-9b5c-8e918c7165a6?rid=599bec99-c3b4-4be6-9d63-5c8c74b1b03e",
    "#comment" : "shared conversation without any media",
    "#category": ("", "grok", "conversation"),
    "#class"   : grok.GrokConversationExtractor,
    "#count"   : 0,
},

{
    "#url"     : "https://grok.com/imagine/post/1b56e16d-6b71-4463-9bae-e3afc41ed310",
    "#category": ("", "grok", "imagine"),
    "#class"   : grok.GrokImagineExtractor,
    "#urls"    : (
        "https://imagine-public.x.ai/imagine-public/share-videos"
        "/1b56e16d-6b71-4463-9bae-e3afc41ed310_hd.mp4",
        "https://imagine-public.x.ai/imagine-public/share-images"
        "/6037bdba-961f-43fd-a530-b4a51abcd950.jpg",
    ),

    # post-level metadata is the same across both yielded files
    "post_id"   : "1b56e16d-6b71-4463-9bae-e3afc41ed310",
    "title"     : "Time lapse",
    "duration"  : 6,
    "user_id"   : str,
    "date"      : "dt:2025-12-07 14:24:54",
},

# extractor pattern only accepts well-formed UUIDs for Imagine posts
{
    "#url"  : "https://grok.com/imagine/post/abc",
    "#class": grok.GrokImagineExtractor,
    "#fail" : True,
},

)

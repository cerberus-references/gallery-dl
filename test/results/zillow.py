# -*- coding: utf-8 -*-

# This program is free software; you can redistribute it and/or modify
# it under the terms of the GNU General Public License version 2 as
# published by the Free Software Foundation.

from gallery_dl.extractor import zillow

__tests__ = (
{
    "#url"     : "https://www.zillow.com/homedetails/142-Robinson-St-Pittsburgh-PA-15213/11412367_zpid/",
    "#category": ("", "zillow", "listing"),
    "#class"   : zillow.ZillowListingExtractor,
    "#count"   : 3,
    "zpid"     : "11412367",
    "address"  : "142 Robinson St",
    "city"     : "Pittsburgh",
    "state"    : "PA",
    "zipcode"  : "15213",
},
{
    "#url"     : "https://www.zillow.com/homedetails/4352-Centre-Ave-Pittsburgh-PA-15213/11407563_zpid/",
    "#category": ("", "zillow", "listing"),
    "#class"   : zillow.ZillowListingExtractor,
    "zpid"     : "11407563",
    "city"     : "Pittsburgh",
    "state"    : "PA",
},
)

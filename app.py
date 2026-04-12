from flask import Flask, render_template, request, jsonify, send_file
from PIL import Image
import numpy as np
import io
import base64
import json
from collections import Counter
import os
import csv
import ssl
import urllib.request
import urllib.error

app = Flask(__name__)


def _fetch_url_bytes(url: str, timeout: int = 120) -> bytes:
    """下载方舟返回的图片 URL。优先使用 certifi 根证书；仍失败可设 ARK_IMAGE_FETCH_SSL_INSECURE=1（仅建议内网/开发）。"""
    req = urllib.request.Request(url, headers={'User-Agent': 'PerlerBeadGenerator/1.0'})
    insecure = os.environ.get('ARK_IMAGE_FETCH_SSL_INSECURE', '').strip().lower() in ('1', 'true', 'yes', 'on')
    if insecure:
        ctx = ssl._create_unverified_context()
        with urllib.request.urlopen(req, timeout=timeout, context=ctx) as r:
            return r.read()
    try:
        import certifi
        ctx = ssl.create_default_context(cafile=certifi.where())
    except Exception:
        ctx = ssl.create_default_context()
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=ctx) as r:
            return r.read()
    except urllib.error.URLError as e:
        if 'CERTIFICATE_VERIFY_FAILED' in str(e) or 'certificate verify failed' in str(e).lower():
            app.logger.warning(
                '下载生成图 URL 时 SSL 校验失败。可设置环境变量 ARK_IMAGE_FETCH_SSL_INSECURE=1 后重启（仅可信网络），'
                '或改用 ARK_IMAGE_RESPONSE_FORMAT=b64_json 避免二次下载。'
            )
        raise

# ============================================================
# 多品牌拼豆色号映射 (数据来源: github.com/maxcleme/beadcolors)
# ============================================================

# Perler (美国) (103 colors)
PERLER_COLORS = [
        {"name": "Evergreen", "hex": "#305545", "code": "80-15179", "brand_code": "80-15179"},
        {"name": "Light Grey", "hex": "#B3BAB8", "code": "80-15181", "brand_code": "80-15181"},
        {"name": "Lavender", "hex": "#AF9FCE", "code": "80-15182", "brand_code": "80-15182"},
        {"name": "Shamrock", "hex": "#008F53", "code": "80-15199", "brand_code": "80-15199"},
        {"name": "Cobalt", "hex": "#0065B1", "code": "80-15200", "brand_code": "80-15200"},
        {"name": "Midnight", "hex": "#2F3C55", "code": "80-15201", "brand_code": "80-15201"},
        {"name": "Robin's Egg", "hex": "#A9CDD5", "code": "80-15202", "brand_code": "80-15202"},
        {"name": "Flamingo", "hex": "#F2AFB7", "code": "80-15203", "brand_code": "80-15203"},
        {"name": "Salmon", "hex": "#E1747A", "code": "80-15204", "brand_code": "80-15204"},
        {"name": "Fawn", "hex": "#C9A385", "code": "80-15205", "brand_code": "80-15205"},
        {"name": "Pewter", "hex": "#94A19D", "code": "80-15206", "brand_code": "80-15206"},
        {"name": "Charcoal", "hex": "#4F595A", "code": "80-15207", "brand_code": "80-15207"},
        {"name": "Toasted Marshmallow", "hex": "#DEDACE", "code": "80-15208", "brand_code": "80-15208"},
        {"name": "Orchid", "hex": "#B1628E", "code": "80-15210", "brand_code": "80-15210"},
        {"name": "Tomato", "hex": "#D14337", "code": "80-15211", "brand_code": "80-15211"},
        {"name": "Spice", "hex": "#D9593A", "code": "80-15212", "brand_code": "80-15212"},
        {"name": "Apricot", "hex": "#F5A168", "code": "80-15213", "brand_code": "80-15213"},
        {"name": "Sherbet", "hex": "#D8E47C", "code": "80-15214", "brand_code": "80-15214"},
        {"name": "Mist", "hex": "#93B0BD", "code": "80-15215", "brand_code": "80-15215"},
        {"name": "Sky", "hex": "#4AC0D8", "code": "80-15216", "brand_code": "80-15216"},
        {"name": "Lagoon", "hex": "#00A4AC", "code": "80-15217", "brand_code": "80-15217"},
        {"name": "Teal", "hex": "#047F8A", "code": "80-15218", "brand_code": "80-15218"},
        {"name": "Fern", "hex": "#7F971A", "code": "80-15219", "brand_code": "80-15219"},
        {"name": "Olive", "hex": "#696E31", "code": "80-15220", "brand_code": "80-15220"},
        {"name": "Cherry", "hex": "#9D2B3A", "code": "80-15961", "brand_code": "80-15961"},
        {"name": "White", "hex": "#EAEFEE", "code": "80-19001", "brand_code": "80-19001"},
        {"name": "Creme", "hex": "#E1E2BB", "code": "80-19002", "brand_code": "80-19002"},
        {"name": "Yellow", "hex": "#E7CE3E", "code": "80-19003", "brand_code": "80-19003"},
        {"name": "Orange", "hex": "#EB7B31", "code": "80-19004", "brand_code": "80-19004"},
        {"name": "Red", "hex": "#B0353C", "code": "80-19005", "brand_code": "80-19005"},
        {"name": "Bubblegum", "hex": "#D8729A", "code": "80-19006", "brand_code": "80-19006"},
        {"name": "Purple", "hex": "#684B86", "code": "80-19007", "brand_code": "80-19007"},
        {"name": "Dark Blue", "hex": "#0E5092", "code": "80-19008", "brand_code": "80-19008"},
        {"name": "Light Blue", "hex": "#278CC9", "code": "80-19009", "brand_code": "80-19009"},
        {"name": "Dark Green", "hex": "#007B4E", "code": "80-19010", "brand_code": "80-19010"},
        {"name": "Light Green", "hex": "#18C7B1", "code": "80-19011", "brand_code": "80-19011"},
        {"name": "Brown", "hex": "#674C44", "code": "80-19012", "brand_code": "80-19012"},
        {"name": "Grey", "hex": "#909497", "code": "80-19017", "brand_code": "80-19017"},
        {"name": "Black", "hex": "#323234", "code": "80-19018", "brand_code": "80-19018"},
        {"name": "Rust", "hex": "#995043", "code": "80-19020", "brand_code": "80-19020"},
        {"name": "Light Brown", "hex": "#936848", "code": "80-19021", "brand_code": "80-19021"},
        {"name": "Peach", "hex": "#E9BFB9", "code": "80-19033", "brand_code": "80-19033"},
        {"name": "Tan", "hex": "#C5AC90", "code": "80-19035", "brand_code": "80-19035"},
        {"name": "Magenta", "hex": "#E04284", "code": "80-19038", "brand_code": "80-19038"},
        {"name": "Pastel Blue", "hex": "#4A9CCF", "code": "80-19052", "brand_code": "80-19052"},
        {"name": "Pastel Green", "hex": "#6DCC94", "code": "80-19053", "brand_code": "80-19053"},
        {"name": "Pastel Lavender", "hex": "#937FBF", "code": "80-19054", "brand_code": "80-19054"},
        {"name": "Pastel Yellow", "hex": "#E9E290", "code": "80-19056", "brand_code": "80-19056"},
        {"name": "Cheddar", "hex": "#FBB146", "code": "80-19057", "brand_code": "80-19057"},
        {"name": "Toothpaste", "hex": "#96D1D4", "code": "80-19058", "brand_code": "80-19058"},
        {"name": "Hot Coral", "hex": "#DD595B", "code": "80-19059", "brand_code": "80-19059"},
        {"name": "Plum", "hex": "#A75D9D", "code": "80-19060", "brand_code": "80-19060"},
        {"name": "Kiwi Lime", "hex": "#69B845", "code": "80-19061", "brand_code": "80-19061"},
        {"name": "Turquoise", "hex": "#0098C5", "code": "80-19062", "brand_code": "80-19062"},
        {"name": "Blush", "hex": "#F99297", "code": "80-19063", "brand_code": "80-19063"},
        {"name": "Periwinkle Blue", "hex": "#6683B7", "code": "80-19070", "brand_code": "80-19070"},
        {"name": "Light Pink", "hex": "#E1BCCE", "code": "80-19079", "brand_code": "80-19079"},
        {"name": "Green", "hex": "#4DAB64", "code": "80-19080", "brand_code": "80-19080"},
        {"name": "Pink", "hex": "#D45496", "code": "80-19083", "brand_code": "80-19083"},
        {"name": "Raspberry", "hex": "#983864", "code": "80-19088", "brand_code": "80-19088"},
        {"name": "Butterscotch", "hex": "#DA9964", "code": "80-19090", "brand_code": "80-19090"},
        {"name": "Parrot Green", "hex": "#009188", "code": "80-19091", "brand_code": "80-19091"},
        {"name": "Dark Grey", "hex": "#585C61", "code": "80-19092", "brand_code": "80-19092"},
        {"name": "Blueberry Creme", "hex": "#85A8E3", "code": "80-19093", "brand_code": "80-19093"},
        {"name": "Cranapple", "hex": "#843947", "code": "80-19096", "brand_code": "80-19096"},
        {"name": "Prickly Pear", "hex": "#BBC938", "code": "80-19097", "brand_code": "80-19097"},
        {"name": "Sand", "hex": "#E5BE9E", "code": "80-19098", "brand_code": "80-19098"},
        {"name": "Mint", "hex": "#B3EED5", "code": "80-15240", "brand_code": "80-15240"},
        {"name": "Sour Apple", "hex": "#A3DE6F", "code": "80-15241", "brand_code": "80-15241"},
        {"name": "Cotton Candy", "hex": "#F479B0", "code": "80-15242", "brand_code": "80-15242"},
        {"name": "Grape", "hex": "#503B9C", "code": "80-15243", "brand_code": "80-15243"},
        {"name": "Rose", "hex": "#D25D72", "code": "80-15244", "brand_code": "80-15244"},
        {"name": "Iris", "hex": "#4E56A3", "code": "80-15245", "brand_code": "80-15245"},
        {"name": "Tangerine", "hex": "#FD5918", "code": "80-15246", "brand_code": "80-15246"},
        {"name": "Forest", "hex": "#005D57", "code": "80-15247", "brand_code": "80-15247"},
        {"name": "Eggplant", "hex": "#6F3255", "code": "80-15248", "brand_code": "80-15248"},
        {"name": "Honey", "hex": "#DA8C2C", "code": "80-15249", "brand_code": "80-15249"},
        {"name": "Gingerbread", "hex": "#7E5446", "code": "80-15250", "brand_code": "80-15250"},
        {"name": "Thistle", "hex": "#8C8CA7", "code": "80-15251", "brand_code": "80-15251"},
        {"name": "Slate Blue", "hex": "#5E6D7B", "code": "80-15252", "brand_code": "80-15252"},
        {"name": "Denim", "hex": "#4C6388", "code": "80-15253", "brand_code": "80-15253"},
        {"name": "Sage", "hex": "#9AA98E", "code": "80-15254", "brand_code": "80-15254"},
        {"name": "Orange Cream", "hex": "#EFB79B", "code": "80-15255", "brand_code": "80-15255"},
        {"name": "Fruit Punch", "hex": "#CA3B65", "code": "80-15256", "brand_code": "80-15256"},
        {"name": "Fuchsia", "hex": "#CB59B9", "code": "80-15257", "brand_code": "80-15257"},
        {"name": "Mulberry", "hex": "#714875", "code": "80-15258", "brand_code": "80-15258"},
        {"name": "Slime", "hex": "#C8C85C", "code": "80-15259", "brand_code": "80-15259"},
        {"name": "Stone", "hex": "#988C8C", "code": "80-15260", "brand_code": "80-15260"},
        {"name": "Dark Spruce", "hex": "#14313B", "code": "80-15261", "brand_code": "80-15261"},
        {"name": "Cocoa", "hex": "#392928", "code": "80-15262", "brand_code": "80-15262"},
        {"name": "Twilight Plum", "hex": "#C685B1", "code": "80-15265", "brand_code": "80-15265"},
        {"name": "Caribbean Sea", "hex": "#6CC8AD", "code": "80-15266", "brand_code": "80-15266"},
        {"name": "Frosted Lilac", "hex": "#CDB7C3", "code": "80-15267", "brand_code": "80-15267"},
        {"name": "Brick", "hex": "#FC9574", "code": "80-15273", "brand_code": "80-15273"},
        {"name": "Rich Butter", "hex": "#F6CA69", "code": "80-15274", "brand_code": "80-15274"},
        {"name": "Peacock", "hex": "#0090AC", "code": "80-15275", "brand_code": "80-15275"},
        {"name": "Carnation Pink", "hex": "#F8C7C9", "code": "80-15276", "brand_code": "80-15276"},
        {"name": "Neon Blue", "hex": "#406AE1", "code": "80-15089", "brand_code": "80-15089"},
        {"name": "Sunflower", "hex": "#DEBA0B", "code": "80-15268", "brand_code": "80-15268"},
        {"name": "Lemon", "hex": "#F6D901", "code": "80-15269", "brand_code": "80-15269"},
        {"name": "Celery", "hex": "#BED4A6", "code": "80-15263", "brand_code": "80-15263"},
        {"name": "Mocha", "hex": "#C8B693", "code": "80-15239", "brand_code": "80-15239"},
        {"name": "Coral", "hex": "#FF9A8B", "code": "80-15272", "brand_code": "80-15272"}
]

# Perler Mini (41 colors)
PERLER_MINI_COLORS = [
        {"name": "Evergreen", "hex": "#305545", "code": "80-15179", "brand_code": "80-15179"},
        {"name": "Light Grey", "hex": "#B3BAB8", "code": "80-15181", "brand_code": "80-15181"},
        {"name": "White", "hex": "#EAEFEE", "code": "80-19001", "brand_code": "80-19001"},
        {"name": "Creme", "hex": "#E1E2BB", "code": "80-19002", "brand_code": "80-19002"},
        {"name": "Yellow", "hex": "#E7CE3E", "code": "80-19003", "brand_code": "80-19003"},
        {"name": "Orange", "hex": "#EB7B31", "code": "80-19004", "brand_code": "80-19004"},
        {"name": "Red", "hex": "#B0353C", "code": "80-19005", "brand_code": "80-19005"},
        {"name": "Bubblegum", "hex": "#D8729A", "code": "80-19006", "brand_code": "80-19006"},
        {"name": "Purple", "hex": "#684B86", "code": "80-19007", "brand_code": "80-19007"},
        {"name": "Dark Blue", "hex": "#0E5092", "code": "80-19008", "brand_code": "80-19008"},
        {"name": "Light Blue", "hex": "#278CC9", "code": "80-19009", "brand_code": "80-19009"},
        {"name": "Light Green", "hex": "#18C7B1", "code": "80-19011", "brand_code": "80-19011"},
        {"name": "Brown", "hex": "#674C44", "code": "80-19012", "brand_code": "80-19012"},
        {"name": "Grey", "hex": "#909497", "code": "80-19017", "brand_code": "80-19017"},
        {"name": "Black", "hex": "#323234", "code": "80-19018", "brand_code": "80-19018"},
        {"name": "Light Brown", "hex": "#936848", "code": "80-19021", "brand_code": "80-19021"},
        {"name": "Peach", "hex": "#E9BFB9", "code": "80-19033", "brand_code": "80-19033"},
        {"name": "Tan", "hex": "#C5AC90", "code": "80-19035", "brand_code": "80-19035"},
        {"name": "Dark Green", "hex": "#007B4E", "code": "80-19010", "brand_code": "80-19010"},
        {"name": "Pastel Blue", "hex": "#4A9CCF", "code": "80-19052", "brand_code": "80-19052"},
        {"name": "Pastel Lavender", "hex": "#937FBF", "code": "80-19054", "brand_code": "80-19054"},
        {"name": "Pastel Yellow", "hex": "#E9E290", "code": "80-19056", "brand_code": "80-19056"},
        {"name": "Cheddar", "hex": "#FBB146", "code": "80-19057", "brand_code": "80-19057"},
        {"name": "Toothpaste", "hex": "#96D1D4", "code": "80-19058", "brand_code": "80-19058"},
        {"name": "Hot Coral", "hex": "#DD595B", "code": "80-19059", "brand_code": "80-19059"},
        {"name": "Plum", "hex": "#A75D9D", "code": "80-19060", "brand_code": "80-19060"},
        {"name": "Kiwi Lime", "hex": "#69B845", "code": "80-19061", "brand_code": "80-19061"},
        {"name": "Turquoise", "hex": "#0098C5", "code": "80-19062", "brand_code": "80-19062"},
        {"name": "Blush", "hex": "#F99297", "code": "80-19063", "brand_code": "80-19063"},
        {"name": "Light Pink", "hex": "#E1BCCE", "code": "80-19079", "brand_code": "80-19079"},
        {"name": "Green", "hex": "#4DAB64", "code": "80-19080", "brand_code": "80-19080"},
        {"name": "Pink", "hex": "#D45496", "code": "80-19083", "brand_code": "80-19083"},
        {"name": "Raspberry", "hex": "#983864", "code": "80-19088", "brand_code": "80-19088"},
        {"name": "Butterscotch", "hex": "#DA9964", "code": "80-19090", "brand_code": "80-19090"},
        {"name": "Parrot Green", "hex": "#009188", "code": "80-19091", "brand_code": "80-19091"},
        {"name": "Dark Grey", "hex": "#585C61", "code": "80-19092", "brand_code": "80-19092"},
        {"name": "Blueberry Creme", "hex": "#85A8E3", "code": "80-19093", "brand_code": "80-19093"},
        {"name": "Cranapple", "hex": "#843947", "code": "80-19096", "brand_code": "80-19096"},
        {"name": "Prickly Pear", "hex": "#BBC938", "code": "80-19097", "brand_code": "80-19097"},
        {"name": "Sand", "hex": "#E5BE9E", "code": "80-19098", "brand_code": "80-19098"},
        {"name": "Toasted Marshmallow", "hex": "#DEDACE", "code": "80-14110", "brand_code": "80-14110"}
]

# Perler Caps (26 colors)
PERLER_CAPS_COLORS = [
        {"name": "Black", "hex": "#323234", "code": "80-16086", "brand_code": "80-16086"},
        {"name": "White", "hex": "#EAEFEE", "code": "80-16087", "brand_code": "80-16087"},
        {"name": "Cotton Candy", "hex": "#F479B0", "code": "80-16088", "brand_code": "80-16088"},
        {"name": "Red", "hex": "#B0353C", "code": "80-16089", "brand_code": "80-16089"},
        {"name": "Magenta", "hex": "#E04284", "code": "80-16090", "brand_code": "80-16090"},
        {"name": "Orange", "hex": "#EB7B31", "code": "80-16091", "brand_code": "80-16091"},
        {"name": "Blush", "hex": "#F99297", "code": "80-16092", "brand_code": "80-16092"},
        {"name": "Cheddar", "hex": "#FBB146", "code": "80-16093", "brand_code": "80-16093"},
        {"name": "Prickly Pear", "hex": "#BBC938", "code": "80-16094", "brand_code": "80-16094"},
        {"name": "Yellow", "hex": "#E7CE3E", "code": "80-16095", "brand_code": "80-16095"},
        {"name": "Kiwi Lime", "hex": "#69B845", "code": "80-16096", "brand_code": "80-16096"},
        {"name": "Shamrock", "hex": "#008F53", "code": "80-16097", "brand_code": "80-16097"},
        {"name": "Lagoon", "hex": "#00A4AC", "code": "80-16098", "brand_code": "80-16098"},
        {"name": "Cobalt", "hex": "#0065B1", "code": "80-16099", "brand_code": "80-16099"},
        {"name": "Toothpaste", "hex": "#96D1D4", "code": "80-16100", "brand_code": "80-16100"},
        {"name": "Blueberry Creme", "hex": "#85A8E3", "code": "80-16101", "brand_code": "80-16101"},
        {"name": "Purple", "hex": "#684B86", "code": "80-16102", "brand_code": "80-16102"},
        {"name": "Plum", "hex": "#A75D9D", "code": "80-16103", "brand_code": "80-16103"},
        {"name": "Rust", "hex": "#995043", "code": "80-16104", "brand_code": "80-16104"},
        {"name": "Brown", "hex": "#674C44", "code": "80-16105", "brand_code": "80-16105"},
        {"name": "Light Brown", "hex": "#936848", "code": "80-16106", "brand_code": "80-16106"},
        {"name": "Tan", "hex": "#C5AC90", "code": "80-16107", "brand_code": "80-16107"},
        {"name": "Sand", "hex": "#E5BE9E", "code": "80-16108", "brand_code": "80-16108"},
        {"name": "Light Gray", "hex": "#B3BAB8", "code": "80-16109", "brand_code": "80-16109"},
        {"name": "Gray", "hex": "#909497", "code": "80-16110", "brand_code": "80-16110"},
        {"name": "Dark Gray", "hex": "#585C61", "code": "80-16111", "brand_code": "80-16111"}
]

# Hama Midi (丹麦) (92 colors)
HAMA_COLORS = [
        {"name": "White", "hex": "#E5ECF1", "code": "H01", "brand_code": "H01"},
        {"name": "Cream", "hex": "#E4E4C5", "code": "H02", "brand_code": "H02"},
        {"name": "Yellow", "hex": "#E9C704", "code": "H03", "brand_code": "H03"},
        {"name": "Orange", "hex": "#D14803", "code": "H04", "brand_code": "H04"},
        {"name": "Red", "hex": "#B4060E", "code": "H05", "brand_code": "H05"},
        {"name": "Pink", "hex": "#EA8AA5", "code": "H06", "brand_code": "H06"},
        {"name": "Purple", "hex": "#712297", "code": "H07", "brand_code": "H07"},
        {"name": "Blue", "hex": "#0239A3", "code": "H08", "brand_code": "H08"},
        {"name": "Light Blue", "hex": "#025BC3", "code": "H09", "brand_code": "H09"},
        {"name": "Green", "hex": "#027643", "code": "H10", "brand_code": "H10"},
        {"name": "Light Green", "hex": "#19CDA7", "code": "H11", "brand_code": "H11"},
        {"name": "Brown", "hex": "#3E271A", "code": "H12", "brand_code": "H12"},
        {"name": "Transparent Red", "hex": "#C02435", "code": "H13", "brand_code": "H13"},
        {"name": "Transparent Yellow", "hex": "#E4AA32", "code": "H14", "brand_code": "H14"},
        {"name": "Transparent Green", "hex": "#37B876", "code": "H16", "brand_code": "H16"},
        {"name": "Grey", "hex": "#838F98", "code": "H17", "brand_code": "H17"},
        {"name": "Black", "hex": "#141315", "code": "H18", "brand_code": "H18"},
        {"name": "Clear", "hex": "#D8D2CE", "code": "H19", "brand_code": "H19"},
        {"name": "Reddish Brown", "hex": "#8D2A0F", "code": "H20", "brand_code": "H20"},
        {"name": "Light Brown", "hex": "#BE6C21", "code": "H21", "brand_code": "H21"},
        {"name": "Dark Red", "hex": "#91020A", "code": "H22", "brand_code": "H22"},
        {"name": "Translucent Purple", "hex": "#683E9A", "code": "H24", "brand_code": "H24"},
        {"name": "Translucent Brown", "hex": "#87593D", "code": "H25", "brand_code": "H25"},
        {"name": "Matt Rose", "hex": "#E8A498", "code": "H26", "brand_code": "H26"},
        {"name": "Beige", "hex": "#DCB18E", "code": "H27", "brand_code": "H27"},
        {"name": "Dark Green", "hex": "#1E2C1C", "code": "H28", "brand_code": "H28"},
        {"name": "Claret", "hex": "#BF0142", "code": "H29", "brand_code": "H29"},
        {"name": "Burgundy", "hex": "#4E0C1B", "code": "H30", "brand_code": "H30"},
        {"name": "Turquoise", "hex": "#489AB9", "code": "H31", "brand_code": "H31"},
        {"name": "Neon Fuchsia", "hex": "#FF208D", "code": "H32", "brand_code": "H32"},
        {"name": "Cerise", "hex": "#FF3956", "code": "H33", "brand_code": "H33"},
        {"name": "Neon Yellow", "hex": "#E5EF13", "code": "H34", "brand_code": "H34"},
        {"name": "Neon Red", "hex": "#FF2833", "code": "H35", "brand_code": "H35"},
        {"name": "Neon Blue", "hex": "#2353B0", "code": "H36", "brand_code": "H36"},
        {"name": "Neon Green", "hex": "#06B73C", "code": "H37", "brand_code": "H37"},
        {"name": "Neon Orange", "hex": "#FD8600", "code": "H38", "brand_code": "H38"},
        {"name": "Fluorescent Yellow", "hex": "#F1F21C", "code": "H39", "brand_code": "H39"},
        {"name": "Fluorescent Orange", "hex": "#FE630B", "code": "H40", "brand_code": "H40"},
        {"name": "Fluorescent Blue", "hex": "#2659B2", "code": "H41", "brand_code": "H41"},
        {"name": "Fluorescent Green", "hex": "#0CBD51", "code": "H42", "brand_code": "H42"},
        {"name": "Pastel Yellow", "hex": "#E7E45A", "code": "H43", "brand_code": "H43"},
        {"name": "Pastel Red", "hex": "#F96160", "code": "H44", "brand_code": "H44"},
        {"name": "Pastel Purple", "hex": "#8E69CD", "code": "H45", "brand_code": "H45"},
        {"name": "Pastel Blue", "hex": "#51AEE4", "code": "H46", "brand_code": "H46"},
        {"name": "Pastel Green", "hex": "#80DF96", "code": "H47", "brand_code": "H47"},
        {"name": "Pastel Pink", "hex": "#D67AD1", "code": "H48", "brand_code": "H48"},
        {"name": "Azure", "hex": "#0FACD1", "code": "H49", "brand_code": "H49"},
        {"name": "Teddybear Brown", "hex": "#F0981E", "code": "H60", "brand_code": "H60"},
        {"name": "Light Grey", "hex": "#A5B3C0", "code": "H70", "brand_code": "H70"},
        {"name": "Dark Grey", "hex": "#445059", "code": "H71", "brand_code": "H71"},
        {"name": "Tan", "hex": "#B78C6D", "code": "H75", "brand_code": "H75"},
        {"name": "Nougat", "hex": "#8A5937", "code": "H76", "brand_code": "H76"},
        {"name": "Cloudy White", "hex": "#CED1C8", "code": "H77", "brand_code": "H77"},
        {"name": "Light Peach", "hex": "#F7C1AA", "code": "H78", "brand_code": "H78"},
        {"name": "Apricot", "hex": "#F87633", "code": "H79", "brand_code": "H79"},
        {"name": "Plum", "hex": "#91175A", "code": "H82", "brand_code": "H82"},
        {"name": "Petrol Blue", "hex": "#037A9F", "code": "H83", "brand_code": "H83"},
        {"name": "Olive Green", "hex": "#687836", "code": "H84", "brand_code": "H84"},
        {"name": "Pastel Rose", "hex": "#DD9BA3", "code": "H95", "brand_code": "H95"},
        {"name": "Pastel Lilac", "hex": "#B491AD", "code": "H96", "brand_code": "H96"},
        {"name": "Pastel Ice Blue", "hex": "#8AAFC2", "code": "H97", "brand_code": "H97"},
        {"name": "Pastel Mint", "hex": "#94CCA4", "code": "H98", "brand_code": "H98"},
        {"name": "Transparent Blue", "hex": "#487ED5", "code": "H15", "brand_code": "H15"},
        {"name": "Green (Glow in the Dark)", "hex": "#FAF8ED", "code": "H55", "brand_code": "H55"},
        {"name": "Red (Glow in the Dark)", "hex": "#EDBF9F", "code": "H56", "brand_code": "H56"},
        {"name": "Blue (Glow in the Dark)", "hex": "#C4D0E3", "code": "H57", "brand_code": "H57"},
        {"name": "Gold", "hex": "#D99350", "code": "H61", "brand_code": "H61"},
        {"name": "Silver", "hex": "#48474A", "code": "H62", "brand_code": "H62"},
        {"name": "Bronze", "hex": "#42312F", "code": "H63", "brand_code": "H63"},
        {"name": "Pearl", "hex": "#EFEBE4", "code": "H64", "brand_code": "H64"},
        {"name": "Translucent Pink", "hex": "#F097B0", "code": "H72", "brand_code": "H72"},
        {"name": "Translucent Aqua", "hex": "#59AEF5", "code": "H73", "brand_code": "H73"},
        {"name": "Translucent Lilac", "hex": "#5B55BD", "code": "H74", "brand_code": "H74"},
        {"name": "Eucalyptus", "hex": "#A9C39B", "code": "H101", "brand_code": "H101"},
        {"name": "Forest Green", "hex": "#356B2D", "code": "H102", "brand_code": "H102"},
        {"name": "Light Yellow", "hex": "#FFE660", "code": "H103", "brand_code": "H103"},
        {"name": "Lime", "hex": "#BCD122", "code": "H104", "brand_code": "H104"},
        {"name": "Light Apricot", "hex": "#FFAC78", "code": "H105", "brand_code": "H105"},
        {"name": "Light Lavender", "hex": "#CCC5ED", "code": "H106", "brand_code": "H106"},
        {"name": "Lavender", "hex": "#6A87C1", "code": "H107", "brand_code": "H107"},
        {"name": "Aubergine", "hex": "#2A2536", "code": "H108", "brand_code": "H108"},
        {"name": "Cloudy Grey", "hex": "#8A847F", "code": "H109", "brand_code": "H109"},
        {"name": "Matcha", "hex": "#838956", "code": "H110", "brand_code": "H110"},
        {"name": "Dark Blush", "hex": "#835854", "code": "H111", "brand_code": "H111"},
        {"name": "Blush", "hex": "#AD8A82", "code": "H112", "brand_code": "H112"},
        {"name": "Aqua", "hex": "#5F887B", "code": "H113", "brand_code": "H113"},
        {"name": "Cherry Red", "hex": "#9A2C31", "code": "H114", "brand_code": "H114"},
        {"name": "Bright Green", "hex": "#6E975F", "code": "H115", "brand_code": "H115"},
        {"name": "Midnight Blue", "hex": "#222838", "code": "H116", "brand_code": "H116"},
        {"name": "Taupe Grey", "hex": "#777169", "code": "H117", "brand_code": "H117"},
        {"name": "Maroon Red", "hex": "#612932", "code": "H118", "brand_code": "H118"},
        {"name": "Sky Blue", "hex": "#4167B4", "code": "H119", "brand_code": "H119"}
]

# Hama Mini (78 colors)
HAMA_MINI_COLORS = [
        {"name": "White", "hex": "#E5ECF1", "code": "H01", "brand_code": "H01"},
        {"name": "Cream", "hex": "#E4E4C5", "code": "H02", "brand_code": "H02"},
        {"name": "Yellow", "hex": "#E9C704", "code": "H03", "brand_code": "H03"},
        {"name": "Orange", "hex": "#D14803", "code": "H04", "brand_code": "H04"},
        {"name": "Red", "hex": "#B4060E", "code": "H05", "brand_code": "H05"},
        {"name": "Pink", "hex": "#EA8AA5", "code": "H06", "brand_code": "H06"},
        {"name": "Purple", "hex": "#712297", "code": "H07", "brand_code": "H07"},
        {"name": "Blue", "hex": "#0239A3", "code": "H08", "brand_code": "H08"},
        {"name": "Light Blue", "hex": "#025BC3", "code": "H09", "brand_code": "H09"},
        {"name": "Green", "hex": "#027643", "code": "H10", "brand_code": "H10"},
        {"name": "Light Green", "hex": "#19CDA7", "code": "H11", "brand_code": "H11"},
        {"name": "Brown", "hex": "#3E271A", "code": "H12", "brand_code": "H12"},
        {"name": "Transparent Red", "hex": "#C02435", "code": "H13", "brand_code": "H13"},
        {"name": "Transparent Yellow", "hex": "#E4AA32", "code": "H14", "brand_code": "H14"},
        {"name": "Transparent Blue", "hex": "#487ED5", "code": "H15", "brand_code": "H15"},
        {"name": "Transparent Green", "hex": "#37B876", "code": "H16", "brand_code": "H16"},
        {"name": "Grey", "hex": "#838F98", "code": "H17", "brand_code": "H17"},
        {"name": "Black", "hex": "#141315", "code": "H18", "brand_code": "H18"},
        {"name": "Clear", "hex": "#D8D2CE", "code": "H19", "brand_code": "H19"},
        {"name": "Reddish Brown", "hex": "#8D2A0F", "code": "H20", "brand_code": "H20"},
        {"name": "Light Brown", "hex": "#BE6C21", "code": "H21", "brand_code": "H21"},
        {"name": "Dark Red", "hex": "#91020A", "code": "H22", "brand_code": "H22"},
        {"name": "Translucent Purple", "hex": "#683E9A", "code": "H24", "brand_code": "H24"},
        {"name": "Matt Rose", "hex": "#E8A498", "code": "H26", "brand_code": "H26"},
        {"name": "Beige", "hex": "#DCB18E", "code": "H27", "brand_code": "H27"},
        {"name": "Dark Green", "hex": "#1E2C1C", "code": "H28", "brand_code": "H28"},
        {"name": "Claret", "hex": "#BF0142", "code": "H29", "brand_code": "H29"},
        {"name": "Burgundy", "hex": "#4E0C1B", "code": "H30", "brand_code": "H30"},
        {"name": "Turquoise", "hex": "#489AB9", "code": "H31", "brand_code": "H31"},
        {"name": "Neon Fuchsia", "hex": "#FF208D", "code": "H32", "brand_code": "H32"},
        {"name": "Cerise", "hex": "#FF3956", "code": "H33", "brand_code": "H33"},
        {"name": "Neon Yellow", "hex": "#E5EF13", "code": "H34", "brand_code": "H34"},
        {"name": "Neon Red", "hex": "#FF2833", "code": "H35", "brand_code": "H35"},
        {"name": "Neon Blue", "hex": "#2353B0", "code": "H36", "brand_code": "H36"},
        {"name": "Neon Green", "hex": "#06B73C", "code": "H37", "brand_code": "H37"},
        {"name": "Neon Orange", "hex": "#FD8600", "code": "H38", "brand_code": "H38"},
        {"name": "Fluorescent Green", "hex": "#0CBD51", "code": "H42", "brand_code": "H42"},
        {"name": "Pastel Yellow", "hex": "#E7E45A", "code": "H43", "brand_code": "H43"},
        {"name": "Pastel Red", "hex": "#F96160", "code": "H44", "brand_code": "H44"},
        {"name": "Pastel Purple", "hex": "#8E69CD", "code": "H45", "brand_code": "H45"},
        {"name": "Pastel Blue", "hex": "#51AEE4", "code": "H46", "brand_code": "H46"},
        {"name": "Pastel Green", "hex": "#80DF96", "code": "H47", "brand_code": "H47"},
        {"name": "Pastel Pink", "hex": "#D67AD1", "code": "H48", "brand_code": "H48"},
        {"name": "Azure", "hex": "#0FACD1", "code": "H49", "brand_code": "H49"},
        {"name": "Teddybear Brown", "hex": "#F0981E", "code": "H60", "brand_code": "H60"},
        {"name": "Light Grey", "hex": "#A5B3C0", "code": "H70", "brand_code": "H70"},
        {"name": "Dark Grey", "hex": "#445059", "code": "H71", "brand_code": "H71"},
        {"name": "Tan", "hex": "#B78C6D", "code": "H75", "brand_code": "H75"},
        {"name": "Nougat", "hex": "#8A5937", "code": "H76", "brand_code": "H76"},
        {"name": "Cloudy White", "hex": "#CED1C8", "code": "H77", "brand_code": "H77"},
        {"name": "Light Peach", "hex": "#F7C1AA", "code": "H78", "brand_code": "H78"},
        {"name": "Apricot", "hex": "#F87633", "code": "H79", "brand_code": "H79"},
        {"name": "Plum", "hex": "#91175A", "code": "H82", "brand_code": "H82"},
        {"name": "Petrol Blue", "hex": "#037A9F", "code": "H83", "brand_code": "H83"},
        {"name": "Olive Green", "hex": "#687836", "code": "H84", "brand_code": "H84"},
        {"name": "Pastel Rose", "hex": "#DD9BA3", "code": "H95", "brand_code": "H95"},
        {"name": "Pastel Lilac", "hex": "#B491AD", "code": "H96", "brand_code": "H96"},
        {"name": "Pastel Ice Blue", "hex": "#8AAFC2", "code": "H97", "brand_code": "H97"},
        {"name": "Pastel Mint", "hex": "#94CCA4", "code": "H98", "brand_code": "H98"},
        {"name": "Eucalyptus", "hex": "#A9C39B", "code": "H101", "brand_code": "H101"},
        {"name": "Forest Green", "hex": "#356B2D", "code": "H102", "brand_code": "H102"},
        {"name": "Light Yellow", "hex": "#FFE660", "code": "H103", "brand_code": "H103"},
        {"name": "Lime", "hex": "#BCD122", "code": "H104", "brand_code": "H104"},
        {"name": "Light Apricot", "hex": "#FFAC78", "code": "H105", "brand_code": "H105"},
        {"name": "Light Lavender", "hex": "#CCC5ED", "code": "H106", "brand_code": "H106"},
        {"name": "Lavender", "hex": "#6A87C1", "code": "H107", "brand_code": "H107"},
        {"name": "Aubergine", "hex": "#2A2536", "code": "H108", "brand_code": "H108"},
        {"name": "Cloudy Grey", "hex": "#8A847F", "code": "H109", "brand_code": "H109"},
        {"name": "Matcha", "hex": "#838956", "code": "H110", "brand_code": "H110"},
        {"name": "Dark Blush", "hex": "#835854", "code": "H111", "brand_code": "H111"},
        {"name": "Blush", "hex": "#AD8A82", "code": "H112", "brand_code": "H112"},
        {"name": "Aqua", "hex": "#5F887B", "code": "H113", "brand_code": "H113"},
        {"name": "Cherry Red", "hex": "#9A2C31", "code": "H114", "brand_code": "H114"},
        {"name": "Bright Green", "hex": "#6E975F", "code": "H115", "brand_code": "H115"},
        {"name": "Midnight Blue", "hex": "#222838", "code": "H116", "brand_code": "H116"},
        {"name": "Taupe Grey", "hex": "#777169", "code": "H117", "brand_code": "H117"},
        {"name": "Maroon Red", "hex": "#612932", "code": "H118", "brand_code": "H118"},
        {"name": "Sky Blue", "hex": "#4167B4", "code": "H119", "brand_code": "H119"}
]

# Hama Maxi (25 colors)
HAMA_MAXI_COLORS = [
        {"name": "White", "hex": "#E5ECF1", "code": "H01", "brand_code": "H01"},
        {"name": "Yellow", "hex": "#E9C704", "code": "H03", "brand_code": "H03"},
        {"name": "Red", "hex": "#B4060E", "code": "H05", "brand_code": "H05"},
        {"name": "Purple", "hex": "#712297", "code": "H07", "brand_code": "H07"},
        {"name": "Light Blue", "hex": "#025BC3", "code": "H09", "brand_code": "H09"},
        {"name": "Green", "hex": "#027643", "code": "H10", "brand_code": "H10"},
        {"name": "Grey", "hex": "#838F98", "code": "H17", "brand_code": "H17"},
        {"name": "Black", "hex": "#141315", "code": "H18", "brand_code": "H18"},
        {"name": "Reddish Brown", "hex": "#8D2A0F", "code": "H20", "brand_code": "H20"},
        {"name": "Matt Rose", "hex": "#E8A498", "code": "H26", "brand_code": "H26"},
        {"name": "Neon Fuchsia", "hex": "#FF208D", "code": "H32", "brand_code": "H32"},
        {"name": "Neon Yellow", "hex": "#E5EF13", "code": "H34", "brand_code": "H34"},
        {"name": "Neon Red", "hex": "#FF2833", "code": "H35", "brand_code": "H35"},
        {"name": "Neon Blue", "hex": "#2353B0", "code": "H36", "brand_code": "H36"},
        {"name": "Neon Green", "hex": "#06B73C", "code": "H37", "brand_code": "H37"},
        {"name": "Neon Orange", "hex": "#FD8600", "code": "H38", "brand_code": "H38"},
        {"name": "Pastel Yellow", "hex": "#E7E45A", "code": "H43", "brand_code": "H43"},
        {"name": "Pastel Red", "hex": "#F96160", "code": "H44", "brand_code": "H44"},
        {"name": "Pastel Purple", "hex": "#8E69CD", "code": "H45", "brand_code": "H45"},
        {"name": "Pastel Blue", "hex": "#51AEE4", "code": "H46", "brand_code": "H46"},
        {"name": "Pastel Green", "hex": "#80DF96", "code": "H47", "brand_code": "H47"},
        {"name": "Pastel Pink", "hex": "#D67AD1", "code": "H48", "brand_code": "H48"},
        {"name": "Teddybear Brown", "hex": "#F0981E", "code": "H60", "brand_code": "H60"},
        {"name": "Light Grey", "hex": "#A5B3C0", "code": "H70", "brand_code": "H70"},
        {"name": "Apricot", "hex": "#F87633", "code": "H79", "brand_code": "H79"}
]

# Artkal A-2.6mm (145 colors)
ARTKAL_A_COLORS = [
        {"name": "White", "hex": "#EAEEF3", "code": "A01", "brand_code": "A01"},
        {"name": "Black", "hex": "#292A2B", "code": "A02", "brand_code": "A02"},
        {"name": "Tangerine", "hex": "#FFA630", "code": "A03", "brand_code": "A03"},
        {"name": "Yellow Orange", "hex": "#E68739", "code": "A04", "brand_code": "A04"},
        {"name": "Tall Poppy", "hex": "#CB3531", "code": "A05", "brand_code": "A05"},
        {"name": "Red", "hex": "#B61927", "code": "A06", "brand_code": "A06"},
        {"name": "Carnation Pink", "hex": "#E182B0", "code": "A07", "brand_code": "A07"},
        {"name": "Hot Pink", "hex": "#DC519A", "code": "A08", "brand_code": "A08"},
        {"name": "Magenta", "hex": "#DA4383", "code": "A09", "brand_code": "A09"},
        {"name": "Picasso", "hex": "#EADE7F", "code": "A10", "brand_code": "A10"},
        {"name": "Yellow", "hex": "#EAC125", "code": "A11", "brand_code": "A11"},
        {"name": "Pistachio", "hex": "#97CF87", "code": "A12", "brand_code": "A12"},
        {"name": "Pastel Green", "hex": "#8BB23A", "code": "A13", "brand_code": "A13"},
        {"name": "Green", "hex": "#009053", "code": "A14", "brand_code": "A14"},
        {"name": "Green Tea", "hex": "#00765F", "code": "A15", "brand_code": "A15"},
        {"name": "Bright Carrot", "hex": "#F96F40", "code": "A16", "brand_code": "A16"},
        {"name": "Orange", "hex": "#EB6027", "code": "A17", "brand_code": "A17"},
        {"name": "Sky Blue", "hex": "#A7CDDE", "code": "A18", "brand_code": "A18"},
        {"name": "Baby Blue", "hex": "#2EABD8", "code": "A19", "brand_code": "A19"},
        {"name": "Light Blue", "hex": "#0084CE", "code": "A20", "brand_code": "A20"},
        {"name": "Dark Blue", "hex": "#004FA4", "code": "A21", "brand_code": "A21"},
        {"name": "Bubble Gun", "hex": "#F2BFB8", "code": "A22", "brand_code": "A22"},
        {"name": "Sand", "hex": "#DCA384", "code": "A23", "brand_code": "A23"},
        {"name": "Beeswax", "hex": "#EED39E", "code": "A24", "brand_code": "A24"},
        {"name": "Lavender", "hex": "#8A7EC2", "code": "A25", "brand_code": "A25"},
        {"name": "Pastel Lavender", "hex": "#9165B2", "code": "A26", "brand_code": "A26"},
        {"name": "Purple", "hex": "#48337E", "code": "A27", "brand_code": "A27"},
        {"name": "Marigold", "hex": "#B27938", "code": "A28", "brand_code": "A28"},
        {"name": "Buccaneer", "hex": "#B35540", "code": "A29", "brand_code": "A29"},
        {"name": "Redwood", "hex": "#9A4541", "code": "A30", "brand_code": "A30"},
        {"name": "Light Brown", "hex": "#895D49", "code": "A31", "brand_code": "A31"},
        {"name": "Brown", "hex": "#65463D", "code": "A32", "brand_code": "A32"},
        {"name": "Gray", "hex": "#959698", "code": "A33", "brand_code": "A33"},
        {"name": "Dark Gray", "hex": "#70757B", "code": "A34", "brand_code": "A34"},
        {"name": "Silver", "hex": "#676B73", "code": "A35", "brand_code": "A35"},
        {"name": "Old Pink", "hex": "#CE6D83", "code": "A36", "brand_code": "A36"},
        {"name": "True Blue", "hex": "#0078BF", "code": "A37", "brand_code": "A37"},
        {"name": "Turquoise", "hex": "#55A4D9", "code": "A38", "brand_code": "A38"},
        {"name": "Shadow Green", "hex": "#9EC9CD", "code": "A39", "brand_code": "A39"},
        {"name": "Key Lomen Pie", "hex": "#CDC03F", "code": "A40", "brand_code": "A40"},
        {"name": "Pastel Yellow", "hex": "#E1D367", "code": "A41", "brand_code": "A41"},
        {"name": "Sandstorm", "hex": "#E1C835", "code": "A42", "brand_code": "A42"},
        {"name": "Paprika", "hex": "#B11836", "code": "A43", "brand_code": "A43"},
        {"name": "Burning Sand", "hex": "#EE927C", "code": "A44", "brand_code": "A44"},
        {"name": "Canary", "hex": "#E2E65D", "code": "A46", "brand_code": "A46"},
        {"name": "Vanilla", "hex": "#E9C1A6", "code": "A47", "brand_code": "A47"},
        {"name": "Corn", "hex": "#ECC03D", "code": "A48", "brand_code": "A48"},
        {"name": "Raspberry Pink", "hex": "#EF67B2", "code": "A49", "brand_code": "A49"},
        {"name": "Maverick", "hex": "#C0B7D7", "code": "A50", "brand_code": "A50"},
        {"name": "Spring Sun", "hex": "#DFDABD", "code": "A51", "brand_code": "A51"},
        {"name": "Butterfly Bush", "hex": "#4F3989", "code": "A52", "brand_code": "A52"},
        {"name": "Bright Green", "hex": "#8EC324", "code": "A53", "brand_code": "A53"},
        {"name": "Medium Turquoise", "hex": "#00A5A1", "code": "A54", "brand_code": "A54"},
        {"name": "Oslo Gray", "hex": "#82878B", "code": "A56", "brand_code": "A56"},
        {"name": "Black Rock", "hex": "#36384D", "code": "A58", "brand_code": "A58"},
        {"name": "Sea Mist", "hex": "#B2D7CE", "code": "A60", "brand_code": "A60"},
        {"name": "Mine Shaft", "hex": "#383E44", "code": "A69", "brand_code": "A69"},
        {"name": "Brunswick Green", "hex": "#153838", "code": "A70", "brand_code": "A70"},
        {"name": "Goldenrod", "hex": "#E8AE00", "code": "A71", "brand_code": "A71"},
        {"name": "Pastel Orange", "hex": "#D9B35E", "code": "A72", "brand_code": "A72"},
        {"name": "Sienna", "hex": "#BB6833", "code": "A73", "brand_code": "A73"},
        {"name": "Deer", "hex": "#BF9168", "code": "A74", "brand_code": "A74"},
        {"name": "Clay", "hex": "#AA744E", "code": "A75", "brand_code": "A75"},
        {"name": "Coral Red", "hex": "#EC625E", "code": "A76", "brand_code": "A76"},
        {"name": "Deep Chestnut", "hex": "#BE5D65", "code": "A77", "brand_code": "A77"},
        {"name": "Red Wine", "hex": "#99323A", "code": "A78", "brand_code": "A78"},
        {"name": "Light Sea Blue", "hex": "#68C4D2", "code": "A79", "brand_code": "A79"},
        {"name": "Sea Blue", "hex": "#0093A9", "code": "A80", "brand_code": "A80"},
        {"name": "Steel Blue", "hex": "#5AB0BF", "code": "A81", "brand_code": "A81"},
        {"name": "Azure", "hex": "#009EC2", "code": "A82", "brand_code": "A82"},
        {"name": "Dark Steel Blue", "hex": "#0084B2", "code": "A83", "brand_code": "A83"},
        {"name": "Drark Algae", "hex": "#ADAD29", "code": "A84", "brand_code": "A84"},
        {"name": "Dark Olive", "hex": "#8F8E3C", "code": "A85", "brand_code": "A85"},
        {"name": "Jade Green", "hex": "#007D2B", "code": "A86", "brand_code": "A86"},
        {"name": "Ghost While", "hex": "#D4D8D3", "code": "A87", "brand_code": "A87"},
        {"name": "Ash Grey", "hex": "#C2C4C2", "code": "A88", "brand_code": "A88"},
        {"name": "Light Gray", "hex": "#A7ACAD", "code": "A89", "brand_code": "A89"},
        {"name": "Charcoal Gray", "hex": "#565A5E", "code": "A90", "brand_code": "A90"},
        {"name": "Dandelion", "hex": "#CEA433", "code": "A91", "brand_code": "A91"},
        {"name": "Pale Skin", "hex": "#DCB794", "code": "A92", "brand_code": "A92"},
        {"name": "Warm Blush", "hex": "#DD9285", "code": "A93", "brand_code": "A93"},
        {"name": "Salmon", "hex": "#E07B69", "code": "A94", "brand_code": "A94"},
        {"name": "Apricot", "hex": "#EF7F61", "code": "A95", "brand_code": "A95"},
        {"name": "Papaya", "hex": "#DC772B", "code": "A96", "brand_code": "A96"},
        {"name": "Himalaya Blue", "hex": "#6AAEDB", "code": "A97", "brand_code": "A97"},
        {"name": "Waterfall", "hex": "#61BBD3", "code": "A98", "brand_code": "A98"},
        {"name": "Lagoon", "hex": "#279BBE", "code": "A99", "brand_code": "A99"},
        {"name": "Electric Blue", "hex": "#00A7E3", "code": "A100", "brand_code": "A100"},
        {"name": "Pool Blue", "hex": "#0077CA", "code": "A101", "brand_code": "A101"},
        {"name": "Caribbian Blue", "hex": "#005AA9", "code": "A102", "brand_code": "A102"},
        {"name": "Deep Water", "hex": "#007F9E", "code": "A103", "brand_code": "A103"},
        {"name": "Petrol Blue", "hex": "#007D91", "code": "A104", "brand_code": "A104"},
        {"name": "Wegdewood Blue", "hex": "#00649A", "code": "A105", "brand_code": "A105"},
        {"name": "Pond Blue", "hex": "#006C9F", "code": "A106", "brand_code": "A106"},
        {"name": "Seashell Beige", "hex": "#CFC179", "code": "A107", "brand_code": "A107"},
        {"name": "Beige", "hex": "#C4AE64", "code": "A108", "brand_code": "A108"},
        {"name": "Beach Beige", "hex": "#AB9745", "code": "A109", "brand_code": "A109"},
        {"name": "Caffe Latté", "hex": "#978138", "code": "A110", "brand_code": "A110"},
        {"name": "Oaktree Brown", "hex": "#907C41", "code": "A111", "brand_code": "A111"},
        {"name": "Khaki", "hex": "#B6AE84", "code": "A112", "brand_code": "A112"},
        {"name": "Light Greengray", "hex": "#A59F65", "code": "A113", "brand_code": "A113"},
        {"name": "Mossy Green", "hex": "#938D54", "code": "A114", "brand_code": "A114"},
        {"name": "Earth Green", "hex": "#8D8B51", "code": "A115", "brand_code": "A115"},
        {"name": "Sage Green", "hex": "#7F7E49", "code": "A116", "brand_code": "A116"},
        {"name": "Pinetree Green", "hex": "#5B6E35", "code": "A117", "brand_code": "A117"},
        {"name": "Frosty Blue", "hex": "#8AD5C9", "code": "A118", "brand_code": "A118"},
        {"name": "Polar Mint", "hex": "#7CD2A5", "code": "A119", "brand_code": "A119"},
        {"name": "Celadon Green", "hex": "#72AC9A", "code": "A120", "brand_code": "A120"},
        {"name": "Eucalyptus", "hex": "#00B26F", "code": "A121", "brand_code": "A121"},
        {"name": "Clover Field", "hex": "#3EB724", "code": "A122", "brand_code": "A122"},
        {"name": "Pooltable Felt", "hex": "#0D7535", "code": "A123", "brand_code": "A123"},
        {"name": "Snake Green", "hex": "#007D6E", "code": "A124", "brand_code": "A124"},
        {"name": "Dark Eucalyptus", "hex": "#006E69", "code": "A125", "brand_code": "A125"},
        {"name": "Marsmallow Rose", "hex": "#DFC3E1", "code": "A126", "brand_code": "A126"},
        {"name": "Light Grape", "hex": "#D38ED4", "code": "A127", "brand_code": "A127"},
        {"name": "Rosebud Pink", "hex": "#D5A6BA", "code": "A128", "brand_code": "A128"},
        {"name": "Fuschia", "hex": "#D6668E", "code": "A129", "brand_code": "A129"},
        {"name": "Candy Violet", "hex": "#B8AAD9", "code": "A130", "brand_code": "A130"},
        {"name": "Flamingo", "hex": "#DF486D", "code": "A131", "brand_code": "A131"},
        {"name": "Pink Plum", "hex": "#BC3CA6", "code": "A132", "brand_code": "A132"},
        {"name": "Amethyst", "hex": "#803897", "code": "A133", "brand_code": "A133"},
        {"name": "Moonlight Blue", "hex": "#A7BAE1", "code": "A134", "brand_code": "A134"},
        {"name": "Summer Rain", "hex": "#AFB8DF", "code": "A135", "brand_code": "A135"},
        {"name": "Azur Blue", "hex": "#6B9AD4", "code": "A136", "brand_code": "A136"},
        {"name": "Cornflower Blue", "hex": "#5A89CE", "code": "A137", "brand_code": "A137"},
        {"name": "Forget Me Not", "hex": "#658AD0", "code": "A138", "brand_code": "A138"},
        {"name": "Indigo", "hex": "#566CBD", "code": "A139", "brand_code": "A139"},
        {"name": "Horizon Blue", "hex": "#4D74C6", "code": "A140", "brand_code": "A140"},
        {"name": "Cobolt", "hex": "#416DBE", "code": "A141", "brand_code": "A141"},
        {"name": "Royal Blue", "hex": "#30429E", "code": "A142", "brand_code": "A142"},
        {"name": "Marine", "hex": "#024288", "code": "A143", "brand_code": "A143"},
        {"name": "Pale Yellow Moss", "hex": "#D6CA6A", "code": "A144", "brand_code": "A144"},
        {"name": "Bloodrose Red", "hex": "#9D1A38", "code": "A145", "brand_code": "A145"},
        {"name": "Spearmint", "hex": "#80B7A1", "code": "A146", "brand_code": "A146"},
        {"name": "Mocha", "hex": "#7A594F", "code": "A147", "brand_code": "A147"},
        {"name": "Creme", "hex": "#EFDBA1", "code": "A148", "brand_code": "A148"},
        {"name": "Iris Violet", "hex": "#8884D0", "code": "A149", "brand_code": "A149"},
        {"name": "Forrest Green", "hex": "#345621", "code": "A150", "brand_code": "A150"},
        {"name": "Lilac", "hex": "#AEADDC", "code": "A151", "brand_code": "A151"},
        {"name": "Pale Lilac", "hex": "#BCC3E1", "code": "A152", "brand_code": "A152"},
        {"name": "Sahara Sand", "hex": "#E3C09A", "code": "A153", "brand_code": "A153"},
        {"name": "Sunkissed Teint", "hex": "#C58B60", "code": "A154", "brand_code": "A154"},
        {"name": "Steel Grey", "hex": "#5A5F65", "code": "A155", "brand_code": "A155"},
        {"name": "Iron Grey", "hex": "#4C5156", "code": "A156", "brand_code": "A156"},
        {"name": "Pepper", "hex": "#3A3E42", "code": "A157", "brand_code": "A157"}
]

# Artkal C-2.6mm (174 colors)
ARTKAL_C_COLORS = [
        {"name": "White", "hex": "#EAEEF3", "code": "C01", "brand_code": "C01"},
        {"name": "Black", "hex": "#292A2B", "code": "C02", "brand_code": "C02"},
        {"name": "Tangerine", "hex": "#FFA630", "code": "C03", "brand_code": "C03"},
        {"name": "Yellow Orange", "hex": "#E68739", "code": "C04", "brand_code": "C04"},
        {"name": "Tall Poppy", "hex": "#CB3531", "code": "C05", "brand_code": "C05"},
        {"name": "Red", "hex": "#B61927", "code": "C06", "brand_code": "C06"},
        {"name": "Carnation Pink", "hex": "#E182B0", "code": "C07", "brand_code": "C07"},
        {"name": "Hot Pink", "hex": "#DC519A", "code": "C08", "brand_code": "C08"},
        {"name": "Magenta", "hex": "#DA4383", "code": "C09", "brand_code": "C09"},
        {"name": "Picasso", "hex": "#EADE7F", "code": "C10", "brand_code": "C10"},
        {"name": "Yellow", "hex": "#EAC125", "code": "C11", "brand_code": "C11"},
        {"name": "Pistachio", "hex": "#97CF87", "code": "C12", "brand_code": "C12"},
        {"name": "Pastel Green", "hex": "#8BB23A", "code": "C13", "brand_code": "C13"},
        {"name": "Green", "hex": "#009053", "code": "C14", "brand_code": "C14"},
        {"name": "Green Tea", "hex": "#00765F", "code": "C15", "brand_code": "C15"},
        {"name": "Bright Carrot", "hex": "#F96F40", "code": "C16", "brand_code": "C16"},
        {"name": "Orange", "hex": "#EB6027", "code": "C17", "brand_code": "C17"},
        {"name": "Sky Blue", "hex": "#A7CDDE", "code": "C18", "brand_code": "C18"},
        {"name": "Baby Blue", "hex": "#2EABD8", "code": "C19", "brand_code": "C19"},
        {"name": "Light Blue", "hex": "#0084CE", "code": "C20", "brand_code": "C20"},
        {"name": "Dark Blue", "hex": "#004FA4", "code": "C21", "brand_code": "C21"},
        {"name": "Bubble Gun", "hex": "#F2BFB8", "code": "C22", "brand_code": "C22"},
        {"name": "Sand", "hex": "#DCA384", "code": "C23", "brand_code": "C23"},
        {"name": "Beeswax", "hex": "#EED39E", "code": "C24", "brand_code": "C24"},
        {"name": "Lavender", "hex": "#8A7EC2", "code": "C25", "brand_code": "C25"},
        {"name": "Pastel Lavender", "hex": "#9165B2", "code": "C26", "brand_code": "C26"},
        {"name": "Purple", "hex": "#48337E", "code": "C27", "brand_code": "C27"},
        {"name": "Marigold", "hex": "#B27938", "code": "C28", "brand_code": "C28"},
        {"name": "Buccaneer", "hex": "#B35540", "code": "C29", "brand_code": "C29"},
        {"name": "Redwood", "hex": "#9A4541", "code": "C30", "brand_code": "C30"},
        {"name": "Light Brown", "hex": "#895D49", "code": "C31", "brand_code": "C31"},
        {"name": "Brown", "hex": "#65463D", "code": "C32", "brand_code": "C32"},
        {"name": "Gray", "hex": "#959698", "code": "C33", "brand_code": "C33"},
        {"name": "Dark Gray", "hex": "#70757B", "code": "C34", "brand_code": "C34"},
        {"name": "Silver", "hex": "#676B73", "code": "C35", "brand_code": "C35"},
        {"name": "Old Pink", "hex": "#CE6D83", "code": "C36", "brand_code": "C36"},
        {"name": "True Blue", "hex": "#0078BF", "code": "C37", "brand_code": "C37"},
        {"name": "Turquoise", "hex": "#55A4D9", "code": "C38", "brand_code": "C38"},
        {"name": "Shadow Green", "hex": "#9EC9CD", "code": "C39", "brand_code": "C39"},
        {"name": "Key Lomen Pie", "hex": "#CDC03F", "code": "C40", "brand_code": "C40"},
        {"name": "Pastel Yellow", "hex": "#E1D367", "code": "C41", "brand_code": "C41"},
        {"name": "Sandstorm", "hex": "#E1C835", "code": "C42", "brand_code": "C42"},
        {"name": "Paprika", "hex": "#B11836", "code": "C43", "brand_code": "C43"},
        {"name": "Burning Sand", "hex": "#EE927C", "code": "C44", "brand_code": "C44"},
        {"name": "Canary", "hex": "#E2E65D", "code": "C46", "brand_code": "C46"},
        {"name": "Vanilla", "hex": "#E9C1A6", "code": "C47", "brand_code": "C47"},
        {"name": "Corn", "hex": "#ECC03D", "code": "C48", "brand_code": "C48"},
        {"name": "Raspberry Pink", "hex": "#EF67B2", "code": "C49", "brand_code": "C49"},
        {"name": "Maverick", "hex": "#C0B7D7", "code": "C50", "brand_code": "C50"},
        {"name": "Spring Sun", "hex": "#DFDABD", "code": "C51", "brand_code": "C51"},
        {"name": "Butterfly Bush", "hex": "#4F3989", "code": "C52", "brand_code": "C52"},
        {"name": "Bright Green", "hex": "#8EC324", "code": "C53", "brand_code": "C53"},
        {"name": "Medium Turquoise", "hex": "#00A5A1", "code": "C54", "brand_code": "C54"},
        {"name": "Oslo Gray", "hex": "#82878B", "code": "C56", "brand_code": "C56"},
        {"name": "Black Rock", "hex": "#36384D", "code": "C58", "brand_code": "C58"},
        {"name": "Sea Mist", "hex": "#B2D7CE", "code": "C60", "brand_code": "C60"},
        {"name": "Mine Shaft", "hex": "#383E44", "code": "C69", "brand_code": "C69"},
        {"name": "Brunswick Green", "hex": "#153838", "code": "C70", "brand_code": "C70"},
        {"name": "Goldenrod", "hex": "#E8AE00", "code": "C71", "brand_code": "C71"},
        {"name": "Pastel Orange", "hex": "#D9B35E", "code": "C72", "brand_code": "C72"},
        {"name": "Sienna", "hex": "#BB6833", "code": "C73", "brand_code": "C73"},
        {"name": "Deer", "hex": "#CDB277", "code": "C74", "brand_code": "C74"},
        {"name": "Clay", "hex": "#AA744E", "code": "C75", "brand_code": "C75"},
        {"name": "Coral Red", "hex": "#EC625E", "code": "C76", "brand_code": "C76"},
        {"name": "Deep Chestnut", "hex": "#BE5D65", "code": "C77", "brand_code": "C77"},
        {"name": "Red Wine", "hex": "#99323A", "code": "C78", "brand_code": "C78"},
        {"name": "Light Sea Blue", "hex": "#68C4D2", "code": "C79", "brand_code": "C79"},
        {"name": "Sea Blue", "hex": "#0093A9", "code": "C80", "brand_code": "C80"},
        {"name": "Steel Blue", "hex": "#5AB0BF", "code": "C81", "brand_code": "C81"},
        {"name": "Azure", "hex": "#009EC2", "code": "C82", "brand_code": "C82"},
        {"name": "Dark Steel Blue", "hex": "#0084B2", "code": "C83", "brand_code": "C83"},
        {"name": "Drark Algae", "hex": "#ADAD29", "code": "C84", "brand_code": "C84"},
        {"name": "Dark Olive", "hex": "#8F8E3C", "code": "C85", "brand_code": "C85"},
        {"name": "Jade Green", "hex": "#007D2B", "code": "C86", "brand_code": "C86"},
        {"name": "Ghost While", "hex": "#D4D8D3", "code": "C87", "brand_code": "C87"},
        {"name": "Ash Grey", "hex": "#C2C4C2", "code": "C88", "brand_code": "C88"},
        {"name": "Light Gray", "hex": "#A7ACAD", "code": "C89", "brand_code": "C89"},
        {"name": "Charcoal Gray", "hex": "#565A5E", "code": "C90", "brand_code": "C90"},
        {"name": "Dandelion", "hex": "#CEA433", "code": "C91", "brand_code": "C91"},
        {"name": "Pale Skin", "hex": "#DCB794", "code": "C92", "brand_code": "C92"},
        {"name": "Warm Blush", "hex": "#DD9285", "code": "C93", "brand_code": "C93"},
        {"name": "Salmon", "hex": "#E07B69", "code": "C94", "brand_code": "C94"},
        {"name": "Apricot", "hex": "#EF7F61", "code": "C95", "brand_code": "C95"},
        {"name": "Papaya", "hex": "#DC772B", "code": "C96", "brand_code": "C96"},
        {"name": "Himalaya Blue", "hex": "#6AAEDB", "code": "C97", "brand_code": "C97"},
        {"name": "Waterfall", "hex": "#61BBD3", "code": "C98", "brand_code": "C98"},
        {"name": "Lagoon", "hex": "#279BBE", "code": "C99", "brand_code": "C99"},
        {"name": "Electric Blue", "hex": "#00A7E3", "code": "C100", "brand_code": "C100"},
        {"name": "Pool Blue", "hex": "#0077CA", "code": "C101", "brand_code": "C101"},
        {"name": "Caribbian Blue", "hex": "#005AA9", "code": "C102", "brand_code": "C102"},
        {"name": "Deep Water", "hex": "#007F9E", "code": "C103", "brand_code": "C103"},
        {"name": "Petrol Blue", "hex": "#007D91", "code": "C104", "brand_code": "C104"},
        {"name": "Wegdewood Blue", "hex": "#00649A", "code": "C105", "brand_code": "C105"},
        {"name": "Pond Blue", "hex": "#006C9F", "code": "C106", "brand_code": "C106"},
        {"name": "Seashell Beige", "hex": "#CFC179", "code": "C107", "brand_code": "C107"},
        {"name": "Beige", "hex": "#C4AE64", "code": "C108", "brand_code": "C108"},
        {"name": "Beach Beige", "hex": "#AB9745", "code": "C109", "brand_code": "C109"},
        {"name": "Caffe Latté", "hex": "#978138", "code": "C110", "brand_code": "C110"},
        {"name": "Oaktree Brown", "hex": "#907C41", "code": "C111", "brand_code": "C111"},
        {"name": "Khaki", "hex": "#B6AE84", "code": "C112", "brand_code": "C112"},
        {"name": "Light Greengray", "hex": "#A59F65", "code": "C113", "brand_code": "C113"},
        {"name": "Mossy Green", "hex": "#938D54", "code": "C114", "brand_code": "C114"},
        {"name": "Earth Green", "hex": "#8D8B51", "code": "C115", "brand_code": "C115"},
        {"name": "Sage Green", "hex": "#7F7E49", "code": "C116", "brand_code": "C116"},
        {"name": "Pinetree Green", "hex": "#5B6E35", "code": "C117", "brand_code": "C117"},
        {"name": "Frosty Blue", "hex": "#8AD5C9", "code": "C118", "brand_code": "C118"},
        {"name": "Polar Mint", "hex": "#7CD2A5", "code": "C119", "brand_code": "C119"},
        {"name": "Celadon Green", "hex": "#72AC9A", "code": "C120", "brand_code": "C120"},
        {"name": "Eucalyptus", "hex": "#00B26F", "code": "C121", "brand_code": "C121"},
        {"name": "Clover Field", "hex": "#3EB724", "code": "C122", "brand_code": "C122"},
        {"name": "Pooltable Felt", "hex": "#0D7535", "code": "C123", "brand_code": "C123"},
        {"name": "Snake Green", "hex": "#007D6E", "code": "C124", "brand_code": "C124"},
        {"name": "Dark Eucalyptus", "hex": "#006E69", "code": "C125", "brand_code": "C125"},
        {"name": "Marsmallow Rose", "hex": "#DFC3E1", "code": "C126", "brand_code": "C126"},
        {"name": "Light Grape", "hex": "#D38ED4", "code": "C127", "brand_code": "C127"},
        {"name": "Rosebud Pink", "hex": "#D5A6BA", "code": "C128", "brand_code": "C128"},
        {"name": "Fuschia", "hex": "#D6668E", "code": "C129", "brand_code": "C129"},
        {"name": "Candy Violet", "hex": "#B8AAD9", "code": "C130", "brand_code": "C130"},
        {"name": "Flamingo", "hex": "#DF486D", "code": "C131", "brand_code": "C131"},
        {"name": "Pink Plum", "hex": "#BC3CA6", "code": "C132", "brand_code": "C132"},
        {"name": "Amethyst", "hex": "#803897", "code": "C133", "brand_code": "C133"},
        {"name": "Moonlight Blue", "hex": "#A7BAE1", "code": "C134", "brand_code": "C134"},
        {"name": "Summer Rain", "hex": "#AFB8DF", "code": "C135", "brand_code": "C135"},
        {"name": "Azur Blue", "hex": "#6B9AD4", "code": "C136", "brand_code": "C136"},
        {"name": "Cornflower Blue", "hex": "#5A89CE", "code": "C137", "brand_code": "C137"},
        {"name": "Forget Me Not", "hex": "#658AD0", "code": "C138", "brand_code": "C138"},
        {"name": "Indigo", "hex": "#566CBD", "code": "C139", "brand_code": "C139"},
        {"name": "Horizon Blue", "hex": "#4D74C6", "code": "C140", "brand_code": "C140"},
        {"name": "Cobolt", "hex": "#416DBE", "code": "C141", "brand_code": "C141"},
        {"name": "Royal Blue", "hex": "#30429E", "code": "C142", "brand_code": "C142"},
        {"name": "Marine", "hex": "#024288", "code": "C143", "brand_code": "C143"},
        {"name": "Pale Yellow Moss", "hex": "#D6CA6A", "code": "C144", "brand_code": "C144"},
        {"name": "Bloodrose Red", "hex": "#9D1A38", "code": "C145", "brand_code": "C145"},
        {"name": "Spearmint", "hex": "#80B7A1", "code": "C146", "brand_code": "C146"},
        {"name": "Mocha", "hex": "#7A594F", "code": "C147", "brand_code": "C147"},
        {"name": "Creme", "hex": "#EFDBA1", "code": "C148", "brand_code": "C148"},
        {"name": "Iris Violet", "hex": "#8884D0", "code": "C149", "brand_code": "C149"},
        {"name": "Forrest Green", "hex": "#345621", "code": "C150", "brand_code": "C150"},
        {"name": "Lilac", "hex": "#AEADDC", "code": "C151", "brand_code": "C151"},
        {"name": "Pale Lilac", "hex": "#BCC3E1", "code": "C152", "brand_code": "C152"},
        {"name": "Sahara Sand", "hex": "#E3C09A", "code": "C153", "brand_code": "C153"},
        {"name": "Sunkissed Teint", "hex": "#C58B60", "code": "C154", "brand_code": "C154"},
        {"name": "Steel Grey", "hex": "#5A5F65", "code": "C155", "brand_code": "C155"},
        {"name": "Iron Grey", "hex": "#4C5156", "code": "C156", "brand_code": "C156"},
        {"name": "Pepper", "hex": "#3A3E42", "code": "C157", "brand_code": "C157"},
        {"name": "Spring Green", "hex": "#5DDB5D", "code": "C45", "brand_code": "C45"},
        {"name": "Conifer", "hex": "#6CC24A", "code": "C55", "brand_code": "C55"},
        {"name": "Fresh Red", "hex": "#BC0423", "code": "C57", "brand_code": "C57"},
        {"name": "Scarlett", "hex": "#531A23", "code": "C59", "brand_code": "C59"},
        {"name": "Feta", "hex": "#F1EB9C", "code": "C61", "brand_code": "C61"},
        {"name": "Carnation", "hex": "#FC3F3F", "code": "C62", "brand_code": "C62"},
        {"name": "Pink Pearl", "hex": "#EABEDB", "code": "C63", "brand_code": "C63"},
        {"name": "Rose", "hex": "#A50050", "code": "C64", "brand_code": "C64"},
        {"name": "Mango", "hex": "#EF7E2E", "code": "C65", "brand_code": "C65"},
        {"name": "Wild Watermelon", "hex": "#FC6C85", "code": "C66", "brand_code": "C66"},
        {"name": "Orchid", "hex": "#B14EB5", "code": "C67", "brand_code": "C67"},
        {"name": "Toothpaste Blue", "hex": "#69C2EE", "code": "C68", "brand_code": "C68"},
        {"name": "Columbia Blue", "hex": "#C3CED6", "code": "CE01", "brand_code": "CE01"},
        {"name": "Pale Cerulean", "hex": "#9AB2DB", "code": "CE02", "brand_code": "CE02"},
        {"name": "Silver Lake Blue", "hex": "#5D88B2", "code": "CE03", "brand_code": "CE03"},
        {"name": "Sky Blue (Crayola)", "hex": "#02BDD1", "code": "CE04", "brand_code": "CE04"},
        {"name": "Maximum Blue Green", "hex": "#52CAAC", "code": "CE05", "brand_code": "CE05"},
        {"name": "Bright Navy Blue", "hex": "#2D6DB2", "code": "CE06", "brand_code": "CE06"},
        {"name": "Black Shadows", "hex": "#C2A3B7", "code": "CE07", "brand_code": "CE07"},
        {"name": "Mountbatten Pink", "hex": "#8A5877", "code": "CE08", "brand_code": "CE08"},
        {"name": "Halayà Úbe", "hex": "#68355D", "code": "CE09", "brand_code": "CE09"},
        {"name": "Deep Mauve", "hex": "#B84FA8", "code": "CE10", "brand_code": "CE10"},
        {"name": "Heliotrope Magenta", "hex": "#B02FA4", "code": "CE11", "brand_code": "CE11"},
        {"name": "Rajah", "hex": "#E2A365", "code": "CE12", "brand_code": "CE12"},
        {"name": "Earth Yellow", "hex": "#BE8E59", "code": "CE13", "brand_code": "CE13"},
        {"name": "Chinese Bronze", "hex": "#A87443", "code": "CE14", "brand_code": "CE14"},
        {"name": "Alloy Orange", "hex": "#A06E52", "code": "CE15", "brand_code": "CE15"},
        {"name": "Orchid Pink", "hex": "#F9C1D7", "code": "CE16", "brand_code": "CE16"},
        {"name": "Caput Mortuum", "hex": "#59292B", "code": "CE17", "brand_code": "CE17"}
]

# Artkal M-2.6mm (220 colors)
ARTKAL_M_COLORS = [
        {"name": "MA1", "hex": "#FFF6D4", "code": "MA1", "brand_code": "MA1"},
        {"name": "MA2", "hex": "#F6F9E5", "code": "MA2", "brand_code": "MA2"},
        {"name": "MA3", "hex": "#FFFBAA", "code": "MA3", "brand_code": "MA3"},
        {"name": "MA4", "hex": "#FFDF58", "code": "MA4", "brand_code": "MA4"},
        {"name": "MA5", "hex": "#FECF4D", "code": "MA5", "brand_code": "MA5"},
        {"name": "MA6", "hex": "#FFA80C", "code": "MA6", "brand_code": "MA6"},
        {"name": "MA7", "hex": "#FF8837", "code": "MA7", "brand_code": "MA7"},
        {"name": "MA8", "hex": "#EAC431", "code": "MA8", "brand_code": "MA8"},
        {"name": "MA9", "hex": "#F1AA8F", "code": "MA9", "brand_code": "MA9"},
        {"name": "MA10", "hex": "#FF8F42", "code": "MA10", "brand_code": "MA10"},
        {"name": "MA11", "hex": "#FFE1A1", "code": "MA11", "brand_code": "MA11"},
        {"name": "MA12", "hex": "#F4B39C", "code": "MA12", "brand_code": "MA12"},
        {"name": "MA13", "hex": "#FFB100", "code": "MA13", "brand_code": "MA13"},
        {"name": "MA14", "hex": "#FF6510", "code": "MA14", "brand_code": "MA14"},
        {"name": "MA15", "hex": "#DAF05C", "code": "MA15", "brand_code": "MA15"},
        {"name": "MA16", "hex": "#F9FBBE", "code": "MA16", "brand_code": "MA16"},
        {"name": "MA17", "hex": "#FFD976", "code": "MA17", "brand_code": "MA17"},
        {"name": "MA18", "hex": "#FFCA9A", "code": "MA18", "brand_code": "MA18"},
        {"name": "MA19", "hex": "#EC7A92", "code": "MA19", "brand_code": "MA19"},
        {"name": "MA20", "hex": "#E5BE55", "code": "MA20", "brand_code": "MA20"},
        {"name": "MA21", "hex": "#FFE596", "code": "MA21", "brand_code": "MA21"},
        {"name": "MA22", "hex": "#F7E898", "code": "MA22", "brand_code": "MA22"},
        {"name": "MA23", "hex": "#F0CBB1", "code": "MA23", "brand_code": "MA23"},
        {"name": "MA24", "hex": "#F5FCD1", "code": "MA24", "brand_code": "MA24"},
        {"name": "MA25", "hex": "#F6D487", "code": "MA25", "brand_code": "MA25"},
        {"name": "MA26", "hex": "#FFCB4B", "code": "MA26", "brand_code": "MA26"},
        {"name": "MB1", "hex": "#D2E318", "code": "MB1", "brand_code": "MB1"},
        {"name": "MB2", "hex": "#79CD41", "code": "MB2", "brand_code": "MB2"},
        {"name": "MB3", "hex": "#82D7A1", "code": "MB3", "brand_code": "MB3"},
        {"name": "MB4", "hex": "#65DF4F", "code": "MB4", "brand_code": "MB4"},
        {"name": "MB5", "hex": "#5FC873", "code": "MB5", "brand_code": "MB5"},
        {"name": "MB6", "hex": "#49D1AE", "code": "MB6", "brand_code": "MB6"},
        {"name": "MB7", "hex": "#009696", "code": "MB7", "brand_code": "MB7"},
        {"name": "MB8", "hex": "#08774F", "code": "MB8", "brand_code": "MB8"},
        {"name": "MB9", "hex": "#183823", "code": "MB9", "brand_code": "MB9"},
        {"name": "MB10", "hex": "#83CFC3", "code": "MB10", "brand_code": "MB10"},
        {"name": "MB11", "hex": "#5A6A27", "code": "MB11", "brand_code": "MB11"},
        {"name": "MB12", "hex": "#045F45", "code": "MB12", "brand_code": "MB12"},
        {"name": "MB13", "hex": "#E2FFB3", "code": "MB13", "brand_code": "MB13"},
        {"name": "MB14", "hex": "#9DD12E", "code": "MB14", "brand_code": "MB14"},
        {"name": "MB15", "hex": "#254B3C", "code": "MB15", "brand_code": "MB15"},
        {"name": "MB16", "hex": "#D0FCAD", "code": "MB16", "brand_code": "MB16"},
        {"name": "MB17", "hex": "#8CA12A", "code": "MB17", "brand_code": "MB17"},
        {"name": "MB18", "hex": "#D2D958", "code": "MB18", "brand_code": "MB18"},
        {"name": "MB19", "hex": "#49BCA9", "code": "MB19", "brand_code": "MB19"},
        {"name": "MB20", "hex": "#E8FDEC", "code": "MB20", "brand_code": "MB20"},
        {"name": "MB21", "hex": "#188B81", "code": "MB21", "brand_code": "MB21"},
        {"name": "MB22", "hex": "#0C5C5B", "code": "MB22", "brand_code": "MB22"},
        {"name": "MB23", "hex": "#3D461B", "code": "MB23", "brand_code": "MB23"},
        {"name": "MB24", "hex": "#EAFCB6", "code": "MB24", "brand_code": "MB24"},
        {"name": "MB25", "hex": "#538771", "code": "MB25", "brand_code": "MB25"},
        {"name": "MB26", "hex": "#8A7A40", "code": "MB26", "brand_code": "MB26"},
        {"name": "MB27", "hex": "#D2DEB6", "code": "MB27", "brand_code": "MB27"},
        {"name": "MB28", "hex": "#9FF4C2", "code": "MB28", "brand_code": "MB28"},
        {"name": "MB29", "hex": "#BBD747", "code": "MB29", "brand_code": "MB29"},
        {"name": "MB30", "hex": "#F5FFE6", "code": "MB30", "brand_code": "MB30"},
        {"name": "MB31", "hex": "#BFE1C2", "code": "MB31", "brand_code": "MB31"},
        {"name": "MB32", "hex": "#9FBA5C", "code": "MB32", "brand_code": "MB32"},
        {"name": "MC1", "hex": "#D5E3DE", "code": "MC1", "brand_code": "MC1"},
        {"name": "MC2", "hex": "#BBF1F4", "code": "MC2", "brand_code": "MC2"},
        {"name": "MC3", "hex": "#73C0DF", "code": "MC3", "brand_code": "MC3"},
        {"name": "MC4", "hex": "#33B3E1", "code": "MC4", "brand_code": "MC4"},
        {"name": "MC5", "hex": "#00A3CA", "code": "MC5", "brand_code": "MC5"},
        {"name": "MC6", "hex": "#58A0D9", "code": "MC6", "brand_code": "MC6"},
        {"name": "MC7", "hex": "#0588CC", "code": "MC7", "brand_code": "MC7"},
        {"name": "MC8", "hex": "#005F9E", "code": "MC8", "brand_code": "MC8"},
        {"name": "MC9", "hex": "#086FB9", "code": "MC9", "brand_code": "MC9"},
        {"name": "MC10", "hex": "#52B4E0", "code": "MC10", "brand_code": "MC10"},
        {"name": "MC11", "hex": "#00A9B9", "code": "MC11", "brand_code": "MC11"},
        {"name": "MC12", "hex": "#1C375A", "code": "MC12", "brand_code": "MC12"},
        {"name": "MC13", "hex": "#CEE0F0", "code": "MC13", "brand_code": "MC13"},
        {"name": "MC14", "hex": "#EBF5F4", "code": "MC14", "brand_code": "MC14"},
        {"name": "MC15", "hex": "#00AAAD", "code": "MC15", "brand_code": "MC15"},
        {"name": "MC16", "hex": "#004C7D", "code": "MC16", "brand_code": "MC16"},
        {"name": "MC17", "hex": "#5BD4F6", "code": "MC17", "brand_code": "MC17"},
        {"name": "MC18", "hex": "#36515C", "code": "MC18", "brand_code": "MC18"},
        {"name": "MC19", "hex": "#0F909D", "code": "MC19", "brand_code": "MC19"},
        {"name": "MC20", "hex": "#0084B7", "code": "MC20", "brand_code": "MC20"},
        {"name": "MC21", "hex": "#DDECFA", "code": "MC21", "brand_code": "MC21"},
        {"name": "MC22", "hex": "#84BAC2", "code": "MC22", "brand_code": "MC22"},
        {"name": "MC23", "hex": "#CBDBDB", "code": "MC23", "brand_code": "MC23"},
        {"name": "MC24", "hex": "#88BDE2", "code": "MC24", "brand_code": "MC24"},
        {"name": "MC25", "hex": "#B3ECE0", "code": "MC25", "brand_code": "MC25"},
        {"name": "MC26", "hex": "#3E9EBF", "code": "MC26", "brand_code": "MC26"},
        {"name": "MC27", "hex": "#E9F0F3", "code": "MC27", "brand_code": "MC27"},
        {"name": "MC28", "hex": "#C2CDE3", "code": "MC28", "brand_code": "MC28"},
        {"name": "MC29", "hex": "#586B8F", "code": "MC29", "brand_code": "MC29"},
        {"name": "MD1", "hex": "#7292E2", "code": "MD1", "brand_code": "MD1"},
        {"name": "MD2", "hex": "#6E8CCC", "code": "MD2", "brand_code": "MD2"},
        {"name": "MD3", "hex": "#13419A", "code": "MD3", "brand_code": "MD3"},
        {"name": "MD4", "hex": "#1E3175", "code": "MD4", "brand_code": "MD4"},
        {"name": "MD5", "hex": "#B850B2", "code": "MD5", "brand_code": "MD5"},
        {"name": "MD6", "hex": "#AD92E9", "code": "MD6", "brand_code": "MD6"},
        {"name": "MD7", "hex": "#5F2D91", "code": "MD7", "brand_code": "MD7"},
        {"name": "MD8", "hex": "#D7CDF1", "code": "MD8", "brand_code": "MD8"},
        {"name": "MD9", "hex": "#BDB2E6", "code": "MD9", "brand_code": "MD9"},
        {"name": "MD10", "hex": "#251B58", "code": "MD10", "brand_code": "MD10"},
        {"name": "MD11", "hex": "#A2BBE7", "code": "MD11", "brand_code": "MD11"},
        {"name": "MD12", "hex": "#CF8BBE", "code": "MD12", "brand_code": "MD12"},
        {"name": "MD13", "hex": "#B80096", "code": "MD13", "brand_code": "MD13"},
        {"name": "MD14", "hex": "#A137A7", "code": "MD14", "brand_code": "MD14"},
        {"name": "MD15", "hex": "#4A388A", "code": "MD15", "brand_code": "MD15"},
        {"name": "MD16", "hex": "#DCE8F6", "code": "MD16", "brand_code": "MD16"},
        {"name": "MD17", "hex": "#AECEF0", "code": "MD17", "brand_code": "MD17"},
        {"name": "MD18", "hex": "#B38EDB", "code": "MD18", "brand_code": "MD18"},
        {"name": "MD19", "hex": "#E8D2EA", "code": "MD19", "brand_code": "MD19"},
        {"name": "MD20", "hex": "#B460C3", "code": "MD20", "brand_code": "MD20"},
        {"name": "MD21", "hex": "#842A94", "code": "MD21", "brand_code": "MD21"},
        {"name": "MD22", "hex": "#4B5E9E", "code": "MD22", "brand_code": "MD22"},
        {"name": "MD23", "hex": "#D6D2E2", "code": "MD23", "brand_code": "MD23"},
        {"name": "MD24", "hex": "#7776D1", "code": "MD24", "brand_code": "MD24"},
        {"name": "MD25", "hex": "#3837A8", "code": "MD25", "brand_code": "MD25"},
        {"name": "MD26", "hex": "#DDC8DD", "code": "MD26", "brand_code": "MD26"},
        {"name": "ME1", "hex": "#FDD6C9", "code": "ME1", "brand_code": "ME1"},
        {"name": "ME2", "hex": "#FFD8F4", "code": "ME2", "brand_code": "ME2"},
        {"name": "ME3", "hex": "#FFA0C3", "code": "ME3", "brand_code": "ME3"},
        {"name": "ME4", "hex": "#F67AAB", "code": "ME4", "brand_code": "ME4"},
        {"name": "ME5", "hex": "#DA5B95", "code": "ME5", "brand_code": "ME5"},
        {"name": "ME6", "hex": "#FF4B78", "code": "ME6", "brand_code": "ME6"},
        {"name": "ME7", "hex": "#9E156B", "code": "ME7", "brand_code": "ME7"},
        {"name": "ME8", "hex": "#FFE1E6", "code": "ME8", "brand_code": "ME8"},
        {"name": "ME9", "hex": "#F378CA", "code": "ME9", "brand_code": "ME9"},
        {"name": "ME10", "hex": "#BE316D", "code": "ME10", "brand_code": "ME10"},
        {"name": "ME11", "hex": "#FFE8DA", "code": "ME11", "brand_code": "ME11"},
        {"name": "ME12", "hex": "#FFA5C6", "code": "ME12", "brand_code": "ME12"},
        {"name": "ME13", "hex": "#B53883", "code": "ME13", "brand_code": "ME13"},
        {"name": "ME14", "hex": "#FFDDC7", "code": "ME14", "brand_code": "ME14"},
        {"name": "ME15", "hex": "#E5C6D0", "code": "ME15", "brand_code": "ME15"},
        {"name": "ME16", "hex": "#F9F2EB", "code": "ME16", "brand_code": "ME16"},
        {"name": "ME17", "hex": "#E7DCE6", "code": "ME17", "brand_code": "ME17"},
        {"name": "ME18", "hex": "#FFD3E6", "code": "ME18", "brand_code": "ME18"},
        {"name": "ME19", "hex": "#FFD5EC", "code": "ME19", "brand_code": "ME19"},
        {"name": "ME20", "hex": "#F3DCE8", "code": "ME20", "brand_code": "ME20"},
        {"name": "ME21", "hex": "#BD9CA3", "code": "ME21", "brand_code": "ME21"},
        {"name": "ME22", "hex": "#C578A5", "code": "ME22", "brand_code": "ME22"},
        {"name": "ME23", "hex": "#A37A9B", "code": "ME23", "brand_code": "ME23"},
        {"name": "ME24", "hex": "#F4E8FF", "code": "ME24", "brand_code": "ME24"},
        {"name": "MF1", "hex": "#FF7F67", "code": "MF1", "brand_code": "MF1"},
        {"name": "MF2", "hex": "#FF5D46", "code": "MF2", "brand_code": "MF2"},
        {"name": "MF3", "hex": "#E3564A", "code": "MF3", "brand_code": "MF3"},
        {"name": "MF4", "hex": "#C7270D", "code": "MF4", "brand_code": "MF4"},
        {"name": "MF5", "hex": "#BE0A27", "code": "MF5", "brand_code": "MF5"},
        {"name": "MF6", "hex": "#83411E", "code": "MF6", "brand_code": "MF6"},
        {"name": "MF7", "hex": "#730037", "code": "MF7", "brand_code": "MF7"},
        {"name": "MF8", "hex": "#AB0022", "code": "MF8", "brand_code": "MF8"},
        {"name": "MF9", "hex": "#DE7995", "code": "MF9", "brand_code": "MF9"},
        {"name": "MF10", "hex": "#AB613C", "code": "MF10", "brand_code": "MF10"},
        {"name": "MF11", "hex": "#5C2929", "code": "MF11", "brand_code": "MF11"},
        {"name": "MF12", "hex": "#F34461", "code": "MF12", "brand_code": "MF12"},
        {"name": "MF13", "hex": "#C64239", "code": "MF13", "brand_code": "MF13"},
        {"name": "MF14", "hex": "#FFA5BB", "code": "MF14", "brand_code": "MF14"},
        {"name": "MF15", "hex": "#BC0018", "code": "MF15", "brand_code": "MF15"},
        {"name": "MF16", "hex": "#FFD7CB", "code": "MF16", "brand_code": "MF16"},
        {"name": "MF17", "hex": "#F19D8A", "code": "MF17", "brand_code": "MF17"},
        {"name": "MF18", "hex": "#DC7B45", "code": "MF18", "brand_code": "MF18"},
        {"name": "MF19", "hex": "#C74651", "code": "MF19", "brand_code": "MF19"},
        {"name": "MF20", "hex": "#D8A89E", "code": "MF20", "brand_code": "MF20"},
        {"name": "MF21", "hex": "#EB9DB9", "code": "MF21", "brand_code": "MF21"},
        {"name": "MF22", "hex": "#FFD4D4", "code": "MF22", "brand_code": "MF22"},
        {"name": "MF23", "hex": "#EA8474", "code": "MF23", "brand_code": "MF23"},
        {"name": "MF24", "hex": "#F7C1C5", "code": "MF24", "brand_code": "MF24"},
        {"name": "MF25", "hex": "#FC5768", "code": "MF25", "brand_code": "MF25"},
        {"name": "MG1", "hex": "#FFE7C8", "code": "MG1", "brand_code": "MG1"},
        {"name": "MG2", "hex": "#FFD6C3", "code": "MG2", "brand_code": "MG2"},
        {"name": "MG3", "hex": "#EEB694", "code": "MG3", "brand_code": "MG3"},
        {"name": "MG4", "hex": "#D9A58C", "code": "MG4", "brand_code": "MG4"},
        {"name": "MG5", "hex": "#F49630", "code": "MG5", "brand_code": "MG5"},
        {"name": "MG6", "hex": "#F19937", "code": "MG6", "brand_code": "MG6"},
        {"name": "MG7", "hex": "#AC745B", "code": "MG7", "brand_code": "MG7"},
        {"name": "MG8", "hex": "#694A42", "code": "MG8", "brand_code": "MG8"},
        {"name": "MG9", "hex": "#F7CC9D", "code": "MG9", "brand_code": "MG9"},
        {"name": "MG10", "hex": "#C7832F", "code": "MG10", "brand_code": "MG10"},
        {"name": "MG11", "hex": "#D3C391", "code": "MG11", "brand_code": "MG11"},
        {"name": "MG12", "hex": "#E6B986", "code": "MG12", "brand_code": "MG12"},
        {"name": "MG13", "hex": "#C67B4F", "code": "MG13", "brand_code": "MG13"},
        {"name": "MG14", "hex": "#8D6242", "code": "MG14", "brand_code": "MG14"},
        {"name": "MG15", "hex": "#F6F7E2", "code": "MG15", "brand_code": "MG15"},
        {"name": "MG16", "hex": "#F2E7D7", "code": "MG16", "brand_code": "MG16"},
        {"name": "MG17", "hex": "#786562", "code": "MG17", "brand_code": "MG17"},
        {"name": "MG18", "hex": "#FEF5EB", "code": "MG18", "brand_code": "MG18"},
        {"name": "MG19", "hex": "#F0AB47", "code": "MG19", "brand_code": "MG19"},
        {"name": "MG20", "hex": "#AE6949", "code": "MG20", "brand_code": "MG20"},
        {"name": "MG21", "hex": "#BF8C6E", "code": "MG21", "brand_code": "MG21"},
        {"name": "MH2", "hex": "#FFFFFF", "code": "MH2", "brand_code": "MH2"},
        {"name": "MH3", "hex": "#9B9B9B", "code": "MH3", "brand_code": "MH3"},
        {"name": "MH4", "hex": "#6D6D6D", "code": "MH4", "brand_code": "MH4"},
        {"name": "MH5", "hex": "#4D4D4D", "code": "MH5", "brand_code": "MH5"},
        {"name": "MH6", "hex": "#3A3A3A", "code": "MH6", "brand_code": "MH6"},
        {"name": "MH7", "hex": "#000000", "code": "MH7", "brand_code": "MH7"},
        {"name": "MH8", "hex": "#FFF0F1", "code": "MH8", "brand_code": "MH8"},
        {"name": "MH9", "hex": "#E3E6DF", "code": "MH9", "brand_code": "MH9"},
        {"name": "MH10", "hex": "#E2E0E7", "code": "MH10", "brand_code": "MH10"},
        {"name": "MH11", "hex": "#BCB8B5", "code": "MH11", "brand_code": "MH11"},
        {"name": "MH12", "hex": "#F7F3E1", "code": "MH12", "brand_code": "MH12"},
        {"name": "MH13", "hex": "#EADDC8", "code": "MH13", "brand_code": "MH13"},
        {"name": "MH14", "hex": "#B8C8C5", "code": "MH14", "brand_code": "MH14"},
        {"name": "MH15", "hex": "#99ABAC", "code": "MH15", "brand_code": "MH15"},
        {"name": "MH16", "hex": "#444236", "code": "MH16", "brand_code": "MH16"},
        {"name": "MH17", "hex": "#FAFBF5", "code": "MH17", "brand_code": "MH17"},
        {"name": "MH18", "hex": "#FEFEEE", "code": "MH18", "brand_code": "MH18"},
        {"name": "MH19", "hex": "#FBF2E4", "code": "MH19", "brand_code": "MH19"},
        {"name": "MH20", "hex": "#9EAEAD", "code": "MH20", "brand_code": "MH20"},
        {"name": "MH21", "hex": "#FDFFF2", "code": "MH21", "brand_code": "MH21"},
        {"name": "MH22", "hex": "#EDEDE7", "code": "MH22", "brand_code": "MH22"},
        {"name": "MH23", "hex": "#B4B8A7", "code": "MH23", "brand_code": "MH23"},
        {"name": "MM1", "hex": "#AEBBA8", "code": "MM1", "brand_code": "MM1"},
        {"name": "MM2", "hex": "#729376", "code": "MM2", "brand_code": "MM2"},
        {"name": "MM3", "hex": "#6A8890", "code": "MM3", "brand_code": "MM3"},
        {"name": "MM4", "hex": "#BEB39D", "code": "MM4", "brand_code": "MM4"},
        {"name": "MM5", "hex": "#B8B78C", "code": "MM5", "brand_code": "MM5"},
        {"name": "MM6", "hex": "#B2AC93", "code": "MM6", "brand_code": "MM6"},
        {"name": "MM7", "hex": "#BC9F94", "code": "MM7", "brand_code": "MM7"},
        {"name": "MM8", "hex": "#968381", "code": "MM8", "brand_code": "MM8"},
        {"name": "MM9", "hex": "#B39D88", "code": "MM9", "brand_code": "MM9"},
        {"name": "MM10", "hex": "#B796A3", "code": "MM10", "brand_code": "MM10"},
        {"name": "MM11", "hex": "#B096B9", "code": "MM11", "brand_code": "MM11"},
        {"name": "MM12", "hex": "#685951", "code": "MM12", "brand_code": "MM12"},
        {"name": "MM13", "hex": "#C79582", "code": "MM13", "brand_code": "MM13"},
        {"name": "MM14", "hex": "#CA694F", "code": "MM14", "brand_code": "MM14"},
        {"name": "MM15", "hex": "#929FA9", "code": "MM15", "brand_code": "MM15"}
]

# Artkal R-5mm (89 colors)
ARTKAL_R_COLORS = [
        {"name": "White", "hex": "#EAEEF3", "code": "R01", "brand_code": "R01"},
        {"name": "Burning Sand", "hex": "#EE927C", "code": "R02", "brand_code": "R02"},
        {"name": "Tangerine", "hex": "#FFA630", "code": "R03", "brand_code": "R03"},
        {"name": "Orange", "hex": "#EB6027", "code": "R04", "brand_code": "R04"},
        {"name": "Tall Poppy", "hex": "#CB3531", "code": "R05", "brand_code": "R05"},
        {"name": "Raspberry Pink", "hex": "#EF67B2", "code": "R06", "brand_code": "R06"},
        {"name": "Gray", "hex": "#959698", "code": "R07", "brand_code": "R07"},
        {"name": "Emerald", "hex": "#1FC467", "code": "R08", "brand_code": "R08"},
        {"name": "Dark Green", "hex": "#00685E", "code": "R09", "brand_code": "R09"},
        {"name": "Baby Blue", "hex": "#2EABD8", "code": "R10", "brand_code": "R10"},
        {"name": "Dark Blue", "hex": "#004FA4", "code": "R11", "brand_code": "R11"},
        {"name": "Pastel Lavender", "hex": "#9165B2", "code": "R12", "brand_code": "R12"},
        {"name": "Black", "hex": "#292A2B", "code": "R13", "brand_code": "R13"},
        {"name": "Sandstorm", "hex": "#E1C835", "code": "R14", "brand_code": "R14"},
        {"name": "Redwood", "hex": "#9A4541", "code": "R15", "brand_code": "R15"},
        {"name": "Brown", "hex": "#65463D", "code": "R16", "brand_code": "R16"},
        {"name": "Light Brown", "hex": "#895D49", "code": "R17", "brand_code": "R17"},
        {"name": "Sand", "hex": "#DCA384", "code": "R18", "brand_code": "R18"},
        {"name": "Bubble Gun", "hex": "#F2BFB8", "code": "R19", "brand_code": "R19"},
        {"name": "Green", "hex": "#009053", "code": "R20", "brand_code": "R20"},
        {"name": "Pastel Green", "hex": "#8BB23A", "code": "R21", "brand_code": "R21"},
        {"name": "Purple", "hex": "#48337E", "code": "R22", "brand_code": "R22"},
        {"name": "Royal Purple", "hex": "#644FA4", "code": "R23", "brand_code": "R23"},
        {"name": "True Blue", "hex": "#0078BF", "code": "R24", "brand_code": "R24"},
        {"name": "Hot Pink", "hex": "#DC519A", "code": "R25", "brand_code": "R25"},
        {"name": "Magenta", "hex": "#DA4383", "code": "R26", "brand_code": "R26"},
        {"name": "Yellow", "hex": "#EAC125", "code": "R27", "brand_code": "R27"},
        {"name": "Lily Pink", "hex": "#DDA1CC", "code": "R28", "brand_code": "R28"},
        {"name": "Pastel Yellow", "hex": "#E1D367", "code": "R29", "brand_code": "R29"},
        {"name": "Shadow Green", "hex": "#9EC9CD", "code": "R30", "brand_code": "R30"},
        {"name": "Sea Mist", "hex": "#B2D7CE", "code": "R31", "brand_code": "R31"},
        {"name": "Beeswax", "hex": "#EED39E", "code": "R32", "brand_code": "R32"},
        {"name": "Maverick", "hex": "#C0B7D7", "code": "R33", "brand_code": "R33"},
        {"name": "Red", "hex": "#B61927", "code": "R34", "brand_code": "R34"},
        {"name": "Mona Lisa", "hex": "#E1CCD2", "code": "R35", "brand_code": "R35"},
        {"name": "Old Pink", "hex": "#CE6D83", "code": "R36", "brand_code": "R36"},
        {"name": "Blue-Green", "hex": "#60BFCB", "code": "R37", "brand_code": "R37"},
        {"name": "Burgundy", "hex": "#A3134A", "code": "R38", "brand_code": "R38"},
        {"name": "Yellow Orange", "hex": "#E68739", "code": "R39", "brand_code": "R39"},
        {"name": "Carnation Pink", "hex": "#E182B0", "code": "R40", "brand_code": "R40"},
        {"name": "Copper", "hex": "#9D5B2E", "code": "R41", "brand_code": "R41"},
        {"name": "Silver", "hex": "#676B73", "code": "R42", "brand_code": "R42"},
        {"name": "Dark Gray", "hex": "#70757B", "code": "R43", "brand_code": "R43"},
        {"name": "Sky Blue", "hex": "#A7CDDE", "code": "R44", "brand_code": "R44"},
        {"name": "Medium Turquoise", "hex": "#00A5A1", "code": "R45", "brand_code": "R45"},
        {"name": "Bright Green", "hex": "#8EC324", "code": "R46", "brand_code": "R46"},
        {"name": "Marigold", "hex": "#B27938", "code": "R47", "brand_code": "R47"},
        {"name": "Corn", "hex": "#ECC03D", "code": "R48", "brand_code": "R48"},
        {"name": "Mulberry Wood", "hex": "#921E5D", "code": "R49", "brand_code": "R49"},
        {"name": "Mandys Pink", "hex": "#E2A488", "code": "R50", "brand_code": "R50"},
        {"name": "Spring Sun", "hex": "#DFDABD", "code": "R51", "brand_code": "R51"},
        {"name": "Picasso", "hex": "#EADE7F", "code": "R52", "brand_code": "R52"},
        {"name": "Turquoise", "hex": "#55A4D9", "code": "R53", "brand_code": "R53"},
        {"name": "Light Blue", "hex": "#0084CE", "code": "R54", "brand_code": "R54"},
        {"name": "Black Rock", "hex": "#36384D", "code": "R55", "brand_code": "R55"},
        {"name": "Pistachio", "hex": "#97CF87", "code": "R57", "brand_code": "R57"},
        {"name": "Canary", "hex": "#E2E65D", "code": "R58", "brand_code": "R58"},
        {"name": "Bright Carrot", "hex": "#F96F40", "code": "R59", "brand_code": "R59"},
        {"name": "Blaze Orange", "hex": "#E5533C", "code": "R60", "brand_code": "R60"},
        {"name": "Vanilla", "hex": "#E9C1A6", "code": "R61", "brand_code": "R61"},
        {"name": "Buccaneer", "hex": "#B35540", "code": "R63", "brand_code": "R63"},
        {"name": "Paprika", "hex": "#B11836", "code": "R64", "brand_code": "R64"},
        {"name": "Lavender", "hex": "#8A7EC2", "code": "R66", "brand_code": "R66"},
        {"name": "Key Lomen Pie", "hex": "#CDC03F", "code": "R68", "brand_code": "R68"},
        {"name": "Green Tea", "hex": "#00765F", "code": "R69", "brand_code": "R69"},
        {"name": "Metallic Gold", "hex": "#696046", "code": "R70", "brand_code": "R70"},
        {"name": "Tan", "hex": "#CC9B74", "code": "R71", "brand_code": "R71"},
        {"name": "Mine Shaft", "hex": "#383E44", "code": "R72", "brand_code": "R72"},
        {"name": "Jade Green", "hex": "#007D2B", "code": "R73", "brand_code": "R73"},
        {"name": "Light Sea Blue", "hex": "#68C4D2", "code": "R74", "brand_code": "R74"},
        {"name": "Azure", "hex": "#009EC2", "code": "R75", "brand_code": "R75"},
        {"name": "Sea Blue", "hex": "#0093A9", "code": "R76", "brand_code": "R76"},
        {"name": "Ghost While", "hex": "#D4D8D3", "code": "R77", "brand_code": "R77"},
        {"name": "Ash Grey", "hex": "#C2C4C2", "code": "R78", "brand_code": "R78"},
        {"name": "Light Gray", "hex": "#A7ACAD", "code": "R79", "brand_code": "R79"},
        {"name": "Pastel Orange", "hex": "#D9B35E", "code": "R80", "brand_code": "R80"},
        {"name": "Deer", "hex": "#BF9168", "code": "R81", "brand_code": "R81"},
        {"name": "Clay", "hex": "#AA744E", "code": "R82", "brand_code": "R82"},
        {"name": "Sienna", "hex": "#BB6833", "code": "R83", "brand_code": "R83"},
        {"name": "Deep Chestnut", "hex": "#BE5D65", "code": "R84", "brand_code": "R84"},
        {"name": "Red Wine", "hex": "#99323A", "code": "R85", "brand_code": "R85"},
        {"name": "Goldenrod", "hex": "#E8AE00", "code": "R86", "brand_code": "R86"},
        {"name": "Coral Red", "hex": "#EC625E", "code": "R87", "brand_code": "R87"},
        {"name": "Charcoal Gray", "hex": "#565A5E", "code": "R88", "brand_code": "R88"},
        {"name": "Drark Algae", "hex": "#ADAD29", "code": "R89", "brand_code": "R89"},
        {"name": "Dark Olive", "hex": "#8F8E3C", "code": "R90", "brand_code": "R90"},
        {"name": "Steel Blue", "hex": "#5AB0BF", "code": "R91", "brand_code": "R91"},
        {"name": "Dark Steel Blue", "hex": "#0084B2", "code": "R92", "brand_code": "R92"},
        {"name": "Brunswick Green", "hex": "#153838", "code": "R93", "brand_code": "R93"}
]

# Artkal S-5mm (199 colors)
ARTKAL_S_COLORS = [
        {"name": "White", "hex": "#EAEEF3", "code": "S01", "brand_code": "S01"},
        {"name": "Burning Sand", "hex": "#EE927C", "code": "S02", "brand_code": "S02"},
        {"name": "Tangerine", "hex": "#FFA630", "code": "S03", "brand_code": "S03"},
        {"name": "Orange", "hex": "#EB6027", "code": "S04", "brand_code": "S04"},
        {"name": "Tall Poppy", "hex": "#CB3531", "code": "S05", "brand_code": "S05"},
        {"name": "Raspberry Pink", "hex": "#EF67B2", "code": "S06", "brand_code": "S06"},
        {"name": "Gray", "hex": "#959698", "code": "S07", "brand_code": "S07"},
        {"name": "Emerald", "hex": "#1FC467", "code": "S08", "brand_code": "S08"},
        {"name": "Dark Green", "hex": "#00685E", "code": "S09", "brand_code": "S09"},
        {"name": "Baby Blue", "hex": "#2EABD8", "code": "S10", "brand_code": "S10"},
        {"name": "Dark Blue", "hex": "#004FA4", "code": "S11", "brand_code": "S11"},
        {"name": "Pastel Lavender", "hex": "#9165B2", "code": "S12", "brand_code": "S12"},
        {"name": "Black", "hex": "#292A2B", "code": "S13", "brand_code": "S13"},
        {"name": "Sandstorm", "hex": "#E1C835", "code": "S14", "brand_code": "S14"},
        {"name": "Redwood", "hex": "#9A4541", "code": "S15", "brand_code": "S15"},
        {"name": "Brown", "hex": "#65463D", "code": "S16", "brand_code": "S16"},
        {"name": "Light Brown", "hex": "#895D49", "code": "S17", "brand_code": "S17"},
        {"name": "Sand", "hex": "#DCA384", "code": "S18", "brand_code": "S18"},
        {"name": "Bubble Gun", "hex": "#F2BFB8", "code": "S19", "brand_code": "S19"},
        {"name": "Green", "hex": "#009053", "code": "S20", "brand_code": "S20"},
        {"name": "Pastel Green", "hex": "#8BB23A", "code": "S21", "brand_code": "S21"},
        {"name": "Purple", "hex": "#48337E", "code": "S22", "brand_code": "S22"},
        {"name": "Royal Purple", "hex": "#644FA4", "code": "S23", "brand_code": "S23"},
        {"name": "True Blue", "hex": "#0078BF", "code": "S24", "brand_code": "S24"},
        {"name": "Hot Pink", "hex": "#DC519A", "code": "S25", "brand_code": "S25"},
        {"name": "Magenta", "hex": "#DA4383", "code": "S26", "brand_code": "S26"},
        {"name": "Yellow", "hex": "#EAC125", "code": "S27", "brand_code": "S27"},
        {"name": "Lily Pink", "hex": "#DDA1CC", "code": "S28", "brand_code": "S28"},
        {"name": "Pastel Yellow", "hex": "#E1D367", "code": "S29", "brand_code": "S29"},
        {"name": "Shadow Green", "hex": "#9EC9CD", "code": "S30", "brand_code": "S30"},
        {"name": "Sea Mist", "hex": "#B2D7CE", "code": "S31", "brand_code": "S31"},
        {"name": "Beeswax", "hex": "#EED39E", "code": "S32", "brand_code": "S32"},
        {"name": "Maverick", "hex": "#C0B7D7", "code": "S33", "brand_code": "S33"},
        {"name": "Red", "hex": "#B61927", "code": "S34", "brand_code": "S34"},
        {"name": "Mona Lisa", "hex": "#E1CCD2", "code": "S35", "brand_code": "S35"},
        {"name": "Old Pink", "hex": "#CE6D83", "code": "S36", "brand_code": "S36"},
        {"name": "Blue-Green", "hex": "#60BFCB", "code": "S37", "brand_code": "S37"},
        {"name": "Burgundy", "hex": "#A3134A", "code": "S38", "brand_code": "S38"},
        {"name": "Yellow Orange", "hex": "#E68739", "code": "S39", "brand_code": "S39"},
        {"name": "Carnation Pink", "hex": "#E182B0", "code": "S40", "brand_code": "S40"},
        {"name": "Copper", "hex": "#9D5B2E", "code": "S41", "brand_code": "S41"},
        {"name": "Silver", "hex": "#676B73", "code": "S42", "brand_code": "S42"},
        {"name": "Dark Gray", "hex": "#70757B", "code": "S43", "brand_code": "S43"},
        {"name": "Sky Blue", "hex": "#A7CDDE", "code": "S44", "brand_code": "S44"},
        {"name": "Medium Turquoise", "hex": "#00A5A1", "code": "S45", "brand_code": "S45"},
        {"name": "Bright Green", "hex": "#8EC324", "code": "S46", "brand_code": "S46"},
        {"name": "Marigold", "hex": "#B27938", "code": "S47", "brand_code": "S47"},
        {"name": "Corn", "hex": "#ECC03D", "code": "S48", "brand_code": "S48"},
        {"name": "Mulberry Wood", "hex": "#921E5D", "code": "S49", "brand_code": "S49"},
        {"name": "Mandys Pink", "hex": "#E2A488", "code": "S50", "brand_code": "S50"},
        {"name": "Spring Sun", "hex": "#DFDABD", "code": "S51", "brand_code": "S51"},
        {"name": "Picasso", "hex": "#EADE7F", "code": "S52", "brand_code": "S52"},
        {"name": "Turquoise", "hex": "#55A4D9", "code": "S53", "brand_code": "S53"},
        {"name": "Light Blue", "hex": "#0084CE", "code": "S54", "brand_code": "S54"},
        {"name": "Pistachio", "hex": "#97CF87", "code": "S55", "brand_code": "S55"},
        {"name": "Bright Carrot", "hex": "#F96F40", "code": "S56", "brand_code": "S56"},
        {"name": "Buccaneer", "hex": "#B35540", "code": "S57", "brand_code": "S57"},
        {"name": "Paprika", "hex": "#B11836", "code": "S58", "brand_code": "S58"},
        {"name": "Butterfly Bush", "hex": "#4F3989", "code": "S59", "brand_code": "S59"},
        {"name": "Lavender", "hex": "#8A7EC2", "code": "S60", "brand_code": "S60"},
        {"name": "Key Lomen Pie", "hex": "#CDC03F", "code": "S61", "brand_code": "S61"},
        {"name": "Green Tea", "hex": "#00765F", "code": "S62", "brand_code": "S62"},
        {"name": "Metallic Gold", "hex": "#696046", "code": "S63", "brand_code": "S63"},
        {"name": "Black Rock", "hex": "#36384D", "code": "S64", "brand_code": "S64"},
        {"name": "Canary", "hex": "#E2E65D", "code": "S65", "brand_code": "S65"},
        {"name": "Blaze Orange", "hex": "#E5533C", "code": "S66", "brand_code": "S66"},
        {"name": "Vanilla", "hex": "#E9C1A6", "code": "S67", "brand_code": "S67"},
        {"name": "Tan", "hex": "#CC9B74", "code": "S68", "brand_code": "S68"},
        {"name": "Mine Shaft", "hex": "#383E44", "code": "S69", "brand_code": "S69"},
        {"name": "Drark Algae", "hex": "#ADAD29", "code": "S70", "brand_code": "S70"},
        {"name": "Jade Green", "hex": "#007D2B", "code": "S71", "brand_code": "S71"},
        {"name": "Light Sea Blue", "hex": "#68C4D2", "code": "S72", "brand_code": "S72"},
        {"name": "Steel Blue", "hex": "#5AB0BF", "code": "S73", "brand_code": "S73"},
        {"name": "Azure", "hex": "#009EC2", "code": "S74", "brand_code": "S74"},
        {"name": "Dark Steel Blue", "hex": "#0084B2", "code": "S75", "brand_code": "S75"},
        {"name": "Sea Blue", "hex": "#0093A9", "code": "S76", "brand_code": "S76"},
        {"name": "Ghost While", "hex": "#D4D8D3", "code": "S77", "brand_code": "S77"},
        {"name": "Ash Grey", "hex": "#C2C4C2", "code": "S78", "brand_code": "S78"},
        {"name": "Light Gray", "hex": "#A7ACAD", "code": "S79", "brand_code": "S79"},
        {"name": "Dark Olive", "hex": "#8F8E3C", "code": "S80", "brand_code": "S80"},
        {"name": "Deer", "hex": "#BF9168", "code": "S81", "brand_code": "S81"},
        {"name": "Clay", "hex": "#AA744E", "code": "S82", "brand_code": "S82"},
        {"name": "Sienna", "hex": "#BB6833", "code": "S83", "brand_code": "S83"},
        {"name": "Deep Chestnut", "hex": "#BE5D65", "code": "S84", "brand_code": "S84"},
        {"name": "Red Wine", "hex": "#99323A", "code": "S85", "brand_code": "S85"},
        {"name": "Goldenrod", "hex": "#E8AE00", "code": "S86", "brand_code": "S86"},
        {"name": "Coral Red", "hex": "#EC625E", "code": "S87", "brand_code": "S87"},
        {"name": "Dark Pink", "hex": "#D62779", "code": "S88", "brand_code": "S88"},
        {"name": "Charcoal Gray", "hex": "#565A5E", "code": "S89", "brand_code": "S89"},
        {"name": "Pastel Orange", "hex": "#D9B35E", "code": "S90", "brand_code": "S90"},
        {"name": "Brunswick Green", "hex": "#153838", "code": "S91", "brand_code": "S91"},
        {"name": "Dandelion", "hex": "#CEA433", "code": "S92", "brand_code": "S92"},
        {"name": "Pale Skin", "hex": "#DCB794", "code": "S93", "brand_code": "S93"},
        {"name": "Warm Blush", "hex": "#DD9285", "code": "S94", "brand_code": "S94"},
        {"name": "Salmon", "hex": "#E07B69", "code": "S95", "brand_code": "S95"},
        {"name": "Apricot", "hex": "#EF7F61", "code": "S96", "brand_code": "S96"},
        {"name": "Papaya", "hex": "#DC772B", "code": "S97", "brand_code": "S97"},
        {"name": "Himalaya Blue", "hex": "#6AAEDB", "code": "S98", "brand_code": "S98"},
        {"name": "Waterfall", "hex": "#61BBD3", "code": "S99", "brand_code": "S99"},
        {"name": "Lagoon", "hex": "#279BBE", "code": "S100", "brand_code": "S100"},
        {"name": "Electric Blue", "hex": "#00A7E3", "code": "S101", "brand_code": "S101"},
        {"name": "Pool Blue", "hex": "#0077CA", "code": "S102", "brand_code": "S102"},
        {"name": "Caribbian Blue", "hex": "#005AA9", "code": "S103", "brand_code": "S103"},
        {"name": "Deep Water", "hex": "#007F9E", "code": "S104", "brand_code": "S104"},
        {"name": "Petrol Blue", "hex": "#007D91", "code": "S105", "brand_code": "S105"},
        {"name": "Wegdewood Blue", "hex": "#00649A", "code": "S106", "brand_code": "S106"},
        {"name": "Pond Blue", "hex": "#006C9F", "code": "S107", "brand_code": "S107"},
        {"name": "Seashell Beige", "hex": "#CFC179", "code": "S108", "brand_code": "S108"},
        {"name": "Beige", "hex": "#C4AE64", "code": "S109", "brand_code": "S109"},
        {"name": "Beach Beige", "hex": "#AB9745", "code": "S110", "brand_code": "S110"},
        {"name": "Caffe Latté", "hex": "#978138", "code": "S111", "brand_code": "S111"},
        {"name": "Oaktree Brown", "hex": "#907C41", "code": "S112", "brand_code": "S112"},
        {"name": "Khaki", "hex": "#B6AE84", "code": "S113", "brand_code": "S113"},
        {"name": "Light Greengray", "hex": "#A59F65", "code": "S114", "brand_code": "S114"},
        {"name": "Mossy Green", "hex": "#938D54", "code": "S115", "brand_code": "S115"},
        {"name": "Earth Green", "hex": "#8D8B51", "code": "S116", "brand_code": "S116"},
        {"name": "Sage Green", "hex": "#7F7E49", "code": "S117", "brand_code": "S117"},
        {"name": "Pinetree Green", "hex": "#5B6E35", "code": "S118", "brand_code": "S118"},
        {"name": "Frosty Blue", "hex": "#8AD5C9", "code": "S119", "brand_code": "S119"},
        {"name": "Polar Mint", "hex": "#7CD2A5", "code": "S120", "brand_code": "S120"},
        {"name": "Celadon Green", "hex": "#72AC9A", "code": "S121", "brand_code": "S121"},
        {"name": "Eucalyptus", "hex": "#00B26F", "code": "S122", "brand_code": "S122"},
        {"name": "Clover Field", "hex": "#3EB724", "code": "S123", "brand_code": "S123"},
        {"name": "Pooltable Felt", "hex": "#0D7535", "code": "S124", "brand_code": "S124"},
        {"name": "Snake Green", "hex": "#007D6E", "code": "S125", "brand_code": "S125"},
        {"name": "Dark Eucalyptus", "hex": "#006E69", "code": "S126", "brand_code": "S126"},
        {"name": "Marsmallow Rose", "hex": "#DFC3E1", "code": "S127", "brand_code": "S127"},
        {"name": "Light Grape", "hex": "#D38ED4", "code": "S128", "brand_code": "S128"},
        {"name": "Rosebud Pink", "hex": "#D5A6BA", "code": "S129", "brand_code": "S129"},
        {"name": "Fuschia", "hex": "#D6668E", "code": "S130", "brand_code": "S130"},
        {"name": "Candy Violet", "hex": "#B8AAD9", "code": "S131", "brand_code": "S131"},
        {"name": "Flamingo", "hex": "#DF486D", "code": "S132", "brand_code": "S132"},
        {"name": "Pink Plum", "hex": "#BC3CA6", "code": "S133", "brand_code": "S133"},
        {"name": "Amethyst", "hex": "#803897", "code": "S134", "brand_code": "S134"},
        {"name": "Moonlight Blue", "hex": "#A7BAE1", "code": "S135", "brand_code": "S135"},
        {"name": "Summer Rain", "hex": "#AFB8DF", "code": "S136", "brand_code": "S136"},
        {"name": "Azur Blue", "hex": "#6B9AD4", "code": "S137", "brand_code": "S137"},
        {"name": "Cornflower Blue", "hex": "#5A89CE", "code": "S138", "brand_code": "S138"},
        {"name": "Forget Me Not", "hex": "#658AD0", "code": "S139", "brand_code": "S139"},
        {"name": "Indigo", "hex": "#566CBD", "code": "S140", "brand_code": "S140"},
        {"name": "Horizon Blue", "hex": "#4D74C6", "code": "S141", "brand_code": "S141"},
        {"name": "Cobolt", "hex": "#416DBE", "code": "S142", "brand_code": "S142"},
        {"name": "Royal Blue", "hex": "#30429E", "code": "S143", "brand_code": "S143"},
        {"name": "Marine", "hex": "#024288", "code": "S144", "brand_code": "S144"},
        {"name": "Pale Yellow Moss", "hex": "#D6CA6A", "code": "S145", "brand_code": "S145"},
        {"name": "Bloodrose Red", "hex": "#9D1A38", "code": "S146", "brand_code": "S146"},
        {"name": "Spearmint", "hex": "#80B7A1", "code": "S147", "brand_code": "S147"},
        {"name": "Mocha", "hex": "#7A594F", "code": "S148", "brand_code": "S148"},
        {"name": "Creme", "hex": "#EFDBA1", "code": "S149", "brand_code": "S149"},
        {"name": "Iris Violet", "hex": "#8884D0", "code": "S150", "brand_code": "S150"},
        {"name": "Forrest Green", "hex": "#345621", "code": "S151", "brand_code": "S151"},
        {"name": "Lilac", "hex": "#AEADDC", "code": "S152", "brand_code": "S152"},
        {"name": "Pale Lilac", "hex": "#BCC3E1", "code": "S153", "brand_code": "S153"},
        {"name": "Sahara Sand", "hex": "#E3C09A", "code": "S154", "brand_code": "S154"},
        {"name": "Sunkissed Teint", "hex": "#C58B60", "code": "S155", "brand_code": "S155"},
        {"name": "Steel Grey", "hex": "#5A5F65", "code": "S156", "brand_code": "S156"},
        {"name": "Iron Grey", "hex": "#4C5156", "code": "S157", "brand_code": "S157"},
        {"name": "Pepper", "hex": "#3A3E42", "code": "S158", "brand_code": "S158"},
        {"name": "Oslo Gray", "hex": "#82878B", "code": "S159", "brand_code": "S159"},
        {"name": "Moon", "hex": "#F1F4FA", "code": "SE1", "brand_code": "SE1"},
        {"name": "Raincloud", "hex": "#A2B2D3", "code": "SE2", "brand_code": "SE2"},
        {"name": "Winter", "hex": "#83A6DC", "code": "SE3", "brand_code": "SE3"},
        {"name": "Tide", "hex": "#70D8ED", "code": "SE4", "brand_code": "SE4"},
        {"name": "Aquamarine", "hex": "#69E3D5", "code": "SE5", "brand_code": "SE5"},
        {"name": "Neptune", "hex": "#2A63C8", "code": "SE6", "brand_code": "SE6"},
        {"name": "Rose Quartz", "hex": "#D5AEC9", "code": "SE7", "brand_code": "SE7"},
        {"name": "Mauve", "hex": "#AF739A", "code": "SE8", "brand_code": "SE8"},
        {"name": "Dark Mauve", "hex": "#704B6D", "code": "SE9", "brand_code": "SE9"},
        {"name": "Wild Berry", "hex": "#D977CD", "code": "SE10", "brand_code": "SE10"},
        {"name": "Sugar Plum", "hex": "#B643AC", "code": "SE11", "brand_code": "SE11"},
        {"name": "Desert", "hex": "#DEB181", "code": "SE12", "brand_code": "SE12"},
        {"name": "Peanut", "hex": "#BC9D77", "code": "SE13", "brand_code": "SE13"},
        {"name": "Toffee", "hex": "#AC7F5D", "code": "SE14", "brand_code": "SE14"},
        {"name": "Bark", "hex": "#A37E66", "code": "SE15", "brand_code": "SE15"},
        {"name": "Glow Yellow", "hex": "#C6C0B4", "code": "SG1", "brand_code": "SG1"},
        {"name": "Glow Pink", "hex": "#DFABBC", "code": "SG2", "brand_code": "SG2"},
        {"name": "Glow Blue", "hex": "#6FADC1", "code": "SG3", "brand_code": "SG3"},
        {"name": "Glitter Blue", "hex": "#3687B2", "code": "SL1", "brand_code": "SL1"},
        {"name": "Glitter Green", "hex": "#117C52", "code": "SL2", "brand_code": "SL2"},
        {"name": "Glitter Red", "hex": "#C22933", "code": "SL3", "brand_code": "SL3"},
        {"name": "Glitter Yellow", "hex": "#CDBD00", "code": "SL4", "brand_code": "SL4"},
        {"name": "Neon Orange", "hex": "#FF7405", "code": "SN1", "brand_code": "SN1"},
        {"name": "Neon Green", "hex": "#01C63E", "code": "SN2", "brand_code": "SN2"},
        {"name": "Neon Yellow", "hex": "#F2F33C", "code": "SN3", "brand_code": "SN3"},
        {"name": "Neon Rose", "hex": "#FF477A", "code": "SN4", "brand_code": "SN4"},
        {"name": "Pearlescent Green", "hex": "#93CA87", "code": "SP1", "brand_code": "SP1"},
        {"name": "Pearlescent Tangerine", "hex": "#FE7F54", "code": "SP2", "brand_code": "SP2"},
        {"name": "Pearlescent Orange", "hex": "#F0A149", "code": "SP3", "brand_code": "SP3"},
        {"name": "Pearlescent Pink", "hex": "#DC9EA9", "code": "SP4", "brand_code": "SP4"},
        {"name": "Pearlescent Red", "hex": "#D63C53", "code": "SP5", "brand_code": "SP5"},
        {"name": "Pearlescent Blue", "hex": "#2C4E97", "code": "SP6", "brand_code": "SP6"},
        {"name": "Pearlescent Purple", "hex": "#64427E", "code": "SP7", "brand_code": "SP7"},
        {"name": "Pearlescent White", "hex": "#E0DBCA", "code": "SP8", "brand_code": "SP8"},
        {"name": "Transparent", "hex": "#C7BCB8", "code": "ST1", "brand_code": "ST1"},
        {"name": "Transparent Pink", "hex": "#F95498", "code": "ST2", "brand_code": "ST2"},
        {"name": "Transparent Tangering", "hex": "#FF7C45", "code": "ST3", "brand_code": "ST3"},
        {"name": "Transparent Yellow", "hex": "#DADF3D", "code": "ST4", "brand_code": "ST4"},
        {"name": "Transparent Green", "hex": "#0FAE58", "code": "ST5", "brand_code": "ST5"},
        {"name": "Transparent Purple", "hex": "#8477B3", "code": "ST6", "brand_code": "ST6"}
]

# Mard (291 colors)
MARD_COLORS = [
        {"name": "A1", "hex": "#FAF4C8", "code": "A1", "brand_code": "A1"},
        {"name": "A10", "hex": "#F77C31", "code": "A10", "brand_code": "A10"},
        {"name": "A11", "hex": "#FFDD99", "code": "A11", "brand_code": "A11"},
        {"name": "A12", "hex": "#FE9F72", "code": "A12", "brand_code": "A12"},
        {"name": "A13", "hex": "#FFC365", "code": "A13", "brand_code": "A13"},
        {"name": "A14", "hex": "#FD543D", "code": "A14", "brand_code": "A14"},
        {"name": "A15", "hex": "#FFF365", "code": "A15", "brand_code": "A15"},
        {"name": "A16", "hex": "#FFFF9F", "code": "A16", "brand_code": "A16"},
        {"name": "A17", "hex": "#FFE36E", "code": "A17", "brand_code": "A17"},
        {"name": "A18", "hex": "#FEBE7D", "code": "A18", "brand_code": "A18"},
        {"name": "A19", "hex": "#FD7C72", "code": "A19", "brand_code": "A19"},
        {"name": "A2", "hex": "#FFFFD5", "code": "A2", "brand_code": "A2"},
        {"name": "A20", "hex": "#FFD568", "code": "A20", "brand_code": "A20"},
        {"name": "A21", "hex": "#FFE395", "code": "A21", "brand_code": "A21"},
        {"name": "A22", "hex": "#F4F57D", "code": "A22", "brand_code": "A22"},
        {"name": "A23", "hex": "#E6C9B7", "code": "A23", "brand_code": "A23"},
        {"name": "A24", "hex": "#F7F8A2", "code": "A24", "brand_code": "A24"},
        {"name": "A25", "hex": "#FFD67D", "code": "A25", "brand_code": "A25"},
        {"name": "A26", "hex": "#FFC830", "code": "A26", "brand_code": "A26"},
        {"name": "A3", "hex": "#FEFF8B", "code": "A3", "brand_code": "A3"},
        {"name": "A4", "hex": "#FBED56", "code": "A4", "brand_code": "A4"},
        {"name": "A5", "hex": "#F4D738", "code": "A5", "brand_code": "A5"},
        {"name": "A6", "hex": "#FEAC4C", "code": "A6", "brand_code": "A6"},
        {"name": "A7", "hex": "#FE8B4C", "code": "A7", "brand_code": "A7"},
        {"name": "A8", "hex": "#FFDA45", "code": "A8", "brand_code": "A8"},
        {"name": "A9", "hex": "#FF995B", "code": "A9", "brand_code": "A9"},
        {"name": "B1", "hex": "#E6EE31", "code": "B1", "brand_code": "B1"},
        {"name": "B10", "hex": "#95D3C2", "code": "B10", "brand_code": "B10"},
        {"name": "B11", "hex": "#5D722A", "code": "B11", "brand_code": "B11"},
        {"name": "B12", "hex": "#166F41", "code": "B12", "brand_code": "B12"},
        {"name": "B13", "hex": "#CAEB7B", "code": "B13", "brand_code": "B13"},
        {"name": "B14", "hex": "#ADE946", "code": "B14", "brand_code": "B14"},
        {"name": "B15", "hex": "#2E5132", "code": "B15", "brand_code": "B15"},
        {"name": "B16", "hex": "#C5ED9C", "code": "B16", "brand_code": "B16"},
        {"name": "B17", "hex": "#9BB13A", "code": "B17", "brand_code": "B17"},
        {"name": "B18", "hex": "#E6EE49", "code": "B18", "brand_code": "B18"},
        {"name": "B19", "hex": "#24B88C", "code": "B19", "brand_code": "B19"},
        {"name": "B2", "hex": "#63F347", "code": "B2", "brand_code": "B2"},
        {"name": "B20", "hex": "#C2F0CC", "code": "B20", "brand_code": "B20"},
        {"name": "B21", "hex": "#156A6B", "code": "B21", "brand_code": "B21"},
        {"name": "B22", "hex": "#0B3C43", "code": "B22", "brand_code": "B22"},
        {"name": "B23", "hex": "#303A21", "code": "B23", "brand_code": "B23"},
        {"name": "B24", "hex": "#EEFCA5", "code": "B24", "brand_code": "B24"},
        {"name": "B25", "hex": "#4E846D", "code": "B25", "brand_code": "B25"},
        {"name": "B26", "hex": "#8D7A35", "code": "B26", "brand_code": "B26"},
        {"name": "B27", "hex": "#CCE1AF", "code": "B27", "brand_code": "B27"},
        {"name": "B28", "hex": "#9EE5B9", "code": "B28", "brand_code": "B28"},
        {"name": "B29", "hex": "#C5E254", "code": "B29", "brand_code": "B29"},
        {"name": "B3", "hex": "#9EF780", "code": "B3", "brand_code": "B3"},
        {"name": "B30", "hex": "#E2FCB1", "code": "B30", "brand_code": "B30"},
        {"name": "B31", "hex": "#B0E792", "code": "B31", "brand_code": "B31"},
        {"name": "B32", "hex": "#9CAB5A", "code": "B32", "brand_code": "B32"},
        {"name": "B4", "hex": "#5DE035", "code": "B4", "brand_code": "B4"},
        {"name": "B5", "hex": "#35E352", "code": "B5", "brand_code": "B5"},
        {"name": "B6", "hex": "#65E2A6", "code": "B6", "brand_code": "B6"},
        {"name": "B7", "hex": "#3DAF80", "code": "B7", "brand_code": "B7"},
        {"name": "B8", "hex": "#1C9C4F", "code": "B8", "brand_code": "B8"},
        {"name": "B9", "hex": "#27523A", "code": "B9", "brand_code": "B9"},
        {"name": "C1", "hex": "#E8FFE7", "code": "C1", "brand_code": "C1"},
        {"name": "C10", "hex": "#3EBCE2", "code": "C10", "brand_code": "C10"},
        {"name": "C11", "hex": "#28DDDE", "code": "C11", "brand_code": "C11"},
        {"name": "C12", "hex": "#1C334D", "code": "C12", "brand_code": "C12"},
        {"name": "C13", "hex": "#CDE8FF", "code": "C13", "brand_code": "C13"},
        {"name": "C14", "hex": "#D5FDFF", "code": "C14", "brand_code": "C14"},
        {"name": "C15", "hex": "#22C4C6", "code": "C15", "brand_code": "C15"},
        {"name": "C16", "hex": "#1557A8", "code": "C16", "brand_code": "C16"},
        {"name": "C17", "hex": "#04D1F6", "code": "C17", "brand_code": "C17"},
        {"name": "C18", "hex": "#1D3344", "code": "C18", "brand_code": "C18"},
        {"name": "C19", "hex": "#1887A2", "code": "C19", "brand_code": "C19"},
        {"name": "C2", "hex": "#A9F9FC", "code": "C2", "brand_code": "C2"},
        {"name": "C20", "hex": "#176DAF", "code": "C20", "brand_code": "C20"},
        {"name": "C21", "hex": "#BEDDFF", "code": "C21", "brand_code": "C21"},
        {"name": "C22", "hex": "#67B4BE", "code": "C22", "brand_code": "C22"},
        {"name": "C23", "hex": "#C8E2FF", "code": "C23", "brand_code": "C23"},
        {"name": "C24", "hex": "#7CC4FF", "code": "C24", "brand_code": "C24"},
        {"name": "C25", "hex": "#A9E5E5", "code": "C25", "brand_code": "C25"},
        {"name": "C26", "hex": "#3CAED8", "code": "C26", "brand_code": "C26"},
        {"name": "C27", "hex": "#D3DFFA", "code": "C27", "brand_code": "C27"},
        {"name": "C28", "hex": "#BBCFED", "code": "C28", "brand_code": "C28"},
        {"name": "C29", "hex": "#34488E", "code": "C29", "brand_code": "C29"},
        {"name": "C3", "hex": "#A0E2FB", "code": "C3", "brand_code": "C3"},
        {"name": "C4", "hex": "#41CCFF", "code": "C4", "brand_code": "C4"},
        {"name": "C5", "hex": "#01ACEB", "code": "C5", "brand_code": "C5"},
        {"name": "C6", "hex": "#50AAF0", "code": "C6", "brand_code": "C6"},
        {"name": "C7", "hex": "#3677D2", "code": "C7", "brand_code": "C7"},
        {"name": "C8", "hex": "#0F54C0", "code": "C8", "brand_code": "C8"},
        {"name": "C9", "hex": "#324BCA", "code": "C9", "brand_code": "C9"},
        {"name": "D1", "hex": "#AEB4F2", "code": "D1", "brand_code": "D1"},
        {"name": "D10", "hex": "#361851", "code": "D10", "brand_code": "D10"},
        {"name": "D11", "hex": "#B9BAE1", "code": "D11", "brand_code": "D11"},
        {"name": "D12", "hex": "#DE9AD4", "code": "D12", "brand_code": "D12"},
        {"name": "D13", "hex": "#B90095", "code": "D13", "brand_code": "D13"},
        {"name": "D14", "hex": "#8B279B", "code": "D14", "brand_code": "D14"},
        {"name": "D15", "hex": "#2F1F90", "code": "D15", "brand_code": "D15"},
        {"name": "D16", "hex": "#E3E1EE", "code": "D16", "brand_code": "D16"},
        {"name": "D17", "hex": "#C4D4F6", "code": "D17", "brand_code": "D17"},
        {"name": "D18", "hex": "#A45EC7", "code": "D18", "brand_code": "D18"},
        {"name": "D19", "hex": "#D8C3D7", "code": "D19", "brand_code": "D19"},
        {"name": "D2", "hex": "#858EDD", "code": "D2", "brand_code": "D2"},
        {"name": "D20", "hex": "#9C32B2", "code": "D20", "brand_code": "D20"},
        {"name": "D21", "hex": "#9A009B", "code": "D21", "brand_code": "D21"},
        {"name": "D22", "hex": "#333A95", "code": "D22", "brand_code": "D22"},
        {"name": "D23", "hex": "#EBDAFC", "code": "D23", "brand_code": "D23"},
        {"name": "D24", "hex": "#7786E5", "code": "D24", "brand_code": "D24"},
        {"name": "D25", "hex": "#494FC7", "code": "D25", "brand_code": "D25"},
        {"name": "D26", "hex": "#DFC2F8", "code": "D26", "brand_code": "D26"},
        {"name": "D3", "hex": "#2F54AF", "code": "D3", "brand_code": "D3"},
        {"name": "D4", "hex": "#182A84", "code": "D4", "brand_code": "D4"},
        {"name": "D5", "hex": "#B843C5", "code": "D5", "brand_code": "D5"},
        {"name": "D6", "hex": "#AC7BDE", "code": "D6", "brand_code": "D6"},
        {"name": "D7", "hex": "#8854B3", "code": "D7", "brand_code": "D7"},
        {"name": "D8", "hex": "#E2D3FF", "code": "D8", "brand_code": "D8"},
        {"name": "D9", "hex": "#D5B9F8", "code": "D9", "brand_code": "D9"},
        {"name": "E1", "hex": "#FDD3CC", "code": "E1", "brand_code": "E1"},
        {"name": "E10", "hex": "#D33793", "code": "E10", "brand_code": "E10"},
        {"name": "E11", "hex": "#FCDDD2", "code": "E11", "brand_code": "E11"},
        {"name": "E12", "hex": "#F78FC3", "code": "E12", "brand_code": "E12"},
        {"name": "E13", "hex": "#B5006D", "code": "E13", "brand_code": "E13"},
        {"name": "E14", "hex": "#FFD1BA", "code": "E14", "brand_code": "E14"},
        {"name": "E15", "hex": "#F8C7C9", "code": "E15", "brand_code": "E15"},
        {"name": "E16", "hex": "#FFF3EB", "code": "E16", "brand_code": "E16"},
        {"name": "E17", "hex": "#FFE2EA", "code": "E17", "brand_code": "E17"},
        {"name": "E18", "hex": "#FFC7DB", "code": "E18", "brand_code": "E18"},
        {"name": "E19", "hex": "#FEBAD5", "code": "E19", "brand_code": "E19"},
        {"name": "E2", "hex": "#FEC0DF", "code": "E2", "brand_code": "E2"},
        {"name": "E20", "hex": "#D8C7D1", "code": "E20", "brand_code": "E20"},
        {"name": "E21", "hex": "#BD9DA1", "code": "E21", "brand_code": "E21"},
        {"name": "E22", "hex": "#B785A1", "code": "E22", "brand_code": "E22"},
        {"name": "E23", "hex": "#937A8D", "code": "E23", "brand_code": "E23"},
        {"name": "E24", "hex": "#E1BCE8", "code": "E24", "brand_code": "E24"},
        {"name": "E3", "hex": "#FFB7E7", "code": "E3", "brand_code": "E3"},
        {"name": "E4", "hex": "#E8649E", "code": "E4", "brand_code": "E4"},
        {"name": "E5", "hex": "#F551A2", "code": "E5", "brand_code": "E5"},
        {"name": "E6", "hex": "#F13D74", "code": "E6", "brand_code": "E6"},
        {"name": "E7", "hex": "#C63478", "code": "E7", "brand_code": "E7"},
        {"name": "E8", "hex": "#FFDBE9", "code": "E8", "brand_code": "E8"},
        {"name": "E9", "hex": "#E970CC", "code": "E9", "brand_code": "E9"},
        {"name": "F1", "hex": "#FD957B", "code": "F1", "brand_code": "F1"},
        {"name": "F10", "hex": "#8A4526", "code": "F10", "brand_code": "F10"},
        {"name": "F11", "hex": "#5A2121", "code": "F11", "brand_code": "F11"},
        {"name": "F12", "hex": "#FD4E6A", "code": "F12", "brand_code": "F12"},
        {"name": "F13", "hex": "#F35744", "code": "F13", "brand_code": "F13"},
        {"name": "F14", "hex": "#FFA9AD", "code": "F14", "brand_code": "F14"},
        {"name": "F15", "hex": "#D30022", "code": "F15", "brand_code": "F15"},
        {"name": "F16", "hex": "#FEC2A6", "code": "F16", "brand_code": "F16"},
        {"name": "F17", "hex": "#E69C79", "code": "F17", "brand_code": "F17"},
        {"name": "F18", "hex": "#D37C46", "code": "F18", "brand_code": "F18"},
        {"name": "F19", "hex": "#C1444A", "code": "F19", "brand_code": "F19"},
        {"name": "F2", "hex": "#FC3D46", "code": "F2", "brand_code": "F2"},
        {"name": "F20", "hex": "#CD9391", "code": "F20", "brand_code": "F20"},
        {"name": "F21", "hex": "#F7B4C6", "code": "F21", "brand_code": "F21"},
        {"name": "F22", "hex": "#FDC0D0", "code": "F22", "brand_code": "F22"},
        {"name": "F23", "hex": "#F67E66", "code": "F23", "brand_code": "F23"},
        {"name": "F24", "hex": "#E698AA", "code": "F24", "brand_code": "F24"},
        {"name": "F25", "hex": "#E54B4F", "code": "F25", "brand_code": "F25"},
        {"name": "F3", "hex": "#F74941", "code": "F3", "brand_code": "F3"},
        {"name": "F4", "hex": "#FC283C", "code": "F4", "brand_code": "F4"},
        {"name": "F5", "hex": "#E7002F", "code": "F5", "brand_code": "F5"},
        {"name": "F6", "hex": "#943630", "code": "F6", "brand_code": "F6"},
        {"name": "F7", "hex": "#971937", "code": "F7", "brand_code": "F7"},
        {"name": "F8", "hex": "#BC0028", "code": "F8", "brand_code": "F8"},
        {"name": "F9", "hex": "#E2677A", "code": "F9", "brand_code": "F9"},
        {"name": "G1", "hex": "#FFE2CE", "code": "G1", "brand_code": "G1"},
        {"name": "G10", "hex": "#D98C39", "code": "G10", "brand_code": "G10"},
        {"name": "G11", "hex": "#E0C593", "code": "G11", "brand_code": "G11"},
        {"name": "G12", "hex": "#FFC890", "code": "G12", "brand_code": "G12"},
        {"name": "G13", "hex": "#B7714A", "code": "G13", "brand_code": "G13"},
        {"name": "G14", "hex": "#8D614C", "code": "G14", "brand_code": "G14"},
        {"name": "G15", "hex": "#FCF9E0", "code": "G15", "brand_code": "G15"},
        {"name": "G16", "hex": "#F2D9BA", "code": "G16", "brand_code": "G16"},
        {"name": "G17", "hex": "#78524B", "code": "G17", "brand_code": "G17"},
        {"name": "G18", "hex": "#FFE4CC", "code": "G18", "brand_code": "G18"},
        {"name": "G19", "hex": "#E07935", "code": "G19", "brand_code": "G19"},
        {"name": "G2", "hex": "#FFC4AA", "code": "G2", "brand_code": "G2"},
        {"name": "G20", "hex": "#A94023", "code": "G20", "brand_code": "G20"},
        {"name": "G21", "hex": "#B88558", "code": "G21", "brand_code": "G21"},
        {"name": "G3", "hex": "#F4C3A5", "code": "G3", "brand_code": "G3"},
        {"name": "G4", "hex": "#E1B383", "code": "G4", "brand_code": "G4"},
        {"name": "G5", "hex": "#EDB045", "code": "G5", "brand_code": "G5"},
        {"name": "G6", "hex": "#E99C17", "code": "G6", "brand_code": "G6"},
        {"name": "G7", "hex": "#9D5B3E", "code": "G7", "brand_code": "G7"},
        {"name": "G8", "hex": "#753832", "code": "G8", "brand_code": "G8"},
        {"name": "G9", "hex": "#E6B483", "code": "G9", "brand_code": "G9"},
        {"name": "H1", "hex": "#FDFBFF", "code": "H1", "brand_code": "H1"},
        {"name": "H10", "hex": "#EEE9EA", "code": "H10", "brand_code": "H10"},
        {"name": "H11", "hex": "#CECDD5", "code": "H11", "brand_code": "H11"},
        {"name": "H12", "hex": "#FFF5ED", "code": "H12", "brand_code": "H12"},
        {"name": "H13", "hex": "#F5ECD2", "code": "H13", "brand_code": "H13"},
        {"name": "H14", "hex": "#CFD7D3", "code": "H14", "brand_code": "H14"},
        {"name": "H15", "hex": "#98A6A8", "code": "H15", "brand_code": "H15"},
        {"name": "H16", "hex": "#1D1414", "code": "H16", "brand_code": "H16"},
        {"name": "H17", "hex": "#F1EDED", "code": "H17", "brand_code": "H17"},
        {"name": "H18", "hex": "#FFFDF0", "code": "H18", "brand_code": "H18"},
        {"name": "H19", "hex": "#F6EFE2", "code": "H19", "brand_code": "H19"},
        {"name": "H2", "hex": "#FEFFFF", "code": "H2", "brand_code": "H2"},
        {"name": "H20", "hex": "#949FA3", "code": "H20", "brand_code": "H20"},
        {"name": "H21", "hex": "#FFFBE1", "code": "H21", "brand_code": "H21"},
        {"name": "H22", "hex": "#CACAD4", "code": "H22", "brand_code": "H22"},
        {"name": "H23", "hex": "#9A9D94", "code": "H23", "brand_code": "H23"},
        {"name": "H3", "hex": "#B6B1BA", "code": "H3", "brand_code": "H3"},
        {"name": "H4", "hex": "#89858C", "code": "H4", "brand_code": "H4"},
        {"name": "H5", "hex": "#48464E", "code": "H5", "brand_code": "H5"},
        {"name": "H6", "hex": "#2F2B2F", "code": "H6", "brand_code": "H6"},
        {"name": "H7", "hex": "#000000", "code": "H7", "brand_code": "H7"},
        {"name": "H8", "hex": "#E7D6DB", "code": "H8", "brand_code": "H8"},
        {"name": "H9", "hex": "#EDEDED", "code": "H9", "brand_code": "H9"},
        {"name": "M1", "hex": "#BCC6B8", "code": "M1", "brand_code": "M1"},
        {"name": "M10", "hex": "#C5B2BC", "code": "M10", "brand_code": "M10"},
        {"name": "M11", "hex": "#9F7594", "code": "M11", "brand_code": "M11"},
        {"name": "M12", "hex": "#644749", "code": "M12", "brand_code": "M12"},
        {"name": "M13", "hex": "#D19066", "code": "M13", "brand_code": "M13"},
        {"name": "M14", "hex": "#C77362", "code": "M14", "brand_code": "M14"},
        {"name": "M15", "hex": "#757D78", "code": "M15", "brand_code": "M15"},
        {"name": "M2", "hex": "#8AA386", "code": "M2", "brand_code": "M2"},
        {"name": "M3", "hex": "#697D80", "code": "M3", "brand_code": "M3"},
        {"name": "M4", "hex": "#E3D2BC", "code": "M4", "brand_code": "M4"},
        {"name": "M5", "hex": "#D0CCAA", "code": "M5", "brand_code": "M5"},
        {"name": "M6", "hex": "#B0A782", "code": "M6", "brand_code": "M6"},
        {"name": "M7", "hex": "#B4A497", "code": "M7", "brand_code": "M7"},
        {"name": "M8", "hex": "#B38281", "code": "M8", "brand_code": "M8"},
        {"name": "M9", "hex": "#A58767", "code": "M9", "brand_code": "M9"},
        {"name": "P1", "hex": "#FCF7F8", "code": "P1", "brand_code": "P1"},
        {"name": "P10", "hex": "#D9C7EA", "code": "P10", "brand_code": "P10"},
        {"name": "P11", "hex": "#F3ECC9", "code": "P11", "brand_code": "P11"},
        {"name": "P12", "hex": "#E6EEF2", "code": "P12", "brand_code": "P12"},
        {"name": "P13", "hex": "#AACBEF", "code": "P13", "brand_code": "P13"},
        {"name": "P14", "hex": "#337680", "code": "P14", "brand_code": "P14"},
        {"name": "P15", "hex": "#668575", "code": "P15", "brand_code": "P15"},
        {"name": "P16", "hex": "#FEBF45", "code": "P16", "brand_code": "P16"},
        {"name": "P17", "hex": "#FEA324", "code": "P17", "brand_code": "P17"},
        {"name": "P18", "hex": "#FEB89F", "code": "P18", "brand_code": "P18"},
        {"name": "P19", "hex": "#FFFEEC", "code": "P19", "brand_code": "P19"},
        {"name": "P2", "hex": "#B0A9AC", "code": "P2", "brand_code": "P2"},
        {"name": "P20", "hex": "#FEBECF", "code": "P20", "brand_code": "P20"},
        {"name": "P21", "hex": "#ECBEBF", "code": "P21", "brand_code": "P21"},
        {"name": "P22", "hex": "#E4A89F", "code": "P22", "brand_code": "P22"},
        {"name": "P23", "hex": "#A56268", "code": "P23", "brand_code": "P23"},
        {"name": "P3", "hex": "#AFDCAB", "code": "P3", "brand_code": "P3"},
        {"name": "P4", "hex": "#FEA49F", "code": "P4", "brand_code": "P4"},
        {"name": "P5", "hex": "#EE8C3E", "code": "P5", "brand_code": "P5"},
        {"name": "P6", "hex": "#5FD0A7", "code": "P6", "brand_code": "P6"},
        {"name": "P7", "hex": "#EB9270", "code": "P7", "brand_code": "P7"},
        {"name": "P8", "hex": "#F0D958", "code": "P8", "brand_code": "P8"},
        {"name": "P9", "hex": "#D9D9D9", "code": "P9", "brand_code": "P9"},
        {"name": "Q1", "hex": "#F2A5E8", "code": "Q1", "brand_code": "Q1"},
        {"name": "Q2", "hex": "#E9EC91", "code": "Q2", "brand_code": "Q2"},
        {"name": "Q3", "hex": "#FFFF00", "code": "Q3", "brand_code": "Q3"},
        {"name": "Q4", "hex": "#FFEBFA", "code": "Q4", "brand_code": "Q4"},
        {"name": "Q5", "hex": "#76CEDE", "code": "Q5", "brand_code": "Q5"},
        {"name": "R1", "hex": "#D50D21", "code": "R1", "brand_code": "R1"},
        {"name": "R10", "hex": "#FFDB4C", "code": "R10", "brand_code": "R10"},
        {"name": "R11", "hex": "#FFEBFA", "code": "R11", "brand_code": "R11"},
        {"name": "R12", "hex": "#D8D5CE", "code": "R12", "brand_code": "R12"},
        {"name": "R13", "hex": "#55514C", "code": "R13", "brand_code": "R13"},
        {"name": "R14", "hex": "#9FE4DF", "code": "R14", "brand_code": "R14"},
        {"name": "R15", "hex": "#77CEE9", "code": "R15", "brand_code": "R15"},
        {"name": "R16", "hex": "#3ECFCA", "code": "R16", "brand_code": "R16"},
        {"name": "R17", "hex": "#4A867A", "code": "R17", "brand_code": "R17"},
        {"name": "R18", "hex": "#7FCD9D", "code": "R18", "brand_code": "R18"},
        {"name": "R19", "hex": "#CDE55D", "code": "R19", "brand_code": "R19"},
        {"name": "R2", "hex": "#F92F83", "code": "R2", "brand_code": "R2"},
        {"name": "R20", "hex": "#E8C7B4", "code": "R20", "brand_code": "R20"},
        {"name": "R21", "hex": "#AD6F3C", "code": "R21", "brand_code": "R21"},
        {"name": "R22", "hex": "#6C372F", "code": "R22", "brand_code": "R22"},
        {"name": "R23", "hex": "#FEB872", "code": "R23", "brand_code": "R23"},
        {"name": "R24", "hex": "#F3C1C0", "code": "R24", "brand_code": "R24"},
        {"name": "R25", "hex": "#C9675E", "code": "R25", "brand_code": "R25"},
        {"name": "R26", "hex": "#D293BE", "code": "R26", "brand_code": "R26"},
        {"name": "R27", "hex": "#EA8CB1", "code": "R27", "brand_code": "R27"},
        {"name": "R28", "hex": "#9C87D6", "code": "R28", "brand_code": "R28"},
        {"name": "R3", "hex": "#FD8324", "code": "R3", "brand_code": "R3"},
        {"name": "R4", "hex": "#F8EC31", "code": "R4", "brand_code": "R4"},
        {"name": "R5", "hex": "#35C75B", "code": "R5", "brand_code": "R5"},
        {"name": "R6", "hex": "#238891", "code": "R6", "brand_code": "R6"},
        {"name": "R7", "hex": "#19779D", "code": "R7", "brand_code": "R7"},
        {"name": "R8", "hex": "#1A60C3", "code": "R8", "brand_code": "R8"},
        {"name": "R9", "hex": "#9A56B4", "code": "R9", "brand_code": "R9"},
        {"name": "T1", "hex": "#FFFFFF", "code": "T1", "brand_code": "T1"},
        {"name": "Y1", "hex": "#FD6FB4", "code": "Y1", "brand_code": "Y1"},
        {"name": "Y2", "hex": "#FEB481", "code": "Y2", "brand_code": "Y2"},
        {"name": "Y3", "hex": "#D7FAA0", "code": "Y3", "brand_code": "Y3"},
        {"name": "Y4", "hex": "#8BDBFA", "code": "Y4", "brand_code": "Y4"},
        {"name": "Y5", "hex": "#E987EA", "code": "Y5", "brand_code": "Y5"},
        {"name": "ZG1", "hex": "#DAABB3", "code": "ZG1", "brand_code": "ZG1"},
        {"name": "ZG2", "hex": "#D6AA87", "code": "ZG2", "brand_code": "ZG2"},
        {"name": "ZG3", "hex": "#C1BD8D", "code": "ZG3", "brand_code": "ZG3"},
        {"name": "ZG4", "hex": "#96869F", "code": "ZG4", "brand_code": "ZG4"},
        {"name": "ZG5", "hex": "#8490A6", "code": "ZG5", "brand_code": "ZG5"},
        {"name": "ZG6", "hex": "#94BFE2", "code": "ZG6", "brand_code": "ZG6"},
        {"name": "ZG7", "hex": "#E2A9D2", "code": "ZG7", "brand_code": "ZG7"},
        {"name": "ZG8", "hex": "#AB91C0", "code": "ZG8", "brand_code": "ZG8"}
]

# Nabbi (法国) (30 colors)
NABBI_COLORS = [
        {"name": "Black", "hex": "#3A3D41", "code": "N01", "brand_code": "N01"},
        {"name": "Dark Brown", "hex": "#50443B", "code": "N02", "brand_code": "N02"},
        {"name": "Brown Medium", "hex": "#5A3E36", "code": "N03", "brand_code": "N03"},
        {"name": "Maroon", "hex": "#813547", "code": "N04", "brand_code": "N04"},
        {"name": "Caramel", "hex": "#A76224", "code": "N05", "brand_code": "N05"},
        {"name": "Tan", "hex": "#AD967E", "code": "N06", "brand_code": "N06"},
        {"name": "Sand", "hex": "#EEB182", "code": "N07", "brand_code": "N07"},
        {"name": "Ash", "hex": "#8D8B7F", "code": "N08", "brand_code": "N08"},
        {"name": "Hunter Green", "hex": "#2F4A39", "code": "N09", "brand_code": "N09"},
        {"name": "Light Grey", "hex": "#D3CBCB", "code": "N10", "brand_code": "N10"},
        {"name": "Purple", "hex": "#644591", "code": "N11", "brand_code": "N11"},
        {"name": "Ivory", "hex": "#E2D0BF", "code": "N12", "brand_code": "N12"},
        {"name": "Orange", "hex": "#F3601B", "code": "N13", "brand_code": "N13"},
        {"name": "Yellow", "hex": "#F9CA00", "code": "N14", "brand_code": "N14"},
        {"name": "White", "hex": "#F4F4F3", "code": "N15", "brand_code": "N15"},
        {"name": "Green", "hex": "#297A3B", "code": "N16", "brand_code": "N16"},
        {"name": "Bright Blue", "hex": "#3B75CB", "code": "N17", "brand_code": "N17"},
        {"name": "Light Rose", "hex": "#E1B4AB", "code": "N18", "brand_code": "N18"},
        {"name": "Red", "hex": "#DF2638", "code": "N19", "brand_code": "N19"},
        {"name": "Light Brown", "hex": "#B58B69", "code": "N20", "brand_code": "N20"},
        {"name": "Light Yellow", "hex": "#F5EC8D", "code": "N21", "brand_code": "N21"},
        {"name": "Lime", "hex": "#48AF4F", "code": "N22", "brand_code": "N22"},
        {"name": "Medium Blue", "hex": "#71A3E6", "code": "N23", "brand_code": "N23"},
        {"name": "Lavender", "hex": "#B6A0DB", "code": "N24", "brand_code": "N24"},
        {"name": "Pink", "hex": "#EE6A97", "code": "N25", "brand_code": "N25"},
        {"name": "Peach", "hex": "#FCA879", "code": "N26", "brand_code": "N26"},
        {"name": "Chocolate", "hex": "#875F52", "code": "N27", "brand_code": "N27"},
        {"name": "Sky", "hex": "#A7C6F1", "code": "N28", "brand_code": "N28"},
        {"name": "Gold", "hex": "#EE9527", "code": "N29", "brand_code": "N29"},
        {"name": "Kiwi", "hex": "#C7BF5E", "code": "N30", "brand_code": "N30"}
]

# Yant (119 colors)
YANT_COLORS = [
        {"name": "white", "hex": "#FFFFFF", "code": "Y002", "brand_code": "Y002"},
        {"name": "shell", "hex": "#E0D4D8", "code": "Y003", "brand_code": "Y003"},
        {"name": "ash", "hex": "#DDDBCE", "code": "Y004", "brand_code": "Y004"},
        {"name": "dove", "hex": "#CEC8CB", "code": "Y005", "brand_code": "Y005"},
        {"name": "fog", "hex": "#D6D4D7", "code": "Y006", "brand_code": "Y006"},
        {"name": "cameo", "hex": "#B5B4B9", "code": "Y007", "brand_code": "Y007"},
        {"name": "gray", "hex": "#8C8A8D", "code": "Y008", "brand_code": "Y008"},
        {"name": "smoke", "hex": "#716E73", "code": "Y009", "brand_code": "Y009"},
        {"name": "iron", "hex": "#4C4C4C", "code": "Y010", "brand_code": "Y010"},
        {"name": "black", "hex": "#000000", "code": "Y011", "brand_code": "Y011"},
        {"name": "skin", "hex": "#EFD8C6", "code": "Y012", "brand_code": "Y012"},
        {"name": "shrimp", "hex": "#EFC096", "code": "Y013", "brand_code": "Y013"},
        {"name": "muscle", "hex": "#E0B998", "code": "Y014", "brand_code": "Y014"},
        {"name": "cedar", "hex": "#BD9C67", "code": "Y015", "brand_code": "Y015"},
        {"name": "linen", "hex": "#D2C196", "code": "Y016", "brand_code": "Y016"},
        {"name": "corduroy", "hex": "#C5A27C", "code": "Y017", "brand_code": "Y017"},
        {"name": "bamboo", "hex": "#DAB476", "code": "Y018", "brand_code": "Y018"},
        {"name": "caramel", "hex": "#C4913E", "code": "Y019", "brand_code": "Y019"},
        {"name": "annatto", "hex": "#CB9360", "code": "Y020", "brand_code": "Y020"},
        {"name": "soil", "hex": "#D7996A", "code": "Y021", "brand_code": "Y021"},
        {"name": "brich", "hex": "#9B6B45", "code": "Y022", "brand_code": "Y022"},
        {"name": "tan", "hex": "#8D5C3E", "code": "Y023", "brand_code": "Y023"},
        {"name": "oak", "hex": "#866A55", "code": "Y024", "brand_code": "Y024"},
        {"name": "chocolate", "hex": "#5D3C37", "code": "Y025", "brand_code": "Y025"},
        {"name": "shy", "hex": "#F8956B", "code": "Y026", "brand_code": "Y026"},
        {"name": "coralline", "hex": "#D5514D", "code": "Y027", "brand_code": "Y027"},
        {"name": "ruby", "hex": "#DB4F3E", "code": "Y028", "brand_code": "Y028"},
        {"name": "sunset", "hex": "#CF3E45", "code": "Y029", "brand_code": "Y029"},
        {"name": "vermillion", "hex": "#9D2234", "code": "Y030", "brand_code": "Y030"},
        {"name": "crimson", "hex": "#9D2234", "code": "Y031", "brand_code": "Y031"},
        {"name": "rose", "hex": "#D668A7", "code": "Y032", "brand_code": "Y032"},
        {"name": "taffy", "hex": "#68393F", "code": "Y033", "brand_code": "Y033"},
        {"name": "chestnut", "hex": "#7D4723", "code": "Y034", "brand_code": "Y034"},
        {"name": "ochre", "hex": "#934A39", "code": "Y035", "brand_code": "Y035"},
        {"name": "brick", "hex": "#6A1A35", "code": "Y036", "brand_code": "Y036"},
        {"name": "pork", "hex": "#F4E2D6", "code": "Y037", "brand_code": "Y037"},
        {"name": "baby", "hex": "#F5DCD8", "code": "Y038", "brand_code": "Y038"},
        {"name": "cheek", "hex": "#F1D8DE", "code": "Y039", "brand_code": "Y039"},
        {"name": "sakura", "hex": "#EEC6DE", "code": "Y040", "brand_code": "Y040"},
        {"name": "pink", "hex": "#F5A3D1", "code": "Y041", "brand_code": "Y041"},
        {"name": "azalea", "hex": "#DB77CF", "code": "Y042", "brand_code": "Y042"},
        {"name": "blusher", "hex": "#E4A0B7", "code": "Y043", "brand_code": "Y043"},
        {"name": "wintersweet", "hex": "#D276A9", "code": "Y044", "brand_code": "Y044"},
        {"name": "bleaberry", "hex": "#C1388A", "code": "Y045", "brand_code": "Y045"},
        {"name": "magenta", "hex": "#DC4A77", "code": "Y046", "brand_code": "Y046"},
        {"name": "jam", "hex": "#9A2461", "code": "Y047", "brand_code": "Y047"},
        {"name": "camelia", "hex": "#A20067", "code": "Y048", "brand_code": "Y048"},
        {"name": "bacon", "hex": "#C97783", "code": "Y049", "brand_code": "Y049"},
        {"name": "hyacinth", "hex": "#D4D5E7", "code": "Y050", "brand_code": "Y050"},
        {"name": "magnolia", "hex": "#BEC2E8", "code": "Y051", "brand_code": "Y051"},
        {"name": "wisteria", "hex": "#BDC6ED", "code": "Y052", "brand_code": "Y052"},
        {"name": "cobalt", "hex": "#A5AFEA", "code": "Y053", "brand_code": "Y053"},
        {"name": "azure", "hex": "#7E84BE", "code": "Y054", "brand_code": "Y054"},
        {"name": "lilac", "hex": "#D9D3EF", "code": "Y055", "brand_code": "Y055"},
        {"name": "amethyst", "hex": "#C2BBE4", "code": "Y056", "brand_code": "Y056"},
        {"name": "hydrangea", "hex": "#C89CCD", "code": "Y057", "brand_code": "Y057"},
        {"name": "briar", "hex": "#A65CBF", "code": "Y058", "brand_code": "Y058"},
        {"name": "tuberose", "hex": "#911F90", "code": "Y059", "brand_code": "Y059"},
        {"name": "wine", "hex": "#6C2988", "code": "Y060", "brand_code": "Y060"},
        {"name": "rosemary", "hex": "#9E6DC6", "code": "Y061", "brand_code": "Y061"},
        {"name": "lavender", "hex": "#907ABB", "code": "Y062", "brand_code": "Y062"},
        {"name": "castle", "hex": "#5D3F87", "code": "Y063", "brand_code": "Y063"},
        {"name": "myrtille", "hex": "#453A86", "code": "Y064", "brand_code": "Y064"},
        {"name": "modena", "hex": "#3D2E55", "code": "Y065", "brand_code": "Y065"},
        {"name": "jade", "hex": "#D9E6CC", "code": "Y066", "brand_code": "Y066"},
        {"name": "powderblue", "hex": "#BFE1E3", "code": "Y067", "brand_code": "Y067"},
        {"name": "elsa", "hex": "#C4DFE8", "code": "Y068", "brand_code": "Y068"},
        {"name": "sky", "hex": "#A4D8EE", "code": "Y069", "brand_code": "Y069"},
        {"name": "seacoast", "hex": "#67ADCF", "code": "Y070", "brand_code": "Y070"},
        {"name": "seacoast", "hex": "#60A7AD", "code": "Y071", "brand_code": "Y071"},
        {"name": "agate", "hex": "#66B5C6", "code": "Y072", "brand_code": "Y072"},
        {"name": "turkey", "hex": "#8CB3DC", "code": "Y073", "brand_code": "Y073"},
        {"name": "danube", "hex": "#577DBE", "code": "Y074", "brand_code": "Y074"},
        {"name": "homeland", "hex": "#4173BC", "code": "Y075", "brand_code": "Y075"},
        {"name": "silence", "hex": "#4A5FBC", "code": "Y076", "brand_code": "Y076"},
        {"name": "rambo", "hex": "#3D54A0", "code": "Y077", "brand_code": "Y077"},
        {"name": "montana", "hex": "#314174", "code": "Y078", "brand_code": "Y078"},
        {"name": "prussian", "hex": "#3D4762", "code": "Y079", "brand_code": "Y079"},
        {"name": "shallot", "hex": "#DDE5B4", "code": "Y080", "brand_code": "Y080"},
        {"name": "burgeon", "hex": "#DADA3C", "code": "Y081", "brand_code": "Y081"},
        {"name": "green", "hex": "#CDE547", "code": "Y082", "brand_code": "Y082"},
        {"name": "lime", "hex": "#A7D446", "code": "Y083", "brand_code": "Y083"},
        {"name": "chloe", "hex": "#A5D38B", "code": "Y084", "brand_code": "Y084"},
        {"name": "scallion", "hex": "#8FD35A", "code": "Y085", "brand_code": "Y085"},
        {"name": "mint", "hex": "#78A54A", "code": "Y086", "brand_code": "Y086"},
        {"name": "turquoise", "hex": "#87CC9D", "code": "Y087", "brand_code": "Y087"},
        {"name": "tiffay", "hex": "#B8DBC7", "code": "Y088", "brand_code": "Y088"},
        {"name": "jadeite", "hex": "#5FAE91", "code": "Y089", "brand_code": "Y089"},
        {"name": "starbucks", "hex": "#3C6E48", "code": "Y090", "brand_code": "Y090"},
        {"name": "tree", "hex": "#33793B", "code": "Y091", "brand_code": "Y091"},
        {"name": "forest", "hex": "#3A6436", "code": "Y092", "brand_code": "Y092"},
        {"name": "jasper", "hex": "#244636", "code": "Y093", "brand_code": "Y093"},
        {"name": "barrack", "hex": "#72833F", "code": "Y094", "brand_code": "Y094"},
        {"name": "pudding", "hex": "#EFE7A9", "code": "Y095", "brand_code": "Y095"},
        {"name": "greamy", "hex": "#E2E2AC", "code": "Y096", "brand_code": "Y096"},
        {"name": "lemon", "hex": "#F5E87F", "code": "Y097", "brand_code": "Y097"},
        {"name": "yellow", "hex": "#F1D937", "code": "Y098", "brand_code": "Y098"},
        {"name": "yolk", "hex": "#F1C530", "code": "Y099", "brand_code": "Y099"},
        {"name": "ginger", "hex": "#DABF3C", "code": "Y100", "brand_code": "Y100"},
        {"name": "mousse", "hex": "#F6D993", "code": "Y101", "brand_code": "Y101"},
        {"name": "mango", "hex": "#E7B53A", "code": "Y102", "brand_code": "Y102"},
        {"name": "wheat", "hex": "#FFBC47", "code": "Y103", "brand_code": "Y103"},
        {"name": "salmon", "hex": "#EBB38E", "code": "Y104", "brand_code": "Y104"},
        {"name": "orange", "hex": "#DF923A", "code": "Y105", "brand_code": "Y105"},
        {"name": "tangerine", "hex": "#F99846", "code": "Y106", "brand_code": "Y106"},
        {"name": "Sun-god", "hex": "#DD781C", "code": "Y107", "brand_code": "Y107"},
        {"name": "azure", "hex": "#E0D1BA", "code": "Y108", "brand_code": "Y108"},
        {"name": "coffee", "hex": "#5E504F", "code": "Y109", "brand_code": "Y109"},
        {"name": "cerise", "hex": "#DF475C", "code": "Y110", "brand_code": "Y110"},
        {"name": "meat", "hex": "#F4D9C4", "code": "Y111", "brand_code": "Y111"},
        {"name": "peach", "hex": "#E9CCC8", "code": "Y112", "brand_code": "Y112"},
        {"name": "chauche", "hex": "#D7E8E2", "code": "Y113", "brand_code": "Y113"},
        {"name": "cloud", "hex": "#C6D3E6", "code": "Y114", "brand_code": "Y114"},
        {"name": "maldives", "hex": "#66B2AE", "code": "Y115", "brand_code": "Y115"},
        {"name": "bud", "hex": "#CCE19E", "code": "Y116", "brand_code": "Y116"},
        {"name": "matcha", "hex": "#9EAE2A", "code": "Y117", "brand_code": "Y117"},
        {"name": "ivory", "hex": "#EAE3D3", "code": "Y118", "brand_code": "Y118"},
        {"name": "milk", "hex": "#EADBC4", "code": "Y119", "brand_code": "Y119"},
        {"name": "persimmon", "hex": "#F26A34", "code": "Y120", "brand_code": "Y120"}
]

# Diamond Dotz (461 colors)
DIAMONDDOTZ_COLORS = [
        {"name": "White Ab", "hex": "#C4BBB2", "code": "5001", "brand_code": "5001"},
        {"name": "Light Blue Ab", "hex": "#92ABA8", "code": "5002", "brand_code": "5002"},
        {"name": "Aegean Blue Ab", "hex": "#0F77A6", "code": "5003", "brand_code": "5003"},
        {"name": "Pink Ab", "hex": "#DE9788", "code": "5004", "brand_code": "5004"},
        {"name": "Yellow Ab", "hex": "#D0A217", "code": "5005", "brand_code": "5005"},
        {"name": "Red Ab", "hex": "#C9433E", "code": "5006", "brand_code": "5006"},
        {"name": "Cream Ab", "hex": "#C8B791", "code": "5007", "brand_code": "5007"},
        {"name": "Bright Green Ab", "hex": "#859129", "code": "5008", "brand_code": "5008"},
        {"name": "Baby Blue Ab", "hex": "#6D9598", "code": "5009", "brand_code": "5009"},
        {"name": "Mauve Ab", "hex": "#AF89A5", "code": "5010", "brand_code": "5010"},
        {"name": "Crystal Ab", "hex": "#5A5C5B", "code": "5011", "brand_code": "5011"},
        {"name": "Orange Ab", "hex": "#D13725", "code": "5012", "brand_code": "5012"},
        {"name": "Aqua Mist", "hex": "#95B3B4", "code": "8165", "brand_code": "8165"},
        {"name": "Mid Aqua Marine", "hex": "#5A95A1", "code": "8174", "brand_code": "8174"},
        {"name": "Aqua Marine", "hex": "#318B9E", "code": "8175", "brand_code": "8175"},
        {"name": "Dark Aqua Marine", "hex": "#0D4F6E", "code": "8176", "brand_code": "8176"},
        {"name": "Pale Turquoise", "hex": "#89B0A1", "code": "8177", "brand_code": "8177"},
        {"name": "Mid Turquoise", "hex": "#719E9C", "code": "8178", "brand_code": "8178"},
        {"name": "Turquoise", "hex": "#46838F", "code": "8179", "brand_code": "8179"},
        {"name": "Dark Turquoise", "hex": "#417C84", "code": "8180", "brand_code": "8180"},
        {"name": "Oriental Turquoise", "hex": "#186572", "code": "8181", "brand_code": "8181"},
        {"name": "Turquoise Ice", "hex": "#999F94", "code": "8183", "brand_code": "8183"},
        {"name": "Pale Slate", "hex": "#70807D", "code": "8184", "brand_code": "8184"},
        {"name": "Mid Slate", "hex": "#5B6C6E", "code": "8185", "brand_code": "8185"},
        {"name": "Slate", "hex": "#3B4B51", "code": "8186", "brand_code": "8186"},
        {"name": "Dark Slate", "hex": "#253D43", "code": "8187", "brand_code": "8187"},
        {"name": "Light Jade", "hex": "#50908D", "code": "8188", "brand_code": "8188"},
        {"name": "Jade", "hex": "#2E7A77", "code": "8189", "brand_code": "8189"},
        {"name": "Dark Jade", "hex": "#0B4343", "code": "8190", "brand_code": "8190"},
        {"name": "Dark Beryl", "hex": "#34554A", "code": "8209", "brand_code": "8209"},
        {"name": "Light Agave", "hex": "#75998E", "code": "8212", "brand_code": "8212"},
        {"name": "Agave", "hex": "#52857D", "code": "8213", "brand_code": "8213"},
        {"name": "Dark Agave", "hex": "#445854", "code": "8214", "brand_code": "8214"},
        {"name": "Pine Green", "hex": "#354F4B", "code": "8215", "brand_code": "8215"},
        {"name": "Dark Pine Green", "hex": "#173632", "code": "8216", "brand_code": "8216"},
        {"name": "Black", "hex": "#1F1F24", "code": "8001", "brand_code": "8001"},
        {"name": "Burnt Umber", "hex": "#372829", "code": "8405", "brand_code": "8405"},
        {"name": "Stone", "hex": "#938072", "code": "8415", "brand_code": "8415"},
        {"name": "Dark Stone", "hex": "#706657", "code": "8416", "brand_code": "8416"},
        {"name": "Smoke", "hex": "#494740", "code": "8417", "brand_code": "8417"},
        {"name": "Black Pearl", "hex": "#342C28", "code": "8418", "brand_code": "8418"},
        {"name": "Dark Ash", "hex": "#9A9078", "code": "8420", "brand_code": "8420"},
        {"name": "Deep Ocean", "hex": "#4D4C51", "code": "8422", "brand_code": "8422"},
        {"name": "Medium Clay", "hex": "#7A5C4E", "code": "8426", "brand_code": "8426"},
        {"name": "Dark Clay", "hex": "#6A4A3C", "code": "8427", "brand_code": "8427"},
        {"name": "Smokey Grey", "hex": "#7A8178", "code": "8436", "brand_code": "8436"},
        {"name": "Dark Cement", "hex": "#71665F", "code": "8437", "brand_code": "8437"},
        {"name": "Thunder Grey", "hex": "#5A5B56", "code": "8438", "brand_code": "8438"},
        {"name": "Storm Grey", "hex": "#433C38", "code": "8439", "brand_code": "8439"},
        {"name": "Medium Dove", "hex": "#7A7B84", "code": "8442", "brand_code": "8442"},
        {"name": "Dark Dove", "hex": "#585862", "code": "8443", "brand_code": "8443"},
        {"name": "Mist", "hex": "#959797", "code": "8444", "brand_code": "8444"},
        {"name": "Pebble", "hex": "#7B8487", "code": "8445", "brand_code": "8445"},
        {"name": "Shadow", "hex": "#4D4B55", "code": "8446", "brand_code": "8446"},
        {"name": "Blue Gum", "hex": "#384A52", "code": "8447", "brand_code": "8447"},
        {"name": "Steel", "hex": "#403E44", "code": "8448", "brand_code": "8448"},
        {"name": "Blue Grey", "hex": "#8797A7", "code": "8108", "brand_code": "8108"},
        {"name": "Mid Blue Grey", "hex": "#657C96", "code": "8109", "brand_code": "8109"},
        {"name": "Blue Shadow", "hex": "#40668D", "code": "8110", "brand_code": "8110"},
        {"name": "Duck Egg Blue", "hex": "#7397A8", "code": "8115", "brand_code": "8115"},
        {"name": "Sky Blue", "hex": "#6489A9", "code": "8116", "brand_code": "8116"},
        {"name": "Mid Sky Blue", "hex": "#50779F", "code": "8117", "brand_code": "8117"},
        {"name": "Dark Sky Blue", "hex": "#425F88", "code": "8118", "brand_code": "8118"},
        {"name": "Light Delft", "hex": "#2A4C81", "code": "8119", "brand_code": "8119"},
        {"name": "Delft", "hex": "#304A7F", "code": "8120", "brand_code": "8120"},
        {"name": "Junior Navy", "hex": "#242F5E", "code": "8121", "brand_code": "8121"},
        {"name": "Azure", "hex": "#6994A8", "code": "8122", "brand_code": "8122"},
        {"name": "Cornflower", "hex": "#2E5F99", "code": "8123", "brand_code": "8123"},
        {"name": "Dark Cornflower", "hex": "#275698", "code": "8124", "brand_code": "8124"},
        {"name": "Forget-Me-Not Blue", "hex": "#5597B9", "code": "8125", "brand_code": "8125"},
        {"name": "Delphinium Blue", "hex": "#347DB5", "code": "8126", "brand_code": "8126"},
        {"name": "Santorini Blue", "hex": "#115EA0", "code": "8127", "brand_code": "8127"},
        {"name": "Reflex Blue", "hex": "#0E5396", "code": "8128", "brand_code": "8128"},
        {"name": "Dark Reflex Blue", "hex": "#0E509D", "code": "8129", "brand_code": "8129"},
        {"name": "Ocean Blue", "hex": "#123F85", "code": "8130", "brand_code": "8130"},
        {"name": "Navy Blue", "hex": "#133B7B", "code": "8131", "brand_code": "8131"},
        {"name": "Light Glacier", "hex": "#82B3AE", "code": "8132", "brand_code": "8132"},
        {"name": "Glacier Blue", "hex": "#59A1AD", "code": "8133", "brand_code": "8133"},
        {"name": "Dark Glacier", "hex": "#3AA5C1", "code": "8134", "brand_code": "8134"},
        {"name": "Pale Denim", "hex": "#386F95", "code": "8135", "brand_code": "8135"},
        {"name": "Denim", "hex": "#125985", "code": "8136", "brand_code": "8136"},
        {"name": "Dark Denim", "hex": "#14416B", "code": "8137", "brand_code": "8137"},
        {"name": "Light Aegean", "hex": "#1D96BC", "code": "8138", "brand_code": "8138"},
        {"name": "Aegean Blue", "hex": "#0E87BB", "code": "8139", "brand_code": "8139"},
        {"name": "Deep Aegean Blue", "hex": "#0967A4", "code": "8140", "brand_code": "8140"},
        {"name": "Light Aqua", "hex": "#269CB3", "code": "8141", "brand_code": "8141"},
        {"name": "Aqua", "hex": "#139AB9", "code": "8142", "brand_code": "8142"},
        {"name": "Dark Aqua", "hex": "#087EA4", "code": "8143", "brand_code": "8143"},
        {"name": "Pale Blue Grey", "hex": "#73869F", "code": "8144", "brand_code": "8144"},
        {"name": "French Blue", "hex": "#586D87", "code": "8145", "brand_code": "8145"},
        {"name": "Dark Blue Grey", "hex": "#334B6D", "code": "8146", "brand_code": "8146"},
        {"name": "Ice Blue", "hex": "#9BB5B5", "code": "8148", "brand_code": "8148"},
        {"name": "Mid Sea Quest", "hex": "#8DB8BA", "code": "8149", "brand_code": "8149"},
        {"name": "Sea Quest", "hex": "#75A6B2", "code": "8150", "brand_code": "8150"},
        {"name": "Dark Sea Quest", "hex": "#608EA4", "code": "8151", "brand_code": "8151"},
        {"name": "Oriental Light Blue", "hex": "#347295", "code": "8152", "brand_code": "8152"},
        {"name": "Oriental Blue", "hex": "#306189", "code": "8153", "brand_code": "8153"},
        {"name": "Mid Oriental Blue", "hex": "#1A4A74", "code": "8154", "brand_code": "8154"},
        {"name": "Dark Oriental Blue", "hex": "#1C4163", "code": "8155", "brand_code": "8155"},
        {"name": "Ink", "hex": "#152F53", "code": "8156", "brand_code": "8156"},
        {"name": "Midnight Blue", "hex": "#17253D", "code": "8157", "brand_code": "8157"},
        {"name": "Indigo", "hex": "#201F31", "code": "8158", "brand_code": "8158"},
        {"name": "Baby Blue", "hex": "#98AEAE", "code": "8159", "brand_code": "8159"},
        {"name": "Light Teal", "hex": "#7A959A", "code": "8160", "brand_code": "8160"},
        {"name": "Mid Teal", "hex": "#5E7F8B", "code": "8161", "brand_code": "8161"},
        {"name": "Teal", "hex": "#486B79", "code": "8162", "brand_code": "8162"},
        {"name": "Dark Teal", "hex": "#244659", "code": "8163", "brand_code": "8163"},
        {"name": "Midnight Teal", "hex": "#183349", "code": "8164", "brand_code": "8164"},
        {"name": "Bluestone", "hex": "#78A9B1", "code": "8166", "brand_code": "8166"},
        {"name": "Heavenly Blue", "hex": "#6793A5", "code": "8167", "brand_code": "8167"},
        {"name": "Light Kingfisher", "hex": "#3188A5", "code": "8168", "brand_code": "8168"},
        {"name": "Kingfisher", "hex": "#1A7095", "code": "8169", "brand_code": "8169"},
        {"name": "Dark Kingfisher", "hex": "#1C5178", "code": "8170", "brand_code": "8170"},
        {"name": "Sapphire", "hex": "#104D80", "code": "8171", "brand_code": "8171"},
        {"name": "Dark Sapphire", "hex": "#143862", "code": "8172", "brand_code": "8172"},
        {"name": "Light Aqua Marine", "hex": "#88B2AF", "code": "8173", "brand_code": "8173"},
        {"name": "Light Eucalypt", "hex": "#89845C", "code": "8282", "brand_code": "8282"},
        {"name": "Gum Green", "hex": "#7E764C", "code": "8283", "brand_code": "8283"},
        {"name": "Green Gold", "hex": "#87734B", "code": "8284", "brand_code": "8284"},
        {"name": "Pale Gold", "hex": "#C2AD70", "code": "8285", "brand_code": "8285"},
        {"name": "Gold", "hex": "#B59040", "code": "8286", "brand_code": "8286"},
        {"name": "Deep Gold", "hex": "#9B7130", "code": "8287", "brand_code": "8287"},
        {"name": "Light Bronze", "hex": "#8F7635", "code": "8288", "brand_code": "8288"},
        {"name": "Dark Khaki", "hex": "#69532C", "code": "8289", "brand_code": "8289"},
        {"name": "Bronze", "hex": "#6D4825", "code": "8290", "brand_code": "8290"},
        {"name": "String", "hex": "#8E7F6B", "code": "8292", "brand_code": "8292"},
        {"name": "Gun Metal", "hex": "#5E5344", "code": "8293", "brand_code": "8293"},
        {"name": "Putty", "hex": "#6E614C", "code": "8294", "brand_code": "8294"},
        {"name": "Linen", "hex": "#A28C62", "code": "8296", "brand_code": "8296"},
        {"name": "Fawn", "hex": "#84644B", "code": "8297", "brand_code": "8297"},
        {"name": "Dark Linen", "hex": "#845B3F", "code": "8298", "brand_code": "8298"},
        {"name": "Mocha", "hex": "#705038", "code": "8303", "brand_code": "8303"},
        {"name": "Olivine", "hex": "#835B3F", "code": "8304", "brand_code": "8304"},
        {"name": "Deep Cadmium", "hex": "#A8662B", "code": "8307", "brand_code": "8307"},
        {"name": "Russet", "hex": "#83422C", "code": "8308", "brand_code": "8308"},
        {"name": "Oaten", "hex": "#DD9E70", "code": "8309", "brand_code": "8309"},
        {"name": "Pale Ginger", "hex": "#9F6F48", "code": "8310", "brand_code": "8310"},
        {"name": "Dark Ginger", "hex": "#94663A", "code": "8311", "brand_code": "8311"},
        {"name": "Golden Ginger", "hex": "#A37140", "code": "8312", "brand_code": "8312"},
        {"name": "Light Ochre", "hex": "#D58762", "code": "8355", "brand_code": "8355"},
        {"name": "Mid Ochre", "hex": "#C4623F", "code": "8356", "brand_code": "8356"},
        {"name": "Dark Ochre", "hex": "#A7492C", "code": "8357", "brand_code": "8357"},
        {"name": "Ochre", "hex": "#9E422A", "code": "8358", "brand_code": "8358"},
        {"name": "Dark Brown", "hex": "#5E2C1F", "code": "8359", "brand_code": "8359"},
        {"name": "Medium Skin Tone", "hex": "#CC8560", "code": "8364", "brand_code": "8364"},
        {"name": "Light Tan", "hex": "#CF844F", "code": "8365", "brand_code": "8365"},
        {"name": "Mid Tan", "hex": "#BE6837", "code": "8366", "brand_code": "8366"},
        {"name": "Tan", "hex": "#B65E33", "code": "8367", "brand_code": "8367"},
        {"name": "Dark Tan", "hex": "#793624", "code": "8368", "brand_code": "8368"},
        {"name": "Red Mud", "hex": "#5E2426", "code": "8380", "brand_code": "8380"},
        {"name": "Dark Burgundy", "hex": "#582225", "code": "8381", "brand_code": "8381"},
        {"name": "Mole Pink", "hex": "#BB7462", "code": "8384", "brand_code": "8384"},
        {"name": "Light Mole", "hex": "#B17771", "code": "8385", "brand_code": "8385"},
        {"name": "Mole", "hex": "#955C56", "code": "8386", "brand_code": "8386"},
        {"name": "Dark Mole", "hex": "#794038", "code": "8387", "brand_code": "8387"},
        {"name": "Medium Latte", "hex": "#C9977A", "code": "8397", "brand_code": "8397"},
        {"name": "Latte", "hex": "#AD7154", "code": "8398", "brand_code": "8398"},
        {"name": "Dark Latte", "hex": "#A56344", "code": "8399", "brand_code": "8399"},
        {"name": "Bark", "hex": "#8A4939", "code": "8400", "brand_code": "8400"},
        {"name": "Brown", "hex": "#703626", "code": "8401", "brand_code": "8401"},
        {"name": "Chocolate Brown", "hex": "#562D26", "code": "8402", "brand_code": "8402"},
        {"name": "Dirty Paw", "hex": "#5A332A", "code": "8403", "brand_code": "8403"},
        {"name": "Purple Brown", "hex": "#482621", "code": "8404", "brand_code": "8404"},
        {"name": "Pale Donkey", "hex": "#B78F7A", "code": "8407", "brand_code": "8407"},
        {"name": "Medium Donkey", "hex": "#9F715D", "code": "8408", "brand_code": "8408"},
        {"name": "Donkey", "hex": "#7C5544", "code": "8409", "brand_code": "8409"},
        {"name": "Charcoal", "hex": "#4A332D", "code": "8410", "brand_code": "8410"},
        {"name": "Grey Green Haze", "hex": "#937F66", "code": "8425", "brand_code": "8425"},
        {"name": "Mid Twig", "hex": "#967063", "code": "8430", "brand_code": "8430"},
        {"name": "Dark Twig", "hex": "#8B6657", "code": "8431", "brand_code": "8431"},
        {"name": "Sepia", "hex": "#66483A", "code": "8432", "brand_code": "8432"},
        {"name": "Dark Sepia", "hex": "#402B29", "code": "8433", "brand_code": "8433"},
        {"name": "Ice", "hex": "#BBBF9F", "code": "8147", "brand_code": "8147"},
        {"name": "Midnight Turquoise", "hex": "#17515E", "code": "8182", "brand_code": "8182"},
        {"name": "Light Reef", "hex": "#68AAA0", "code": "8191", "brand_code": "8191"},
        {"name": "Medium Reef", "hex": "#4B968C", "code": "8192", "brand_code": "8192"},
        {"name": "Reef", "hex": "#3A8E81", "code": "8193", "brand_code": "8193"},
        {"name": "Dark Reef", "hex": "#086D62", "code": "8194", "brand_code": "8194"},
        {"name": "Waterfall", "hex": "#2E8879", "code": "8195", "brand_code": "8195"},
        {"name": "Deep Waterfall", "hex": "#1A8677", "code": "8196", "brand_code": "8196"},
        {"name": "Spa", "hex": "#569089", "code": "8198", "brand_code": "8198"},
        {"name": "Deep Spa", "hex": "#32857C", "code": "8199", "brand_code": "8199"},
        {"name": "Blue Green", "hex": "#23766F", "code": "8200", "brand_code": "8200"},
        {"name": "Dark Blue Green", "hex": "#0A544F", "code": "8201", "brand_code": "8201"},
        {"name": "Soft Green", "hex": "#719279", "code": "8202", "brand_code": "8202"},
        {"name": "Light Apple Green", "hex": "#6E987C", "code": "8203", "brand_code": "8203"},
        {"name": "Apple Green", "hex": "#608D79", "code": "8204", "brand_code": "8204"},
        {"name": "Dark Apple Green", "hex": "#48775D", "code": "8205", "brand_code": "8205"},
        {"name": "Wattle Green", "hex": "#224D3E", "code": "8206", "brand_code": "8206"},
        {"name": "Light Juniper", "hex": "#386659", "code": "8210", "brand_code": "8210"},
        {"name": "Juniper", "hex": "#254B43", "code": "8211", "brand_code": "8211"},
        {"name": "Pale Mint Green", "hex": "#9BC79E", "code": "8217", "brand_code": "8217"},
        {"name": "Medium Mint Green", "hex": "#72B388", "code": "8218", "brand_code": "8218"},
        {"name": "Mint Green", "hex": "#4E9F6B", "code": "8219", "brand_code": "8219"},
        {"name": "Bright Mint Green", "hex": "#359A63", "code": "8220", "brand_code": "8220"},
        {"name": "Light Emerald", "hex": "#389A5C", "code": "8221", "brand_code": "8221"},
        {"name": "Emerald Green", "hex": "#15733B", "code": "8222", "brand_code": "8222"},
        {"name": "Dark Emerald", "hex": "#0D6A46", "code": "8223", "brand_code": "8223"},
        {"name": "Holly Green", "hex": "#165337", "code": "8224", "brand_code": "8224"},
        {"name": "Chartreuse", "hex": "#B0AE84", "code": "8225", "brand_code": "8225"},
        {"name": "Antique Green", "hex": "#889572", "code": "8226", "brand_code": "8226"},
        {"name": "Light Jungle", "hex": "#567654", "code": "8227", "brand_code": "8227"},
        {"name": "Jungle", "hex": "#4D6C4B", "code": "8228", "brand_code": "8228"},
        {"name": "Deep Jungle", "hex": "#2C4931", "code": "8229", "brand_code": "8229"},
        {"name": "Veridian", "hex": "#23462C", "code": "8230", "brand_code": "8230"},
        {"name": "Pastel Green", "hex": "#8EAC74", "code": "8231", "brand_code": "8231"},
        {"name": "Pale Fern", "hex": "#819D51", "code": "8232", "brand_code": "8232"},
        {"name": "Fern", "hex": "#587D43", "code": "8233", "brand_code": "8233"},
        {"name": "Medium Fern", "hex": "#4C7342", "code": "8234", "brand_code": "8234"},
        {"name": "Dark Fern", "hex": "#30542B", "code": "8235", "brand_code": "8235"},
        {"name": "Pale Chartreuse", "hex": "#AEB277", "code": "8236", "brand_code": "8236"},
        {"name": "Palm Green", "hex": "#6D774B", "code": "8238", "brand_code": "8238"},
        {"name": "Cedar Green", "hex": "#325D3A", "code": "8241", "brand_code": "8241"},
        {"name": "Parrot", "hex": "#9DAA2B", "code": "8242", "brand_code": "8242"},
        {"name": "Dark Parrot", "hex": "#7DA034", "code": "8243", "brand_code": "8243"},
        {"name": "Lorikeet", "hex": "#528C33", "code": "8244", "brand_code": "8244"},
        {"name": "Kelly Green", "hex": "#0E5E23", "code": "8245", "brand_code": "8245"},
        {"name": "Mid Kelly Green", "hex": "#0D5A27", "code": "8246", "brand_code": "8246"},
        {"name": "Dark Kelly Green", "hex": "#0F532C", "code": "8247", "brand_code": "8247"},
        {"name": "Light Frog Green", "hex": "#97A01E", "code": "8248", "brand_code": "8248"},
        {"name": "Frog Green", "hex": "#467B11", "code": "8249", "brand_code": "8249"},
        {"name": "Leprachaun", "hex": "#3D631F", "code": "8250", "brand_code": "8250"},
        {"name": "Loden Green", "hex": "#395821", "code": "8251", "brand_code": "8251"},
        {"name": "Lichen", "hex": "#928F4F", "code": "8253", "brand_code": "8253"},
        {"name": "Pickle Green", "hex": "#6A7F30", "code": "8254", "brand_code": "8254"},
        {"name": "Mineral Green", "hex": "#636325", "code": "8256", "brand_code": "8256"},
        {"name": "Medium Forest", "hex": "#4F5438", "code": "8257", "brand_code": "8257"},
        {"name": "Forest", "hex": "#444532", "code": "8258", "brand_code": "8258"},
        {"name": "Dark Forest", "hex": "#393528", "code": "8259", "brand_code": "8259"},
        {"name": "Bright Lime", "hex": "#C0B329", "code": "8271", "brand_code": "8271"},
        {"name": "Greenstone", "hex": "#707F65", "code": "8421", "brand_code": "8421"},
        {"name": "Turquoise Breath", "hex": "#627B75", "code": "8207", "brand_code": "8207"},
        {"name": "Beryl", "hex": "#417A70", "code": "8208", "brand_code": "8208"},
        {"name": "Deep Chartreuse", "hex": "#A59755", "code": "8237", "brand_code": "8237"},
        {"name": "Celery Green", "hex": "#B7A05F", "code": "8252", "brand_code": "8252"},
        {"name": "Grey Green", "hex": "#8F907D", "code": "8260", "brand_code": "8260"},
        {"name": "Pale Olive", "hex": "#919266", "code": "8261", "brand_code": "8261"},
        {"name": "Grass Green", "hex": "#6D734E", "code": "8262", "brand_code": "8262"},
        {"name": "Olive", "hex": "#4E522F", "code": "8263", "brand_code": "8263"},
        {"name": "Sage", "hex": "#5C5F47", "code": "8264", "brand_code": "8264"},
        {"name": "Green Haze", "hex": "#778376", "code": "8265", "brand_code": "8265"},
        {"name": "Hunter Green", "hex": "#314737", "code": "8266", "brand_code": "8266"},
        {"name": "Dark Pickle", "hex": "#827F55", "code": "8267", "brand_code": "8267"},
        {"name": "Sap Green", "hex": "#535F3F", "code": "8268", "brand_code": "8268"},
        {"name": "Dark Olive", "hex": "#444F33", "code": "8269", "brand_code": "8269"},
        {"name": "Pale Yellow", "hex": "#D0AC57", "code": "8270", "brand_code": "8270"},
        {"name": "Bright Khaki", "hex": "#9E851D", "code": "8272", "brand_code": "8272"},
        {"name": "May Green", "hex": "#677323", "code": "8273", "brand_code": "8273"},
        {"name": "Mid May Green", "hex": "#616429", "code": "8274", "brand_code": "8274"},
        {"name": "Light Khaki", "hex": "#998542", "code": "8275", "brand_code": "8275"},
        {"name": "Khaki", "hex": "#8B772B", "code": "8276", "brand_code": "8276"},
        {"name": "Dark May Green", "hex": "#555526", "code": "8277", "brand_code": "8277"},
        {"name": "Army Green", "hex": "#4B5024", "code": "8278", "brand_code": "8278"},
        {"name": "Winter Green", "hex": "#8B8C6C", "code": "8279", "brand_code": "8279"},
        {"name": "Eucalypt", "hex": "#727655", "code": "8280", "brand_code": "8280"},
        {"name": "Dark Eucalypt", "hex": "#5F633E", "code": "8281", "brand_code": "8281"},
        {"name": "Purple Smoke", "hex": "#9E898B", "code": "8089", "brand_code": "8089"},
        {"name": "Pale Mushroom", "hex": "#8D777F", "code": "8090", "brand_code": "8090"},
        {"name": "Mushroom", "hex": "#6F515F", "code": "8091", "brand_code": "8091"},
        {"name": "Dark Mushroom", "hex": "#613D4B", "code": "8092", "brand_code": "8092"},
        {"name": "Light Mauve", "hex": "#986174", "code": "8093", "brand_code": "8093"},
        {"name": "Mauve", "hex": "#6F3E58", "code": "8094", "brand_code": "8094"},
        {"name": "Dark Mauve", "hex": "#623249", "code": "8095", "brand_code": "8095"},
        {"name": "Maroon", "hex": "#411B2E", "code": "8096", "brand_code": "8096"},
        {"name": "Pale Lilac", "hex": "#C196B3", "code": "8097", "brand_code": "8097"},
        {"name": "Lilac", "hex": "#B581BB", "code": "8098", "brand_code": "8098"},
        {"name": "Mid Lilac", "hex": "#9D6095", "code": "8099", "brand_code": "8099"},
        {"name": "Light Purple", "hex": "#743876", "code": "8100", "brand_code": "8100"},
        {"name": "Purple", "hex": "#612969", "code": "8101", "brand_code": "8101"},
        {"name": "Dark Purple", "hex": "#542663", "code": "8102", "brand_code": "8102"},
        {"name": "Purple Ice", "hex": "#B39AB6", "code": "8103", "brand_code": "8103"},
        {"name": "Lavenda", "hex": "#977AAD", "code": "8104", "brand_code": "8104"},
        {"name": "Jacaranda", "hex": "#4E3E91", "code": "8105", "brand_code": "8105"},
        {"name": "Imperial Purple", "hex": "#403184", "code": "8106", "brand_code": "8106"},
        {"name": "Royal Purple", "hex": "#3C1948", "code": "8107", "brand_code": "8107"},
        {"name": "Dark Lavenda", "hex": "#576299", "code": "8111", "brand_code": "8111"},
        {"name": "Soft Violet", "hex": "#7557A3", "code": "8112", "brand_code": "8112"},
        {"name": "Gentian", "hex": "#483989", "code": "8113", "brand_code": "8113"},
        {"name": "Gentian Violet", "hex": "#583E8D", "code": "8114", "brand_code": "8114"},
        {"name": "Light Oyster", "hex": "#9A8C8F", "code": "8388", "brand_code": "8388"},
        {"name": "Mid Oyster", "hex": "#948087", "code": "8389", "brand_code": "8389"},
        {"name": "Oyster", "hex": "#7D6B73", "code": "8390", "brand_code": "8390"},
        {"name": "Light Java", "hex": "#94757A", "code": "8391", "brand_code": "8391"},
        {"name": "Java", "hex": "#69494F", "code": "8392", "brand_code": "8392"},
        {"name": "Dark Java", "hex": "#624145", "code": "8393", "brand_code": "8393"},
        {"name": "Red Gold Metallic", "hex": "#806945", "code": "7001", "brand_code": "7001"},
        {"name": "Prism Metallic", "hex": "#202D39", "code": "7002", "brand_code": "7002"},
        {"name": "Rich Gold Metallic", "hex": "#6E6048", "code": "7003", "brand_code": "7003"},
        {"name": "Pewter Metallic", "hex": "#2A2B30", "code": "7004", "brand_code": "7004"},
        {"name": "Silver Metallic", "hex": "#686763", "code": "7005", "brand_code": "7005"},
        {"name": "Dark Gold Metallic", "hex": "#8E7659", "code": "7006", "brand_code": "7006"},
        {"name": "Classic Gold Metallic", "hex": "#6C6046", "code": "7007", "brand_code": "7007"},
        {"name": "Light Gold Metallic", "hex": "#6E674C", "code": "7008", "brand_code": "7008"},
        {"name": "Platinum Metallic", "hex": "#666354", "code": "7009", "brand_code": "7009"},
        {"name": "Neon Green", "hex": "#74BD4B", "code": "3001", "brand_code": "3001"},
        {"name": "Neon Yellow", "hex": "#E8CF18", "code": "3002", "brand_code": "3002"},
        {"name": "Neon Pink", "hex": "#F53961", "code": "3003", "brand_code": "3003"},
        {"name": "Neon Orange", "hex": "#F5693E", "code": "3004", "brand_code": "3004"},
        {"name": "Glow In The Dark", "hex": "#C4C5C5", "code": "4001", "brand_code": "4001"},
        {"name": "Light Orange", "hex": "#F07D19", "code": "8330", "brand_code": "8330"},
        {"name": "Mid Orange", "hex": "#F26F26", "code": "8331", "brand_code": "8331"},
        {"name": "Bright Orange", "hex": "#EF5B27", "code": "8332", "brand_code": "8332"},
        {"name": "Dark Orange", "hex": "#F15028", "code": "8333", "brand_code": "8333"},
        {"name": "Flame", "hex": "#D73A2A", "code": "8334", "brand_code": "8334"},
        {"name": "Deep Coral", "hex": "#ED5C3D", "code": "8339", "brand_code": "8339"},
        {"name": "Tangerine", "hex": "#E43525", "code": "8340", "brand_code": "8340"},
        {"name": "Pink Pearl", "hex": "#E99676", "code": "8343", "brand_code": "8343"},
        {"name": "Light Terra Cotta", "hex": "#EF784C", "code": "8344", "brand_code": "8344"},
        {"name": "Terra Cotta", "hex": "#CC4F31", "code": "8345", "brand_code": "8345"},
        {"name": "Dark Terra Cotta", "hex": "#CD4B2B", "code": "8346", "brand_code": "8346"},
        {"name": "Pink Marble", "hex": "#DC8261", "code": "8347", "brand_code": "8347"},
        {"name": "Mid Nacre", "hex": "#E1AF98", "code": "8354", "brand_code": "8354"},
        {"name": "Skin Tone", "hex": "#DC8957", "code": "8362", "brand_code": "8362"},
        {"name": "Dark Skin Tone", "hex": "#D46A3F", "code": "8363", "brand_code": "8363"},
        {"name": "Pale Rose", "hex": "#D38B8A", "code": "8004", "brand_code": "8004"},
        {"name": "Mid Rose", "hex": "#DE7F82", "code": "8005", "brand_code": "8005"},
        {"name": "Rose", "hex": "#D05257", "code": "8006", "brand_code": "8006"},
        {"name": "Blush", "hex": "#E06659", "code": "8011", "brand_code": "8011"},
        {"name": "Musk", "hex": "#EA737D", "code": "8016", "brand_code": "8016"},
        {"name": "Dark Musk", "hex": "#DF4652", "code": "8017", "brand_code": "8017"},
        {"name": "Pink", "hex": "#F28890", "code": "8027", "brand_code": "8027"},
        {"name": "Light Hot Pink", "hex": "#EB5B67", "code": "8028", "brand_code": "8028"},
        {"name": "Hot Pink", "hex": "#DB303E", "code": "8029", "brand_code": "8029"},
        {"name": "Pale Pink", "hex": "#EEB7A0", "code": "8031", "brand_code": "8031"},
        {"name": "Light Carnation", "hex": "#F28A8B", "code": "8032", "brand_code": "8032"},
        {"name": "Carnation", "hex": "#E9496D", "code": "8033", "brand_code": "8033"},
        {"name": "Pastel Pink", "hex": "#F0AF9F", "code": "8035", "brand_code": "8035"},
        {"name": "Mid Pink", "hex": "#EA8691", "code": "8036", "brand_code": "8036"},
        {"name": "Floral", "hex": "#D86271", "code": "8037", "brand_code": "8037"},
        {"name": "Dark Floral", "hex": "#B83151", "code": "8038", "brand_code": "8038"},
        {"name": "Cerise", "hex": "#9C2031", "code": "8041", "brand_code": "8041"},
        {"name": "Ice Pink", "hex": "#F0C3A1", "code": "8043", "brand_code": "8043"},
        {"name": "Frilly Pink", "hex": "#E67078", "code": "8044", "brand_code": "8044"},
        {"name": "Light Frilly Pink", "hex": "#EA9498", "code": "8048", "brand_code": "8048"},
        {"name": "Lilac Pink", "hex": "#D97A84", "code": "8049", "brand_code": "8049"},
        {"name": "Light Fuschia", "hex": "#C65B67", "code": "8050", "brand_code": "8050"},
        {"name": "Fuschia", "hex": "#B0344A", "code": "8051", "brand_code": "8051"},
        {"name": "Dark Fuschia", "hex": "#961F3C", "code": "8052", "brand_code": "8052"},
        {"name": "Deep Blush", "hex": "#9A0B2B", "code": "8053", "brand_code": "8053"},
        {"name": "Baby Pink", "hex": "#EB9EA9", "code": "8054", "brand_code": "8054"},
        {"name": "Light Magenta", "hex": "#A94A62", "code": "8055", "brand_code": "8055"},
        {"name": "Mid Magenta", "hex": "#A43456", "code": "8056", "brand_code": "8056"},
        {"name": "Magenta", "hex": "#74162F", "code": "8057", "brand_code": "8057"},
        {"name": "Dark Magenta", "hex": "#5E1124", "code": "8058", "brand_code": "8058"},
        {"name": "Lolly Pink", "hex": "#DD7787", "code": "8059", "brand_code": "8059"},
        {"name": "Light Jazz Pink", "hex": "#E96983", "code": "8060", "brand_code": "8060"},
        {"name": "Jazz Pink", "hex": "#DB496B", "code": "8061", "brand_code": "8061"},
        {"name": "Mid Jazz Pink", "hex": "#D4325E", "code": "8062", "brand_code": "8062"},
        {"name": "Dark Jazz Pink", "hex": "#C32244", "code": "8063", "brand_code": "8063"},
        {"name": "Cyclamen", "hex": "#AA1037", "code": "8064", "brand_code": "8064"},
        {"name": "Light Cyclamen", "hex": "#D74D73", "code": "8065", "brand_code": "8065"},
        {"name": "Mid Cyclamen", "hex": "#D42758", "code": "8066", "brand_code": "8066"},
        {"name": "Dark Cyclamen", "hex": "#C00E3E", "code": "8067", "brand_code": "8067"},
        {"name": "Pink Mist", "hex": "#E0A8AD", "code": "8068", "brand_code": "8068"},
        {"name": "Crepe Myrtle", "hex": "#D685A9", "code": "8069", "brand_code": "8069"},
        {"name": "Light Puce", "hex": "#DA84A4", "code": "8070", "brand_code": "8070"},
        {"name": "Puce", "hex": "#CB427E", "code": "8071", "brand_code": "8071"},
        {"name": "Dark Puce", "hex": "#AA1150", "code": "8072", "brand_code": "8072"},
        {"name": "Bright Cerise", "hex": "#A91454", "code": "8073", "brand_code": "8073"},
        {"name": "Port Wine", "hex": "#7A0829", "code": "8074", "brand_code": "8074"},
        {"name": "Pale Soft Pink", "hex": "#E09991", "code": "8075", "brand_code": "8075"},
        {"name": "Soft Pink", "hex": "#D87E7D", "code": "8076", "brand_code": "8076"},
        {"name": "Rose Bud", "hex": "#C36063", "code": "8077", "brand_code": "8077"},
        {"name": "Pink Haze", "hex": "#B0797C", "code": "8082", "brand_code": "8082"},
        {"name": "Blossom", "hex": "#E9A299", "code": "8083", "brand_code": "8083"},
        {"name": "Sweet Pea", "hex": "#A1607C", "code": "8084", "brand_code": "8084"},
        {"name": "Rose Quartz", "hex": "#7F3844", "code": "8085", "brand_code": "8085"},
        {"name": "Mid Garnet", "hex": "#642430", "code": "8086", "brand_code": "8086"},
        {"name": "Garnet", "hex": "#591B29", "code": "8087", "brand_code": "8087"},
        {"name": "Feather Pink", "hex": "#EC9781", "code": "8336", "brand_code": "8336"},
        {"name": "Light Coral", "hex": "#EE846A", "code": "8337", "brand_code": "8337"},
        {"name": "Coral", "hex": "#ED7359", "code": "8338", "brand_code": "8338"},
        {"name": "Pearl", "hex": "#D4A893", "code": "8342", "brand_code": "8342"},
        {"name": "Light Nacre", "hex": "#DFB1A2", "code": "8353", "brand_code": "8353"},
        {"name": "Light Ballet Pink", "hex": "#E3A993", "code": "8369", "brand_code": "8369"},
        {"name": "Ballet Slipper Pink", "hex": "#E99880", "code": "8370", "brand_code": "8370"},
        {"name": "Pale Salmon", "hex": "#D8907A", "code": "8371", "brand_code": "8371"},
        {"name": "Salmon", "hex": "#CF785E", "code": "8372", "brand_code": "8372"},
        {"name": "Ice Burgundy", "hex": "#CB968F", "code": "8378", "brand_code": "8378"},
        {"name": "Dark Rose", "hex": "#BA3E44", "code": "8007", "brand_code": "8007"},
        {"name": "Geranium", "hex": "#A62B32", "code": "8008", "brand_code": "8008"},
        {"name": "Light Blush", "hex": "#E58F7B", "code": "8010", "brand_code": "8010"},
        {"name": "Pale Scarlet", "hex": "#E44542", "code": "8012", "brand_code": "8012"},
        {"name": "Scarlet", "hex": "#C92B2F", "code": "8013", "brand_code": "8013"},
        {"name": "Bright Red", "hex": "#AC0F1E", "code": "8014", "brand_code": "8014"},
        {"name": "Red", "hex": "#940915", "code": "8015", "brand_code": "8015"},
        {"name": "Lipstick", "hex": "#D32C3C", "code": "8018", "brand_code": "8018"},
        {"name": "Flamingo", "hex": "#D82530", "code": "8019", "brand_code": "8019"},
        {"name": "Flag Red", "hex": "#BA0A19", "code": "8020", "brand_code": "8020"},
        {"name": "Crimson", "hex": "#8F101E", "code": "8021", "brand_code": "8021"},
        {"name": "Dark Crimson", "hex": "#710B1D", "code": "8022", "brand_code": "8022"},
        {"name": "Burgundy", "hex": "#5C0917", "code": "8023", "brand_code": "8023"},
        {"name": "Claret", "hex": "#731122", "code": "8024", "brand_code": "8024"},
        {"name": "Ruby", "hex": "#69081B", "code": "8025", "brand_code": "8025"},
        {"name": "Shiraz", "hex": "#460A15", "code": "8026", "brand_code": "8026"},
        {"name": "Bright Pink", "hex": "#D32638", "code": "8030", "brand_code": "8030"},
        {"name": "Wine", "hex": "#5B0D1D", "code": "8042", "brand_code": "8042"},
        {"name": "Light Dusky Pink", "hex": "#994249", "code": "8078", "brand_code": "8078"},
        {"name": "Dusky Pink", "hex": "#873438", "code": "8079", "brand_code": "8079"},
        {"name": "Dark Dusky Pink", "hex": "#6E272D", "code": "8080", "brand_code": "8080"},
        {"name": "Sangria", "hex": "#54181C", "code": "8081", "brand_code": "8081"},
        {"name": "Dark Garnet", "hex": "#551623", "code": "8088", "brand_code": "8088"},
        {"name": "Poppy", "hex": "#C42C26", "code": "8335", "brand_code": "8335"},
        {"name": "Sunset", "hex": "#D72227", "code": "8341", "brand_code": "8341"},
        {"name": "Light Brick Red", "hex": "#D16440", "code": "8348", "brand_code": "8348"},
        {"name": "Brick Red", "hex": "#AE442C", "code": "8349", "brand_code": "8349"},
        {"name": "Dark Brick Red", "hex": "#A73B2C", "code": "8350", "brand_code": "8350"},
        {"name": "Rust", "hex": "#902A22", "code": "8351", "brand_code": "8351"},
        {"name": "Dark Rust", "hex": "#77231E", "code": "8352", "brand_code": "8352"},
        {"name": "Mid Salmon", "hex": "#DA7560", "code": "8373", "brand_code": "8373"},
        {"name": "Dark Salmon", "hex": "#B85044", "code": "8374", "brand_code": "8374"},
        {"name": "Siena", "hex": "#B14338", "code": "8375", "brand_code": "8375"},
        {"name": "Dark Siena", "hex": "#A23534", "code": "8376", "brand_code": "8376"},
        {"name": "Light Burgundy", "hex": "#85272E", "code": "8377", "brand_code": "8377"},
        {"name": "White", "hex": "#DEDAD0", "code": "8002", "brand_code": "8002"},
        {"name": "Ecru", "hex": "#EBC8AE", "code": "8003", "brand_code": "8003"},
        {"name": "Ivory", "hex": "#AEA79C", "code": "8291", "brand_code": "8291"},
        {"name": "Steam Cloud", "hex": "#B4AA91", "code": "8295", "brand_code": "8295"},
        {"name": "Bone", "hex": "#C4AB8F", "code": "8299", "brand_code": "8299"},
        {"name": "Sand", "hex": "#A87F67", "code": "8301", "brand_code": "8301"},
        {"name": "Porcelain Pink", "hex": "#D39D90", "code": "8382", "brand_code": "8382"},
        {"name": "Light Mole Pink", "hex": "#D69C8E", "code": "8383", "brand_code": "8383"},
        {"name": "Magnolia", "hex": "#DFBFAB", "code": "8394", "brand_code": "8394"},
        {"name": "Pampas", "hex": "#D3B3A0", "code": "8395", "brand_code": "8395"},
        {"name": "Light Latte", "hex": "#BF9D90", "code": "8396", "brand_code": "8396"},
        {"name": "Baby Blossom", "hex": "#D3AD9C", "code": "8406", "brand_code": "8406"},
        {"name": "Frost", "hex": "#C8C6C6", "code": "8411", "brand_code": "8411"},
        {"name": "Alabaster", "hex": "#CFC097", "code": "8412", "brand_code": "8412"},
        {"name": "Light Stone", "hex": "#B8A794", "code": "8413", "brand_code": "8413"},
        {"name": "Mid Stone", "hex": "#998D80", "code": "8414", "brand_code": "8414"},
        {"name": "Ash", "hex": "#969186", "code": "8419", "brand_code": "8419"},
        {"name": "Frosty Pink", "hex": "#CCAF9E", "code": "8423", "brand_code": "8423"},
        {"name": "Light Clay", "hex": "#AE8D79", "code": "8424", "brand_code": "8424"},
        {"name": "Snow Drift", "hex": "#C8AFA1", "code": "8428", "brand_code": "8428"},
        {"name": "Twig", "hex": "#A38074", "code": "8429", "brand_code": "8429"},
        {"name": "Arctic Grey", "hex": "#A0A096", "code": "8434", "brand_code": "8434"},
        {"name": "Cement", "hex": "#837976", "code": "8435", "brand_code": "8435"},
        {"name": "Pale Dove", "hex": "#A4A39F", "code": "8440", "brand_code": "8440"},
        {"name": "Dove", "hex": "#85858B", "code": "8441", "brand_code": "8441"},
        {"name": "Cream", "hex": "#CDAA73", "code": "8300", "brand_code": "8300"},
        {"name": "Straw", "hex": "#E18C37", "code": "8305", "brand_code": "8305"},
        {"name": "Cadmium", "hex": "#BF742E", "code": "8306", "brand_code": "8306"},
        {"name": "Sahara", "hex": "#D59E57", "code": "8313", "brand_code": "8313"},
        {"name": "Canary", "hex": "#C99240", "code": "8314", "brand_code": "8314"},
        {"name": "Harvest Gold", "hex": "#CA8F3A", "code": "8315", "brand_code": "8315"},
        {"name": "Sunflower", "hex": "#B06C22", "code": "8316", "brand_code": "8316"},
        {"name": "Citrus", "hex": "#CCB742", "code": "8317", "brand_code": "8317"},
        {"name": "Dark Citrus", "hex": "#E2BC0C", "code": "8318", "brand_code": "8318"},
        {"name": "Wattle", "hex": "#EBBF0E", "code": "8319", "brand_code": "8319"},
        {"name": "Dark Wattle", "hex": "#E3AD07", "code": "8320", "brand_code": "8320"},
        {"name": "Primrose Yellow", "hex": "#E0BB71", "code": "8321", "brand_code": "8321"},
        {"name": "Dark Primrose", "hex": "#EAC05A", "code": "8322", "brand_code": "8322"},
        {"name": "Lemon Cadmium", "hex": "#E3B415", "code": "8323", "brand_code": "8323"},
        {"name": "Sunshine", "hex": "#EBA514", "code": "8324", "brand_code": "8324"},
        {"name": "Marigold", "hex": "#F7A224", "code": "8325", "brand_code": "8325"},
        {"name": "Baby Yellow", "hex": "#ECBA6F", "code": "8326", "brand_code": "8326"},
        {"name": "Lemon Yellow", "hex": "#EDB861", "code": "8327", "brand_code": "8327"},
        {"name": "Daffodil", "hex": "#E7A723", "code": "8328", "brand_code": "8328"},
        {"name": "Chrome", "hex": "#EF9028", "code": "8329", "brand_code": "8329"},
        {"name": "Parchment", "hex": "#E4C28B", "code": "8360", "brand_code": "8360"},
        {"name": "Light Skin Tone", "hex": "#EEB077", "code": "8361", "brand_code": "8361"}
]

# 品牌映射表
BRAND_PALETTES = {
    "perler": PERLER_COLORS,
    "perler_mini": PERLER_MINI_COLORS,
    "perler_caps": PERLER_CAPS_COLORS,
    "hama": HAMA_COLORS,
    "hama_mini": HAMA_MINI_COLORS,
    "hama_maxi": HAMA_MAXI_COLORS,
    "artkal_a": ARTKAL_A_COLORS,
    "artkal_c": ARTKAL_C_COLORS,
    "artkal_m": ARTKAL_M_COLORS,
    "artkal_r": ARTKAL_R_COLORS,
    "artkal_s": ARTKAL_S_COLORS,
    "mard": MARD_COLORS,
    "nabbi": NABBI_COLORS,
    "yant": YANT_COLORS,
    "diamondDotz": DIAMONDDOTZ_COLORS,
}

BRAND_NAMES = {
    "perler": "Perler (美国)",
    "perler_mini": "Perler Mini",
    "perler_caps": "Perler Caps",
    "hama": "Hama Midi (丹麦)",
    "hama_mini": "Hama Mini",
    "hama_maxi": "Hama Maxi",
    "artkal_a": "Artkal A-2.6mm",
    "artkal_c": "Artkal C-2.6mm",
    "artkal_m": "Artkal M-2.6mm",
    "artkal_r": "Artkal R-5mm",
    "artkal_s": "Artkal S-5mm",
    "mard": "Mard",
    "nabbi": "Nabbi (法国)",
    "yant": "Yant",
    "diamondDotz": "Diamond Dotz",
}

# 显示品牌名（去掉括号后缀用于显示）
def get_brand_label(bid):
    labels = {
        "perler": "Perler", "perler_mini": "Perler Mini", "perler_caps": "Perler Caps",
        "hama": "Hama Midi", "hama_mini": "Hama Mini", "hama_maxi": "Hama Maxi",
        "artkal_a": "Artkal", "artkal_c": "Artkal C", "artkal_m": "Artkal M",
        "artkal_r": "Artkal R", "artkal_s": "Artkal S",
        "mard": "Mard", "nabbi": "Nabbi", "yant": "Yant", "diamondDotz": "Diamond Dotz",
    }
    return labels.get(bid, bid)

def hex_to_rgb(hex_color):
    hex_color = hex_color.lstrip('#')
    return tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))


def color_distance(c1, c2):
    return sum((a - b) ** 2 for a, b in zip(c1, c2)) ** 0.5


def find_closest_color(pixel_color, color_palette):
    min_dist = float('inf')
    closest = color_palette[0]
    for color in color_palette:
        palette_rgb = hex_to_rgb(color['hex'])
        dist = color_distance(pixel_color, palette_rgb)
        if dist < min_dist:
            min_dist = dist
            closest = color
    return closest


def reduce_colors(pixel_data, color_palette, max_colors):
    if max_colors >= len(color_palette):
        return color_palette
    color_counts = Counter()
    for row in pixel_data:
        for pixel in row:
            color_counts[pixel['color']['code']] += 1
    most_used = color_counts.most_common(max_colors)
    used_codes = {code for code, _ in most_used}
    reduced = [c for c in color_palette if c['code'] in used_codes]
    if len(reduced) < max_colors:
        unused = [c for c in color_palette if c['code'] not in used_codes]
        reduced.extend(unused[:max_colors - len(reduced)])
    return reduced


def process_image(image, grid_size, max_colors, brand, exclude_colors=None):
    palette = BRAND_PALETTES.get(brand, BRAND_PALETTES['perler'])
    if exclude_colors:
        exclude_set = set(exclude_colors)
        palette = [c for c in palette if c['code'] not in exclude_set]

    img = image.convert('RGB')
    img = img.resize((grid_size, grid_size), Image.Resampling.LANCZOS)
    pixels = np.array(img)

    pixel_data = []
    for y in range(grid_size):
        row = []
        for x in range(grid_size):
            rgb = tuple(pixels[y, x])
            closest = find_closest_color(rgb, palette)
            row.append({
                'x': x, 'y': y,
                'original_rgb': rgb,
                'color': closest
            })
        pixel_data.append(row)

    # 颜色数量限制
    if max_colors < len(palette):
        reduced = reduce_colors(pixel_data, palette, max_colors)
        for y in range(grid_size):
            for x in range(grid_size):
                orig_rgb = pixel_data[y][x]['original_rgb']
                pixel_data[y][x]['color'] = find_closest_color(orig_rgb, reduced)

    # 统计
    bead_counts = Counter()
    for row in pixel_data:
        for pixel in row:
            bead_counts[pixel['color']['code']] += 1

    bead_summary = []
    for code, count in sorted(bead_counts.items(), key=lambda x: -x[1]):
        info = next((c for c in palette if c['code'] == code), None)
        if info:
            bead_summary.append({
                'code': code,
                'name': info['name'],
                'hex': info['hex'],
                'brand_code': info.get('brand_code', info['code']),
                'count': count,
                'brand': brand,
            })

    return pixel_data, bead_summary


def create_preview_image(pixel_data, grid_size, show_labels=True):
    """生成预览图，show_labels=True=带色号编号(下载用)，False=纯色块(预览用)"""
    from PIL import ImageDraw, ImageFont

    # 计算合适格子大小（能容纳色号的最小尺寸）
    cell_size = max(16, min(32, max(600 // grid_size, 16)))

    LABEL_W = 32   # 左侧行号列宽度
    LABEL_H = 18   # 顶部列号行高度
    FONT_SZ = max(6, cell_size // 3)

    # 尝试加载系统字体
    font = None
    for font_path in [
        '/System/Library/Fonts/Hiragino Sans GB.ttc',
        '/System/Library/Fonts/STHeiti Light.ttc',
        '/Library/Fonts/Arial.ttf',
        '/Library/Fonts/Tahoma.ttf',
        '/System/Library/FontsSupplemental/Arial.ttf',
    ]:
        try:
            font = ImageFont.truetype(font_path, FONT_SZ)
            break
        except Exception:
            pass

    W = LABEL_W + grid_size * cell_size
    H = LABEL_H + grid_size * cell_size
    img = Image.new('RGB', (W, H), (220, 220, 225))
    px = img.load()
    draw = ImageDraw.Draw(img)

    # 判断文字是否需要反色（根据格底色亮度）
    def needs_light_text(r, g, b):
        return 0.299 * r + 0.587 * g + 0.114 * b < 128

    def short_code(code_str):
        """把长码缩短显示，如 '80-15179' -> '179'，'H01' -> 'H01'"""
        if len(code_str) <= 3:
            return code_str
        # 取后3位
        return code_str[-3:]

    # 画格子颜色
    for y in range(grid_size):
        for x in range(grid_size):
            color_data = pixel_data[y][x]['color']
            rgb = hex_to_rgb(color_data['hex'])
            cx = LABEL_W + x * cell_size
            cy = LABEL_H + y * cell_size

            # 填色
            for dy in range(cell_size):
                for dx in range(cell_size):
                    px[cx + dx, cy + dy] = rgb

            # 色号文字（仅在 show_labels=True 时绘制）
            if show_labels:
                code = color_data.get('brand_code', color_data['code'])
                display_code = short_code(code)
                light = needs_light_text(*rgb)
                txt_color = (255, 255, 255) if light else (10, 10, 10)
                try:
                    bbox = draw.textbbox((0, 0), display_code, font=font)
                    tw = bbox[2] - bbox[0]
                    th = bbox[3] - bbox[1]
                    tx = cx + (cell_size - tw) // 2
                    ty = cy + (cell_size - th) // 2
                    for ox in [-1, 0, 1]:
                        for oy in [-1, 0, 1]:
                            if ox or oy:
                                draw.text((tx + ox, ty + oy), display_code, font=font, fill=(50, 50, 50))
                    draw.text((tx, ty), display_code, font=font, fill=txt_color)
                except Exception:
                    pass

    # 顶部列号（仅在 show_labels=True 时绘制）
    if show_labels:
        for x in range(grid_size):
            if x % 5 == 0:
                cx = LABEL_W + x * cell_size
                label = str(x + 1)
                try:
                    bbox = draw.textbbox((0, 0), label, font=font)
                    tw = bbox[2] - bbox[0]
                    tx = cx + (cell_size - tw) // 2
                    draw.text((tx, 2), label, font=font, fill=(80, 80, 100))
                except Exception:
                    pass

        # 左侧行号（每5行标一个）
        for y in range(grid_size):
            if y % 5 == 0:
                cy = LABEL_H + y * cell_size
                label = str(y + 1)
                try:
                    bbox = draw.textbbox((0, 0), label, font=font)
                    tw = bbox[2] - bbox[0]
                    th = bbox[3] - bbox[1]
                    ty = cy + (cell_size - th) // 2
                    draw.text((2, ty), label, font=font, fill=(80, 80, 100))
                except Exception:
                    pass

    # 边框
    draw.rectangle([LABEL_W, LABEL_H, W - 1, H - 1], outline=(120, 120, 130), width=1)
    # 行列分隔线（每5格加粗）
    for x in range(0, grid_size, 5):
        cx = LABEL_W + x * cell_size
        draw.line([(cx, LABEL_H), (cx, H - 1)], fill=(100, 100, 115), width=1)
    for y in range(0, grid_size, 5):
        cy = LABEL_H + y * cell_size
        draw.line([(LABEL_W, cy), (W - 1, cy)], fill=(100, 100, 115), width=1)

    return img


# ── 路由 ────────────────────────────────────────────────

@app.route('/')
def index():
    return render_template('index.html')


@app.route('/api/brands', methods=['GET'])
def get_brands():
    return jsonify([
        {"id": k, "name": v}
        for k, v in BRAND_NAMES.items()
    ])


@app.route('/api/colors', methods=['GET'])
def get_colors():
    brand = request.args.get('brand', 'perler')
    palette = BRAND_PALETTES.get(brand, BRAND_PALETTES['perler'])
    return jsonify(palette)


def _load_dotenv_if_present():
    """从项目根目录 .env 加载环境变量（不覆盖已在进程环境中的键）。"""
    root = os.path.dirname(os.path.abspath(__file__))
    path = os.path.join(root, '.env')
    if not os.path.isfile(path):
        return
    try:
        with open(path, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith('#') or '=' not in line:
                    continue
                key, _, val = line.partition('=')
                key = key.strip()
                val = val.strip().strip('"').strip("'")
                if key and key not in os.environ:
                    os.environ[key] = val
    except OSError:
        pass


def get_ark_api_key():
    """
    方舟 API Key：仅从 ARK_API_KEY 环境变量或项目根目录 .env 读取（不写入源码）。
    本地可将 .env 置于仓库根目录（已在 .gitignore），或在启动前 export ARK_API_KEY。
    """
    _load_dotenv_if_present()
    return (os.environ.get('ARK_API_KEY') or '').strip()


def _ark_ai_prompt(grid_size: int) -> str:
    return (
        f'将输入图片转换为适合 {grid_size}×{grid_size} 尺寸拼豆的 Q 版卡通风格图像。'
        '只保留图像最本质、最核心的特征，简化细节、弱化纹理，造型圆润可爱，轮廓清晰干净，'
        '色彩高度概括，避免复杂线条与细碎色块，确保后续可轻松转为拼豆图案。'
    )


@app.route('/api/ai-config', methods=['GET'])
def api_ai_config():
    """供前端判断是否展示/启用 AI 图生图，避免未配置时误调接口。"""
    import sys

    has_key = bool(get_ark_api_key())
    sdk_ok = True
    try:
        from volcenginesdkarkruntime import Ark  # noqa: F401
    except ImportError:
        sdk_ok = False

    available = has_key and sdk_ok
    hint = ''
    if available:
        hint = '使用火山方舟将当前图转为适合拼豆的 Q 版风格'
    elif not sdk_ok and has_key:
        hint = (
            '已检测到 API Key，但当前运行服务的 Python 未安装方舟 SDK。'
            '请用「正在使用的同一解释器」执行 pip install，然后重启 app.py。'
        )
    elif not sdk_ok:
        hint = '未安装方舟 SDK：pip install "volcengine-python-sdk[ark]"'
    elif not has_key:
        hint = '未配置方舟 API Key（请设置环境变量 ARK_API_KEY 或使用根目录 .env），AI 生成已关闭'

    return jsonify({
        'available': available,
        'has_key': has_key,
        'sdk_ok': sdk_ok,
        'hint': hint,
        'python_executable': sys.executable,
    })


@app.route('/api/ai-enhance', methods=['POST'])
def api_ai_enhance():
    """调用火山方舟图生图，返回 PNG data URL，供前端替换上传图后继续拼豆流程。"""
    if 'image' not in request.files:
        return jsonify({'error': 'No image'}), 400

    try:
        from volcenginesdkarkruntime import Ark
    except ImportError:
        return jsonify({
            'error': '未安装方舟 SDK，请执行: pip install "volcengine-python-sdk[ark]"'
        }), 501

    api_key = get_ark_api_key()
    if not api_key:
        return jsonify({'error': '未配置方舟 API Key'}), 503

    try:
        grid_size = int(request.form.get('grid_size', 50))
        grid_size = min(max(grid_size, 10), 100)

        raw = request.files['image'].stream.read()
        if not raw:
            return jsonify({'error': '空文件'}), 400

        img_in = Image.open(io.BytesIO(raw)).convert('RGB')
        max_side = int(os.environ.get('ARK_MAX_INPUT_SIDE', '2048'))
        w, h = img_in.size
        if max(w, h) > max_side:
            scale = max_side / float(max(w, h))
            img_in = img_in.resize(
                (max(1, int(w * scale)), max(1, int(h * scale))),
                Image.Resampling.LANCZOS,
            )
        buf_png = io.BytesIO()
        img_in.save(buf_png, format='PNG', optimize=True)
        b64_in = base64.b64encode(buf_png.getvalue()).decode()
        image_ref = f'data:image/png;base64,{b64_in}'

        base_url = os.environ.get('ARK_BASE_URL', 'https://ark.cn-beijing.volces.com/api/v3')
        model = os.environ.get('ARK_IMAGE_MODEL', 'doubao-seedream-5-0-260128')
        size = os.environ.get('ARK_IMAGE_SIZE', '2K')
        wm_raw = os.environ.get('ARK_IMAGE_WATERMARK', 'true').strip().lower()
        use_watermark = wm_raw in ('1', 'true', 'yes', 'on')
        # 默认 b64_json：避免再请求 TOS/CDN URL，可绕过本机/公司代理上的 SSL 校验问题
        resp_format = (os.environ.get('ARK_IMAGE_RESPONSE_FORMAT', 'b64_json') or 'b64_json').strip()

        client = Ark(base_url=base_url, api_key=api_key)
        resp = client.images.generate(
            model=model,
            prompt=_ark_ai_prompt(grid_size),
            image=image_ref,
            sequential_image_generation='disabled',
            response_format=resp_format,
            size=size,
            stream=False,
            watermark=use_watermark,
        )

        if not getattr(resp, 'data', None):
            return jsonify({'error': '方舟 API 未返回图片数据'}), 502

        item = resp.data[0]
        out_url = getattr(item, 'url', None) or getattr(item, 'image_url', None)
        out_b64 = getattr(item, 'b64_json', None)

        image_bytes = None
        if out_b64:
            image_bytes = base64.b64decode(out_b64)
        elif out_url:
            image_bytes = _fetch_url_bytes(out_url, timeout=120)
        else:
            return jsonify({'error': 'API 响应中无 url 或 b64_json'}), 502

        img_out = Image.open(io.BytesIO(image_bytes)).convert('RGB')
        buf_out = io.BytesIO()
        img_out.save(buf_out, format='PNG', optimize=True)
        b64_out = base64.b64encode(buf_out.getvalue()).decode()

        return jsonify({
            'success': True,
            'preview': f'data:image/png;base64,{b64_out}',
            'source_url': out_url,
        })
    except Exception as e:
        app.logger.exception('api_ai_enhance failed: %s', e)
        return jsonify({'error': str(e)}), 500


@app.route('/api/preview', methods=['POST'])
def api_preview():
    if 'image' not in request.files:
        return jsonify({'error': 'No image'}), 400

    try:
        grid_size = int(request.form.get('grid_size', 50))
        max_colors = int(request.form.get('max_colors', 48))
        brand = request.form.get('brand', 'perler')
        raw_exclude = request.form.get('exclude_colors', '[]')
        exclude_colors = json.loads(raw_exclude) if raw_exclude else []

        grid_size = min(max(grid_size, 10), 100)
        max_colors = min(max(max_colors, 2), 500)

        image = Image.open(request.files['image'].stream)
        pixel_data, _ = process_image(image, grid_size, max_colors, brand, exclude_colors)
        # 预览不带编号，纯色块
        preview_img = create_preview_image(pixel_data, grid_size, show_labels=False)

        buf = io.BytesIO()
        preview_img.save(buf, format='PNG')
        b64 = base64.b64encode(buf.getvalue()).decode()

        return jsonify({
            'success': True,
            'preview': f'data:image/png;base64,{b64}'
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/convert', methods=['POST'])
def convert_image():
    if 'image' not in request.files:
        return jsonify({'error': 'No image uploaded'}), 400

    file = request.files['image']
    if file.filename == '':
        return jsonify({'error': 'No file selected'}), 400

    try:
        grid_size = int(request.form.get('grid_size', 50))
        max_colors = int(request.form.get('max_colors', 48))
        brand = request.form.get('brand', 'perler')
        raw_exclude = request.form.get('exclude_colors', '[]')
        exclude_colors = json.loads(raw_exclude) if raw_exclude else []

        grid_size = min(max(grid_size, 10), 100)
        max_colors = min(max(max_colors, 2), 500)

        image = Image.open(file.stream)
        pixel_data, bead_summary = process_image(image, grid_size, max_colors, brand, exclude_colors)
        # 生成结果页预览：不带编号
        preview_img = create_preview_image(pixel_data, grid_size, show_labels=False)

        buf = io.BytesIO()
        preview_img.save(buf, format='PNG')
        preview_base64 = base64.b64encode(buf.getvalue()).decode()

        simplified_pixels = [
            [{'c': p['color']['code'], 'h': p['color']['hex']} for p in row]
            for row in pixel_data
        ]

        return jsonify({
            'success': True,
            'grid_size': grid_size,
            'brand': brand,
            'pixel_data': simplified_pixels,
            'bead_summary': bead_summary,
            'preview': f'data:image/png;base64,{preview_base64}'
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/download-pattern', methods=['POST'])
def download_pattern():
    data = request.json
    grid_size = data.get('grid_size', 50)
    brand = data.get('brand', 'perler')
    pixel_data = data.get('pixel_data', [])
    bead_summary = data.get('bead_summary', [])

    brand_label = get_brand_label(brand)

    lines = []
    lines.append("=" * 60)
    lines.append(f"  {brand_label} BEAD PATTERN")
    lines.append("=" * 60)
    lines.append(f"  Grid Size : {grid_size} x {grid_size}")
    lines.append(f"  Brand     : {BRAND_NAMES.get(brand, brand)}")
    lines.append(f"  Total     : {sum(b['count'] for b in bead_summary)} beads")
    lines.append("=" * 60)
    lines.append("")
    lines.append("COLOR LEGEND:")
    lines.append("-" * 40)
    lines.append(f"{'Brand Code':<12} {'Color Name':<25} {'Hex':<10} {'Count':>8}")
    lines.append("-" * 40)
    for bead in bead_summary:
        lines.append(f"{bead['brand_code']:<12} {bead['name']:<25} {bead['hex']:<10} {bead['count']:>8}")
    lines.append("-" * 40)
    lines.append("")
    lines.append("PATTERN GRID:")
    lines.append("-" * 40)
    lines.append("(each number = color code)")
    lines.append("")
    for row in pixel_data:
        line = '  '.join(p['c'] for p in row)
        lines.append(line)
    lines.append("")
    lines.append("=" * 60)
    lines.append("Generated by Perler Bead Generator")
    lines.append("=" * 60)

    output = '\n'.join(lines)
    buf = io.BytesIO(output.encode('utf-8'))
    buf.seek(0)
    return send_file(buf, mimetype='text/plain',
                    as_attachment=True,
                    download_name=f'{brand}_pattern.txt')


@app.route('/api/download-image', methods=['POST'])
def download_image():
    """下载带编号的图案 PNG"""
    data = request.json
    pixel_data_raw = data.get('pixel_data', [])
    grid_size = data.get('grid_size', 50)
    brand = data.get('brand', 'perler')

    if not pixel_data_raw:
        return jsonify({'error': 'No pattern data'}), 400

    try:
        # 构建带完整 color 信息的 pixel_data 供预览图使用
        palette = BRAND_PALETTES.get(brand, BRAND_PALETTES['perler'])
        color_map = {c['code']: c for c in palette}

        pixel_data = []
        for row in pixel_data_raw:
            mapped_row = []
            for p in row:
                code = p['c']
                info = color_map.get(code, {'code': code, 'hex': p['h'], 'brand_code': code})
                mapped_row.append({
                    'color': info,
                    'x': 0, 'y': 0, 'original_rgb': (0,0,0)
                })
            pixel_data.append(mapped_row)

        # 生成带编号的图
        preview_img = create_preview_image(pixel_data, grid_size, show_labels=True)

        buf_out = io.BytesIO()
        preview_img.save(buf_out, format='PNG', optimize=True)
        buf_out.seek(0)

        return send_file(buf_out, mimetype='image/png',
                         as_attachment=True,
                         download_name=f'{brand}_bead_pattern.png')
    except Exception as e:
        return jsonify({'error': str(e)}), 500


if __name__ == '__main__':
    port = int(os.environ.get('PORT', '5001'))
    app.run(debug=True, host='0.0.0.0', port=port)

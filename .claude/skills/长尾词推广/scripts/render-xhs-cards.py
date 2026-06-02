"""
小红书 9 宫格图文卡片渲染器 · 参考实现 + 可复用绘图原语
=========================================================

当前实现：「全屋定制增项套路 8 连击」9 张图
设计语言：Oat Silence (燕麦原木 × 编辑杂志 × 信息图)
画布尺寸：1242 x 1656 px (3:4 vertical，小红书标准)
字体：Hiragino Sans GB (W3 idx=1 细体 / W6 idx=3 粗体)

------------------------------------------------------------
如何复用本脚本生成新关键词的 9 张图
------------------------------------------------------------

1. 复制本文件到 /tmp/render_xhs_<slug>.py
2. 改 OUT 路径到新关键词的 images/ 目录
3. 改 page1_cover() 的标题大字、合同卡片内容、价签数字
4. 改每个 body_pX(d, x1, y1, x2, y2, accent) 函数的内容
5. 改文件末尾的 build_route_page 调用：num_label / title / subtitle / footer_note / serial
6. 跑 python3 render_xhs_<slug>.py
7. 用 Read 工具看 P1、抽 1-2 张内页、P9，检查文字溢出 / callout 穿字 / 元素重叠

**严禁修改** 的全局原语（保持 9 套图视觉一致）：
- 色板 OAT / WOOD / BLACK / GREY / RED
- 字体加载函数 fW3 / fW6
- make_canvas（含纸感噪点）
- draw_topmark / draw_footer / draw_serial / draw_tag_chip
- build_route_page 的内部布局结构

**可以改**：
- page1_cover 标题与合同卡片内容
- 每个 body_pX 的内部视觉元素
- build_route_page 调用时传入的文案

------------------------------------------------------------
已踩过的坑
------------------------------------------------------------

1. callout 标注线穿过价格文字 → 用三段折线（垂直→水平→水平偏移），别把文字放在线终点
2. 家具线稿太大溢出 body 区 → body_h 约 760，元素 y2-y1 别超过这个
3. 表单字段越出页脚区 → 圆圈 r 用 200 不用 260，整体上移
4. ttc 字体 index 选错 → 用 idx=1 (W3) 和 idx=3 (W6)，已验证对中文最干净

------------------------------------------------------------
当前内容（增项套路 8 连击）的页面映射
------------------------------------------------------------

P1 封面 - 大字「增项套路 8 连击」+ 合同卡片 + 朱红 +¥1800 价签
P2 套路① 按展开面积算钱 - 柱状对比图 ¥6000 → ¥8400 (+40%)
P3 套路② 五金选配 - 3 个线稿图标 + 朱红价签
P4 套路③ 板材陷阱 - 左右板材色卡对比
P5 套路④ 见光板 - 衣柜线稿 + 3 个朱红虚线标注
P6 套路⑤ 异形加价 - 3 个家具剖面 + 系数 ×1.15/1.20/1.30
P7 套路⑥⑦ 结账尾巴 - 5 行隐藏发票卡
P8 正面示范 - 报价单卡片 + 3 行高亮（用原木色标签条，卖点页）
P9 互动收尾 - 圆圈「你家几㎡？」+ 3 行表单
"""
import os
import random
from PIL import Image, ImageDraw, ImageFont, ImageFilter

OUT = "/Users/yongqian/Desktop/长尾关键词推广/03_发布包/小红书/全屋定制增项套路有哪些/images"
os.makedirs(OUT, exist_ok=True)

W, H = 1242, 1656
MARGIN = 100

# Color palette
OAT = (244, 239, 230)          # #F4EFE6  bg
OAT_DEEP = (231, 222, 207)     # subtle paper depth
WOOD = (201, 162, 122)         # #C9A27A
WOOD_PALE = (228, 209, 184)
BLACK = (28, 28, 28)           # #1C1C1C
GREY = (110, 105, 95)
GREY_MID = (160, 152, 138)
RED = (192, 57, 43)            # #C0392B
RED_DEEP = (158, 41, 32)

# Fonts
FONT_PATH = "/System/Library/Fonts/Hiragino Sans GB.ttc"
# idx 1 = W3 (light), idx 3 = W6 (bold)
def fW3(size): return ImageFont.truetype(FONT_PATH, size, index=1)
def fW6(size): return ImageFont.truetype(FONT_PATH, size, index=3)

random.seed(20260602)

def make_canvas():
    img = Image.new('RGB', (W, H), OAT)
    # Add subtle paper noise
    px = img.load()
    for y in range(0, H, 3):
        for x in range(0, W, 3):
            n = random.randint(-3, 3)
            r, g, b = px[x, y]
            px[x, y] = (max(0, min(255, r+n)), max(0, min(255, g+n)), max(0, min(255, b+n)))
    img = img.filter(ImageFilter.SMOOTH)
    return img

def text_size(draw, text, font):
    bbox = draw.textbbox((0, 0), text, font=font)
    return bbox[2] - bbox[0], bbox[3] - bbox[1]

def draw_text(draw, text, xy, font, color, anchor='lt', spacing=0):
    if spacing == 0:
        draw.text(xy, text, font=font, fill=color, anchor=anchor)
        return
    # letter spacing emulation
    x, y = xy
    for ch in text:
        draw.text((x, y), ch, font=font, fill=color, anchor=anchor)
        w, _ = text_size(draw, ch, font)
        x += w + spacing

def draw_hairline(draw, x1, y1, x2, y2, color=BLACK, width=2):
    draw.line([(x1, y1), (x2, y2)], fill=color, width=width)

# ---------- Shared header / footer ----------
def draw_serial(draw, text, y=140):
    """thin centered serial like '— 02 / 09 —'"""
    f = fW3(26)
    tw, _ = text_size(draw, text, f)
    cx = W // 2
    draw_hairline(draw, cx - tw//2 - 60, y+18, cx - tw//2 - 24, y+18, color=GREY_MID, width=2)
    draw.text((cx, y), text, font=f, fill=GREY, anchor='mt')
    draw_hairline(draw, cx + tw//2 + 24, y+18, cx + tw//2 + 60, y+18, color=GREY_MID, width=2)

def draw_topmark(draw, left_text="OAT · SILENCE", right_text="装修避坑 · 2026"):
    f = fW3(22)
    # letter spacing for left
    draw_text(draw, left_text, (MARGIN, 80), f, GREY_MID, spacing=3)
    # right
    tw, _ = text_size(draw, right_text, f)
    draw.text((W - MARGIN, 80), right_text, font=f, fill=GREY_MID, anchor='rt')

def draw_footer(draw, text="广州 · 深圳 · 惠州   |   工厂直营 · 报价当场出"):
    f = fW3(24)
    draw_hairline(draw, MARGIN, H - 150, W - MARGIN, H - 150, color=GREY_MID, width=1)
    draw.text((W // 2, H - 110), text, font=f, fill=GREY, anchor='mt')

def draw_tag_chip(draw, x, y, label, color=RED, w=200, h=64):
    """Thin bordered rectangle tag like 套路 ① / 卖点 / etc."""
    draw.rectangle([(x, y), (x + w, y + h)], outline=color, width=3)
    f = fW6(28)
    draw.text((x + w//2, y + h//2), label, font=f, fill=color, anchor='mm')

# ---------- Page 1: Cover ----------
def page1_cover():
    img = make_canvas()
    d = ImageDraw.Draw(img)
    draw_topmark(d)

    # Eyebrow
    f_eye = fW3(28)
    draw_text(d, "全屋定制 · 避坑攻略", (MARGIN, 260), f_eye, GREY, spacing=4)

    # Massive headline (two lines for impact)
    f_huge = fW6(180)
    d.text((MARGIN, 320), "增项套路", font=f_huge, fill=BLACK)
    # Second line with mixed weight + red accent
    f_huge2 = fW6(180)
    d.text((MARGIN, 540), "8", font=f_huge2, fill=RED)
    # measure "8" width
    w8, _ = text_size(d, "8", f_huge2)
    d.text((MARGIN + w8 + 30, 540), "连击", font=f_huge2, fill=BLACK)

    # Decorative red diagonal small mark
    d.line([(MARGIN, 770), (MARGIN + 140, 770)], fill=RED, width=4)

    # Contract card mock (center-bottom)
    card_x, card_y = 250, 880
    card_w, card_h = W - 500, 480
    # Card body (slightly off-white)
    d.rectangle([(card_x, card_y), (card_x + card_w, card_y + card_h)],
                fill=(252, 249, 243), outline=GREY_MID, width=2)
    # Card top stripe (like a contract header)
    d.rectangle([(card_x, card_y), (card_x + card_w, card_y + 60)], fill=OAT_DEEP)
    f_ctitle = fW6(26)
    d.text((card_x + 30, card_y + 18), "FURNITURE  CONTRACT", font=f_ctitle, fill=BLACK)
    f_ctitle_zh = fW3(22)
    d.text((card_x + card_w - 30, card_y + 22), "定制合同样本", font=f_ctitle_zh, fill=GREY, anchor='rt')

    # Faux contract lines
    f_line = fW3(28)
    lines = [
        ("01    计价方式", "按 展开面积"),
        ("02    柜体单价", "￥ 699 / 延米"),
        ("03    五金 / 拉手", "另算 · 选配"),
        ("04    见光板 / 收口", "另算"),
        ("05    板材", "国产基材"),
        ("06    安装 · 清运", "另算"),
    ]
    ly = card_y + 110
    for k, v in lines:
        d.text((card_x + 40, ly), k, font=f_line, fill=BLACK)
        d.text((card_x + card_w - 40, ly), v, font=f_line, fill=GREY, anchor='rt')
        # underline (subtle)
        d.line([(card_x + 40, ly + 50), (card_x + card_w - 40, ly + 50)],
               fill=OAT_DEEP, width=1)
        ly += 56

    # RED circle around "增项" reference: draw a red oval over line 03
    oval_x1 = card_x + card_w - 360
    oval_y1 = card_y + 110 + 2*56 - 8
    oval_x2 = card_x + card_w - 30
    oval_y2 = card_y + 110 + 2*56 + 46
    d.ellipse([(oval_x1, oval_y1), (oval_x2, oval_y2)], outline=RED, width=4)

    # Red price-tag sticker top-right of card
    tag_x, tag_y = card_x + card_w - 110, card_y - 50
    tag_w, tag_h = 200, 90
    d.polygon([
        (tag_x, tag_y),
        (tag_x + tag_w, tag_y),
        (tag_x + tag_w, tag_y + tag_h),
        (tag_x, tag_y + tag_h),
        (tag_x - 30, tag_y + tag_h // 2),
    ], fill=RED)
    f_tag = fW6(34)
    d.text((tag_x + tag_w//2 - 10, tag_y + tag_h//2), "+ ￥1800", font=f_tag, fill=OAT, anchor='mm')

    # Bottom: city line
    f_city = fW3(28)
    d.text((W // 2, H - 200), "广  州   ·   深  圳   ·   惠  州", font=f_city, fill=BLACK, anchor='mt')
    # Tiny tagline
    f_tag2 = fW3(22)
    d.text((W // 2, H - 145), "Edited Avoidance Guide  ·  2026", font=f_tag2, fill=GREY_MID, anchor='mt')

    return img

# ---------- Generic 套路 page builder ----------
def build_route_page(num_label, title, subtitle, body_draw_fn, footer_note, accent=RED, serial="—  ", is_positive=False):
    img = make_canvas()
    d = ImageDraw.Draw(img)
    draw_topmark(d)
    draw_serial(d, serial, y=140)

    # Top tag chip
    chip_color = accent
    draw_tag_chip(d, MARGIN, 220, num_label, color=chip_color, w=240, h=70)

    # Big headline
    f_hl = fW6(96)
    d.text((MARGIN, 320), title, font=f_hl, fill=BLACK)

    # Subtitle
    f_sub = fW3(36)
    d.text((MARGIN, 440), subtitle, font=f_sub, fill=GREY)

    # Thin divider
    d.line([(MARGIN, 510), (MARGIN + 80, 510)], fill=accent, width=3)

    # Body drawn by callback (canvas area: y 580 .. 1340)
    body_draw_fn(d, MARGIN, 580, W - MARGIN, 1340, accent)

    # Footer note small
    f_note = fW3(28)
    d.text((MARGIN, 1380), footer_note, font=f_note, fill=GREY)

    draw_footer(d)
    return img

# ---------- Page 2: 套路①  按展开面积 ----------
def body_p2(d, x1, y1, x2, y2, accent):
    # Two bars
    mid = (x1 + x2) // 2
    bar_w = 200
    base_y = y2 - 80

    # Left (smaller) - wood color
    h1 = 350
    bx1 = x1 + 180
    d.rectangle([(bx1, base_y - h1), (bx1 + bar_w, base_y)], fill=WOOD)
    # value text top
    f_val = fW6(56)
    d.text((bx1 + bar_w//2, base_y - h1 - 20), "¥ 6000", font=f_val, fill=BLACK, anchor='mb')
    # label bottom
    f_lab = fW3(30)
    d.text((bx1 + bar_w//2, base_y + 25), "延 米 计 价", font=f_lab, fill=GREY, anchor='mt')

    # Right (taller) - red
    h2 = 500
    bx2 = x2 - 180 - bar_w
    d.rectangle([(bx2, base_y - h2), (bx2 + bar_w, base_y)], fill=accent)
    d.text((bx2 + bar_w//2, base_y - h2 - 20), "¥ 8400", font=f_val, fill=BLACK, anchor='mb')
    d.text((bx2 + bar_w//2, base_y + 25), "展 开 面 积", font=f_lab, fill=GREY, anchor='mt')

    # Baseline
    d.line([(x1 + 100, base_y), (x2 - 100, base_y)], fill=BLACK, width=2)

    # Arrow between bars
    ax1 = bx1 + bar_w + 60
    ax2 = bx2 - 60
    ay = base_y - 300
    d.line([(ax1, ay), (ax2, ay)], fill=accent, width=4)
    # arrowhead
    d.polygon([(ax2, ay), (ax2 - 22, ay - 14), (ax2 - 22, ay + 14)], fill=accent)
    f_delta = fW6(42)
    d.text(((ax1+ax2)//2, ay - 50), "+ 40%", font=f_delta, fill=accent, anchor='mb')

# ---------- Page 3: 套路②  五金选配 ----------
def body_p3(d, x1, y1, x2, y2, accent):
    # Three hardware icons (simple line drawings) + price tags
    items = [
        ("铰   链", "+ ￥600", 'hinge'),
        ("拉   手", "+ ￥500", 'handle'),
        ("阻 尼 器", "+ ￥400", 'damper'),
    ]
    region_w = (x2 - x1) // 3
    icon_y_top = y1 + 80
    for i, (label, price, kind) in enumerate(items):
        cx = x1 + region_w * i + region_w // 2
        # icon area box (subtle frame)
        bx1, by1 = cx - 130, icon_y_top
        bx2, by2 = cx + 130, icon_y_top + 280
        d.rectangle([(bx1, by1), (bx2, by2)], outline=GREY_MID, width=2)
        # draw a simple line-art icon centered
        if kind == 'hinge':
            # two rectangles connected (a hinge)
            d.rectangle([(cx-90, by1+80), (cx-10, by1+170)], outline=BLACK, width=3)
            d.rectangle([(cx+10, by1+80), (cx+90, by1+170)], outline=BLACK, width=3)
            d.ellipse([(cx-12, by1+115), (cx+12, by1+139)], outline=BLACK, width=3)
            d.line([(cx, by1+50), (cx, by1+80)], fill=BLACK, width=3)
            d.line([(cx, by1+170), (cx, by1+200)], fill=BLACK, width=3)
        elif kind == 'handle':
            # long bar handle
            d.rounded_rectangle([(cx-100, by1+125), (cx+100, by1+145)], radius=10, outline=BLACK, width=3)
            # mounting feet
            d.line([(cx-80, by1+145), (cx-80, by1+175)], fill=BLACK, width=3)
            d.line([(cx+80, by1+145), (cx+80, by1+175)], fill=BLACK, width=3)
            d.line([(cx-100, by1+175), (cx+100, by1+175)], fill=BLACK, width=2)
        else:
            # damper - cylinder
            d.rectangle([(cx-90, by1+115), (cx+30, by1+155)], outline=BLACK, width=3)
            d.line([(cx+30, by1+135), (cx+90, by1+135)], fill=BLACK, width=3)
            d.line([(cx+85, by1+125), (cx+95, by1+125)], fill=BLACK, width=3)
            d.line([(cx+85, by1+145), (cx+95, by1+145)], fill=BLACK, width=3)
        # label
        f_lab = fW6(40)
        d.text((cx, by2 + 40), label, font=f_lab, fill=BLACK, anchor='mt')
        # red price tag
        f_pr = fW6(36)
        tw, th = text_size(d, price, f_pr)
        tag_w, tag_h = tw + 50, th + 28
        tx, ty = cx - tag_w//2, by2 + 110
        d.rectangle([(tx, ty), (tx+tag_w, ty+tag_h)], fill=accent)
        d.text((cx, ty + tag_h//2 - 2), price, font=f_pr, fill=OAT, anchor='mm')

    # Bottom sum
    f_sum = fW3(32)
    d.text(((x1+x2)//2, y2 - 30), "三 件 合 计   1500   元", font=f_sum, fill=GREY, anchor='mb')

# ---------- Page 4: 套路③  板材陷阱 ----------
def body_p4(d, x1, y1, x2, y2, accent):
    # Two color swatches side by side
    cx = (x1 + x2) // 2
    sw = 360
    sh = 460
    sy = y1 + 80
    # Left - generic (yellowish)
    lx = x1 + 100
    d.rectangle([(lx, sy), (lx+sw, sy+sh)], fill=(213, 188, 138), outline=GREY_MID, width=2)
    # wood-grain hint lines
    for i in range(10):
        yy = sy + 40 + i*45
        d.line([(lx+20, yy), (lx+sw-20, yy)], fill=(190, 165, 115), width=1)
    f_lab = fW6(36)
    d.text((lx + sw//2, sy + sh + 30), "国 产 基 材", font=f_lab, fill=BLACK, anchor='mt')
    f_sub = fW3(26)
    d.text((lx + sw//2, sy + sh + 80), "甲醛释放·常规", font=f_sub, fill=GREY, anchor='mt')

    # Right - premium (clean ivory)
    rx = x2 - 100 - sw
    d.rectangle([(rx, sy), (rx+sw, sy+sh)], fill=(238, 230, 215), outline=GREY_MID, width=2)
    # very fine grain
    for i in range(20):
        yy = sy + 20 + i*22
        d.line([(rx+25, yy), (rx+sw-25, yy)], fill=(225, 215, 195), width=1)
    d.text((rx + sw//2, sy + sh + 30), "进 口 板 材", font=f_lab, fill=BLACK, anchor='mt')
    d.text((rx + sw//2, sy + sh + 80), "EGGER  /  KRONOSPAN  ·  ENF 级", font=fW6(24), fill=accent, anchor='mt')

    # Red diagonal between them
    d.line([(lx+sw+20, sy+sh+20), (rx-20, sy-20)], fill=accent, width=3)

    # Top labels
    f_topl = fW3(26)
    d.text((lx + sw//2, sy - 30), "店 内 默 认", font=f_topl, fill=GREY, anchor='mb')
    d.text((rx + sw//2, sy - 30), "签 单 加 价", font=f_topl, fill=accent, anchor='mb')

# ---------- Page 5: 套路④  见光板 ----------
def body_p5(d, x1, y1, x2, y2, accent):
    # Centered minimal wardrobe front view (sized to fit body region cleanly)
    cx = (x1 + x2) // 2
    cab_w = 500
    cab_h = 600
    cab_x1 = cx - cab_w//2
    cab_y1 = y1 + 80
    cab_x2 = cab_x1 + cab_w
    cab_y2 = cab_y1 + cab_h
    # Wardrobe outline
    d.rectangle([(cab_x1, cab_y1), (cab_x2, cab_y2)], outline=WOOD, width=4)
    # Three vertical doors
    door_h = (cab_y2 - cab_y1)
    door_w = cab_w // 3
    for i in range(1, 3):
        d.line([(cab_x1 + door_w*i, cab_y1), (cab_x1 + door_w*i, cab_y2)], fill=WOOD, width=3)
    # tiny handles
    for i in range(3):
        hx = cab_x1 + door_w*i + door_w//2
        d.line([(hx-22, cab_y1 + door_h//2), (hx+22, cab_y1 + door_h//2)], fill=WOOD, width=3)

    # Highlight 3 spots with red dashed circles (using dotted segments)
    def dashed_ellipse(d, bbox, color, width, dash=12, gap=8):
        # approximate dashed ellipse by drawing many small arcs
        import math
        cx_ = (bbox[0] + bbox[2]) / 2
        cy_ = (bbox[1] + bbox[3]) / 2
        rx_ = (bbox[2] - bbox[0]) / 2
        ry_ = (bbox[3] - bbox[1]) / 2
        steps = 60
        for i in range(steps):
            if i % 2 == 0:
                a1 = i * 360 / steps
                a2 = (i+1) * 360 / steps
                d.arc(bbox, start=a1, end=a2, fill=color, width=width)

    # spot 1: top edge
    spot1 = (cab_x1 - 30, cab_y1 - 30, cab_x1 + 90, cab_y1 + 60)
    dashed_ellipse(d, spot1, accent, 3)
    # spot 2: side panel right
    spot2 = (cab_x2 - 30, cab_y1 + cab_h//2 - 60, cab_x2 + 70, cab_y1 + cab_h//2 + 60)
    dashed_ellipse(d, spot2, accent, 3)
    # spot 3: bottom corner left
    spot3 = (cab_x1 - 40, cab_y2 - 60, cab_x1 + 80, cab_y2 + 40)
    dashed_ellipse(d, spot3, accent, 3)

    # callout lines + labels — labels live in dedicated zones, lines connect WITHOUT crossing text
    f_call = fW6(26)
    f_price = fW3(22)
    # top-left callout (顶封板)
    d.line([(cab_x1 + 30, cab_y1 + 5), (cab_x1 - 30, cab_y1 - 50), (cab_x1 - 200, cab_y1 - 50)], fill=accent, width=2)
    d.text((cab_x1 - 215, cab_y1 - 100), "顶  封  板", font=f_call, fill=accent, anchor='lt')
    d.text((cab_x1 - 215, cab_y1 - 70), "+ ￥ 200~400", font=f_price, fill=GREY, anchor='lt')
    # right-middle callout (见光侧板)
    d.line([(cab_x2 - 10, cab_y1 + cab_h//2), (cab_x2 + 110, cab_y1 + cab_h//2)], fill=accent, width=2)
    d.text((cab_x2 + 120, cab_y1 + cab_h//2 - 38), "见 光 侧 板", font=f_call, fill=accent, anchor='lt')
    d.text((cab_x2 + 120, cab_y1 + cab_h//2 + 2), "+ ￥ 400~800", font=f_price, fill=GREY, anchor='lt')
    # bottom-left callout (收口条)
    d.line([(cab_x1 + 30, cab_y2 - 10), (cab_x1 - 30, cab_y2 + 50), (cab_x1 - 200, cab_y2 + 50)], fill=accent, width=2)
    d.text((cab_x1 - 215, cab_y2 + 70), "收  口  条", font=f_call, fill=accent, anchor='lt')
    d.text((cab_x1 - 215, cab_y2 + 100), "+ ￥ 150~300", font=f_price, fill=GREY, anchor='lt')

# ---------- Page 6: 套路⑤  异形加价 ----------
def body_p6(d, x1, y1, x2, y2, accent):
    items = [
        ("顶 天 立 地", "× 1.15"),
        ("L  形 拐 角", "× 1.20"),
        ("加 深 / 加 高", "× 1.30"),
    ]
    region_w = (x2 - x1) // 3
    ay_top = y1 + 80
    box_h = 380

    for i, (label, mult) in enumerate(items):
        cx = x1 + region_w * i + region_w // 2
        bx1, bx2 = cx - 150, cx + 150
        by1, by2 = ay_top, ay_top + box_h
        # Frame
        d.rectangle([(bx1, by1), (bx2, by2)], outline=GREY_MID, width=2)
        # Draw line-art cabinet inside, varied per item
        if i == 0:
            # Floor-to-ceiling tall narrow
            d.rectangle([(cx-80, by1+30), (cx+80, by2-30)], outline=WOOD, width=3)
            d.line([(cx, by1+30), (cx, by2-30)], fill=WOOD, width=2)
        elif i == 1:
            # L-shape corner
            d.rectangle([(cx-100, by1+150), (cx+10, by2-30)], outline=WOOD, width=3)
            d.rectangle([(cx+10, by1+60), (cx+100, by2-30)], outline=WOOD, width=3)
        else:
            # Deep cabinet (perspective)
            d.polygon([(cx-90, by1+80), (cx+50, by1+80), (cx+90, by1+120), (cx+90, by2-50), (cx-50, by2-50), (cx-90, by1+80+10)], outline=WOOD, width=3)
            d.line([(cx+50, by1+80), (cx+50, by2-90)], fill=WOOD, width=2)
            d.line([(cx+50, by2-90), (cx+90, by2-50)], fill=WOOD, width=2)

        # Label
        f_lab = fW6(38)
        d.text((cx, by2 + 40), label, font=f_lab, fill=BLACK, anchor='mt')
        # Mult
        f_mu = fW6(56)
        d.text((cx, by2 + 100), mult, font=f_mu, fill=accent, anchor='mt')

# ---------- Page 7: 套路⑥⑦  结账小尾巴 ----------
def body_p7(d, x1, y1, x2, y2, accent):
    # Invoice card centered
    inv_w = 800
    inv_h = 700
    inv_x1 = (x1 + x2)//2 - inv_w//2
    inv_y1 = y1 + 40
    inv_x2 = inv_x1 + inv_w
    inv_y2 = inv_y1 + inv_h
    # Paper card
    d.rectangle([(inv_x1, inv_y1), (inv_x2, inv_y2)], fill=(252, 250, 244), outline=GREY_MID, width=2)
    # Header strip
    d.rectangle([(inv_x1, inv_y1), (inv_x2, inv_y1 + 70)], fill=OAT_DEEP)
    f_h = fW6(30)
    d.text((inv_x1 + 30, inv_y1 + 22), "INVOICE   ·   安  装  结  算", font=f_h, fill=BLACK)
    f_h2 = fW3(22)
    d.text((inv_x2 - 30, inv_y1 + 28), "No. 2026 — 0X", font=f_h2, fill=GREY, anchor='rt')

    # Rows
    items = [
        ("打 孔 费",   "¥  120"),
        ("开 槽 费",   "¥   80"),
        ("上 门 测 量", "¥  200"),
        ("安 装 辅 料", "¥  350"),
        ("垃 圾 清 运", "¥  150"),
    ]
    f_row_l = fW3(36)
    f_row_r = fW6(40)
    ry = inv_y1 + 130
    for k, v in items:
        d.text((inv_x1 + 50, ry), k, font=f_row_l, fill=BLACK)
        d.text((inv_x2 - 50, ry + 4), v, font=f_row_r, fill=accent, anchor='rt')
        d.line([(inv_x1 + 50, ry + 60), (inv_x2 - 50, ry + 60)], fill=OAT_DEEP, width=1)
        ry += 80
    # Sum
    d.line([(inv_x1 + 50, ry + 10), (inv_x2 - 50, ry + 10)], fill=BLACK, width=2)
    f_sum_l = fW6(38)
    d.text((inv_x1 + 50, ry + 30), "合     计", font=f_sum_l, fill=BLACK)
    d.text((inv_x2 - 50, ry + 30), "¥  900", font=fW6(48), fill=accent, anchor='rt')

# ---------- Page 8: 正面示范  ----------
def body_p8(d, x1, y1, x2, y2, accent):
    # 3 highlighted lines on a quote-sheet card
    sheet_w = 880
    sheet_h = 760
    sx1 = (x1+x2)//2 - sheet_w//2
    sy1 = y1 + 30
    sx2 = sx1 + sheet_w
    sy2 = sy1 + sheet_h
    d.rectangle([(sx1, sy1), (sx2, sy2)], fill=(252, 250, 244), outline=GREY_MID, width=2)
    # Header
    d.rectangle([(sx1, sy1), (sx2, sy1 + 70)], fill=WOOD_PALE)
    f_h = fW6(30)
    d.text((sx1 + 30, sy1 + 22), "QUOTATION   ·   定 制 报 价 单", font=f_h, fill=BLACK)
    d.text((sx2 - 30, sy1 + 28), "签 字 即 锁 价", font=fW3(22), fill=GREY, anchor='rt')

    # Three highlighted rows
    rows = [
        ("01", "按  投  影  面  积  计  算", "口径统一  · 不按延米/不按展开"),
        ("02", "签  字  不  增  项", "合同条款 · 任何加项现场拒绝"),
        ("03", "爱  格  ENF  级  板  材", "EGGER  /  KRONOSPAN  · 检测报告随单"),
    ]
    f_num = fW6(40)
    f_main = fW6(44)
    f_note = fW3(26)
    ry = sy1 + 140
    for num, main, note in rows:
        # Wood-tone highlight bar behind
        d.rectangle([(sx1 + 40, ry - 10), (sx2 - 40, ry + 70)], fill=WOOD_PALE)
        # Check box
        d.rectangle([(sx1 + 60, ry + 8), (sx1 + 100, ry + 48)], outline=BLACK, width=3)
        d.line([(sx1 + 67, ry + 28), (sx1 + 78, ry + 42)], fill=accent, width=4)
        d.line([(sx1 + 78, ry + 42), (sx1 + 95, ry + 14)], fill=accent, width=4)
        # Number
        d.text((sx1 + 130, ry + 8), num, font=f_num, fill=GREY)
        # Main text
        d.text((sx1 + 220, ry + 4), main, font=f_main, fill=BLACK)
        # Note line below highlight
        d.text((sx1 + 220, ry + 90), note, font=f_note, fill=GREY)
        ry += 200

# ---------- Page 9: 互动收尾 ----------
def body_p9(d, x1, y1, x2, y2, accent):
    cx = (x1 + x2)//2
    # Tagline above circle
    f_top = fW3(28)
    d.text((cx, y1 + 50), "评 论 区 报 户 型     ·     一 对 一 算 价", font=f_top, fill=GREY, anchor='mt')

    # Circle (tighter, positioned higher in body area)
    cy_circle = y1 + 290
    r = 200
    d.ellipse([(cx-r, cy_circle-r), (cx+r, cy_circle+r)], outline=WOOD, width=4)
    d.ellipse([(cx-r+14, cy_circle-r+14), (cx+r-14, cy_circle+r-14)], outline=WOOD_PALE, width=2)
    f_q = fW6(76)
    d.text((cx, cy_circle), "你 家 几 ㎡？", font=f_q, fill=BLACK, anchor='mm')

    # 3 form lines below — fit cleanly within body region
    base_y = cy_circle + r + 80
    fields = ["户   型", "城   市", "预   算"]
    f_field = fW3(32)
    for i, label in enumerate(fields):
        ly = base_y + i * 72
        d.text((cx - 280, ly), label, font=f_field, fill=BLACK)
        d.line([(cx - 130, ly + 38), (cx + 320, ly + 38)], fill=BLACK, width=2)

# ---------- Generate all ----------
print("Generating 9 cards...")

p1 = page1_cover()
p1.save(os.path.join(OUT, "P1_封面.png"))
print("  P1_封面.png")

# helper for serial
def serial(n): return f"—   0{n} / 09   —"

p2 = build_route_page("套 路   ①", "按 展 开 面 积 算 钱", "同一个柜子，差价 30%", body_p2, "报价用 A，下单换 B，是最常见的偷换计价方式。", serial=serial(2))
p2.save(os.path.join(OUT, "P2_套路1按展开面积.png"))
print("  P2_套路1按展开面积.png")

p3 = build_route_page("套 路   ②", "五 金 全 是 “选 配”", "一套配件，1500 起跳", body_p3, "柜体单价看着便宜，五金、阻尼、拉手加完，差价立刻补回来。", serial=serial(3))
p3.save(os.path.join(OUT, "P3_套路2五金选配.png"))
print("  P3_套路2五金选配.png")

p4 = build_route_page("套 路   ③", "板 材 “升 级” 陷 阱", "默认低板，到店再加价", body_p4, "认准爱格 EGGER · 克诺斯邦 KRONOSPAN · ENF 级 · 检测报告随单。", serial=serial(4))
p4.save(os.path.join(OUT, "P4_套路3板材陷阱.png"))
print("  P4_套路3板材陷阱.png")

p5 = build_route_page("套 路   ④", "看 不 见 的 地 方 最 贵", "见光板 · 收口条 · 封板", body_p5, "一面墙的隐藏加项叠起来，常常多收 800 ~ 2000 元。", serial=serial(5))
p5.save(os.path.join(OUT, "P5_套路4见光板.png"))
print("  P5_套路4见光板.png")

p6 = build_route_page("套 路   ⑤", "尺 寸 一 动 · 价 格 就 动", "异形 · 加高 · 加深", body_p6, "2.7m 以上 / 深度 600mm 以上 / L 形拐角 都是分水岭。", serial=serial(6))
p6.save(os.path.join(OUT, "P6_套路5异形加价.png"))
print("  P6_套路5异形加价.png")

p7 = build_route_page("套 路   ⑥⑦", "结 账 才 出 现 的 小 尾 巴", "打孔 · 开槽 · 上门 · 辅料 · 清运", body_p7, "合计 ¥900 上下，通常不写进合同正文，结账才报。", serial=serial(7))
p7.save(os.path.join(OUT, "P7_套路67结账尾巴.png"))
print("  P7_套路67结账尾巴.png")

p8 = build_route_page("卖 点 · 这 样 写 才 是 真 一 口 价", "不 踩 坑 报 价   3   行 字", "签合同前对照这三条，缺一项都谨慎", body_p8, "广州 · 深圳 · 惠州  工厂直营 · 可参观 · 报价当场出。", accent=WOOD, serial=serial(8))
p8.save(os.path.join(OUT, "P8_正面示范.png"))
print("  P8_正面示范.png")

p9 = build_route_page("互 动 · 我 帮 你 算 一 版", "评 论 区 报 户 型", "工厂自家口径，对一份不踩坑报价", body_p9, "私信扣「不增项」，发你完整报价单与板材小样清单。", accent=WOOD, serial=serial(9))
p9.save(os.path.join(OUT, "P9_互动收尾.png"))
print("  P9_互动收尾.png")

print("\nAll 9 cards saved to:")
print(OUT)

#!/usr/bin/env python3
"""Karafsa OS - K + kilic logosu ve turevlerini uretir (PIL ile, saf raster)."""
import math
from PIL import Image, ImageDraw, ImageFont, ImageFilter

RED_DARK = (110, 0, 10, 255)
RED_MID = (178, 0, 18, 255)
RED_BRIGHT = (230, 20, 30, 255)
RED_GLOW = (255, 40, 40, 255)
STEEL_DARK = (60, 62, 68, 255)
STEEL_LIGHT = (200, 205, 212, 255)
STEEL_HILITE = (240, 242, 245, 255)
BLACK = (0, 0, 0, 255)


def draw_k(draw, ox, oy, scale, outline=True):
    """Bold geometric K harfi. ox,oy sol-ust referans, scale piksel birimi."""
    def p(x, y):
        return (ox + x * scale, oy + y * scale)

    # Dikey govde
    body = [p(0, 0), p(2.2, 0), p(2.2, 10), p(0, 10)]
    # Ust kol (govdeden sag-ust'a)
    upper_arm = [p(2.2, 4.6), p(2.2, 3.2), p(7.6, 0), p(9.4, 0), p(3.6, 4.6)]
    # Alt kol (govdeden sag-alt'a) - govdeye yakin yerde biraz kalinlasan klasik K
    lower_arm = [p(2.2, 5.4), p(3.6, 5.4), p(9.4, 10), p(7.6, 10), p(2.2, 6.6)]

    for shape in (body, upper_arm, lower_arm):
        # hafif kabartma icin once koyu golge, sonra parlak dolgu
        draw.polygon(shape, fill=RED_DARK)
    inset = 0.16
    body_i = [p(inset, inset), p(2.2 - inset, inset), p(2.2 - inset, 10 - inset), p(inset, 10 - inset)]
    draw.polygon(body_i, fill=RED_BRIGHT)
    draw.polygon([p(2.2 - 0.1, 4.6), p(2.2 - 0.1, 3.3), p(7.5, 0.12), p(9.1, 0.12), p(3.55, 4.55)], fill=RED_MID)
    draw.polygon([p(2.2 - 0.1, 5.4), p(3.5, 5.42), p(9.1, 9.88), p(7.5, 9.88), p(2.2 - 0.1, 6.55)], fill=RED_MID)

    if outline:
        for shape in (body, upper_arm, lower_arm):
            draw.line(shape + [shape[0]], fill=BLACK, width=max(3, int(scale * 0.09)), joint="curve")

    # Asinmis/carpismis gorunum icin ust kolun uzerinde ince, keskin bir catlak
    crack = [p(5.4, 1.55), p(5.85, 1.85), p(5.55, 2.05), p(6.05, 2.5)]
    draw.line(crack, fill=BLACK, width=max(2, int(scale * 0.045)), joint="curve")


def draw_sword(draw, cx, top_y, bottom_y, canvas_size):
    """K'nin tepesinden girip icinden asagi inen kilic (blade + capraz guard + kabza + topuz)."""
    w = canvas_size
    ow = max(2, int(w * 0.006))  # outline kalinligi

    blade_half_top = w * 0.026
    blade_half_mid = w * 0.020
    tip_y = bottom_y + w * 0.06

    # --- Blade ---
    blade = [
        (cx - blade_half_top, top_y),
        (cx + blade_half_top, top_y),
        (cx + blade_half_mid, tip_y - w * 0.16),
        (cx + w * 0.006, tip_y - w * 0.02),
        (cx, tip_y),
        (cx - w * 0.006, tip_y - w * 0.02),
        (cx - blade_half_mid, tip_y - w * 0.16),
    ]
    draw.polygon(blade, fill=STEEL_DARK, outline=BLACK)
    draw.line(blade + [blade[0]], fill=BLACK, width=ow, joint="curve")
    # fuller (orta parlaklik cizgisi)
    draw.line([(cx, top_y + w * 0.01), (cx, tip_y - w * 0.01)], fill=STEEL_LIGHT, width=max(2, int(w * 0.008)))
    draw.line([(cx - blade_half_top * 0.4, top_y + w * 0.015), (cx - w * 0.01, tip_y - w * 0.18)],
               fill=STEEL_HILITE, width=max(1, int(w * 0.004)))

    # --- Crossguard (capraz, kilic gorunumu icin egimli) ---
    guard_cy = top_y - w * 0.006
    guard_half = w * 0.11
    guard_thick = w * 0.02
    tilt = w * 0.018
    guard = [
        (cx - guard_half, guard_cy + tilt),
        (cx - guard_half * 0.5, guard_cy - guard_thick + tilt * 0.5),
        (cx + guard_half * 0.5, guard_cy - guard_thick - tilt * 0.5),
        (cx + guard_half, guard_cy - tilt),
        (cx + guard_half * 0.55, guard_cy + guard_thick * 0.4 - tilt),
        (cx - guard_half * 0.55, guard_cy + guard_thick * 0.4 + tilt),
    ]
    draw.polygon(guard, fill=STEEL_DARK, outline=BLACK)
    draw.line(guard + [guard[0]], fill=BLACK, width=ow, joint="curve")
    draw.line([(cx - guard_half * 0.85, guard_cy - guard_thick * 0.3), (cx + guard_half * 0.85, guard_cy - guard_thick * 0.3)],
               fill=STEEL_HILITE, width=max(1, int(w * 0.004)))

    # --- Kabza (hilt) ---
    hilt_w = w * 0.017
    hilt_top = guard_cy - w * 0.11
    hilt_bottom = guard_cy - guard_thick
    draw.rectangle([cx - hilt_w, hilt_top, cx + hilt_w, hilt_bottom], fill=(55, 30, 22, 255), outline=BLACK)
    wraps = 5
    for i in range(1, wraps):
        yy = hilt_top + (hilt_bottom - hilt_top) * i / wraps
        draw.line([(cx - hilt_w, yy), (cx + hilt_w, yy)], fill=(25, 12, 9, 255), width=max(1, int(w * 0.0035)))

    # --- Topuz (pommel) ---
    pommel_r = w * 0.02
    pommel_cy = hilt_top - pommel_r * 0.3
    draw.ellipse([cx - pommel_r, pommel_cy - pommel_r, cx + pommel_r, pommel_cy + pommel_r],
                 fill=STEEL_DARK, outline=BLACK, width=ow)
    draw.ellipse([cx - pommel_r * 0.4, pommel_cy - pommel_r * 0.4, cx + pommel_r * 0.1, pommel_cy + pommel_r * 0.1],
                 fill=STEEL_HILITE)

    # Giris noktasinda kirmizi "kan/isik" parlamasi (crossguard'in hemen altinda, K'ye battigi yer)
    glow_r = w * 0.06
    glow = Image.new("RGBA", (int(glow_r * 2), int(glow_r * 2)), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse([0, 0, glow_r * 2, glow_r * 2], fill=(255, 20, 20, 150))
    glow = glow.filter(ImageFilter.GaussianBlur(glow_r * 0.35))
    return glow, (int(cx - glow_r), int(guard_cy - glow_r * 0.7))


def build_icon(size=512):
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    k_scale = size / 12.5
    k_w = 9.4 * k_scale
    ox = (size - k_w) / 2
    oy = size * 0.14
    draw_k(draw, ox, oy, k_scale)

    cx = size / 2
    top_y = size * 0.02
    bottom_y = oy + 10 * k_scale * 0.78
    glow, gpos = draw_sword(draw, cx, top_y, bottom_y, size)
    img.alpha_composite(glow, gpos)
    return img


def build_wallpaper(w=1920, h=1080):
    img = Image.new("RGBA", (w, h), (0, 0, 0, 255))
    draw = ImageDraw.Draw(img)

    icon = build_icon(size=int(h * 0.62))
    ix = (w - icon.width) // 2
    iy = int(h * 0.06)
    img.alpha_composite(icon, (ix, iy))

    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", int(h * 0.09))
    except Exception:
        font = ImageFont.load_default()
    text = "KARAFSA"
    bbox = draw.textbbox((0, 0), text, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    tx = (w - tw) / 2
    ty = iy + icon.height + int(h * 0.02)
    # hafif kirmizi parlama
    glow_layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    gdraw = ImageDraw.Draw(glow_layer)
    gdraw.text((tx, ty), text, font=font, fill=(255, 30, 30, 255))
    glow_layer = glow_layer.filter(ImageFilter.GaussianBlur(int(h * 0.01)))
    img.alpha_composite(glow_layer)
    draw.text((tx, ty), text, font=font, fill=(220, 15, 25, 255))

    return img.convert("RGB")


def build_wallpaper_plain(w=1920, h=1080):
    """Karafsa Ayarlari'ndaki 'duz siyah' secenegi icin - sadece logo, KARAFSA yazisi yok."""
    img = Image.new("RGBA", (w, h), (0, 0, 0, 255))
    icon = build_icon(size=int(h * 0.5))
    img.alpha_composite(icon, ((w - icon.width) // 2, (h - icon.height) // 2))
    return img.convert("RGB")


def build_splash(w=1024, h=768):
    """Plymouth / boot splash - sade, ortalanmis logo, alt kisimda ince yukleniyor cubugu icin bosluk."""
    img = Image.new("RGBA", (w, h), (0, 0, 0, 255))
    icon = build_icon(size=int(h * 0.5))
    img.alpha_composite(icon, ((w - icon.width) // 2, int(h * 0.18)))
    return img.convert("RGB")


if __name__ == "__main__":
    import os
    out = "/home/claude/work/assets/out"
    os.makedirs(out, exist_ok=True)

    build_icon(512).save(f"{out}/karafsa-k.png")
    build_icon(256).save(f"{out}/karafsa-k-256.png")
    build_icon(64).save(f"{out}/karafsa-k-64.png")
    build_wallpaper().save(f"{out}/karafsa-wallpaper.png")
    build_wallpaper_plain().save(f"{out}/karafsa-plain.png")
    build_splash(1024, 768).save(f"{out}/karafsa-splash.png")
    build_splash(640, 480).save(f"{out}/isolinux-splash.png")
    print("done")

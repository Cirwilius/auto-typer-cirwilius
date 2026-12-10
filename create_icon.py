#!/usr/bin/env python3
"""Create an ICO file for Auto Typer by Cirwilius"""

from PIL import Image, ImageDraw

# Create a 256x256 base image
img = Image.new('RGBA', (256, 256), (0, 0, 0, 0))
draw = ImageDraw.Draw(img)

# Background - rounded rectangle
margin = 16
draw.rounded_rectangle(
    [margin, margin, 256-margin, 256-margin],
    radius=32,
    fill=(52, 152, 219, 255),
    outline=(41, 128, 185, 255),
    width=4
)

# Draw keyboard keys
key_color = (255, 255, 255, 255)
key_outline = (200, 200, 200, 255)
key_width = 36
key_height = 36
key_gap = 8
start_x = 64
start_y = 80
rows = 4
cols = 4

for row in range(rows):
    for col in range(cols):
        x = start_x + col * (key_width + key_gap)
        y = start_y + row * (key_height + key_gap)
        draw.rounded_rectangle(
            [x, y, x + key_width, y + key_height],
            radius=6,
            fill=key_color,
            outline=key_outline,
            width=2
        )

# Add "AC" text in center (Auto Typer by Cirwilius)
try:
    from PIL import ImageFont
    font = ImageFont.truetype("arial.ttf", 48)
except:
    font = ImageFont.load_default()

text = "AC"
bbox = draw.textbbox((0, 0), text, font=font)
text_w = bbox[2] - bbox[0]
text_h = bbox[3] - bbox[1]
text_x = (256 - text_w) // 2
text_y = (256 - text_h) // 2 + 20
draw.text((text_x, text_y), text, fill=(52, 152, 219, 255), font=font)

# Save as ICO with multiple sizes
sizes = [(16, 16), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)]
img.save('icon.ico', format='ICO', sizes=sizes)
print("Icon created: icon.ico (Auto Typer by Cirwilius)")
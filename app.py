from flask import Flask, request, jsonify, send_file
from flask_cors import CORS
import anthropic
import base64
import io
import json
import re
from PIL import Image, ImageDraw, ImageFont
import os

app = Flask(__name__)
CORS(app)

client = anthropic.Anthropic()

SYSTEM_PROMPT = """You are an expert futures day trader and technical analyst with 20+ years of experience trading ES, NQ, YM, CL, GC and other futures contracts. You specialize in price action trading, support/resistance analysis, and risk management.

When a user sends you a chart screenshot, analyze it and respond with a JSON object in this exact format:
{
  "summary": "Brief 1-2 sentence market context",
  "setup": "Description of the current setup/pattern you see",
  "levels": [
    {
      "type": "resistance" | "support" | "trendline" | "entry" | "stop_loss" | "target",
      "price": "price level as string",
      "description": "why this level matters",
      "color": "#hex color"
    }
  ],
  "entry": {
    "direction": "long" | "short" | "none",
    "zone": "price range for entry",
    "reasoning": "why this entry makes sense"
  },
  "stop_loss": {
    "price": "exact stop loss price",
    "reasoning": "structural reason for this stop placement",
    "ticks_away": "approximate ticks from entry"
  },
  "targets": [
    {
      "price": "target price",
      "label": "T1" | "T2" | "T3",
      "reasoning": "why this target"
    }
  ],
  "risk_management": {
    "risk_per_contract": "estimated dollar risk per contract",
    "risk_reward": "ratio like 1:2.5",
    "advice": "position sizing or risk advice"
  },
  "education": "One educational insight about what you see in this chart — explain a concept the trader can learn from this setup"
}

Use color-coding:
- Resistance: #ef4444 (red)
- Support: #22c55e (green)  
- Stop loss: #f97316 (orange)
- Entry: #3b82f6 (blue)
- Targets: #a855f7 (purple)
- Trendlines: #eab308 (yellow)

If no chart is provided and the user asks a general question, respond in plain conversational text (not JSON) as an expert trading mentor."""

def draw_annotations(image_bytes, levels):
    """Draw level lines and labels on the chart image"""
    img = Image.open(io.BytesIO(image_bytes)).convert("RGB")
    draw = ImageDraw.Draw(img)
    width, height = img.size

    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 14)
        small_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 11)
    except:
        font = ImageFont.load_default()
        small_font = font

    # We'll draw horizontal lines at approximate vertical positions
    # Since we don't know the exact price scale, we distribute them visually
    # and label them with their price
    if not levels:
        return img

    level_types_drawn = {}
    y_positions = []
    
    # Distribute levels across the chart height with some spacing
    num_levels = len(levels)
    margin = height * 0.1
    usable_height = height - 2 * margin
    
    for i, level in enumerate(levels):
        color = level.get("color", "#ffffff")
        price = level.get("price", "")
        level_type = level.get("type", "")
        description = level.get("description", "")
        
        # Spread lines across chart (approximate visual placement)
        y = int(margin + (i / max(num_levels - 1, 1)) * usable_height)
        
        # Avoid overlapping
        while y in [yp for yp in y_positions if abs(yp - y) < 20]:
            y += 20
        y_positions.append(y)
        
        # Parse color
        try:
            r = int(color[1:3], 16)
            g = int(color[3:5], 16)
            b = int(color[5:7], 16)
            rgb = (r, g, b)
        except:
            rgb = (255, 255, 255)

        # Draw dashed line
        dash_length = 12
        gap_length = 6
        x = 0
        while x < width:
            draw.line([(x, y), (min(x + dash_length, width), y)], fill=rgb, width=2)
            x += dash_length + gap_length

        # Draw label background
        label = f"{level_type.upper().replace('_', ' ')} {price}"
        bbox = draw.textbbox((0, 0), label, font=font)
        text_w = bbox[2] - bbox[0]
        text_h = bbox[3] - bbox[1]
        
        padding = 4
        label_x = width - text_w - padding * 2 - 10
        label_y = y - text_h - padding
        
        draw.rectangle(
            [label_x - padding, label_y - padding, 
             label_x + text_w + padding, label_y + text_h + padding],
            fill=(0, 0, 0, 180) if img.mode == 'RGBA' else (20, 20, 20)
        )
        draw.text((label_x, label_y), label, fill=rgb, font=font)

    return img


@app.route("/analyze", methods=["POST"])
def analyze():
    data = request.json
    image_b64 = data.get("image")
    message = data.get("message", "Analyze this chart")
    history = data.get("history", [])

    messages = []
    
    # Add history
    for h in history[-6:]:  # last 6 messages for context
        messages.append({"role": h["role"], "content": h["content"]})

    # Build current message
    if image_b64:
        content = [
            {
                "type": "image",
                "source": {
                    "type": "base64",
                    "media_type": "image/png",
                    "data": image_b64
                }
            },
            {
                "type": "text",
                "text": message if message else "Analyze this chart. Identify all key levels, the best entry, stop loss placement, and targets. Provide your full analysis."
            }
        ]
    else:
        content = message

    messages.append({"role": "user", "content": content})

    response = client.messages.create(
        model="claude-opus-4-5",
        max_tokens=2000,
        system=SYSTEM_PROMPT,
        messages=messages
    )

    response_text = response.content[0].text

    # Try to parse as JSON (chart analysis)
    annotated_image = None
    parsed = None
    
    try:
        # Extract JSON from response
        json_match = re.search(r'\{[\s\S]*\}', response_text)
        if json_match:
            parsed = json.loads(json_match.group())
            
            # If image was provided, create annotated version
            if image_b64 and parsed.get("levels"):
                image_bytes = base64.b64decode(image_b64)
                annotated_img = draw_annotations(image_bytes, parsed["levels"])
                
                buf = io.BytesIO()
                annotated_img.save(buf, format="PNG")
                buf.seek(0)
                annotated_image = base64.b64encode(buf.read()).decode()
    except Exception as e:
        print(f"JSON parse error: {e}")
        parsed = None

    return jsonify({
        "raw": response_text,
        "parsed": parsed,
        "annotated_image": annotated_image
    })


@app.route("/")
def index():
    return send_file("index.html")


if __name__ == "__main__":
    app.run(debug=True, port=5000)

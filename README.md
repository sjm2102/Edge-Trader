# EDGE TRADER — AI Chart Analyst

An AI-powered trading copilot that analyzes your thinkorswim chart screenshots and returns:
- Annotated chart image with key levels drawn
- Support & resistance levels
- Entry zone
- Stop loss placement (with structural reasoning)
- Price targets
- Risk/reward ratio
- Educational insights

## Setup

### 1. Install dependencies
```bash
pip install -r requirements.txt
```

### 2. Set your Anthropic API key
```bash
# Mac/Linux
export ANTHROPIC_API_KEY=your_api_key_here

# Windows
set ANTHROPIC_API_KEY=your_api_key_here
```

Get your API key at: https://console.anthropic.com

### 3. Run the app
```bash
python app.py
```

### 4. Open in browser
Go to: http://localhost:5000

## How to Use

1. Open thinkorswim on one side of your screen
2. Open http://localhost:5000 in a browser on the other side
3. Take a screenshot of your chart (Cmd+Shift+4 on Mac, Win+Shift+S on Windows)
4. Either:
   - Drag and drop the screenshot into the app
   - Click the upload area to browse for it
   - Paste it directly (Ctrl+V / Cmd+V)
5. Optionally type a message like "I'm thinking of going long here"
6. Hit Send — get back your annotated chart + full analysis

## Tips
- The more of the chart you capture, the better the analysis
- Include recent swing highs/lows in your screenshot
- You can also just type questions without uploading a chart
- Use the quick-start chips on the welcome screen for common questions

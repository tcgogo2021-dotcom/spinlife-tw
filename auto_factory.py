name: SpinLife 自動生成美食網頁
on:
  workflow_dispatch:

permissions:
  contents: write

jobs:
  generate-foods:
    runs-on: ubuntu-latest
    steps:
      - name: Checkout repository
        uses: actions/checkout@v4

      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: '3.11'

      - name: Install dependencies
        run: pip install google-genai

      - name: Generate 5000 foods.js
        env:
          GEMINI_API_KEY: ${{ secrets.GEMINI_API_KEY }}
        run: python generate_5000_foods.py

      - name: Commit and push foods.js
        run: |
          git config --global user.name "github-actions[bot]"
          git config --global user.email "github-actions[bot]@https://github.com"
          git add foods.js
          git commit -m "Auto generate 5000 foods database" || exit 0
          git push

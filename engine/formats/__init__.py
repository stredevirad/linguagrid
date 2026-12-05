"""Format adapters: turn a file or structure into sentences, translate them, rebuild the original structure.

- text.py       plain text and paragraphs; also the shared core (localize_texts) every other adapter uses:
                sentence split with engine/segment.py, ONE pipeline.localize_batch call per target language
- i18n_json.py  i18next / React Native JSON, keys never translated, incremental sync with engine/bundles.py
- chat.py       [{role, text}] conversations, per-message language detection with engine/detect.py
- html_md.py    HTML (text + alt/title/placeholder only) and Markdown (line by line)
- docx.py       Word files: paragraphs, table cells, headers/footers, run formatting, right-to-left for Arabic
"""

---
name: long-image-ocr
description: Transcribe text from long/tall screenshots and images by splitting them into overlapping segments for accurate OCR. Use when the user wants to extract text from a long screenshot, tall image, chat history screenshot, or any image that is too long to read accurately in one pass.
argument-hint: [image-path] [optional-output-path]
allowed-tools: Bash(python*), Bash(ls *), Bash(mkdir *), Read, Write, Glob
---

# Long Image OCR - Split & Merge Transcription

Accurately transcribe text from long/tall images by splitting them into overlapping segments, reading each segment individually, and merging the results.

## Why this skill exists

Large language models struggle with very tall images (e.g., chat screenshots, long articles, scrolling captures). Text recognition accuracy degrades significantly as image height increases. This skill solves the problem by:

1. Splitting the image into small overlapping segments
2. Reading each segment individually (where OCR accuracy is high)
3. Intelligently merging results by removing duplicated overlap content

## Workflow

### Step 1: Analyze the image

Run the splitting script to break the image into overlapping segments:

```bash
python ~/.claude/skills/long-image-ocr/scripts/split_image.py "$ARGUMENTS[0]"
```

The script will:
- Detect image dimensions
- Calculate optimal segment size based on image width and height
- Split with configurable overlap (default 200px) to avoid cutting through text
- Save segments to a temp directory
- Print the segment file paths and metadata

### Step 2: Read each segment

Use the Read tool to read each segment image file. Read ALL segments - do not skip any.

**CRITICAL**: Read segments in parallel batches for efficiency. Read up to 12 segments at a time in parallel.

### Step 3: Transcribe each segment

For each segment, transcribe all visible text accurately:
- Preserve the original language (Chinese, English, etc.)
- Preserve formatting: speaker names, timestamps, bullet points, headings
- Note any UI elements that provide context (chat bubbles, avatars, etc.)
- If text is cut off at segment boundaries, include the partial text

### Step 4: Merge and deduplicate

When combining transcriptions from overlapping segments:
- Each segment overlaps with the next by ~200px (configurable)
- Find the overlapping content between consecutive segments
- Keep the version from whichever segment shows it more completely
- Remove duplicate lines/paragraphs that appear in the overlap zone
- Ensure smooth transitions between segments

### Step 5: Output the result

Write the final merged transcription to the output path:
- If `$ARGUMENTS[1]` is provided, use that as the output path
- Otherwise, save next to the source image with `-transcription.md` suffix
- Format as clean Markdown
- Preserve the document's natural structure (headings, paragraphs, lists, dialogue format, etc.)

## Tips for accuracy

- If a segment's text seems garbled or incomplete, note it and cross-reference with adjacent segments
- For chat/messaging screenshots: identify speaker names, timestamps, and message content
- For articles/documents: preserve headings, paragraphs, and formatting
- For code screenshots: preserve indentation and syntax exactly
- When uncertain about a character, use context from surrounding text to resolve

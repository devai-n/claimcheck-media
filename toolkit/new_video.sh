#!/bin/bash
# usage: bash new_video.sh ID   -> creates ~/cc_work/ID with page.html (copy of the template) and links to the toolkit
set -e; TK="$(cd "$(dirname "$0")" && pwd)"; W="$HOME/cc_work/$1"
mkdir -p "$W"; [ -e "$W/page.html" ] || cp "$TK/template.html" "$W/page.html"
ln -sf "$TK/cc.js" "$W/cc.js"; ln -sf "$TK/rough.js" "$W/rough.js"; echo "$W"

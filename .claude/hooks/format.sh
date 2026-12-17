#!/bin/sh
# Claude Code PostToolUse hook: run Prettier on any file Claude just edited or wrote.
file=$(python3 -c 'import json, sys; print(json.load(sys.stdin).get("tool_input", {}).get("file_path", ""))')
case "$file" in
  *.js | *.vue | *.json | *.md | *.css)
    "$CLAUDE_PROJECT_DIR/frontend/node_modules/.bin/prettier" --write "$file" > /dev/null 2>&1
    ;;
esac
exit 0

#!/bin/sh
# 把技能装进 WorkBuddy(或其他认 SKILL.md 的助手):SKILLS_DIR 可改
D="${SKILLS_DIR:-$HOME/.workbuddy/skills}"; mkdir -p "$D" && cp -r "$(dirname "$0")/skills/glucose-watch" "$D/" && echo "已装到 $D/glucose-watch"

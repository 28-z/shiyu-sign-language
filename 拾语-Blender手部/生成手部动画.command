#!/bin/zsh
set -eu
base="${0:A:h}"
blender="$HOME/Applications/Blender.app/Contents/MacOS/Blender"
if [[ ! -x "$blender" ]]; then blender="/Applications/Blender.app/Contents/MacOS/Blender"; fi
if [[ ! -x "$blender" ]]; then echo '请先安装 Blender 4.5 LTS'; exit 1; fi
file="${1:-}"
if [[ -z "$file" ]]; then
  file="$(/usr/bin/osascript -e 'POSIX path of (choose file with prompt "选择拾语工作台导出的 JSON 动作" of type {"json"})')" || exit 0
fi
side="$(/usr/bin/osascript -e 'button returned of (display dialog "选用双手动作可以输出老师示范，单手文件请选特写。" buttons {"左手","右手","人物"} default button "人物")')" || exit 0
opts=()
if [[ "$side" = "左手" ]]; then opts+=(--left); fi
if [[ "$side" = "人物" ]]; then opts+=(--avatar); fi
out="$(mktemp -d "$base/渲染-$(date +%Y%m%d-%H%M%S)-XXXXXX")"
"$blender" --background --factory-startup -t 6 --python-exit-code 9 --python "$base/build.py" -- "$file" --out "$out" --video "${opts[@]}"
echo "已保存到 $out"
/usr/bin/open "$out"

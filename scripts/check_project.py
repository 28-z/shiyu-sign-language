"""从任意目录检查课包、成片、跟练资源和规则，无需摄像头。"""
from pathlib import Path
import re
import subprocess
import sys
from zipfile import ZipFile, BadZipFile

ROOT = Path(__file__).resolve().parents[1]
LESSON = ROOT / "拾语-第一课-自然动作版"
APP = ROOT / "sign-practice-demo"
QA = ROOT / "手语AI单词跟练与纠偏-第6版" / "准确度检查"
sys.dont_write_bytecode = True
sys.path.insert(0, str(LESSON))
from lib import home, new, old, words


def require(condition, message):
    if not condition:
        raise ValueError(message)


def check_lesson():
    require(len(set(words)) == len(words) == 16, "第一课词表数量或去重检查失败")
    with ZipFile(LESSON / "拾语-16词自然动作版-视频与字幕.zip") as bundle:
        require(bundle.testzip() is None, "教学交付包 CRC 校验失败")
        for i, word in enumerate(words, 1):
            for path in (old(word, "blend"), old(word, "mp4"), new(word, "blend"),
                         home(word) / f"{word}-动作.json", home(word) / f"{word}.wav"):
                require(path.stat().st_size > 0, f"工程素材为空 {path}")
            report = (LESSON / "work" / f"{word}-解码记录.txt").read_text(encoding="utf-8")
            require(all(s in report for s in ("PASS", "黑帧0", "PTS异常0")), f"{word} 解码记录异常")
            video = new(word, "mp4")
            for path in (video, video.with_suffix(".srt")):
                data = path.read_bytes()
                require(data and data == bundle.read(f"{i:02d}-{word}{path.suffix}"),
                        f"{path.name} 与教学交付包不一致")
    print("16 词工程素材、历史解码记录、成片及字幕与交付包核对通过。", flush=True)


def check_app():
    worker = (APP / "vision-worker.js").read_text(encoding="utf-8")
    models = re.findall(r"\['([\w-]+\.task)',\s*(\d+)\]", worker)
    require(len(models) == 3, "请核对 vision-worker.js 中的模型清单")
    for name, size in models:
        path = APP / "models" / name
        require(path.stat().st_size == int(size), f"{name} 大小与加载器预期不符")
        with ZipFile(path) as archive:
            require(archive.testzip() is None, f"{name} 模型内容损坏")
    for suffix in ("", "_nosimd"):
        stem = APP / "vendor" / "wasm" / f"vision_wasm{suffix}_internal"
        require(stem.with_suffix(".js").stat().st_size > 0, f"{stem}.js 为空")
        with stem.with_suffix(".wasm").open("rb") as f:
            require(f.read(4) == b"\0asm", f"{stem}.wasm 文件头异常")
    tests = sorted((APP / "tests").glob("*.test.mjs"))
    require(tests, "找不到跟练测试")
    subprocess.run(["node", "--test", *tests], cwd=APP, check=True)
    output = subprocess.check_output(["node", "规则复现.mjs"], cwd=QA, encoding="utf-8")
    require(output.strip() == (QA / "规则复现结果.txt").read_text(encoding="utf-8").strip(),
            "第六版规则复现结果与历史记录不同")
    print("跟练资源与测试通过，第六版规则复现与存档一致。")


if __name__ == "__main__":
    try:
        subprocess.run([sys.executable, "校验首课.py"], cwd=ROOT, check=True)
        check_lesson()
        check_app()
    except (OSError, ValueError, KeyError, BadZipFile, subprocess.CalledProcessError) as err:
        sys.exit(f"校验失败，{err}")

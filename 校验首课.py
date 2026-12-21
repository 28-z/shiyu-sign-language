"""内部课包检查。python3 校验首课.py [课包路径] [--release]
默认核对首版五词模板。--release 再检查发布必填字段，不替代真人审核与媒体实播。
"""
import argparse
import json
import re
from pathlib import Path


def filled(v):
    return isinstance(v, str) and bool(v.strip())


def check(course, release=False):
    errors = []

    def require(ok, label):
        if not ok:
            errors.append(label)

    if not isinstance(course, dict):
        return ["课包根节点必须是对象"]
    for key in ("lessonId", "version", "title", "unitId"):
        require(filled(course.get(key)), key + " 缺失")
    words = course.get("words")
    if not isinstance(words, list) or not all(isinstance(w, dict) for w in words):
        return errors + ["words 需为词卡对象列表"]
    ids = [w.get("wordId") for w in words]
    require(ids == course.get("orderedWordIds") == ["W0" + str(i) for i in range(1, 6)], "五词 ID 或顺序错误")
    require([w.get("label") for w in words] == ["你好", "谢谢", "对不起", "没关系", "再见"], "首课词序不符")
    if release:
        require(course.get("status") == "approved" and "draft" not in str(course.get("version")), "需要正式版本号和 approved 状态")
    for w in words:
        prefix = str(w.get("wordId")) + " " + str(w.get("label")) + " · "
        require(filled(w.get("scene")), prefix + "缺情境")
        components = [w.get(k) for k in ("media", "details", "review")]
        steps, tips = w.get("steps"), w.get("tips")
        if not all(isinstance(v, dict) for v in components) or not isinstance(tips, list):
            errors.append(prefix + "需提供 media、details、review 对象及 tips 数组")
            continue
        media, details, review = components
        if not isinstance(steps, list) or not steps or not all(isinstance(s, dict) for s in steps):
            errors.append(prefix + "缺少步骤对象")
            continue
        step_ids = [s.get("id") for s in steps]
        require(all(map(filled, step_ids)) and len(set(step_ids)) == len(steps), prefix + "步骤 ID 缺失或重复")
        if w.get("wordId") == "W02":
            require(len(steps) == 3, prefix + "当前原型需三步")
        if not release:
            continue
        require(1 <= len(tips) <= 2 and all(map(filled, tips)), prefix + "需 1–2 个默认要点")
        require(all(filled(details.get(k)) for k in ("手形", "位置", "轨迹", "朝向", "表情")), prefix + "补齐五项说明")
        duration = media.get("durationMs")
        valid_duration = type(duration) is int and duration > 0
        require(valid_duration and filled(media.get("url")) and filled(media.get("poster")), prefix + "缺视频、封面或时长")
        require(review.get("approved") is True and all(filled(review.get(k)) for k in
                ("sourceRef", "rightsRef", "teacherRef", "deafReviewerRef")), prefix + "缺依据、授权或审核")
        require(re.fullmatch(r"[a-fA-F0-9]{64}", str(media.get("sha256"))) and
                media["sha256"] == review.get("approvedSha256"), prefix + "成片指纹缺失或与审核版本不符")
        prev_start = prev_end = -1
        for i, step in enumerate(steps, 1):
            p = prefix + "步骤 " + str(i)
            require(all(filled(step.get(k)) for k in ("title", "hint", "thumb")), p + " 缺标题、提示或缩略图")
            a, b = step.get("startMs"), step.get("endMs")
            if not (valid_duration and type(a) is int and type(b) is int and 0 <= a < b <= duration):
                errors.append(p + " 时间码缺失或越界")
                continue
            require(a >= prev_start and b > prev_end, p + " 步骤时间顺序错误")
            if w.get("wordId") == "W02" and i == 3:
                require(a <= prev_end, p + " 与上一步有空隙，请复核回正过渡")
            prev_start, prev_end = a, b
    return errors


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", nargs="?", type=Path, default=Path(__file__).with_name("首课内容包.json"))
    parser.add_argument("--release", action="store_true")
    args = parser.parse_args()
    try:
        issues = check(json.loads(args.file.read_text(encoding="utf-8")), args.release)
    except (OSError, ValueError) as error:
        parser.error(str(error))
    if issues:
        print("未通过，共", len(issues), "项")
        print("\n".join(issues))
        raise SystemExit(1)
    print("发布字段检查通过，仍需核对实际成片和签审。" if args.release else "五词模板结构通过，未作发布检查。")


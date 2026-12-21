# 手语 AI 单词跟练与纠偏

[在线练习](https://sign-practice-demo-20261203.tiledcashew128.chatgpt.site/) · 第 6 版 · 规则版本 2026-12-04.2

在浏览器中学习「你好」和「谢谢」。先看分步示范，再开启摄像头跟练。页面根据手形、动作顺序、身体位置和表情生成反馈。摄像头画面在浏览器本地处理，应用无需后端或 API 密钥。

## 本地运行

下载并解压完整仓库，或用 Git 克隆。进入含有 `index.html` 的目录，启动静态服务。

```sh
python3 -m http.server 8000 --bind 127.0.0.1
```

打开 [本地练习页](http://127.0.0.1:8000/)，选择一个词，进入跟练并允许浏览器访问摄像头。停止服务时按 Ctrl+C。直接双击 HTML 文件会影响模块和模型加载。

要部署到其他网站，请使用 HTTPS 静态托管，保留目录结构。服务器应将 `.mjs` 作为 JavaScript、`.wasm` 作为 WebAssembly 提供，并允许读取 `.task` 模型。运行时无需安装 npm 依赖。

## 文件说明

| 文件 | 用途 |
| --- | --- |
| `index.html`、`app.mjs`、`words.mjs` | 界面、摄像头流程和词条 |
| `vision-worker.js` | 在 Web Worker 中加载模型并运行推理 |
| `preparation.mjs`、`guide.mjs` | 准备倒计时和画面引导 |
| `assessment.mjs`、`thumb-motion.mjs` | 关键点计算、动作计数与评分 |
| `models/`、`vendor/` | 预训练模型、MediaPipe Tasks Vision 0.10.21 和 WebAssembly 运行库 |
| `tests/` | 基于合成输入的自动化测试 |

## 验证与限制

使用支持内置测试运行器的 Node.js 在仓库根目录运行以下命令。

```sh
node --test tests/*.test.mjs
```

页面按选定词条的右手动作规则进行判断。请等开始提示后再做动作，保持整只手清晰入镜。镜像、遮挡、光线和动作速度都可能影响结果。评分仅供练习参考，自动化测试不能衡量真人手语准确率。

## 第三方资源

[MediaPipe Tasks Vision 0.10.21](https://www.npmjs.com/package/@mediapipe/tasks-vision/v/0.10.21) 的许可证和来源见 [vendor/LICENSE](vendor/LICENSE) 和 [vendor/SOURCE.txt](vendor/SOURCE.txt)。

随附 Google MediaPipe 的 float16 第 1 版模型，原始下载地址如下。

- [Hand Landmarker](https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task)
- [Face Landmarker](https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/1/face_landmarker.task)
- [Pose Landmarker Lite](https://storage.googleapis.com/mediapipe-models/pose_landmarker/pose_landmarker_lite/float16/1/pose_landmarker_lite.task)

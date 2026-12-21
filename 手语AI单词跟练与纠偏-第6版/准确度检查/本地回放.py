"""仅在本地映射现有工程与样片。Ctrl+C 停止。"""
from pathlib import Path
from tempfile import TemporaryDirectory
from functools import partial
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler

here=Path(__file__).resolve().parent
proj=here.parent/'手语测试-最后版副本'
base=here.parents[1]
sources={'m':base.parent/'视频抓取/MOOC日常手语','r':base.parent/'视频抓取/日常手语五词/动作练习'}
with TemporaryDirectory() as folder:
    root=Path(folder)
    for item in proj.iterdir():
        if item.name in ('models','vendor','vision-worker.js','assessment.mjs','thumb-motion.mjs','preparation.mjs'):
            (root/item.name).symlink_to(item)
    for src in ['视频回放','拇指追踪']:
        (root/(src+'.html')).symlink_to(here/(src+'.html'))
    for key,path in sources.items():
        for i in range(1,6):
            (root/f'{key}{i}.mp4').symlink_to(next(path.glob(f'0{i}-*.mp4')))
    for i,word in enumerate(['你好','谢谢'],1):
        (root/f'a{i}.mp4').symlink_to(base/f'拾语-第一课-自然动作版/video/{word}-自然动作版.mp4')
    class Handler(SimpleHTTPRequestHandler):
        def guess_type(self,path):
            if path.endswith('.mjs'): return 'text/javascript'
            return super().guess_type(path)
    with ThreadingHTTPServer(('127.0.0.1',0),partial(Handler,directory=folder)) as server:
        for file in ['视频回放','拇指追踪']:
            print(f'http://127.0.0.1:{server.server_port}/{file}.html',flush=True)
        try: server.serve_forever()
        except KeyboardInterrupt: pass

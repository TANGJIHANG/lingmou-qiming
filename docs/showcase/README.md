# 首页实验数据复核

[返回项目首页](../../README.md)

## 真实视频抽帧

[storefront.csv](storefront.csv) 中每个 clip 是一段匿名视频，seconds 为采样时刻，front_id 对应[照片索引](../../data/ref/storefront_dev_1226/index.csv)中的正面照片编号。每段在时长的 10%、30%、50%、70%、90% 处各取一帧。

四列数值是 RANSAC 内点数。original 和 640 分别指原尺寸和宽度为 640 像素的参考图。front 仅使用正面照，best 取同一店铺所有参考照片的最高内点数。视频帧始终缩至 640 像素宽。原始实验使用组内原片，公开照片经过脱敏和重编码。

在仓库根目录运行以下 Python 代码可以复核四个计数。原始视频未公开，因此这里仅复核统计汇总。

~~~python
import csv
from collections import Counter

with open("docs/showcase/storefront.csv", encoding="utf-8") as f:
    rows = list(csv.DictReader(f))
clips = Counter(r["clip"] for r in rows)
assert len(clips) == 18 and set(clips.values()) == {5}
for key in ("original_front", "original_best", "640_front", "640_best"):
    print(key, sum(int(r[key]) >= 47 for r in rows))
~~~

## 回放与摄像头测试

- [replay.csv](replay.csv) 与 [replay.gif](replay.gif) 来自公开照片的受控回放。frame 从 0 开始，t 是回放秒数，speech 仅在触发新提示时记录，n_inliers 是几何验证内点数。不同 OpenCV 版本可能导致结果略有变化。
- [camera.json](camera.json) 摘自摄像头探针输出，仅保留采集与传输统计。
- [screen.csv](screen.csv) 与 [screen.gif](screen.gif) 对应另一次屏幕目标实机测试。动图为降帧预览，测试速度以记录为准。
- [concept.png](concept.png) 为团队产品概念图，不能作为实物验收依据。

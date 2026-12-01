# 1.6.42 新增边界记录

B站动态：在公开动态页明确点击“评论 1192”标签，并滚动页面中所有可滚动元素后，站点仍然只发出一次 `reply/wbi/main`，响应只有 3 根评论。这个匿名窗口不因 UI 操作扩展，不能与未落盘的读数合并。

大众点评：匿名浏览器打开公开搜索页直接落到二维码登录页，捕获到的响应没有公开店铺点评接口。

网络可达性：本轮 Jina 阅读器的四个马蜂窝变体、Hugging Face 数据集接口两条探测全部 URLError。这只是当轮网络观测，不推断服务永久不可用；Reddit Parquet 归档路线本轮无法评估。

证据在 `work/new-sources-20261119/boundary-1682/evidence.json`，输入捕获分别位于 `bili-opus-1681/`、`dianping-1678/`、`mfw_pages.py` 与 `hf_probe.py`。没有登录、Cookie 读取、验证码绕过或身份轮换。

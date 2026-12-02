<p align="center">
  <img src="docs/logo.svg" alt="Ciallo～(∠・ω< )⌒★" width="420">
</p>

# ciallo-poetry · 古诗词 ciallo 生成器

<p align="center">
  <a href="https://connectedgraph.github.io/ciallo-poetry/">
    <img src="docs/screenshot.png" alt="ciallo 古诗生成器：我欲乘风归去，又恐 Ciallo 玉宇" width="820">
  </a>
</p>

> 我欲乘风归去，又恐 **Ciallo**～(∠・ω< )⌒★ 玉宇

大家好呀！Ciallo～(∠・ω< )⌒★！
闲着没事，我把 37 万篇开源古诗词全扫了一遍，就为了干一件大事：把里面所有能强行谐音成 Ciallo～(∠・ω< )⌒★ 的句子全揪出来！顺手还做了个能瞎逛、能抽卡的网页。

<a href="https://connectedgraph.github.io/ciallo-poetry/"><img src="docs/play.svg" alt="ciallo" height="44"></a>

纯娱乐。

---

### 音系过滤规则

光看声母容易把发音差太远的字也算进来（比如 `lian` 听起来就不像 `llo`），所以加了一层简单的听感过滤：

1. **硬门槛**：左字声母是 `c / ch / q`，右字声母是 `l`。不符合直接淘汰，多音字默认只取第一个读音。
2. **韵母匹配**：左字优先带 `a` 音（如 `a / ia / an / ang`），右字优先圆唇音（`o / ou / uo / iu`）。如果两个字刚好挨在一起，连读会自然过渡，韵母要求会适当放宽。
3. **声调加分**：左字第四声、右字第二声听感最贴近，占一小部分权重。
4. **筛选阈值**：综合分低于 **0.65** 的结果不会进入展示画廊和词池，但仍会记录在 `matches.jsonl` 里方便随时调参。

* **过滤效果**：像「三月」「沉吟」会在第一步直接淘汰，而「千里」「层楼」「琼楼」「石泉流」这类读起来顺口的词会被保留下来。

## 样例

| 原句 | 结果 |
|---|---|
| 我欲乘风归去，又恐琼楼玉宇 | 我欲乘风归去，又恐 **Ciallo**～(∠・ω< )⌒★ 玉宇 |
| 一点寒芒先到，随后枪出如龙 | 一点寒芒先到，随后枪 **Cia** 如 **llo**～(∠・ω< )⌒★ |
| 欲穷千里目，更上一层楼 | 欲穷 **Ciallo**～(∠・ω< )⌒★ 目，更上一层楼 |
| 问君能有几多愁，恰似一江春水向东流 | 问君能有几多愁，**Cia** 似一江春水向东 **llo**～(∠・ω< )⌒★ |
| 昔人已乘黄鹤去，此地空余黄鹤楼 | 昔人已 **Cia** 黄鹤去，此地空余黄鹤 **llo**～(∠・ω< )⌒★ |
| 黄沙百战穿金甲，不破楼兰终不还 | 黄沙百战 **Cia** 金甲，不破 **llo**～(∠・ω< )⌒★ 兰终不还 |
| 一身转战三千里，一剑曾当百万师 | 一身转战三 **Ciallo**～(∠・ω< )⌒★，一剑曾当百万师 |
| 杨柳青青江水平，闻郎江上唱歌声 | 杨柳 **Cia cia** 江水平，闻 **llo**～(∠・ω< )⌒★ 江上唱歌声 |


## 用法

```bash
./install.sh        # 初始化环境、下载语料与词表并运行完整流程（可重复执行，首次约 6 分钟）
./serve.sh          # 启动本地服务并自动打开浏览器（默认端口 8788）
PORT=9000 ./serve.sh
```

线上版通过 GitHub Actions 自动部署：每次 push 到 main 分支，都会将 web/ 目录以纯静态页面的形式发布至 GitHub Pages，无需后端服务。

---

## 随机句 API

词池也可以直接当接口用：`python3 api.py`（默认 `0.0.0.0:8801`，纯标准库，不依赖框架）。

```
GET /api/random                        随机一句
GET /api/random?count=5                一次抽多句（上限 20）
GET /api/random?genre=词&dynasty=宋     按体裁、朝代、作者过滤
GET /api/random?min=0.9                只要音系分 ≥ 0.9 的
GET /api/random?format=text            返回纯文本
GET /api/stats                         语料统计
GET /api/health                        健康检查
```

```console
$ curl 'http://127.0.0.1:8801/api/random?format=text'
金丸落飞鸟，夜入Ciallo～(∠・ω< )⌒★卧。
—— 唐 · 李白《少年子》
```

JSON 模式返回 `line`（原句）、`text`（替换后）、`title`、`author`、`dynasty`、`genre`、`pair`、`span`、`score`、`url` 等字段；CORS 全开，限流 120 次/分钟/IP。`./serve.sh` 的 8788 端口也挂着同一套路由，调前端时不用另开进程。

GitHub Pages 是纯静态的，线上不跑这个服务，要公网调用需把 `api.py` 部署到自己的机器。

---

## 语料

| 来源 | 许可 | 用途 |
|---|---|---|
| [chinese-poetry/chinese-poetry](https://github.com/chinese-poetry/chinese-poetry) | MIT | 全唐诗 / 全宋诗 / 宋词 / 元曲 / 诗经 / 楚辞 / 花间集 / 纳兰 / 蒙学，37 万篇 |
| [jieba 词典](https://github.com/fxsjy/jieba) | MIT | 34.9 万词 + 词频，用来判断「Cia 和 llo 是不是一个好懂的词」 |
| [古诗文网](https://www.gushiwen.cn/mingjus/) | 人工核对 | 名句榜单，确认句子的归属 |


## 目录

```
ciallo-poetry/
├── pipeline/
│   ├── match.py            # 规则引擎（存在性 + 配对 + 渲染）
│   ├── phon.py             # 音系分（硬门 + 韵母 + 声调）
│   ├── test_samples.py     # 8 句验收测试 + 4 句反例
│   ├── build_corpus.py     # 各数据集 → 统一 JSONL（繁转简、去重）
│   ├── build_pinyin.py     # 全字拼音表
│   ├── build_matches.py    # 全量扫描 + 打分
│   └── curate.py           # 导出前端数据
├── web/                    # 纯静态前端（无框架、无构建）
├── api.py                  # 随机句 API（独立进程，也可挂在 serve.py 上）
├── serve.py / serve.sh     # 本地服务（静态 + /api/analyze）
└── install.sh
```

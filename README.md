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

把 37 万篇开源古诗词扫一遍，找出所有能改成 `ciallo～(∠・ω< )⌒★` 的句子。
配一个能逛、能随机抽的网页。

**在线试玩：<https://connectedgraph.github.io/ciallo-poetry/>**

纯娱乐。

---

## 规则

| 位置 | 条件 |
|---|---|
| 左半（**Cia**） | 声母是 `c` / `ch` / `q` 的字 |
| 右半（**llo**） | 声母是 `l` 的字 |

只要一行里**左边有一个这样的字、右边有一个这样的字**，这一行就算命中：

- 两个字**相邻** → 合成一个词写 **Ciallo**（琼楼、千里、层楼）
- 两个字**隔开** → 写成 **Cia…llo** 把整句框住（枪…龙、恰似一江春水向东…流）

排版细节：颜文字挂在本行最后一个 `llo` 后面；
相邻两个 Cia 字（叠字如「青青」）写成 **Cia cia**。

### 音系分类

声母只是硬门，过门之后还要看**韵母和声调**像不像：

```
硬门：Cia ∈ {c, ch, q}，llo = l。不过门直接 0，不打折
韵母：Cia 要 a 系（a/ia/ua/ian/an/ang…）
      llo 要圆唇后元音（o/ou/uo/iu），lian 这种 ian 明显不搭
声调：Cia 四声最贴（qia4），llo 二声最贴（lou2）
相邻成词：韵母放宽 25%，连读会把 n/ng 接到下字
总分 = 韵母^0.35 × 声调^0.15
```

于是「三月 sān yuè」「沉吟 chén yín」「须臾 xū yú」被硬门挡掉（0 分），
「千里 qiān lǐ」「层楼 céng lóu」「琼楼 qióng lóu」「石泉流 shí quán liú」留下。
**多音字只用第一个读音**，避免「昔 xī / cuò」这种生僻读法污染判断。

低于 **0.65** 的音系分不进 pool 和画廊（`matches.jsonl` 里仍保留，阈值随时可调）。

---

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
./install.sh        # 幂等：建 venv、下语料与词表、跑全流水线（首次约 6 分钟）
./serve.sh          # 起服务并打开浏览器（默认 8788），已含下方的 API
PORT=9000 ./serve.sh
python3 api.py      # 只跑随机 API（默认 8801）
```

线上版由 GitHub Actions 发布（`.github/workflows/pages.yml`）：
push 到 `main` 就把 `web/` 整个目录发到 Pages，纯静态，不需要服务端。

页面是顶部 tab 切换的三个视图（不再是一条长页）：

- **随机抽** —— 首屏卡片流，左右箭头 / 滚轮 / 方向键切换，点当前卡复制；可按体裁抽
- **画廊** —— 按体裁/朝代/热度/短句/随机筛，点卡片复制
- **关于** —— 项目说明和 GitHub 仓库链接

规则和样例只在 README 和 `pipeline/test_samples.py` 里，不放 landing ——
那是开发时反推出来的东西，摆在首页反而让人摸不着头脑。

---

## API

`api.py` 把 pool 包成随机句接口，纯标准库，不依赖 Flask：

```bash
python3 api.py                   # 0.0.0.0:8801
curl 'http://127.0.0.1:8801/api/random?count=1'
```

| 接口 | 说明 |
|---|---|
| `GET /api/random` | 随机一句 |
| `GET /api/random?count=3` | 一次抽 3 句（上限 20） |
| `GET /api/random?genre=词&dynasty=宋&author=苏轼` | 按体裁 / 朝代 / 作者筛 |
| `GET /api/random?min=0.9` | 只要音系分 ≥ 0.9 的 |
| `GET /api/random?format=text` | 纯文本，适合 curl |
| `GET /api/stats` | 语料统计 |
| `GET /api/health` | 健康检查 |

```json
{
  "count": 1,
  "pool": 60000,
  "items": [
    {
      "id": "034a0a94bef3",
      "line": "金丸落飞鸟，夜入琼楼卧。",
      "text": "金丸落飞鸟，夜入Ciallo～(∠・ω< )⌒★卧。",
      "title": "少年子",
      "author": "李白",
      "dynasty": "唐",
      "genre": "诗",
      "pair": "琼楼",
      "span": 0,
      "score": 0.985,
      "url": "https://connectedgraph.github.io/ciallo-poetry/"
    }
  ]
}
```

`format=text` 直接给一行：

```
金丸落飞鸟，夜入Ciallo～(∠・ω< )⌒★卧。
—— 唐 · 李白《少年子》
```

CORS 全开，限流 120 次/分钟/IP；参数非法时回退默认值，过滤后为空回 404。
`./serve.sh` 的 8788 端口也挂了同一套路由，改前端时不用另开进程。
GitHub Pages 是纯静态，线上没有这层 API——要公网可用得把它单独跑在一台机器上。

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
├── api.py                  # 随机句 API（独立进程，也挂在 serve.py 上）
├── serve.py / serve.sh     # 本地服务（静态 + /api/random + /api/analyze）
└── install.sh
```

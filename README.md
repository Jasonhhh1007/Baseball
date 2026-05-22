# 棒球投手测评程序

根据投手的**基础数据**（K、BB、IP、H、HR 等）和**高阶数据**（ERA、WHIP、FIP 等），评估其当前水平与近期状态。

## 功能

- **跨赛季加权对比**：本赛季场次 ÷ 上赛季场次 → 决定权重，样本少的赛季权重更低
- **近五场状态**：用最近 5 场合计数据 vs 本赛季，判断火热 / 稳定 / 低迷
- **自动推算**：K/9、BB/9、ERA、WHIP、FIP、K% 等
- **四维评分** + 水平定位
- **结构化文字测评**：本赛季表现 / 对比上赛季（进步·退步）/ 近五场趋势（上升·下降）

### 加权公式

```
本赛季权重 = min(1, 本赛季场次 G ÷ 上赛季场次 G)
上赛季权重 = 1 - 本赛季权重
加权指标   = 本赛季率 × 本赛季权重 + 上赛季率 × 上赛季权重
```

综合评分在同时提供两个赛季时，基于加权后的率指标计算。

## 环境

- Python 3.10+
- CLI：无第三方依赖
- Web：需要 Flask（见 `requirements.txt`）

## Web 界面（推荐）

**Windows 一键启动**：双击项目根目录的 `start.bat`

或命令行：

```bash
pip install -r requirements.txt
python run_web.py
```

启动后会自动打开浏览器，地址为 **http://127.0.0.1:8080**（若 8080 被占用会自动换端口，请看终端提示）。

- 左侧填写投手数据，点击「开始测评」
- 右侧显示综合评分、指标卡片、四维分析与要点
- 顶部可一键加载「王牌示例」「平均示例」
- **导出 PDF**：测评后点击「下载 PDF 报告」，或表单区「导出 PDF」

### 无法访问？

1. **必须先启动服务**：浏览器里打不开，通常是因为没有运行 `start.bat` 或 `python run_web.py`，终端窗口需保持打开。
2. **看终端里的地址**：以终端打印的 `http://127.0.0.1:xxxx` 为准，不要用旧地址 5000。
3. **用 http 不要用 https**：地址以 `http://` 开头。
4. **依赖未装**：先执行 `python -m pip install -r requirements.txt`。
5. **端口占用**：`python run_web.py -p 8888` 指定其他端口。

## 命令行

```bash
# 内置示例
python main.py --demo

# 从 JSON 读取
python main.py -f samples/ace_pitcher.json

# 交互输入
python main.py -i

# 保存文本报告
python main.py -f samples/ace_pitcher.json -o report.txt

# 导出 PDF
python main.py -f samples/ace_pitcher.json --pdf report.pdf
```

PDF 导出依赖 `reportlab`（已列入 `requirements.txt`），Windows 会自动使用微软雅黑等系统字体显示中文。

## JSON 数据格式

```json
{
  "name": "投手姓名",
  "current": { "games": 8, "ip": 48, "k": 62, "bb": 8, "h": 32, "hr": 3 },
  "last":    { "games": 32, "ip": 164, "k": 196, "bb": 29, "h": 118, "hr": 14 },
  "last5":   { "ip": 32, "k": 38, "bb": 4, "h": 18, "hr": 2 }
}
```

| 区块 | 说明 |
|------|------|
| `current` | 本赛季累计，`games` 为出场场次 |
| `last` | 上赛季完整赛季，`games` 为总场次 |
| `last5` | 近 **五场** 比赛合计（非局数区间） |

Web 表单对应字段：`curr_games`, `curr_ip`, … / `last_games`, `last_ip`, … / `last5_ip`, …

## 评分说明

基准参考近年 MLB 联盟大致水平（可在 `pitcher_evaluator/benchmarks.py` 调整）。  
样本局数过少（<20 IP）时会提示结果不稳定。

## 项目结构

```
Baseball-1/
├── run_web.py              # 启动 Web
├── main.py                 # 命令行入口
├── web/
│   ├── app.py              # Flask 服务
│   ├── templates/          # 页面
│   └── static/             # CSS / JS
├── pitcher_evaluator/
│   ├── models.py           # 数据模型
│   ├── benchmarks.py       # 联盟基准
│   ├── analyzer.py         # 分析引擎
│   ├── report.py           # 文本报告
│   └── serialize.py        # JSON 序列化
└── samples/                # 示例 JSON
```

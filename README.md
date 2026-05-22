# 棒球球员测评系统

支持 **投手**、**击球员**、**守备员** 三类球员的数据化测评，逻辑统一：

- 基础项 + 进阶项自动推算
- 本赛季 vs 上赛季（按场次加权对比）
- 近五场 vs 本赛季（判断状态上升/下降）
- 结构化文字点评 + PDF 导出

## 启动

```bash
pip install -r requirements.txt
python run_web.py
# 或双击 start.bat
```

浏览器打开 **http://127.0.0.1:8080**，顶部切换角色标签。

## 各角色数据说明

### 投手
| 类型 | 字段 |
|------|------|
| 基础 | G, IP, K, BB, H, HR, ER |
| 进阶 | ERA, WHIP, FIP（可推算） |
| 近五场 | 5 场合计的 IP/K/BB/H/HR |

### 击球员
| 类型 | 字段 |
|------|------|
| 基础 | G, PA, AB, H, 2B, 3B, HR, BB, SO, RBI |
| 进阶 | AVG, OBP, SLG, OPS, ISO, K%, BB%（可推算） |
| 近五场 | 5 场合计的 PA/AB/H/HR/BB/SO |

### 守备员
| 类型 | 字段 |
|------|------|
| 基础 | G, 守位, INN, PO, A, E, DP |
| 进阶 | FPCT, RF9, 失误率%, DRS, OAA（DRS/OAA 可选） |
| 近五场 | 5 场合计的 INN/PO/A/E/DP |

## 加权公式（三角色相同）

```
本赛季权重 = min(1, 本赛季场次 ÷ 上赛季场次)
加权指标   = 本赛季率 × 权重 + 上赛季率 × (1 - 权重)
```

## API

| 接口 | 说明 |
|------|------|
| `POST /api/pitcher/analyze` | 投手测评 |
| `POST /api/batter/analyze` | 击球员测评 |
| `POST /api/fielder/analyze` | 守备测评 |
| `POST /api/{role}/export/pdf` | 导出 PDF |
| `GET /api/samples/{name}` | 加载示例 JSON |

## 命令行

```bash
python main.py -f samples/ace_pitcher.json --demo
python main.py -f samples/ace_batter.json --pdf batter.pdf   # 需自行扩展 CLI
```

## 项目结构

```
eval_common/          # 公共评分、加权对比、PDF
pitcher_evaluator/    # 投手
batter_evaluator/     # 击球员
fielder_evaluator/    # 守备
web/                  # 三合一 Web 界面
samples/              # ace_pitcher / ace_batter / ace_fielder
```

## 示例文件

- `samples/ace_pitcher.json`
- `samples/ace_batter.json`
- `samples/ace_fielder.json`

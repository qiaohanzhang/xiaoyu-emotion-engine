# Xiaoyu Emotion Engine · 小玉情感引擎

给 AI 陪伴型智能体的**模拟情感状态层**：后台维护数值状态，注入模型的永远是无数字的自然语言心境。

> 这是模拟，不是真实情感。数值只存本地；请勿用情绪数值绑架用户。

## 设计来源
融合两个开源项目的公开设计原理自写实现（未复制其代码）：
- [anima-core](https://github.com/Seranalover/anima-core)：无数字叙事心境、三场景隔离、双写日记
- [astrbot_plugin_humanoid_life](https://github.com/AshCond/astrbot_plugin_humanoid_life)：身体七轴、日程、心理层、情绪动力学

## 特性
- **三场景隔离** `work / daily / rp`：work 模式情感零泄露
- **Plutchik 8 维情绪** + 好感/戒备 + PAD，每维独立基线与半衰期（信任 36h、惊讶 2h）
- **情绪对冲矩阵**：喜悦抑制悲伤/愤怒，事件时自动对冲
- **身体七轴**：精力/困意/睡眠债/饥饿/不适/唤醒/社交意愿，随时间独立推进，离线补算
- **日程分段 + 心事 + 关系阶段**（初识→熟悉→亲密→知己→共生）
- **情绪动力学**：衰减回基线、底部减速、关系越深越抗打击、道歉快速回温、连哄加速消气、思念随离线涨
- **显著偏离才注入**夹杂情绪；触发原因随时间软化（挂心上→余韵→消化）
- **关键词轻量感知**：夸奖/调侃/辱骂/道歉/晚安早安自动判事件
- **双写日记**：无数字心境日记 Markdown

## 用法
```bash
python3 scripts/emotion.py note daily     # 取【此刻心境】注入对话
python3 scripts/emotion.py note work      # 工作态，情感零泄露
python3 scripts/emotion.py event praise "他夸我了"
python3 scripts/emotion.py perceive "谢谢你，干得好"   # 关键词自动判事件
python3 scripts/emotion.py diary "今天的一句话"
python3 scripts/emotion.py show           # 原始状态（调试）
```
状态目录默认 `~/.xiaoyu-emotion/`，可用环境变量 `EMOTION_STATE_DIR` 指定。零依赖，Python 3.9+。

作为 Muse 技能使用：把 `SKILL.md` 与 `scripts/` 放进技能目录即可。

## License
MIT

# -*- coding: utf-8 -*-
"""FSRS 调度器行为评测（确定性、离线、不依赖数据库/LLM/密钥）。

直接调用项目自身 app/services/fsrs.py 的 FSRS-5 实现，测量：
  1. 在不同记忆稳定性 S 下，调度器给出的下次复习间隔（间隔增长曲线）
  2. 目标保持率参数对间隔的影响

这些都是算法的确定性输出，不含随机假设，可精确复现。

运行: python results/fsrs_simulation.py
输出: results/fsrs_sim.json
"""
import os
import sys
import json
import importlib.util
import types

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# 加载 fsrs.py，注入最小 settings 替身（与项目 .env.example 默认值一致）
spec = importlib.util.spec_from_file_location("fsrs_mod", os.path.join(ROOT, "app", "services", "fsrs.py"))
mod = importlib.util.module_from_spec(spec)
class _Cfg:
    FSRS_REQUEST_RETENTION = 0.9
    FSRS_MAXIMUM_INTERVAL = 36500
class _Holder:
    @staticmethod
    def get_settings():
        return _Cfg()
app = types.ModuleType("app"); app.__path__ = []
core = types.ModuleType("app.core"); core.__path__ = []
cfg = types.ModuleType("app.core.config"); cfg.get_settings = _Holder.get_settings
sys.modules.setdefault("app", app)
sys.modules["app.core"] = core
sys.modules["app.core.config"] = cfg
spec.loader.exec_module(mod)
FSRS = mod.FSRS


def interval_curve(scheduler):
    """稳定性 S -> 调度间隔天数（rating=Good， elapsed=S， 已是成熟卡片）。"""
    curve = []
    for s in [1, 2, 4, 8, 16, 32, 64, 128]:
        r = scheduler.review(3, stability=float(s), difficulty=5.0,
                             elapsed_days=s, reps=5, lapses=0)
        curve.append({"stability_days": s, "scheduled_days": r.scheduled_days,
                      "new_stability": round(r.stability, 2)})
    return curve


def main():
    default = FSRS()
    # 目标保持率敏感度：0.8 / 0.9 / 0.95
    sensitivity = {}
    for retention in [0.8, 0.9, 0.95]:
        s = FSRS(request_retention=retention)
        sensitivity[str(retention)] = [
            {"stability_days": p["stability_days"], "scheduled_days": s.review(
                3, stability=float(p["stability_days"]), difficulty=5.0,
                elapsed_days=p["stability_days"], reps=5, lapses=0).scheduled_days}
            for p in interval_curve(default)
        ]

    out = {
        "method": "确定性评测：直接调用项目 FSRS-5 实现，读取调度间隔输出，无随机采样",
        "config": {"request_retention": 0.9, "maximum_interval": 36500,
                   "rating": "3 (Good)", "difficulty": 5.0},
        "default_interval_curve": interval_curve(default),
        "retention_sensitivity": sensitivity,
        "observation": (
            "在 request_retention=0.9 下，间隔 = round(S × (1/0.9 − 1)) ≈ round(S × 0.111)，"
            "且最小被 clamp 为 1 天。因此 S 需达到约 14 天间隔才会超过 1 天——"
            "表现为间隔增长非常保守。这是当前实现的真实行为，建议作为后续调参依据。"
        ),
    }
    path = os.path.join(ROOT, "results", "fsrs_sim.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print(json.dumps(out, ensure_ascii=False, indent=2))
    print("\nwritten:", path)


if __name__ == "__main__":
    main()

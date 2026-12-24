# -*- coding: utf-8 -*-
"""阶段 3：生成“短句 vs 连续描述”播报策略对照的小样本离线测试材料。

产出（results/speech_ab/）：
  audio/*.wav            TTS 合成的播报语音
  quiz_formA.html / quiz_formB.html   自包含的网页听测（本地打开，无需服务器）
  trials_A.json / trials_B.json       题目与真值
  results_template.csv  结果模板
用法：把网页发给被试，戴耳机本地打开，做完后点“下载结果”。
注意：本脚本只生成材料与流程，不产生真人数据；数据收集和统计需线下完成。
"""
from __future__ import annotations

import json
import random
import time
from pathlib import Path

import pyttsx3

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results/speech_ab"
AUDIO = OUT / "audio"
SEED = 20261215

SCENARIOS = [
    # (id, direction, metres)
    ("s01", "right", 6), ("s02", "left", 4), ("s03", "front", 3), ("s04", "right", 3),
    ("s05", "left", 5), ("s06", "front", 5), ("s07", "right", 4), ("s08", "left", 6),
    ("s09", "front", 4), ("s10", "right", 5), ("s11", "left", 3), ("s12", "front", 6),
]
SIDE = {"left": "左前方", "front": "正前方", "right": "右前方"}


def short_text(direction, metres):
    return f"目标在你{SIDE[direction]}，约{metres}米。"


def long_text(direction, metres):
    return (f"你的{SIDE[direction]}有一家店，招牌和门脸已经出现在画面里，"
            f"距离大约{metres}米，继续朝那个方向走就能到。")


TEXT_FUNCS = {"short": short_text, "long": long_text}


def synth_clips():
    AUDIO.mkdir(parents=True, exist_ok=True)
    clips = {}
    for strategy, fn in TEXT_FUNCS.items():
        for sid, direction, metres in SCENARIOS:
            text = fn(direction, metres)
            fname = f"{strategy}_{direction}_{metres}m.wav"
            path = AUDIO / fname
            if not path.exists() or path.stat().st_size < 2000:
                # pyttsx3 复用同一个 engine 连续 save_to_file 会卡住，这里每条语音重建 engine
                engine = pyttsx3.init()
                engine.setProperty("rate", 170)
                engine.save_to_file(text, str(path))
                engine.runAndWait()
                try:
                    engine.stop()
                except Exception:
                    pass
                del engine
                print("语音：", fname)
            clips[(strategy, sid)] = {"text": text, "audio": "audio/" + fname}
    return clips


def make_trials(clips, form):
    """form A：s01-s06 短句、s07-s12 长句；form B 反之。"""
    rows = []
    for n, (sid, direction, metres) in enumerate(SCENARIOS):
        if form == "A":
            strategy = "short" if n < 6 else "long"
        else:
            strategy = "long" if n < 6 else "short"
        rows.append({
            "scenario_id": sid, "strategy": strategy,
            "direction": direction, "metres": metres,
            "text": clips[(strategy, sid)]["text"],
            "audio": clips[(strategy, sid)]["audio"],
        })
    rng = random.Random(SEED + (0 if form == "A" else 1))
    rng.shuffle(rows)
    return rows


HTML_TEMPLATE = """<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<title>导盲语音播报理解小测（{form} 卷）</title>
<style>
 body {{ font-family: "Microsoft YaHei", sans-serif; max-width: 760px; margin: 24px auto; padding: 0 16px; color:#222; }}
 h1 {{ font-size: 22px; }}
 .card {{ border:1px solid #ddd; border-radius:10px; padding:18px; margin:16px 0; }}
 .row {{ margin:10px 0; }}
 label {{ margin-right:16px; }}
 input[type=number] {{ width:80px; padding:4px; }}
 select {{ padding:4px; }}
 button {{ padding:8px 18px; font-size:15px; border-radius:6px; border:1px solid #4a6fa5; background:#4a6fa5; color:#fff; cursor:pointer; }}
 button:disabled {{ opacity:.4; cursor:not-allowed; }}
 #bar {{ color:#666; font-size:13px; }}
 .ok {{ color:#1a7f37; }} .bad {{ color:#b42318; }}
 small {{ color:#666; }}
</style>
</head>
<body>
<h1>导盲语音播报理解小测（{form} 卷）</h1>
<p>请戴耳机，在安静环境完成。每题会播放一段语音，听完后请选择“目标相对你的方位”、填写“大约距离”，
并给理解难度打分（1=很容易，5=很费劲）。可以重听，但请尽量减少重听。</p>
<div class="card" id="intro">
  <p>共 {n} 题，预计 3–5 分钟。结果只用于本项目离线评估，不会上传。</p>
  <button id="start">开始</button>
</div>
<div class="card" id="quiz" style="display:none">
  <div id="bar"></div>
  <audio id="player" controls></audio>
  <div class="row">听完后请回答：</div>
  <div class="row">
    方位：<select id="dir">
      <option value="">请选择</option><option value="left">左前方</option>
      <option value="front">正前方</option><option value="right">右前方</option>
    </select>
  </div>
  <div class="row">距离（米）：<input id="dist" type="number" min="0" max="30" step="0.5"></div>
  <div class="row">理解难度：
    <select id="effort">
      <option value="">请选择</option>
      <option value="1">1 很容易</option><option value="2">2 比较容易</option>
      <option value="3">3 一般</option><option value="4">4 比较费劲</option>
      <option value="5">5 很费劲</option>
    </select>
  </div>
  <div class="row"><small id="hint">请先播放语音。</small></div>
  <button id="next" disabled>下一题</button>
</div>
<div class="card" id="done" style="display:none">
  <h2>完成</h2>
  <div id="summary"></div>
  <p><button id="download">下载结果 CSV</button></p>
  <p><small>请把下载的 CSV 发给项目组（文件名一般含 speech_ab_）。</small></p>
</div>
<script>
const TRIALS = __TRIALS__;
const FORM = "__FORM__";
let i = 0;
const rows = [];
const player = document.getElementById("player");
let played = false, replays = 0, playEndAt = 0;
const startBtn = document.getElementById("start");
const quiz = document.getElementById("quiz");
const done = document.getElementById("done");

function loadTrial() {{
  if (i >= TRIALS.length) {{ finish(); return; }}
  const t = TRIALS[i];
  played = false; replays = 0; playEndAt = 0;
  player.src = t.audio;
  player.load();
  document.getElementById("bar").textContent = `第 ${{i+1}} / ${{TRIALS.length}} 题`;
  document.getElementById("dir").value = "";
  document.getElementById("dist").value = "";
  document.getElementById("effort").value = "";
  document.getElementById("hint").textContent = "请先播放语音。";
  document.getElementById("next").disabled = true;
  player.onplay = () => {{ if (played) replays += 1; }};
  player.onended = () => {{
    played = true;
    playEndAt = performance.now();
    document.getElementById("hint").textContent = "已播放，可以回答或重听。";
    document.getElementById("next").disabled = false;
  }};
}}
startBtn.onclick = () => {{
  document.getElementById("intro").style.display = "none";
  quiz.style.display = "block";
  loadTrial();
}};
document.getElementById("next").onclick = () => {{
  const dir = document.getElementById("dir").value;
  const dist = document.getElementById("dist").value;
  const effort = document.getElementById("effort").value;
  if (!played) {{ alert("请先完整播放语音。"); return; }}
  if (!dir || dist === "" || !effort) {{ alert("请填写方位、距离和理解难度。"); return; }}
  const t = TRIALS[i];
  const rt = playEndAt ? Math.round(performance.now() - playEndAt) : -1;
  rows.push({{
    form: FORM, trial: i + 1, scenario_id: t.scenario_id, strategy: t.strategy,
    true_direction: t.direction, true_metres: t.metres,
    answer_direction: dir, answer_metres: Number(dist), effort: Number(effort),
    rt_ms: Math.max(0, rt), replays: replays
  }});
  i += 1;
  loadTrial();
}};
function finish() {{
  quiz.style.display = "none";
  done.style.display = "block";
  const byStrat = {{}};
  for (const r of rows) {{
    const s = byStrat[r.strategy] ||= {{n:0, dirOK:0, absErr:0, effort:0}};
    s.n += 1;
    if (r.answer_direction === r.true_direction) s.dirOK += 1;
    s.absErr += Math.abs(r.answer_metres - r.true_metres);
    s.effort += r.effort;
  }}
  let html = "<table border='1' cellpadding='4' style='border-collapse:collapse'>";
  html += "<tr><th>策略</th><th>题数</th><th>方位正确率</th><th>距离平均绝对误差(m)</th><th>平均难度(1-5)</th></tr>";
  for (const k of Object.keys(byStrat)) {{
    const s = byStrat[k];
    html += `<tr><td>${{k === "short" ? "短句" : "连续描述"}}</td><td>${{s.n}}</td><td>${{(100*s.dirOK/s.n).toFixed(0)}}%</td>` +
            `<td>${{(s.absErr/s.n).toFixed(2)}}</td><td>${{(s.effort/s.n).toFixed(2)}}</td></tr>`;
  }}
  html += "</table>";
  document.getElementById("summary").innerHTML = html;
  document.getElementById("download").onclick = () => {{
    const cols = ["form","trial","scenario_id","strategy","true_direction","true_metres",
                  "answer_direction","answer_metres","effort","rt_ms","replays"];
    let csv = "\\ufeff" + cols.join(",") + "\\n";
    for (const r of rows) csv += cols.map(c => JSON.stringify(r[c] ?? "")).join(",") + "\\n";
    const blob = new Blob([csv], {{type: "text/csv;charset=utf-8;"}});
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = `speech_ab_${{FORM}}.csv`;
    a.click();
  }};
}}
loadTrial;
</script>
</body>
</html>
"""


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    clips = synth_clips()
    for form in ("A", "B"):
        trials = make_trials(clips, form)
        (OUT / f"trials_{form}.json").write_text(json.dumps(trials, ensure_ascii=False, indent=2),
                                                encoding="utf-8")
        html = HTML_TEMPLATE.replace("__TRIALS__", json.dumps(trials, ensure_ascii=False))
        html = html.replace("__FORM__", form)
        # 注意：模板里的 f-string 双大括号已在模板中写成 {{ }}；这里再还原成单括号
        html = html.replace("{{", "{").replace("}}", "}")
        n = str(len(trials))
        html = html.replace("{form}", form).replace("{n}", n)
        (OUT / f"quiz_form{form}.html").write_text(html, encoding="utf-8")
        print("生成：", OUT / f"quiz_form{form}.html", "题目数", len(trials))
    with open(OUT / "results_template.csv", "w", encoding="utf-8-sig") as f:
        f.write("form,trial,scenario_id,strategy,true_direction,true_metres,"
                "answer_direction,answer_metres,effort,rt_ms,replays\n")


if __name__ == "__main__":
    main()

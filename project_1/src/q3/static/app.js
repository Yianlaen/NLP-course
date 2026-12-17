"use strict";
const byId = id => document.getElementById(id);
const examples = [
  ["大学一年级，学过比例，容易混淆条件概率里的分母。","理解条件概率，知道如何确定分母。"],
  ["会做高斯消元，正在学向量空间。","用秩判断三个向量是否线性无关，并说明理由。"],
  ["会求幂函数的导数，复合求导时容易漏乘。","用链式法则对复合函数求导，找出容易漏掉的一步。"]
];
const levels = {easy:"基础",medium:"进阶",hard:"挑战"};
const verdict = {correct:"正确",partial:"部分正确",incorrect:"需要订正",question:"答疑",hint:"提示"};
const offline = document.getElementById("offline-data");
let session = offline ? "demo" : localStorage.getItem("learner");
if (!session) {
  session = crypto.randomUUID().replaceAll("-", "");
  localStorage.setItem("learner", session);
}
let current, replay, live = false, index = -1, busy = false;
function node(tag, text, cls) {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  e.textContent = text;
  return e;
}
function showError(msg) {
  byId("error").hidden = !msg;
  byId("error").textContent = msg;
}
async function request(path, method="GET", body) {
  const result = await fetch(path, {method, headers:{"X-Learner":session,"Content-Type":"application/json"},
                                     body:body && JSON.stringify(body)});
  const data = await result.json();
  if (!result.ok) throw Error(typeof data.detail === "string" ? data.detail : "请检查输入后重试。");
  return data;
}
function fields(values) {
  [byId("background").value, byId("goal").value] = values;
}
function bubble(parent, title, text, type) {
  const div = node("div", "", "bubble "+type);
  div.append(node("strong", title), document.createTextNode(text));
  parent.append(div);
}
function render() {
  const playing = index >= 0;
  const state = playing ? replay[index] : current;
  const {item, memory, history} = state;
  document.body.classList.toggle("busy", busy);
  document.body.classList.toggle("focus", Boolean(item));
  byId("watch").setAttribute("aria-pressed", playing);
  byId("live").setAttribute("aria-pressed", !playing);
  byId("title").textContent = playing ? "从一次错答开始" : item ? "一步一步，讲清思路" : "今天想练什么？";
  byId("status").textContent = busy ? busy : playing ? "已录制的课堂 · 不调用 API" :
      live ? "实时辅导已就绪" : "离线模式 · 可查看课堂回放";
  byId("mode").textContent = playing ? "课堂回放" : item ? "当前练习" : "开始之前";
  byId("topic").textContent = item ? item.topic : "从一个困惑出发";
  byId("question").textContent = item ? item.question :
      "选一个学习目标，让老师按你的基础出一道题。答错后可以追问，也可以只要一个提示，自己再试一次。";
  byId("difficulty").textContent = item ? levels[item.level] : "";
  byId("notes").textContent = item?.notes.length ? "参考知识卡　"+item.notes.join(" · ") : "";
  byId("welcome").hidden = Boolean(item);
  byId("respond").hidden = playing || !item || item.finished;
  byId("next").hidden = playing || !live || !item?.finished;
  if (!live) byId("respond").hidden = true;
  byId("playback").hidden = !playing;
  byId("key").hidden = !item?.finished;
  byId("turns").replaceChildren();
  if (item) {
    for (const t of item.turns) {
      bubble(byId("turns"), "学生", t.student, "student");
      bubble(byId("turns"), "老师 · "+verdict[t.verdict], t.feedback, "tutor");
    }
    byId("turns").scrollTop = byId("turns").scrollHeight;
    if (item.finished) byId("key").replaceChildren(node("strong","参考答案　"+item.answer),
                                                  document.createTextNode(item.reasoning));
  }
  byId("correct").textContent = (memory.correct||0)+" / "+(memory.count||0);
  byId("level").textContent = levels[memory.next||"medium"];
  byId("recall").replaceChildren();
  for (const text of memory.observations||[]) byId("recall").append(node("p", text));
  if (!memory.observations?.length) byId("recall").append(node("p","作答后，这里会记下你已掌握的步骤和还需练习的地方。","empty"));
  byId("history").replaceChildren();
  for (const h of history.slice().reverse()) {
    const row = node("p", h.topic);
    row.append(node("span",verdict[h.verdict]));
    byId("history").append(row);
  }
  if (!history.length) byId("history").append(node("p","尚未提交解答。","empty"));
  for (const e of document.querySelectorAll("button, textarea, input")) e.disabled=Boolean(busy);
  for (const e of byId("profile").elements) e.disabled = Boolean(busy) || playing || !live;
  byId("start").disabled = Boolean(busy) || playing || !live;
  byId("start").textContent = playing ? "回放中" : item ? "按计划换题 →" : "出一道题 →";
  byId("forget").disabled = Boolean(busy) || playing;
  if (playing) {
    fields([state.profile.background,state.profile.goal]);
    document.querySelector('input[value="'+item.level+'"]').checked = true;
    byId("prev").disabled = index===0;
    byId("counter").textContent = (index+1)+" / "+replay.length;
    byId("forward").textContent = ["查看错答 →","查看提示 →","查看订正 →","看后续练习 →"][index]||"重新回放";
  }
}
async function send(body, status) {
  if (busy || index>=0) return;
  busy=status;
  render();
  showError("");
  try {
    current = await request("/api/study","POST",{...body,rev:current.rev});
    byId("response").value="";
    if (matchMedia("(max-width:735px)").matches) window.scrollTo({top:0,behavior:"smooth"});
  } catch (e) {showError(e.message);}
  finally {busy=false;render();}
}
byId("profile").onsubmit = e => {
  e.preventDefault();
  send({background:byId("background").value.trim(),goal:byId("goal").value.trim(),
        level:document.querySelector("input[name=level]:checked").value},"正在出题并独立验算…");
};
byId("ask").onclick = () => {
  const box = byId("response");
  if (!box.reportValidity() || !box.value.trim()) return;
  send({text:box.value.trim(),action:"question"},"老师正在解答你的疑问…");
};
byId("respond").onsubmit = e => {
  e.preventDefault();
  send({text:byId("response").value.trim(),action:"answer"},"老师正在检查你的思路…");
};
byId("solution").onclick = () => send({action:"reveal"},"正在打开解析…");
byId("hint").onclick = () => send({action:"hint",text:byId("response").value.trim()},"正在准备提示…");
byId("next").onclick = () => {
  document.querySelector('input[value="auto"]').checked=true;
  byId("profile").requestSubmit();
};
document.querySelectorAll("[data-example]").forEach(e=>e.onclick=()=>fields(examples[e.dataset.example]));
let draft;
byId("watch").onclick=byId("sample").onclick=()=>{
  if (index<0) draft=[byId("background").value,byId("goal").value,document.querySelector("input:checked").value];
  index=0;showError("");render();
};
byId("prev").onclick=()=>{index=Math.max(0,index-1);render();};
byId("forward").onclick=()=>{index=(index+1)%replay.length;render();};
byId("live").onclick=()=>{
  if (index<0) return;
  index=-1;
  fields(draft||examples[0]);
  document.querySelector('input[value="'+(draft?.[2]||"auto")+'"]').checked=true;
  showError("");render();
};
byId("forget").onclick=async()=>{
  if (!confirm("删除这台浏览器对应的学习记录？本机 API 提示词和费用日志会保留。")) return;
  try {await request("/api/state","DELETE");localStorage.removeItem("learner");location.reload();}
  catch(e){showError(e.message);}
};
async function boot() {
  for (const e of document.querySelectorAll("button")) e.disabled=true;
  if (offline) {
    replay=JSON.parse(offline.textContent);
    index=0;
    byId("forget").hidden=byId("live").hidden=true;
    document.querySelector(".disclosure").textContent="课堂回放使用模拟学生和真实 API 回复。订正答案由脚本填入。回放期间所有数据都在本机。";
    render();
    return;
  }
  replay=await (await fetch("/static/replay.json")).json();
  current=await request("/api/state");
  live=current.live;
  if (current.profile.goal) fields([current.profile.background,current.profile.goal]);
  if (!live) index=0;
  render();
}
boot().catch(e=>showError(e.message));

const $ = id => document.getElementById(id);
let data = null;

// build elements with textContent so resume text can never inject HTML
function el(tag, text, cls) {
  const e = document.createElement(tag);
  if (text !== undefined) e.textContent = text;
  if (cls) e.className = cls;
  return e;
}
function chips(parent, title, items, cls) {
  parent.append(el("h3", title));
  const box = el("div");
  if (!items.length) box.append(el("span", "None"));
  items.forEach(i => box.append(el("span", i, "chip " + (cls || ""))));
  parent.append(box);
}

function render(d) {
  const skillCount = Object.values(d.skills).flat().length;
  const cards = [["Resume quality", d.quality.score + "/100"], ["Skills found", skillCount], ["Words", d.stats.words]];
  if (d.match) cards.unshift(["Job match", d.match.score + "%"]);
  $("scores").replaceChildren(...cards.map(([label, value]) => {
    const c = el("div", undefined, "score"); c.append(el("b", value), el("span", label)); return c;
  }));

  const info = [["Name", d.name], ["Email", d.contacts.email], ["Phone", d.contacts.phone],
    ["LinkedIn", d.contacts.linkedin], ["GitHub", d.contacts.github],
    ["Experience (years stated)", d.experience_years], ["Education", d.education.join("\n")],
    ["Sections detected", d.sections.join(", ")]];
  $("details").replaceChildren(...info.flatMap(([k, v]) => {
    const dd = el("dd", v || "Not found"); dd.style.whiteSpace = "pre-line"; return [el("dt", k), dd];
  }));

  $("skills").replaceChildren();
  Object.entries(d.skills).forEach(([cat, list]) => chips($("skills"), cat, list));
  if (!skillCount) $("skills").textContent = "No skills from the dictionary were found.";

  $("matchcard").hidden = !d.match;
  $("match").replaceChildren();
  if (d.match) {
    const m = d.match;
    $("match").append(el("p", `Skill coverage: ${m.skill_coverage === null ? "n/a" : m.skill_coverage + "%"} · Keyword coverage: ${m.keyword_coverage}% · Cosine similarity: ${m.cosine_similarity}`));
    chips($("match"), "Matched skills", m.matched_skills, "good");
    chips($("match"), "Missing skills", m.missing_skills, "bad");
    chips($("match"), "Job keywords in your resume", m.matched_keywords, "good");
    chips($("match"), "Job keywords not in your resume", m.missing_keywords, "bad");
  }

  $("kw").replaceChildren(...d.keywords.map((k, i) => {
    const tr = el("tr");
    tr.append(el("td", i + 1), el("td", k.keyword));
    const score = el("td"), bar = el("span", undefined, "bar");
    bar.style.width = Math.max(4, k.score * 0.7) + "px";
    score.append(bar, document.createTextNode(k.score));
    tr.append(score, el("td", k.tfidf), el("td", k.textrank), el("td", k.rake), el("td", k.count));
    return tr;
  }));

  $("checks").replaceChildren(...d.quality.checks.map(c =>
    el("li", c.passed ? "✓ " + c.label : "✗ " + c.label + ": " + c.tip, c.passed ? "pass" : "fail")));
  $("raw").textContent = d.text;
  $("results").hidden = false;
  $("results").scrollIntoView({behavior: "smooth"});
}

$("form").addEventListener("submit", async e => {
  e.preventDefault();
  $("error").hidden = true; $("go").disabled = true; $("go").textContent = "Analyzing…";
  try {
    const res = await fetch("/api/analyze", {method: "POST", body: new FormData($("form"))});
    const body = await res.json();
    if (!res.ok) throw new Error(body.error);
    data = body; render(body);
  } catch (err) {
    $("error").textContent = err.message; $("error").hidden = false; $("results").hidden = true;
  } finally {
    $("go").disabled = false; $("go").textContent = "Analyze resume";
  }
});
$("form").addEventListener("reset", () => { $("results").hidden = true; $("error").hidden = true; $("topval").textContent = 20; });
$("top").addEventListener("input", e => $("topval").textContent = e.target.value);
$("sample").addEventListener("click", async () => {
  $("file").value = "";
  $("text").value = await (await fetch("/static/sample_resume.txt")).text();
  $("jd").value = await (await fetch("/static/sample_job.txt")).text();
});

function download(name, content, type) {
  const a = el("a");
  a.href = URL.createObjectURL(new Blob([content], {type})); a.download = name; a.click();
  URL.revokeObjectURL(a.href);
}
$("csv").addEventListener("click", () => {
  const rows = [["keyword", "score", "tfidf", "textrank", "rake", "count"],
    ...data.keywords.map(k => [k.keyword, k.score, k.tfidf, k.textrank, k.rake, k.count])];
  download("keywords.csv", rows.map(r => r.map(v => `"${v}"`).join(",")).join("\n"), "text/csv");
});
$("json").addEventListener("click", () => download("analysis.json", JSON.stringify(data, null, 2), "application/json"));

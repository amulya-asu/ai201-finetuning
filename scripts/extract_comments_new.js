/* ============================================================================
 * TakeMeter — Reddit comment extractor (NEW analysis-rich threads only)
 *
 * Same as extract_comments.js but only the 3 new [Research]/science threads,
 * and it writes to "reddit_comments_new.csv" so your existing data is untouched.
 *
 * RUN: open https://www.reddit.com (any page) → F12 → Console → paste → Enter.
 * ========================================================================== */

const THREAD_URLS = [
  "https://www.reddit.com/r/SkincareAddiction/comments/17uxrkb/research_a_warning_before_you_buy_the_medicube/",
  "https://www.reddit.com/r/SkincareAddiction/comments/1kmpxgh/why_is_using_clay_masks_daily_too_much_research/",
  "https://www.reddit.com/r/AsianBeauty/comments/5sva6b/discussion_the_science_and_cell_biology_of/",
].map(u => u.replace("old.reddit.com", "www.reddit.com"));

const MIN_WORDS = 8;
const REQUEST_DELAY_MS = 1500;
const OUT_NAME = "reddit_comments_new.csv";

const BOT_AUTHORS = new Set(["automoderator", "[deleted]", "remindmebot", "sneakpeekbot"]);
const LOW_EFFORT = /^(thanks?|thank you|same|lol+|this[.!]?|agreed|following|saving( this)?|rip|f|\^this|remindme.*)$/i;

function clean(body) {
  let t = body;
  t = t.replace(/!\[.*?\]\(.*?\)/g, " ");
  t = t.replace(/\[([^\]]+)\]\((https?:\/\/[^)]+)\)/g, "$1");
  t = t.replace(/https?:\/\/\S+/g, " ");
  t = t.replace(/\/?u\/[A-Za-z0-9_-]+/g, " ");
  t = t.replace(/\b[\w.+-]+@[\w-]+\.[\w.-]+\b/g, " ");
  t = t.replace(/[​-‍﻿]/g, "");
  t = t.replace(/\p{Extended_Pictographic}/gu, " ");
  t = t.replace(/[\u{1F3FB}-\u{1F3FF}\u{FE00}-\u{FE0F}]/gu, " "); // skin-tone + variation selectors
  t = t.replace(/&amp;/g, "&").replace(/&lt;/g, "<").replace(/&gt;/g, ">");
  t = t.replace(/[ \t]+/g, " ").replace(/\n{3,}/g, "\n\n").trim();
  return t;
}

function keep(author, raw, cleaned) {
  if (!cleaned) return false;
  if (["[deleted]", "[removed]"].includes(raw.trim())) return false;
  if (BOT_AUTHORS.has((author || "").toLowerCase())) return false;
  if (LOW_EFFORT.test(cleaned.trim())) return false;
  if (cleaned.split(/\s+/).length < MIN_WORDS) return false;
  return true;
}

function walk(node, out) {
  if (!node || !node.data) return;
  const d = node.data;
  if (node.kind === "t1") {
    const cleaned = clean(d.body || "");
    if (keep(d.author, d.body || "", cleaned)) out.push(cleaned);
  }
  const replies = d.replies;
  if (replies && replies.data && Array.isArray(replies.data.children)) {
    for (const child of replies.data.children) walk(child, out);
  }
}

function csvField(s) { return '"' + String(s).replace(/"/g, '""') + '"'; }
function download(name, text) {
  const blob = new Blob([text], { type: "text/csv;charset=utf-8;" });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = name;
  document.body.appendChild(a); a.click(); a.remove();
}
const sleep = (ms) => new Promise(r => setTimeout(r, ms));

(async () => {
  const all = [];
  for (const url of THREAD_URLS) {
    const jsonUrl = url.replace(/\/?$/, "") + ".json?limit=500&depth=20";
    try {
      const res = await fetch(jsonUrl, { headers: { Accept: "application/json" } });
      if (!res.ok) { console.warn("HTTP", res.status, "for", jsonUrl); await sleep(REQUEST_DELAY_MS); continue; }
      const data = await res.json();
      const before = all.length;
      for (const child of data[1].data.children) walk(child, all);
      console.log(`+${all.length - before} comments  <-  ${url.split("/comments/")[1].split("/")[0]}`);
    } catch (e) { console.warn("Failed:", jsonUrl, e.message); }
    await sleep(REQUEST_DELAY_MS);
  }
  const seen = new Set();
  const unique = all.filter(t => { const k = t.toLowerCase(); if (seen.has(k)) return false; seen.add(k); return true; });
  download(OUT_NAME, ["text,label,notes", ...unique.map(t => `${csvField(t)},,`)].join("\n"));
  console.log(`\nDONE. ${all.length} kept, ${unique.length} unique → ${OUT_NAME}`);
})();

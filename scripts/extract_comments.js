/* ============================================================================
 * TakeMeter — Reddit comment extractor (browser console version)
 *
 * HOW TO RUN:
 *   1. Open a Reddit tab in Chrome (any page on https://www.reddit.com).
 *      Running it from a reddit.com tab avoids cross-origin (CORS) blocking.
 *   2. Press F12 → "Console" tab.
 *   3. Paste this whole file, press Enter.
 *   4. Wait ~15-20s (it rate-limits politely). A file
 *      "reddit_comments.csv" downloads automatically.
 *
 * WHAT IT DOES:
 *   - Fetches each thread's public .json comment tree (no login/API key).
 *   - Walks every comment, including deep replies.
 *   - Stage-1 cleaning: drops [deleted]/[removed], bots/AutoModerator, empty
 *     and very short comments, bare one-liners. Removes usernames, links,
 *     image/markdown syntax, emojis, zero-width chars; collapses whitespace.
 *   - De-dupes identical bodies.
 *   - Outputs CSV columns: text,label,notes  (label/notes left blank for you).
 * ========================================================================== */

const THREAD_URLS = [
  "https://www.reddit.com/r/SkincareAddiction/comments/c1hrfz/misc_i_think_i_have_a_sheet_mask_addiction_have/",
  "https://www.reddit.com/r/AsianBeauty/comments/1pfo2g0/finally_finished_my_first_tub_of_daily_sheet_masks/",
  "https://www.reddit.com/r/AsianBeauty/comments/1tt9l44/do_sheet_masks_actually_do_anything/",
  "https://www.reddit.com/r/AsianBeauty/comments/11jme90/any_good_sheet_masks_for_acneprone_skin_that/",
  "https://www.reddit.com/r/AsianBeauty/comments/y02bnt/review_every_sheet_mask_ive_ever_tried_30/",
  "https://www.reddit.com/r/AsianBeauty/comments/q5a1ry/discussion_lets_talk_about_sheet_masks/",
  "https://www.reddit.com/r/AsianBeauty/comments/a5x216/do_sheet_masks_actually_work/",
  "https://www.reddit.com/r/AsianBeauty/comments/4ges89/anyone_else_feel_like_sheet_masks_arent_giving/",
];

const MIN_WORDS = 8;            // drop comments shorter than this (junk one-liners)
const REQUEST_DELAY_MS = 1500;  // politeness between requests

const BOT_AUTHORS = new Set(["automoderator", "[deleted]", "remindmebot", "sneakpeekbot"]);
const LOW_EFFORT = /^(thanks?|thank you|same|lol+|this[.!]?|agreed|following|saving( this)?|rip|f|\^this|remindme.*)$/i;

// ---- cleaning -------------------------------------------------------------
function clean(body) {
  let t = body;
  t = t.replace(/!\[.*?\]\(.*?\)/g, " ");              // markdown images
  t = t.replace(/\[([^\]]+)\]\((https?:\/\/[^)]+)\)/g, "$1"); // [text](url) -> text
  t = t.replace(/https?:\/\/\S+/g, " ");               // bare URLs
  t = t.replace(/\/?u\/[A-Za-z0-9_-]+/g, " ");         // u/username mentions (PII)
  t = t.replace(/\b[\w.+-]+@[\w-]+\.[\w.-]+\b/g, " "); // emails (PII)
  t = t.replace(/[​-‍﻿]/g, "");         // zero-width chars
  t = t.replace(/\p{Extended_Pictographic}/gu, " ");   // emojis
  t = t.replace(/[︀-️☀-➿]/g, " "); // symbols/variation selectors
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

// ---- recursive comment walk ----------------------------------------------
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

// ---- CSV helpers ----------------------------------------------------------
function csvField(s) { return '"' + String(s).replace(/"/g, '""') + '"'; }
function download(name, text) {
  const blob = new Blob([text], { type: "text/csv;charset=utf-8;" });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = name;
  document.body.appendChild(a); a.click(); a.remove();
}
const sleep = (ms) => new Promise(r => setTimeout(r, ms));

// ---- main -----------------------------------------------------------------
(async () => {
  const all = [];
  for (const url of THREAD_URLS) {
    const jsonUrl = url.replace(/\/?$/, "") + ".json?limit=500&depth=20";
    try {
      const res = await fetch(jsonUrl, { headers: { Accept: "application/json" } });
      if (!res.ok) { console.warn("HTTP", res.status, "for", jsonUrl); await sleep(REQUEST_DELAY_MS); continue; }
      const data = await res.json();
      const commentsListing = data[1];
      const before = all.length;
      for (const child of commentsListing.data.children) walk(child, all);
      console.log(`+${all.length - before} comments  <-  ${url.split("/comments/")[1].split("/")[0]}`);
    } catch (e) {
      console.warn("Failed:", jsonUrl, e.message);
    }
    await sleep(REQUEST_DELAY_MS);
  }

  // de-dupe identical bodies
  const seen = new Set();
  const unique = all.filter(t => { const k = t.toLowerCase(); if (seen.has(k)) return false; seen.add(k); return true; });

  const rows = ["text,label,notes", ...unique.map(t => `${csvField(t)},,`)];
  download("reddit_comments.csv", rows.join("\n"));
  console.log(`\nDONE. ${all.length} kept after filtering, ${unique.length} unique → reddit_comments.csv`);
})();

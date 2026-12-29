(function () {
  var T = {
    en: {
      nav_inbox: "Inbox", nav_sheet: "Sheet", nav_ledger: "Ledger", nav_exc: "Exceptions", nav_case: "Case study",
      kick: "Invoice inbox automation",
      h1: "An invoice arrives by email. It is parsed, checked, written to a sheet and posted to the books.",
      lede: "Eight real invoice emails are replayed through the same code that runs in production. Four of them carry a problem on purpose: a duplicate, an unknown vendor, arithmetic that does not add up, and a VAT rate that is not 14%. The problem is named, and the document is held instead of posted.",
      inbox_h: "The inbox", inbox_p: "Click an email to send it through the pipeline again. Duplicates are refused by the fingerprint, not by a person noticing.",
      empty: "Pick an email on the left, or upload an invoice of your own below.",
      upload_h: "Send your own invoice through it", upload_p: "A PDF, a .eml file, or plain invoice text. It goes through the identical parser, checks and ledger.",
      choose: "Choose a file", nofile: "no file chosen", paste_sum: "or paste invoice text", send: "Send it through",
      sheet_h: "The sheet", sheet_p: "One row per invoice, in the shape a spreadsheet expects.",
      ledger_h: "The ledger", ledger_p: "Double entry, in piastres. Every posted invoice is one journal entry with three lines.",
      exc_h: "Exceptions", exc_p: "What the pipeline refused to accept silently, and why.",
      runs_h: "Runs", runs_p: "Every email that came in, what happened to it, and when.",
      honest_h: "What is real here, and what is not",
      honest_1: "The invoices are invented, and so are the vendors. The eight emails are real .eml files with real PDF attachments, built by the script in this repo.",
      honest_2: "The parser, the checks, the sheet and the ledger are the production code, running against a hosted PostgreSQL database.",
      honest_3: "The inbox side is an IMAP poller (or any mail provider's webhook) posting to /api/ingest/upload. The demo replays files instead of reading a live mailbox, so no real mail account is involved.",
      honest_4: "The ledger is a working double-entry book, not a full accounting system: no period close, no bank reconciliation, no multi-currency. It is the piece that proves the automation posts correctly.",
      foot_built: "Built by",
      s_invoices: "invoices processed", s_posted: "posted to the ledger", s_vat: "VAT input recorded", s_exc: "open exceptions",
      p_parsed: "Parsed", p_checked: "Checked", p_sheet: "Sheet row", p_ledger: "Journal entry",
      posted: "Posted", held: "Held: the invoice does not add up", duplicate: "Refused: duplicate invoice", failed: "Refused: the document could not be read",
      no_journal: "No journal entry was written for this one.", lines: "lines", row: "row", account: "account",
      col_row: "Row", col_date: "Date", col_vendor: "Vendor", col_no: "Invoice", col_net: "Net", col_vat: "VAT", col_total: "Total", col_acc: "Account", col_status: "Status",
      col_account: "Account", col_debit: "Debit", col_credit: "Credit", col_when: "When", col_what: "What", col_detail: "Detail",
      balanced: "Debits equal credits", unbalanced: "The ledger does not balance",
      resolve: "Mark resolved", resolved: "resolved", open: "open", err: "Something went wrong"
    },
    ar: {
      nav_inbox: "الوارد", nav_sheet: "الشيت", nav_ledger: "الدفتر", nav_exc: "الاستثناءات", nav_case: "دراسة الحالة",
      kick: "أتمتة فواتير الوارد",
      h1: "الفاتورة تيجي على الإيميل، تتفكّ وتتراجع وتتكتب في الشيت وتترحّل على الدفاتر.",
      lede: "ثمانية إيميلات فواتير حقيقية بتعدي على نفس الكود اللي شغال في الإنتاج. أربعة منهم فيهم مشكلة مقصودة: فاتورة مكررة، ومورد مش مسجل، وحساب مش مظبوط، ونسبة ضريبة مش ١٤٪. المشكلة بتتسمى، والمستند بيتوقف بدل ما يترحّل.",
      inbox_h: "الوارد", inbox_p: "اضغط على أي إيميل يشغّل المسار تاني. التكرار بيترفض ببصمة الفاتورة، مش بانتباه حد.",
      empty: "اختار إيميل من الشمال، أو ارفع فاتورة من عندك تحت.",
      upload_h: "جرّب فاتورة من عندك", upload_p: "PDF أو ملف .eml أو نص فاتورة. بتعدي على نفس المحلل والفحوص والدفتر.",
      choose: "اختار ملف", nofile: "مفيش ملف", paste_sum: "أو الصق نص الفاتورة", send: "شغّلها",
      sheet_h: "الشيت", sheet_p: "صف لكل فاتورة، بالشكل اللي الشيت بيستقبله.",
      ledger_h: "الدفتر", ledger_p: "قيد مزدوج بالقروش. كل فاتورة مرحّلة = قيد واحد بتلات سطور.",
      exc_h: "الاستثناءات", exc_p: "اللي المسار رفض يقبله بالسكوت، وليه.",
      runs_h: "التشغيلات", runs_p: "كل إيميل وصل، حصل فيه إيه، وإمتى.",
      honest_h: "إيه الحقيقي هنا وإيه اللي مش حقيقي",
      honest_1: "الفواتير والموردين متخيّلين. الإيميلات الثمانية ملفات .eml حقيقية ومرفقاتها PDF حقيقية، ومولّدها سكربت في الريبو.",
      honest_2: "المحلل والفحوص والشيت والدفتر هو كود الإنتاج نفسه، شغال على قاعدة PostgreSQL مستضافة.",
      honest_3: "جهة الوارد سكربت IMAP (أو ويب هوك من أي مزود بريد) بيبعت على /api/ingest/upload. الديمو بيعيد تشغيل ملفات بدل ما يقرأ صندوق بريد حقيقي.",
      honest_4: "الدفتر دفتر قيد مزدوج شغال، مش نظام محاسبة كامل: مفيش إقفال فترة ولا مطابقة بنك ولا عملات متعددة. هو الجزء اللي يثبت إن الترحيل صحيح.",
      foot_built: "من عمل",
      s_invoices: "فاتورة اتعالجت", s_posted: "مرحّلة على الدفتر", s_vat: "ضريبة مشتريات مسجلة", s_exc: "استثناءات مفتوحة",
      p_parsed: "اتفكّت", p_checked: "اتراجعت", p_sheet: "صف في الشيت", p_ledger: "قيد في الدفتر",
      posted: "مرحّلة", held: "موقوفة: الفاتورة مش مظبوطة", duplicate: "مرفوضة: فاتورة مكررة", failed: "مرفوضة: المستند مش مقروء",
      no_journal: "مفيش قيد اتكتب للفاتورة دي.", lines: "سطر", row: "صف", account: "حساب",
      col_row: "صف", col_date: "التاريخ", col_vendor: "المورد", col_no: "الفاتورة", col_net: "الصافي", col_vat: "الضريبة", col_total: "الإجمالي", col_acc: "الحساب", col_status: "الحالة",
      col_account: "الحساب", col_debit: "مدين", col_credit: "دائن", col_when: "إمتى", col_what: "إيه", col_detail: "التفصيل",
      balanced: "المدين يساوي الدائن", unbalanced: "الدفتر مش متوازن",
      resolve: "اعتبرها اتحلّت", resolved: "اتحلّت", open: "مفتوحة", err: "حصل خطأ"
    }
  };
  var lang = "en";
  try { var s = localStorage.getItem("fatoura_lang"); if (s === "ar" || s === "en") lang = s; } catch (e) {}
  var q = new URLSearchParams(location.search).get("lang"); if (q === "ar" || q === "en") lang = q;
  function t(k) { return (T[lang] && T[lang][k]) || T.en[k] || k; }
  function money(c) { var n = (c || 0) / 100; return n.toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 }); }
  function el(tag, cls, text) { var n = document.createElement(tag); if (cls) n.className = cls; if (text != null) n.textContent = text; return n; }
  function api(path, opts) {
    return fetch(path, opts).then(function (r) { return r.json().then(function (j) { if (!r.ok) throw new Error(j.error || r.status); return j; }); });
  }

  function applyLang() {
    document.documentElement.lang = lang;
    document.documentElement.dir = lang === "ar" ? "rtl" : "ltr";
    document.querySelectorAll("[data-t]").forEach(function (n) { var k = n.getAttribute("data-t"); if (T[lang][k]) n.textContent = T[lang][k]; });
    document.getElementById("lang").textContent = lang === "ar" ? "English" : "العربية";
    document.querySelector("#ledger-note").textContent = t("ledger_p");
  }

  function renderStats(s) {
    var box = document.getElementById("stats");
    box.innerHTML = "";
    [[s.invoices, t("s_invoices")], [money(s.posted_total_cents), t("s_posted")],
     [money(s.posted_vat_cents), t("s_vat")], [s.open_exceptions, t("s_exc")]].forEach(function (p) {
      var d = el("div", "stat"); d.appendChild(el("b", null, p[0])); d.appendChild(el("span", null, p[1])); box.appendChild(d);
    });
  }

  function renderSamples(m) {
    var list = document.getElementById("mail-list");
    list.innerHTML = "";
    m.invoices.forEach(function (inv) {
      var li = el("li", "mail");
      li.appendChild(el("div", "from", inv.vendor));
      li.appendChild(el("div", "sub", inv.subject));
      var clean = inv.expect === "posted";
      li.appendChild(el("span", "tag " + (clean ? "clean" : "problem"), clean ? "clean invoice" : inv.expect.replace(/_/g, " ")));
      li.addEventListener("click", function () { runSample(inv.key, li); });
      list.appendChild(li);
    });
  }

  function runSample(key, node) {
    var box = document.getElementById("result");
    box.innerHTML = "";
    box.appendChild(el("p", "muted", "…"));
    api("/api/ingest/sample/" + encodeURIComponent(key), { method: "POST" })
      .then(function (d) { renderResult(d); refresh(); })
      .catch(function (e) { box.innerHTML = ""; box.appendChild(el("p", "muted", t("err") + ": " + e.message)); });
  }

  function renderResult(d) {
    var box = document.getElementById("result");
    box.innerHTML = "";
    var v = el("div", "verdict " + d.status, t(d.status) || d.status);
    box.appendChild(v);
    var detail = d.detail_view;
    var inv = detail && detail.invoice;
    var steps = el("div", "steps");
    if (inv) {
      var p1 = el("div", "step");
      p1.appendChild(el("h4", null, t("p_parsed")));
      p1.appendChild(el("p", null, inv.vendor + " · " + inv.invoice_no + " · " + inv.invoice_date + " · net " + money(inv.net_cents) + " + VAT " + money(inv.vat_cents) + " = " + money(inv.total_cents) + " EGP"));
      if (detail.lines.length) p1.appendChild(el("p", "muted", detail.lines.length + " " + t("lines") + ": " + detail.lines.map(function (l) { return l.description; }).join(", ")));
      steps.appendChild(p1);
    }
    var p2 = el("div", "step");
    p2.appendChild(el("h4", null, t("p_checked")));
    var ul = el("ul", "checks");
    (d.checks || []).forEach(function (c) {
      var li = el("li", c.ok ? "ok" : "bad");
      li.appendChild(el("span", "mark", c.ok ? "✓" : "✕"));
      li.appendChild(el("span", null, c.detail));
      ul.appendChild(li);
    });
    p2.appendChild(ul);
    steps.appendChild(p2);
    if (inv && d.status !== "duplicate") {
      var p3 = el("div", "step");
      p3.appendChild(el("h4", null, t("p_sheet")));
      p3.appendChild(el("p", null, "row for " + inv.vendor + ", account " + (inv.vendor ? "" : "") + money(inv.total_cents) + " EGP, status " + inv.status));
      steps.appendChild(p3);
    }
    if (detail && detail.journal && detail.journal.length) {
      var p4 = el("div", "step");
      p4.appendChild(el("h4", null, t("p_ledger") + " · " + detail.journal[0].entry_no));
      var tb = el("table");
      var hr = el("tr");
      [t("col_account"), t("col_debit"), t("col_credit")].forEach(function (h) { hr.appendChild(el("th", null, h)); });
      tb.appendChild(hr);
      detail.journal[0].lines.forEach(function (l) {
        var tr = el("tr");
        tr.appendChild(el("td", null, l.account_code + " · " + l.account_name));
        tr.appendChild(el("td", "num", l.debit_cents ? money(l.debit_cents) : ""));
        tr.appendChild(el("td", "num", l.credit_cents ? money(l.credit_cents) : ""));
        tb.appendChild(tr);
      });
      p4.appendChild(tb);
      steps.appendChild(p4);
    } else if (inv) {
      var p5 = el("div", "step");
      p5.appendChild(el("h4", null, t("p_ledger")));
      p5.appendChild(el("p", "muted", t("no_journal")));
      steps.appendChild(p5);
    }
    box.appendChild(steps);
  }

  function renderSheet(d) {
    var tb = document.getElementById("sheet-table");
    tb.innerHTML = "";
    var hr = el("tr");
    [t("col_row"), t("col_date"), t("col_vendor"), t("col_no"), t("col_net"), t("col_vat"), t("col_total"), t("col_acc"), t("col_status")].forEach(function (h) { hr.appendChild(el("th", null, h)); });
    tb.appendChild(hr);
    d.rows.forEach(function (r) {
      var tr = el("tr");
      tr.appendChild(el("td", null, r.row_no));
      tr.appendChild(el("td", null, r.entry_date));
      tr.appendChild(el("td", null, r.vendor));
      tr.appendChild(el("td", null, r.invoice_no));
      tr.appendChild(el("td", "num", money(r.net_cents)));
      tr.appendChild(el("td", "num", money(r.vat_cents)));
      tr.appendChild(el("td", "num", money(r.total_cents)));
      tr.appendChild(el("td", null, r.account_code));
      tr.appendChild(el("td", null, r.status));
      tb.appendChild(tr);
    });
  }

  function renderLedger(d) {
    var tb = document.getElementById("ledger-table");
    tb.innerHTML = "";
    var hr = el("tr");
    [t("col_account"), t("col_debit"), t("col_credit")].forEach(function (h) { hr.appendChild(el("th", null, h)); });
    tb.appendChild(hr);
    d.rows.forEach(function (r) {
      var tr = el("tr");
      tr.appendChild(el("td", null, r.account_code + " · " + r.account_name));
      tr.appendChild(el("td", "num", money(r.debit_cents)));
      tr.appendChild(el("td", "num", money(r.credit_cents)));
      tb.appendChild(tr);
    });
    var tr2 = el("tr");
    tr2.appendChild(el("th", null, d.balanced ? t("balanced") : t("unbalanced")));
    tr2.appendChild(el("th", "num", money(d.total_debit_cents)));
    tr2.appendChild(el("th", "num", money(d.total_credit_cents)));
    tb.appendChild(tr2);
  }

  function renderExceptions(d) {
    var list = document.getElementById("exc-list");
    list.innerHTML = "";
    if (!d.exceptions.length) { list.appendChild(el("li", "muted", "—")); return; }
    d.exceptions.forEach(function (x) {
      var li = el("li", "exc");
      li.appendChild(el("b", null, x.kind.replace(/_/g, " ") + " · "));
      li.appendChild(el("span", null, x.detail));
      li.appendChild(el("span", "tag", x.resolved ? t("resolved") : t("open")));
      if (!x.resolved) {
        var b = el("button", "btn", t("resolve"));
        b.style.marginInlineStart = "10px";
        b.addEventListener("click", function () {
          api("/api/exceptions/" + x.id + "/resolve", { method: "POST" }).then(refresh);
        });
        li.appendChild(b);
      }
      list.appendChild(li);
    });
  }

  function renderRuns(d) {
    var tb = document.getElementById("runs-table");
    tb.innerHTML = "";
    var hr = el("tr");
    [t("col_when"), t("col_what"), t("col_detail")].forEach(function (h) { hr.appendChild(el("th", null, h)); });
    tb.appendChild(hr);
    d.runs.forEach(function (r) {
      var tr = el("tr");
      tr.appendChild(el("td", null, (r.started_at || "").replace("T", " ").slice(0, 16)));
      tr.appendChild(el("td", null, (r.subject || r.source_ref || r.source) + " · " + r.status));
      tr.appendChild(el("td", null, r.detail || ""));
      tb.appendChild(tr);
    });
  }

  function refresh() {
    return Promise.all([api("/api/summary"), api("/api/sheet"), api("/api/ledger"), api("/api/exceptions"), api("/api/runs")])
      .then(function (r) { renderStats(r[0]); renderSheet(r[1]); renderLedger(r[2]); renderExceptions(r[3]); renderRuns(r[4]); });
  }

  document.getElementById("lang").addEventListener("click", function () {
    lang = lang === "ar" ? "en" : "ar";
    try { localStorage.setItem("fatoura_lang", lang); } catch (e) {}
    applyLang();
    refresh();
    api("/api/samples").then(renderSamples);
  });

  document.getElementById("file").addEventListener("change", function (e) {
    var f = e.target.files[0];
    document.getElementById("file-name").textContent = f ? f.name : t("nofile");
    if (!f) return;
    var fd = new FormData(); fd.append("file", f);
    var box = document.getElementById("result"); box.innerHTML = ""; box.appendChild(el("p", "muted", "…"));
    api("/api/ingest/upload", { method: "POST", body: fd })
      .then(function (d) { renderResult(d); refresh(); })
      .catch(function (err) { box.innerHTML = ""; box.appendChild(el("p", "muted", t("err") + ": " + err.message)); });
  });

  document.getElementById("send-text").addEventListener("click", function () {
    var text = document.getElementById("paste").value;
    if (!text.trim()) return;
    var box = document.getElementById("result"); box.innerHTML = ""; box.appendChild(el("p", "muted", "…"));
    api("/api/ingest/text", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ text: text }) })
      .then(function (d) { renderResult(d); refresh(); })
      .catch(function (err) { box.innerHTML = ""; box.appendChild(el("p", "muted", t("err") + ": " + err.message)); });
  });

  applyLang();
  api("/api/samples").then(renderSamples).catch(function () {});
  refresh().catch(function () {});
})();

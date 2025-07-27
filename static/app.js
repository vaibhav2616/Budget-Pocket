const el = {
  monthFilter: document.getElementById("month-filter"),
  clearMonthBtn: document.getElementById("clear-month-btn"),
  netBalance: document.getElementById("net-balance"),
  totalIncome: document.getElementById("total-income"),
  totalExpenses: document.getElementById("total-expenses"),
  txForm: document.getElementById("tx-form"),
  txType: document.getElementById("tx-type"),
  txAmount: document.getElementById("tx-amount"),
  txCategory: document.getElementById("tx-category"),
  txDate: document.getElementById("tx-date"),
  txNote: document.getElementById("tx-note"),
  formFeedback: document.getElementById("form-feedback"),
  breakdownChart: document.getElementById("breakdown-chart"),
  typeFilter: document.getElementById("type-filter"),
  txList: document.getElementById("tx-list"),
};

// Default date input to today's date
el.txDate.value = new Date().toISOString().slice(0, 10);

function formatMoney(value) {
  const num = Number(value);
  const formatted = Math.abs(num).toLocaleString("en-IN", {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  });
  return `${num < 0 ? "-" : ""}₹${formatted}`;
}

async function apiJson(url, options = {}) {
  const res = await fetch(url, options);
  const data = await res.json();
  if (!res.ok) {
    const detail = Array.isArray(data.detail)
      ? data.detail.map((d) => d.msg).join(", ")
      : data.detail || "Request error";
    throw new Error(detail);
  }
  return data;
}

function renderBreakdown(items) {
  el.breakdownChart.innerHTML = "";
  if (items.length === 0) {
    const p = document.createElement("p");
    p.className = "hint";
    p.textContent = "No expenses recorded for this range.";
    el.breakdownChart.appendChild(p);
    return;
  }

  for (const item of items) {
    const row = document.createElement("div");
    row.className = "bar-row";

    const meta = document.createElement("div");
    meta.className = "bar-meta";

    const label = document.createElement("span");
    label.textContent = item.category;

    const val = document.createElement("span");
    val.textContent = `${formatMoney(item.total)} (${item.percent}%)`;

    meta.append(label, val);

    const track = document.createElement("div");
    track.className = "bar-track";

    const fill = document.createElement("div");
    fill.className = "bar-fill";
    fill.style.width = `${Math.min(item.percent, 100)}%`;

    track.appendChild(fill);
    row.append(meta, track);
    el.breakdownChart.appendChild(row);
  }
}


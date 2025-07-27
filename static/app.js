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

function renderTransactions(items) {
  el.txList.innerHTML = "";
  if (items.length === 0) {
    const p = document.createElement("p");
    p.className = "hint";
    p.textContent = "No transactions match the selected filters.";
    el.txList.appendChild(p);
    return;
  }

  for (const tx of items) {
    const item = document.createElement("article");
    item.className = "tx-item";

    const left = document.createElement("div");
    left.className = "tx-left";

    const title = document.createElement("span");
    title.className = "tx-title";
    title.textContent = tx.category;

    const meta = document.createElement("span");
    meta.className = "tx-meta";
    meta.textContent = tx.note ? `${tx.tx_date} • ${tx.note}` : tx.tx_date;

    left.append(title, meta);

    const right = document.createElement("div");
    right.className = "tx-right";

    const amt = document.createElement("span");
    amt.className = `tx-amount ${tx.tx_type}`;
    amt.textContent = `${tx.tx_type === "income" ? "+" : "-"}${formatMoney(tx.amount)}`;

    const delBtn = document.createElement("button");
    delBtn.type = "button";
    delBtn.className = "btn btn-danger";
    delBtn.textContent = "Delete";
    delBtn.addEventListener("click", async () => {
      await apiJson(`/api/transactions/${tx.id}`, { method: "DELETE" });
      await refreshAll();
    });

    right.append(amt, delBtn);
    item.append(left, right);
    el.txList.appendChild(item);
  }
}

async function refreshAll() {
  const month = el.monthFilter.value;
  const txType = el.typeFilter.value;

  const summaryParams = new URLSearchParams();
  if (month) summaryParams.set("month", month);

  const txParams = new URLSearchParams();
  if (month) txParams.set("month", month);
  if (txType) txParams.set("tx_type", txType);

  const [summary, txData] = await Promise.all([
    apiJson(`/api/summary${summaryParams.toString() ? `?${summaryParams}` : ""}`),
    apiJson(`/api/transactions${txParams.toString() ? `?${txParams}` : ""}`),
  ]);

  el.netBalance.textContent = formatMoney(summary.net_balance);
  el.totalIncome.textContent = formatMoney(summary.total_income);
  el.totalExpenses.textContent = formatMoney(summary.total_expenses);
  renderBreakdown(summary.expense_by_category);
  renderTransactions(txData.transactions);
}

el.txForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  el.formFeedback.textContent = "";
  el.formFeedback.className = "feedback";

  try {
    await apiJson("/api/transactions", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        tx_type: el.txType.value,
        category: el.txCategory.value,
        amount: Number(el.txAmount.value),
        note: el.txNote.value,
        tx_date: el.txDate.value,
      }),
    });
    el.txAmount.value = "";
    el.txCategory.value = "";
    el.txNote.value = "";
    el.formFeedback.textContent = "Transaction saved!";
    el.formFeedback.classList.add("ok");
    await refreshAll();
  } catch (err) {
    el.formFeedback.textContent = err.message;
    el.formFeedback.classList.add("error");
  }
});

el.monthFilter.addEventListener("change", refreshAll);
el.typeFilter.addEventListener("change", refreshAll);
el.clearMonthBtn.addEventListener("click", () => {
  el.monthFilter.value = "";
  refreshAll();
});

refreshAll();

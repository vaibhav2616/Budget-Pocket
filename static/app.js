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


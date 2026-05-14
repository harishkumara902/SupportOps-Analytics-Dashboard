const palette = {
  cyan: "#2dd4bf",
  blue: "#60a5fa",
  amber: "#f59e0b",
  rose: "#fb7185",
  emerald: "#34d399",
  violet: "#a78bfa",
  slate: "#94a3b8"
};

Chart.defaults.color = "#cbd5e1";
Chart.defaults.borderColor = "rgba(51, 65, 85, 0.75)";
Chart.defaults.font.family = "Inter, ui-sans-serif, system-ui";
Chart.defaults.plugins.tooltip.backgroundColor = "#020617";
Chart.defaults.plugins.tooltip.borderColor = "#334155";
Chart.defaults.plugins.tooltip.borderWidth = 1;
Chart.defaults.plugins.tooltip.padding = 12;

async function fetchData(name) {
  const response = await fetch(`/api/${name}`);
  if (!response.ok) throw new Error(`Failed to load ${name}`);
  return response.json();
}

function node(id) {
  return document.getElementById(id);
}

function chart(id, config) {
  const element = node(id);
  if (!element) return;
  new Chart(element, {
    ...config,
    options: {
      maintainAspectRatio: true,
      responsive: true,
      plugins: {
        legend: { position: "bottom", labels: { boxWidth: 10, boxHeight: 10, usePointStyle: true } },
        ...(config.options?.plugins || {})
      },
      scales: config.type === "doughnut" ? undefined : {
        x: { grid: { display: false }, ticks: { color: "#94a3b8" }, ...(config.options?.scales?.x || {}) },
        y: { beginAtZero: true, ticks: { color: "#94a3b8" }, grid: { color: "rgba(51, 65, 85, 0.55)" }, ...(config.options?.scales?.y || {}) }
      },
      ...(config.options || {})
    }
  });
}

function compact(value, size = 18) {
  return value && value.length > size ? `${value.slice(0, size - 1)}...` : value;
}

async function dashboardCharts() {
  const [trends, departments, channels, predictions] = await Promise.all([
    fetchData("monthly_trends"),
    fetchData("ticket_summary"),
    fetchData("channel_analysis"),
    fetchData("sla-predictions")
  ]);

  chart("trendChart", {
    type: "line",
    data: {
      labels: trends.map(row => row.month),
      datasets: [
        { label: "Created", data: trends.map(row => row.created_tickets), borderColor: palette.blue, backgroundColor: "rgba(96, 165, 250, 0.12)", fill: true, tension: 0.35, pointRadius: 0 },
        { label: "Resolved", data: trends.map(row => row.resolved_tickets), borderColor: palette.cyan, backgroundColor: "rgba(45, 212, 191, 0.08)", fill: true, tension: 0.35, pointRadius: 0 },
        { label: "SLA Breaches", data: trends.map(row => row.sla_breaches), borderColor: palette.rose, borderDash: [5, 5], backgroundColor: "transparent", tension: 0.35, pointRadius: 0 },
        { label: "Escalations", data: trends.map(row => row.escalations), borderColor: palette.amber, backgroundColor: "transparent", tension: 0.35, pointRadius: 0 }
      ]
    }
  });

  chart("departmentChart", {
    type: "bar",
    data: {
      labels: departments.map(row => compact(row.department)),
      datasets: [
        { label: "Ticket Volume", data: departments.map(row => row.ticket_count), backgroundColor: "rgba(96, 165, 250, 0.82)", borderRadius: 8 },
        { label: "SLA Breaches", data: departments.map(row => row.sla_breaches), backgroundColor: "rgba(251, 113, 133, 0.82)", borderRadius: 8 }
      ]
    }
  });

  chart("channelChart", {
    type: "doughnut",
    data: {
      labels: channels.map(row => row.channel),
      datasets: [{ data: channels.map(row => row.ticket_count), backgroundColor: [palette.cyan, palette.blue, palette.amber, palette.violet, palette.emerald], borderColor: "#0f172a", borderWidth: 4 }]
    },
    options: { cutout: "68%" }
  });

  chart("predictionChart", {
    type: "bar",
    data: {
      labels: predictions.predictions.slice(0, 8).map(row => `#${row.ticket_id}`),
      datasets: [{ label: "Predicted Breach Risk %", data: predictions.predictions.slice(0, 8).map(row => row.risk_score), backgroundColor: "rgba(251, 113, 133, 0.82)", borderRadius: 8 }]
    }
  });
}

async function escalationCharts() {
  const data = await fetchData("escalation_analysis");
  const byDepartment = {};
  data.forEach(row => {
    byDepartment[row.department] = (byDepartment[row.department] || 0) + row.escalation_count;
  });
  chart("escalationChart", {
    type: "bar",
    data: {
      labels: Object.keys(byDepartment),
      datasets: [{ label: "Escalations", data: Object.values(byDepartment), backgroundColor: "rgba(245, 158, 11, 0.85)", borderRadius: 8 }]
    },
    options: { indexAxis: "y", plugins: { legend: { display: false } } }
  });
}

async function analyticsCharts() {
  const [sla, regions, products, priorities, channels, sentiment] = await Promise.all([
    fetchData("sla_analysis"),
    fetchData("region_analytics"),
    fetchData("product_analytics"),
    fetchData("priority_analysis"),
    fetchData("channel_analysis"),
    fetchData("sentiment")
  ]);

  chart("slaChart", {
    type: "bar",
    data: {
      labels: sla.map(row => row.priority),
      datasets: [
        { label: "Tickets", data: sla.map(row => row.ticket_count), backgroundColor: "rgba(96, 165, 250, 0.75)", borderRadius: 8 },
        { label: "Breach %", data: sla.map(row => row.breach_pct), backgroundColor: "rgba(251, 113, 133, 0.85)", borderRadius: 8 },
        { label: "Avg Resolution Hours", data: sla.map(row => row.avg_resolution_hours), backgroundColor: "rgba(45, 212, 191, 0.75)", borderRadius: 8 }
      ]
    }
  });

  chart("regionChart", {
    type: "bar",
    data: {
      labels: regions.map(row => row.region),
      datasets: [
        { label: "Tickets", data: regions.map(row => row.ticket_count), backgroundColor: "rgba(45, 212, 191, 0.8)", borderRadius: 8 },
        { label: "Avg NPS", data: regions.map(row => row.avg_nps), backgroundColor: "rgba(245, 158, 11, 0.8)", borderRadius: 8 },
        { label: "Avg CSAT", data: regions.map(row => row.avg_csat), backgroundColor: "rgba(52, 211, 153, 0.8)", borderRadius: 8 }
      ]
    }
  });

  chart("productChart", {
    type: "bar",
    data: {
      labels: products.map(row => compact(row.product, 17)),
      datasets: [
        { label: "Tickets", data: products.map(row => row.ticket_count), backgroundColor: "rgba(96, 165, 250, 0.78)", borderRadius: 8 },
        { label: "Urgent Tickets", data: products.map(row => row.urgent_tickets), backgroundColor: "rgba(251, 113, 133, 0.82)", borderRadius: 8 },
        { label: "SLA Breach %", data: products.map(row => row.sla_breach_pct), backgroundColor: "rgba(245, 158, 11, 0.78)", borderRadius: 8 }
      ]
    }
  });

  const priorityLabels = [...new Set(priorities.map(row => row.priority))];
  const statuses = [...new Set(priorities.map(row => row.status))];
  chart("priorityStackChart", {
    type: "bar",
    data: {
      labels: priorityLabels,
      datasets: statuses.map((status, index) => ({
        label: status,
        data: priorityLabels.map(priority => {
          const match = priorities.find(row => row.priority === priority && row.status === status);
          return match ? match.ticket_count : 0;
        }),
        backgroundColor: [palette.blue, palette.cyan, palette.amber, palette.emerald, palette.violet][index % 5],
        borderRadius: 5
      }))
    },
    options: { scales: { x: { stacked: true }, y: { stacked: true } } }
  });

  chart("channelEfficiencyChart", {
    type: "bar",
    data: {
      labels: channels.map(row => row.channel),
      datasets: [
        { label: "Avg Resolution Hours", data: channels.map(row => row.avg_resolution_hours), backgroundColor: "rgba(96, 165, 250, 0.82)", borderRadius: 8 },
        { label: "SLA Breach %", data: channels.map(row => row.sla_breach_pct), backgroundColor: "rgba(251, 113, 133, 0.82)", borderRadius: 8 }
      ]
    }
  });

  chart("sentimentChart", {
    type: "doughnut",
    data: {
      labels: sentiment.summary.map(row => row.sentiment),
      datasets: [{ data: sentiment.summary.map(row => row.count), backgroundColor: [palette.emerald, palette.slate, palette.rose], borderColor: "#0f172a", borderWidth: 4 }]
    },
    options: { cutout: "64%" }
  });
}

document.addEventListener("DOMContentLoaded", () => {
  if (node("trendChart") || node("departmentChart") || node("channelChart")) dashboardCharts().catch(console.error);
  if (node("escalationChart")) escalationCharts().catch(console.error);
  if (node("slaChart") || node("regionChart") || node("productChart") || node("priorityStackChart")) analyticsCharts().catch(console.error);
  setupChatbot();
  setupRealtime();
});

function addChatMessage(text, align = "left") {
  const box = node("chatMessages");
  if (!box) return;
  const item = document.createElement("div");
  item.className = align === "right"
    ? "ml-10 rounded-xl bg-cyan-300 p-3 text-sm font-semibold text-slate-950"
    : "mr-10 rounded-xl bg-slate-900 p-3 text-sm text-slate-300";
  item.textContent = text;
  box.appendChild(item);
  box.scrollTop = box.scrollHeight;
}

function setupChatbot() {
  const toggle = node("chatbotToggle");
  const body = node("chatbotBody");
  const form = node("chatForm");
  const input = node("chatInput");
  if (!toggle || !body || !form || !input) return;
  toggle.addEventListener("click", () => body.classList.toggle("hidden"));
  form.addEventListener("submit", async event => {
    event.preventDefault();
    const message = input.value.trim();
    if (!message) return;
    input.value = "";
    addChatMessage(message, "right");
    const response = await fetch("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message })
    });
    const data = await response.json();
    addChatMessage(data.answer || "I could not answer that yet.");
  });
}

function setupRealtime() {
  const badge = node("liveBadge");
  const timer = node("refreshTimer");
  if (!badge && !timer) return;
  let seconds = 30;
  async function refresh() {
    try {
      const data = await fetchData("realtime");
      if (badge) badge.textContent = `Live · ${data.urgent_open} urgent`;
      if (timer) timer.textContent = `Updated · ${new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}`;
    } catch (error) {
      if (timer) timer.textContent = "Offline";
    }
  }
  refresh();
  setInterval(() => {
    seconds -= 1;
    if (seconds <= 0) {
      seconds = 30;
      refresh();
    } else if (timer) {
      timer.textContent = `Refresh in ${seconds}s`;
    }
  }, 1000);
}

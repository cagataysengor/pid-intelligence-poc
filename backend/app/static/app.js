const fileInput = document.querySelector("#fileInput");
const analyzeButton = document.querySelector("#analyzeButton");
const sampleSelect = document.querySelector("#sampleSelect");
const statusLabel = document.querySelector("#status");
const fileName = document.querySelector("#fileName");
const preview = document.querySelector("#preview");
const overlay = document.querySelector("#overlay");
const elementsEl = document.querySelector("#elements");
const elementCount = document.querySelector("#elementCount");
const detectorSource = document.querySelector("#detectorSource");
const edgeCount = document.querySelector("#edgeCount");
const graphEl = document.querySelector("#graph");
const codeEl = document.querySelector("#code");
const verdictEl = document.querySelector("#verdict");
const jsonOutput = document.querySelector("#jsonOutput");
const jsonStatus = document.querySelector("#jsonStatus");
const validationOutput = document.querySelector("#validationOutput");
const validationStatus = document.querySelector("#validationStatus");
const copyJsonButton = document.querySelector("#copyJsonButton");
const downloadJsonButton = document.querySelector("#downloadJsonButton");
const copyCodeButton = document.querySelector("#copyCodeButton");
const downloadCodeButton = document.querySelector("#downloadCodeButton");
const toggleCodeButton = document.querySelector("#toggleCodeButton");
const toggleJsonButton = document.querySelector("#toggleJsonButton");
const codeBody = document.querySelector("#codeBody");
const jsonBody = document.querySelector("#jsonBody");

let selectedFile = null;
let latestResult = null;

fileInput.addEventListener("change", () => {
  const [file] = fileInput.files;
  if (file) setSelectedFile(file);
});

sampleSelect.addEventListener("change", async () => {
  await selectSample(sampleSelect.value);
});

analyzeButton.addEventListener("click", async () => {
  if (selectedFile) await analyze(selectedFile);
});

copyJsonButton.addEventListener("click", async () => {
  if (!latestResult) return;
  await copyText(JSON.stringify(buildExportModel(latestResult), null, 2));
});

downloadJsonButton.addEventListener("click", () => {
  if (!latestResult) return;
  downloadText("pid-simulation-model.json", JSON.stringify(buildExportModel(latestResult), null, 2));
});

copyCodeButton.addEventListener("click", async () => {
  if (!latestResult) return;
  await copyText(latestResult.simulation_code);
});

downloadCodeButton.addEventListener("click", () => {
  if (!latestResult) return;
  downloadText("simulation_model.py", latestResult.simulation_code);
});

toggleCodeButton.addEventListener("click", () => {
  togglePanelBody(codeBody, toggleCodeButton);
});

toggleJsonButton.addEventListener("click", () => {
  togglePanelBody(jsonBody, toggleJsonButton);
});

selectSample(sampleSelect.value);

async function selectSample(sampleKey) {
  try {
    setStatus("Loading sample");
    const file = await loadSampleImage(sampleKey);
    setSelectedFile(file);
  } catch (error) {
    setStatus("Error");
    elementsEl.className = "list empty";
    elementsEl.textContent = error.message;
  }
}

function setSelectedFile(file) {
  selectedFile = file;
  fileName.textContent = file.name;
  analyzeButton.disabled = false;

  const url = URL.createObjectURL(file);
  preview.src = url;
  preview.style.display = "block";
  overlay.innerHTML = "";
  latestResult = null;
  setExportEnabled(false);
  jsonOutput.textContent = "Run analysis to generate model JSON.";
  jsonStatus.textContent = "No model";
  validationOutput.className = "validation-output empty";
  validationOutput.textContent = "Run analysis to validate the graph.";
  validationStatus.textContent = "Not run";
  detectorSource.textContent = "Detector: idle";
  setStatus("Ready");
}

async function analyze(file) {
  setStatus("Analyzing");
  analyzeButton.disabled = true;

  const form = new FormData();
  form.append("file", file);

  try {
    const response = await fetch("/api/v1/analyze", {
      method: "POST",
      body: form,
    });

    if (!response.ok) {
      const error = await response.json();
      throw new Error(error.detail || "Analysis failed");
    }

    const result = await response.json();
    latestResult = result;
    renderResult(result);
    setExportEnabled(true);
    setStatus("Complete");
  } catch (error) {
    setStatus("Error");
    elementsEl.className = "list empty";
    elementsEl.textContent = error.message;
  } finally {
    analyzeButton.disabled = false;
  }
}

function renderResult(result) {
  renderElements(result.detected.elements);
  detectorSource.textContent = `Detector: ${result.detected.detection_source}`;
  renderOverlay(result.detected);
  renderGraph(result.graph);
  codeEl.textContent = result.simulation_code;
  verdictEl.textContent = result.agent_review.verdict;
  jsonOutput.textContent = JSON.stringify(buildExportModel(result), null, 2);
  jsonStatus.textContent = `${result.graph.nodes.length} nodes`;
  renderValidation(result);
}

function renderValidation(result) {
  validationStatus.textContent = result.validation.is_valid ? "Valid" : "Needs review";
  validationOutput.className = "validation-output";
  validationOutput.innerHTML = "";

  const graphGroup = document.createElement("div");
  graphGroup.className = "validation-group";
  graphGroup.appendChild(row("Graph", result.validation.is_valid ? "Topology checks passed" : humanizeWarnings(result.validation.warnings)));
  graphGroup.appendChild(row("Unconnected", result.validation.orphan_nodes.join(", ") || "None"));
  graphGroup.appendChild(row("Adapter Schema", result.simulation_tool_result.messages.join("; ")));
  validationOutput.appendChild(graphGroup);

  const agentGroup = document.createElement("div");
  agentGroup.className = "validation-group";
  for (const step of result.agent_review.steps) {
    agentGroup.appendChild(row(titleCase(step.name), `${step.status}: ${step.detail}`));
  }
  validationOutput.appendChild(agentGroup);
}

function row(label, value) {
  const element = document.createElement("div");
  element.className = "validation-row";
  element.innerHTML = `<strong>${escapeHtml(label)}</strong><span>${escapeHtml(value)}</span>`;
  return element;
}

function renderOverlay(detected) {
  overlay.innerHTML = "";
  const imageWidth = detected.image_width || preview.naturalWidth;
  const imageHeight = detected.image_height || preview.naturalHeight;
  if (!imageWidth || !imageHeight) return;

  const scaleX = preview.clientWidth / imageWidth;
  const scaleY = preview.clientHeight / imageHeight;

  for (const element of detected.elements) {
    const box = document.createElement("div");
    box.className = "box";
    box.style.left = `${element.bbox.x * scaleX}px`;
    box.style.top = `${element.bbox.y * scaleY}px`;
    box.style.width = `${element.bbox.width * scaleX}px`;
    box.style.height = `${element.bbox.height * scaleY}px`;

    const label = document.createElement("span");
    label.textContent = `${element.id} ${element.kind}`;
    box.appendChild(label);
    overlay.appendChild(box);
  }
}

function renderElements(elements) {
  elementCount.textContent = String(elements.length);
  elementsEl.className = "list";
  elementsEl.innerHTML = "";

  for (const element of elements) {
    const item = document.createElement("div");
    item.className = "item";
    item.innerHTML = `
      <span class="badge">${escapeHtml(element.kind)}</span>
      <div>
        <strong>${escapeHtml(element.id)}</strong>
        <div>${escapeHtml(element.label)}</div>
      </div>
      <span class="confidence">${Math.round(element.confidence * 100)}%</span>
    `;
    elementsEl.appendChild(item);
  }
}

function renderGraph(graph) {
  edgeCount.textContent = `${graph.edges.length} edges`;
  const layout = layoutGraph(graph);
  const positions = layout.positions;
  graphEl.setAttribute("viewBox", `0 0 ${layout.width} ${layout.height}`);

  graphEl.innerHTML = `
    <defs>
      <marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
        <path d="M 0 0 L 10 5 L 0 10 z" fill="#6b7c93"></path>
      </marker>
    </defs>
  `;

  for (const edge of graph.edges) {
    const source = positions[edge.source];
    const target = positions[edge.target];
    if (!source || !target) continue;

    const path = svg("path", {
      class: `edge ${edge.kind}`,
      d: routedPath(source, target),
    });
    graphEl.appendChild(path);

    const midpoint = edgeMidpoint(source, target);
    const labelWidth = Math.max(edge.kind.length * 7 + 18, 48);
    graphEl.appendChild(
      svg("rect", {
        class: "edge-label-bg",
        x: midpoint.x - labelWidth / 2,
        y: midpoint.y - 12,
        width: labelWidth,
        height: 20,
        rx: 10,
      }),
    );
    const label = svg("text", {
      class: "edge-label",
      x: midpoint.x,
      y: midpoint.y + 2,
    });
    label.textContent = edge.kind;
    graphEl.appendChild(label);
  }

  for (const node of graph.nodes) {
    const position = positions[node.id];
    const group = svg("g", { class: `node ${cssClass(node.kind)}` });
    group.appendChild(
      svg("rect", {
        class: "node-card",
        x: position.x - 58,
        y: position.y - 34,
        width: 116,
        height: 68,
        rx: 8,
      }),
    );

    const chipWidth = Math.min(Math.max(node.kind.length * 7 + 16, 44), 96);
    group.appendChild(
      svg("rect", {
        class: "node-chip",
        x: position.x - chipWidth / 2,
        y: position.y + 11,
        width: chipWidth,
        height: 17,
        rx: 8,
      }),
    );

    const id = svg("text", { class: "node-title", x: position.x, y: position.y - 8, "text-anchor": "middle" });
    id.textContent = node.id;
    const kind = svg("text", { class: "node-chip-text", x: position.x, y: position.y + 23, "text-anchor": "middle" });
    kind.textContent = node.kind;
    group.appendChild(id);
    group.appendChild(kind);
    graphEl.appendChild(group);
  }
}

function layoutGraph(graph) {
  const nodeMap = new Map(graph.nodes.map((node) => [node.id, node]));
  const incoming = new Map(graph.nodes.map((node) => [node.id, 0]));
  const outgoing = new Map(graph.nodes.map((node) => [node.id, []]));

  for (const edge of graph.edges) {
    if (!nodeMap.has(edge.source) || !nodeMap.has(edge.target)) continue;
    incoming.set(edge.target, (incoming.get(edge.target) || 0) + 1);
    outgoing.get(edge.source).push(edge.target);
  }

  const queue = graph.nodes
    .filter((node) => (incoming.get(node.id) || 0) === 0)
    .map((node) => node.id);
  if (!queue.length && graph.nodes.length) queue.push(graph.nodes[0].id);

  const levels = new Map();
  for (const id of queue) levels.set(id, 0);

  while (queue.length) {
    const current = queue.shift();
    const currentLevel = levels.get(current) || 0;
    for (const target of outgoing.get(current) || []) {
      const nextLevel = Math.max(levels.get(target) ?? 0, currentLevel + 1);
      if (!levels.has(target) || nextLevel > levels.get(target)) {
        levels.set(target, nextLevel);
        queue.push(target);
      }
    }
  }

  for (const node of graph.nodes) {
    if (!levels.has(node.id)) levels.set(node.id, 0);
  }

  const columns = new Map();
  for (const node of graph.nodes) {
    const level = levels.get(node.id) || 0;
    if (!columns.has(level)) columns.set(level, []);
    columns.get(level).push(node);
  }

  const sortedLevels = Array.from(columns.keys()).sort((a, b) => a - b);
  const columnGap = 170;
  const rowGap = 120;
  const marginX = 90;
  const marginY = 80;
  const positions = {};
  let maxRows = 1;

  for (const level of sortedLevels) {
    const column = columns.get(level).sort((a, b) => kindRank(a.kind) - kindRank(b.kind) || a.id.localeCompare(b.id));
    maxRows = Math.max(maxRows, column.length);
    column.forEach((node, row) => {
      positions[node.id] = {
        x: marginX + level * columnGap,
        y: marginY + row * rowGap,
      };
    });
  }

  const width = Math.max(900, marginX * 2 + (sortedLevels.length - 1) * columnGap);
  const height = Math.max(430, marginY * 2 + (maxRows - 1) * rowGap);
  return { positions, width, height };
}

function routedPath(source, target) {
  const dx = target.x - source.x;
  if (Math.abs(dx) < 80) {
    const bendY = source.y < target.y ? 44 : -44;
    return `M ${source.x + 62} ${source.y} C ${source.x + 92} ${source.y + bendY}, ${target.x - 92} ${target.y - bendY}, ${target.x - 62} ${target.y}`;
  }
  const c1x = source.x + Math.max(dx * 0.45, 70);
  const c2x = target.x - Math.max(dx * 0.45, 70);
  return `M ${source.x + 62} ${source.y} C ${c1x} ${source.y}, ${c2x} ${target.y}, ${target.x - 62} ${target.y}`;
}

function edgeMidpoint(source, target) {
  return {
    x: (source.x + target.x) / 2,
    y: (source.y + target.y) / 2 - 10,
  };
}

function cssClass(value) {
  return String(value).toLowerCase().replaceAll(/[^a-z0-9_-]/g, "_");
}

function kindRank(kind) {
  const ranks = {
    pump: 0,
    sensor: 1,
    flow_arrow: 2,
    fitting: 3,
    valve: 4,
    equipment: 5,
    tank: 6,
    symbol: 7,
  };
  return ranks[kind] ?? 8;
}

function svg(name, attributes) {
  const element = document.createElementNS("http://www.w3.org/2000/svg", name);
  for (const [key, value] of Object.entries(attributes)) {
    element.setAttribute(key, value);
  }
  return element;
}

function setStatus(value) {
  statusLabel.textContent = value;
}

async function loadSampleImage(sampleKey) {
  const sample = SAMPLE_DIAGRAMS[sampleKey] || Object.values(SAMPLE_DIAGRAMS)[0];
  if (!sample) throw new Error("No sample diagrams are configured.");
  const response = await fetch(sample.path);
  if (!response.ok) throw new Error(`Sample could not be loaded: ${sample.label}`);
  const blob = await response.blob();
  return new File([blob], sample.fileName, { type: "image/png" });
}

function loadImage(url) {
  return new Promise((resolve, reject) => {
    const image = new Image();
    image.onload = () => resolve(image);
    image.onerror = reject;
    image.src = url;
  });
}

function buildExportModel(result) {
  return {
    file_name: result.file_name,
    detected: result.detected,
    graph: result.graph,
    validation: result.validation,
    simulation_tool_result: result.simulation_tool_result,
    simulation_code: result.simulation_code,
    agent_review: result.agent_review,
  };
}

function humanizeWarnings(warnings) {
  if (!warnings.length) return "No warnings";
  return warnings
    .map((warning) =>
      warning
        .replace("Some detected components are not connected to the process graph.", "One or more detected symbols are not connected to any inferred pipe/signal path.")
        .replace("The graph has multiple disconnected process islands.", "The inferred graph contains separate subnetworks; this usually means some pipe connections were missed.")
    )
    .join("; ");
}

function titleCase(value) {
  return String(value)
    .split("_")
    .map((part) => part.charAt(0).toUpperCase() + part.slice(1))
    .join(" ");
}

function setExportEnabled(enabled) {
  copyJsonButton.disabled = !enabled;
  downloadJsonButton.disabled = !enabled;
  copyCodeButton.disabled = !enabled;
  downloadCodeButton.disabled = !enabled;
}

function togglePanelBody(body, button) {
  const collapsed = body.classList.toggle("is-collapsed");
  button.textContent = collapsed ? "Show" : "Hide";
  button.setAttribute("aria-expanded", String(!collapsed));
}

async function copyText(text) {
  if (!navigator.clipboard) {
    setStatus("Copy unavailable");
    window.setTimeout(() => setStatus("Complete"), 1200);
    return;
  }

  try {
    await navigator.clipboard.writeText(text);
    setStatus("Copied");
    window.setTimeout(() => setStatus("Complete"), 900);
  } catch {
    setStatus("Copy blocked");
    window.setTimeout(() => setStatus("Complete"), 1200);
  }
}

function downloadText(fileNameValue, text) {
  const blob = new Blob([text], { type: "text/plain" });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = fileNameValue;
  link.click();
  URL.revokeObjectURL(url);
}

function escapeHtml(value) {
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

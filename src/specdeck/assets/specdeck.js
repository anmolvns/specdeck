(() => {
  const config = window.SpecDeck || {};
  const openapiUrl = config.openapiUrl || "/openapi.json";
  const jsonUrl = config.jsonUrl || openapiUrl;
  const analysisUrl = config.analysisUrl;
  const themeStorageKey = config.themeStorageKey || "specdeck-theme";
  const tokenStorageKey = config.tokenStorageKey || "specdeck-bearer-token";
  const operationMethods = new Set(["get", "post", "put", "patch", "delete", "options", "head", "trace"]);
  let bearerToken = localStorage.getItem(tokenStorageKey) || "";
  let currentSpec = null;
  let currentAnalysis = null;

  const mergeParameters = (pathParameters, operationParameters) => {
    const parameters = new Map();
    [...pathParameters, ...operationParameters].forEach((parameter) => {
      if (parameter?.name && parameter.in) parameters.set(`${parameter.in}:${parameter.name}`, parameter);
    });
    return [...parameters.values()];
  };

  const normalizeGroup = (group) => String(group || "API").trim() || "API";

  const extractOperations = (spec) => {
    const operations = [];
    Object.entries(spec.paths || {}).forEach(([path, methods]) => {
      const pathParameters = Array.isArray(methods?.parameters) ? methods.parameters : [];
      Object.entries(methods || {}).forEach(([method, operation]) => {
        const methodKey = method.toLowerCase();
        if (!operationMethods.has(methodKey) || !operation) return;
        operations.push({
          id: `${methodKey.toUpperCase()} ${path}`,
          method: methodKey.toUpperCase(),
          path,
          summary: operation.summary || operation.operationId || "",
          description: operation.description || "",
          tags: Array.isArray(operation.tags) ? operation.tags : [],
          group: normalizeGroup(Array.isArray(operation.tags) && operation.tags.length ? operation.tags[0] : "API"),
          deprecated: Boolean(operation.deprecated),
          parameters: mergeParameters(pathParameters, Array.isArray(operation.parameters) ? operation.parameters : []),
          requestBody: operation.requestBody || null,
          responses: operation.responses || {},
          security: operation.security
        });
      });
    });
    return operations;
  };

  const resolveServers = (spec) => {
    const servers = Array.isArray(spec.servers) ? spec.servers : [];
    const urls = servers.map((server) => server && server.url).filter(Boolean);
    return urls.length ? urls : [window.location.origin];
  };

  const buildRequestUrl = (baseUrl, path, pathValues = {}, queryValues = {}) => {
    const normalizedBase = String(baseUrl || "").replace(/\/$/, "");
    let resolvedPath = String(path || "");
    Object.entries(pathValues).forEach(([name, value]) => {
      resolvedPath = resolvedPath.replace(`{${name}}`, encodeURIComponent(value));
    });
    const url = new URL(
      `${normalizedBase}${resolvedPath.startsWith("/") ? "" : "/"}${resolvedPath}`,
      window.location.origin
    );
    Object.entries(queryValues).forEach(([name, value]) => {
      if (value !== undefined && value !== null && String(value) !== "") url.searchParams.set(name, value);
    });
    return url.toString();
  };

  const buildGroups = (operations) => [...new Set(operations.map((operation) => normalizeGroup(operation.group)))]
    .map((name) => ({ name, count: operations.filter((operation) => normalizeGroup(operation.group) === name).length }));

  const buildRequestHeaders = (headerValues = {}, token = "", hasBody = false) => {
    const headers = { ...headerValues };
    const hasHeader = (name) => Object.keys(headers).some((headerName) => headerName.toLowerCase() === name);
    const normalizedToken = String(token || "").trim().replace(/^Bearer\s+/i, "");
    if (normalizedToken && !hasHeader("authorization")) headers.Authorization = `Bearer ${normalizedToken}`;
    if (hasBody && !hasHeader("content-type")) headers["Content-Type"] = "application/json";
    return headers;
  };

  window.SpecDeckUI = { extractOperations, resolveServers, buildRequestUrl, buildGroups, buildRequestHeaders };

  const getElement = (id) => document.getElementById(id);
  const setText = (id, value) => {
    const element = getElement(id);
    if (element) element.textContent = value;
  };
  const create = (tag, className, text) => {
    const element = document.createElement(tag);
    if (className) element.className = className;
    if (text !== undefined) element.textContent = text;
    return element;
  };
  const clear = (element) => {
    if (element) element.replaceChildren();
  };
  const titleCase = (value) => String(value || "API")
    .replace(/[-_]+/g, " ")
    .replace(/\b\w/g, (letter) => letter.toUpperCase());
  const methodClass = (method) => `method-${String(method).toLowerCase()}`;
  const operationLabel = (operation) => operation.summary || operation.path;
  const analysisOperation = (operation) => (currentAnalysis?.operations || []).find((item) => item.id === operation.id);

  const renderStats = (spec, analysis, operations) => {
    const schemes = spec.components?.securitySchemes || {};
    const tagNames = new Set(operations.map((operation) => operation.group));
    setText("stat-endpoints", String(analysis?.counts?.endpoints ?? operations.length));
    setText("stat-tags", String(analysis?.counts?.tags ?? tagNames.size));
    setText("stat-schemas", String(analysis?.counts?.schemas ?? Object.keys(spec.components?.schemas || {}).length));
    setText("stat-auth", Object.keys(schemes).length ? `${Object.keys(schemes).length} configured` : "None");
    setText("header-version", spec.info?.version ? `v${spec.info.version}` : "Versioned");
  };

  const renderSectionTreeFromAnalysis = (analysis, operations) => {
    const tree = getElement("api-section-tree");
    if (!tree) return;
    clear(tree);
    const groups = buildGroups(operations);
    if (!groups.length) {
      tree.append(create("p", "nav-loading", "No API sections found."));
      return;
    }
    groups.forEach((group) => {
      const link = create("button", "tag-link");
      link.type = "button";
      link.append(create("span", "", titleCase(group.name)), create("span", "tag-count", String(group.count)));
      link.addEventListener("click", () => filterEndpoints(group.name));
      tree.append(link);
    });
  };

  const renderEndpointList = (operations, analysis, query = "") => {
    const list = getElement("endpoint-list");
    if (!list) return;
    clear(list);
    const normalizedQuery = query.trim().toLowerCase();
    const matching = operations.filter((operation) => [operation.method, operation.path, operation.summary, operation.group, ...operation.tags]
      .join(" ").toLowerCase().includes(normalizedQuery));
    if (!matching.length) {
      list.append(create("p", "nav-loading", "No endpoints match this search."));
      return;
    }
    matching.forEach((operation) => {
      const button = create("button", `endpoint-item ${methodClass(operation.method)}`);
      button.type = "button";
      const details = create("span", "endpoint-copy");
      details.append(create("strong", "", operationLabel(operation)), create("small", "", operation.path));
      button.append(create("span", "method-badge", operation.method), details);
      if (analysisOperation(operation)?.authRequired) button.append(create("span", "material-symbols-outlined", "lock"));
      button.addEventListener("click", () => selectOperation(operation));
      list.append(button);
    });
  };

  const renderQualityList = (analysis) => {
    const list = getElement("quality-list");
    if (!list) return;
    clear(list);
    const issues = analysis?.issues || [];
    if (!issues.length) {
      list.append(create("p", "nav-loading", "No OpenAPI quality issues found."));
      return;
    }
    issues.forEach((issue) => {
      const item = create("div", `quality-item severity-${issue.severity || "info"}`);
      item.append(create("strong", "", String(issue.severity || "info").toUpperCase()), create("span", "", issue.message));
      list.append(item);
    });
  };

  const renderSchemaList = (spec) => {
    const list = getElement("schema-list");
    if (!list) return;
    clear(list);
    const schemas = spec.components?.schemas || {};
    const names = Object.keys(schemas).sort();
    if (!names.length) {
      list.append(create("p", "nav-loading", "No component schemas found."));
      return;
    }
    names.forEach((name) => {
      const schema = schemas[name] || {};
      const item = create("div", "schema-item");
      item.append(create("strong", "", name), create("span", "", schema.type || "object"));
      list.append(item);
    });
  };

  const renderOperationDetail = (operation) => {
    const container = getElement("operation-detail");
    if (!container) return;
    clear(container);
    if (!operation) {
      container.append(create("p", "nav-loading", "Select an endpoint to inspect it."));
      return;
    }
    const heading = create("div", "operation-heading");
    heading.append(create("span", `method-badge ${methodClass(operation.method)}`, operation.method), create("h2", "", operationLabel(operation)));
    container.append(heading, create("code", "operation-path", operation.path));
    if (operation.description) container.append(create("p", "operation-description", operation.description));
    if (operation.tags.length) container.append(create("p", "operation-tags", operation.tags.join(", ")));
    const responseList = create("div", "response-summary");
    responseList.append(create("strong", "", "Responses"));
    const statuses = Object.keys(operation.responses);
    responseList.append(create("span", "", statuses.length ? statuses.join(", ") : "None declared"));
    container.append(responseList);
  };

  const addParameterInput = (form, parameter) => {
    const label = create("label", "request-field");
    label.append(create("span", "", `${parameter.name}${parameter.required ? " *" : ""}`));
    const input = create("input");
    input.name = parameter.name;
    input.placeholder = parameter.schema?.type || "value";
    input.required = Boolean(parameter.required);
    label.append(input);
    form.append(label);
    return input;
  };

  const renderRequestRunner = (operation) => {
    const container = getElement("request-runner");
    if (!container) return;
    clear(container);
    if (!operation || !currentSpec) {
      container.append(create("p", "nav-loading", "Select an endpoint to send a request."));
      return;
    }
    container.append(create("h2", "", "Request runner"));
    const form = create("form", "request-form");
    const serverLabel = create("label", "request-field");
    serverLabel.append(create("span", "", "Server"));
    const server = create("select");
    resolveServers(currentSpec).forEach((url) => {
      const option = create("option", "", url);
      option.value = url;
      server.append(option);
    });
    serverLabel.append(server);
    form.append(serverLabel);
    const tokenLabel = create("label", "request-field");
    tokenLabel.append(create("span", "", "Bearer / API token"));
    const tokenInput = create("textarea");
    tokenInput.name = "token";
    tokenInput.autocomplete = "off";
    tokenInput.spellcheck = false;
    tokenInput.placeholder = "Optional access token";
    tokenInput.value = bearerToken;
    tokenLabel.append(tokenInput);
    form.append(tokenLabel);
    const persistRunnerToken = () => {
      bearerToken = String(tokenInput.value || "").trim().replace(/^Bearer\s+/i, "");
      tokenInput.value = bearerToken;
      if (bearerToken) localStorage.setItem(tokenStorageKey, bearerToken);
      else localStorage.removeItem(tokenStorageKey);
    };
    tokenInput.addEventListener("input", persistRunnerToken);
    const pathValues = {};
    const queryValues = {};
    const headerValues = {};
    operation.parameters.forEach((parameter) => {
      if (!parameter?.name || !["path", "query", "header"].includes(parameter.in)) return;
      const input = addParameterInput(form, parameter);
      const target = parameter.in === "path" ? pathValues : parameter.in === "query" ? queryValues : headerValues;
      input.addEventListener("input", () => { target[parameter.name] = input.value; });
    });
    let bodyInput = null;
    if (operation.requestBody) {
      const bodyLabel = create("label", "request-field");
      bodyLabel.append(create("span", "", "JSON body"));
      bodyInput = create("textarea");
      bodyInput.name = "body";
      bodyInput.placeholder = "{}";
      bodyLabel.append(bodyInput);
      form.append(bodyLabel);
    }
    const send = create("button", "primary-button", "Send request");
    send.type = "submit";
    form.append(send);
    const response = create("pre", "request-response", "Response will appear here.");
    form.addEventListener("submit", async (event) => {
      event.preventDefault();
      persistRunnerToken();
      const bodyText = bodyInput?.value.trim() || "";
      const headers = buildRequestHeaders(headerValues, bearerToken, Boolean(bodyText));
      send.disabled = true;
      response.textContent = "Sending request...";
      try {
        const url = buildRequestUrl(server.value, operation.path, pathValues, queryValues);
        const started = performance.now();
        const fetchResponse = await fetch(url, {
          method: operation.method,
          headers,
          body: bodyText && !["GET", "HEAD"].includes(operation.method) ? bodyText : undefined,
          credentials: "same-origin"
        });
        const duration = Math.round(performance.now() - started);
        const responseText = await fetchResponse.text();
        const responseHeaders = [...fetchResponse.headers.entries()].map(([name, value]) => `${name}: ${value}`).join("\n");
        response.textContent = `Status: ${fetchResponse.status} ${fetchResponse.statusText}\nDuration: ${duration} ms\n${responseHeaders}\n\n${responseText}`;
      } catch {
        response.textContent = "Request failed in the browser. Check CORS, network access, and authentication.";
      } finally {
        send.disabled = false;
      }
    });
    container.append(form, response);
  };

  const selectOperation = (operation) => {
    renderOperationDetail(operation);
    renderRequestRunner(operation);
    document.querySelectorAll(".endpoint-item").forEach((item) => item.classList.toggle("active", item.textContent.includes(operation?.path || "")));
  };

  const filterEndpoints = (tag) => {
    const input = getElement("endpoint-search");
    if (input) input.value = tag;
    renderEndpointList(extractOperations(currentSpec || {}), currentAnalysis, tag);
  };

  const renderLoadError = () => {
    ["stat-endpoints", "stat-tags", "stat-schemas"].forEach((id) => setText(id, "Unavailable"));
    setText("stat-auth", "Unknown");
    ["endpoint-list", "quality-list", "schema-list", "operation-detail", "request-runner"].forEach((id) => {
      const element = getElement(id);
      if (element) {
        clear(element);
        element.append(create("p", "nav-loading", "Unable to load the OpenAPI document."));
      }
    });
  };

  const applyTheme = (theme) => {
    const nextTheme = theme === "dark" ? "dark" : "light";
    document.documentElement.dataset.theme = nextTheme;
    localStorage.setItem(themeStorageKey, nextTheme);
    document.querySelectorAll("[data-theme-icon]").forEach((icon) => { icon.textContent = nextTheme === "dark" ? "light_mode" : "dark_mode"; });
  };

  const syncAuthModal = () => {
    const input = getElement("bearer-token-input");
    const status = getElement("bearer-auth-status");
    const clearButton = getElement("bearer-token-clear");
    if (input) input.value = bearerToken;
    if (status) status.textContent = bearerToken ? "Bearer token is currently authorized for requests." : "";
    if (clearButton) clearButton.disabled = !bearerToken;
  };
  const openAuthModal = () => {
    const modal = getElement("bearer-auth-modal");
    if (modal) modal.setAttribute("aria-hidden", "false");
    syncAuthModal();
  };
  const closeAuthModal = () => getElement("bearer-auth-modal")?.setAttribute("aria-hidden", "true");

  document.querySelectorAll("[data-json-link]").forEach((link) => link.setAttribute("href", jsonUrl));
  document.querySelectorAll("[data-openapi-label]").forEach((element) => { element.textContent = openapiUrl; });
  applyTheme(document.documentElement.dataset.theme);
  document.querySelectorAll("[data-theme-toggle]").forEach((button) => button.addEventListener("click", () => applyTheme(document.documentElement.dataset.theme === "dark" ? "light" : "dark")));
  document.querySelectorAll("[data-auth-open]").forEach((button) => button.addEventListener("click", openAuthModal));
  document.querySelectorAll("[data-auth-close]").forEach((button) => button.addEventListener("click", closeAuthModal));
  getElement("bearer-token-save")?.addEventListener("click", () => {
    bearerToken = String(getElement("bearer-token-input")?.value || "").trim().replace(/^Bearer\s+/i, "");
    if (bearerToken) localStorage.setItem(tokenStorageKey, bearerToken);
    syncAuthModal();
  });
  getElement("bearer-token-clear")?.addEventListener("click", () => {
    bearerToken = "";
    localStorage.removeItem(tokenStorageKey);
    syncAuthModal();
  });
  getElement("endpoint-search")?.addEventListener("input", (event) => renderEndpointList(extractOperations(currentSpec || {}), currentAnalysis, event.target.value));
  document.querySelector("[data-schema-link]")?.addEventListener("click", (event) => {
    event.preventDefault();
    getElement("schema-list")?.scrollIntoView({ behavior: "smooth", block: "start" });
  });

  Promise.all([
    fetch(openapiUrl, { credentials: "same-origin" }).then((response) => response.json()),
    analysisUrl ? fetch(analysisUrl, { credentials: "same-origin" }).then((response) => response.ok ? response.json() : null) : Promise.resolve(null)
  ])
    .then(([spec, analysis]) => {
      currentSpec = spec;
      currentAnalysis = analysis;
      const operations = extractOperations(spec);
      renderStats(spec, analysis, operations);
      renderSectionTreeFromAnalysis(analysis, operations);
      renderEndpointList(operations, analysis);
      renderQualityList(analysis);
      renderSchemaList(spec);
      selectOperation(operations[0]);
    })
    .catch(renderLoadError);
})();

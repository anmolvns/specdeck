(() => {
  const config = window.SpecDeck || {};
  const openapiUrl = config.openapiUrl || "/openapi.json";
  const jsonUrl = config.jsonUrl || openapiUrl;
  const themeStorageKey = config.themeStorageKey || "specdeck-theme";
  const tokenStorageKey = config.tokenStorageKey || "specdeck-bearer-token";
  let bearerToken = localStorage.getItem(tokenStorageKey) || "";
  let bearerSchemeNames = [];

  document.querySelectorAll("[data-json-link]").forEach((link) => {
    link.setAttribute("href", jsonUrl);
  });
  document.querySelectorAll("[data-openapi-label]").forEach((element) => {
    element.textContent = openapiUrl;
  });

  const swaggerUi = SwaggerUIBundle({
    url: openapiUrl,
    dom_id: "#swagger-ui",
    deepLinking: true,
    displayOperationId: false,
    defaultModelsExpandDepth: 1,
    filter: true,
    persistAuthorization: true,
    showExtensions: true,
    showCommonExtensions: true,
    layout: "BaseLayout",
    presets: [
      SwaggerUIBundle.presets.apis,
      SwaggerUIBundle.SwaggerUIStandalonePreset
    ],
    requestInterceptor: (request) => {
      request.credentials = "same-origin";
      if (bearerToken) {
        request.headers = request.headers || {};
        request.headers.Authorization = `Bearer ${bearerToken}`;
      }
      return request;
    }
  });
  window.swaggerUi = swaggerUi;

  const operationMethods = new Set(["get", "post", "put", "patch", "delete", "options", "head", "trace"]);
  const setText = (id, value) => {
    const element = document.getElementById(id);
    if (element) {
      element.textContent = value;
    }
  };

  const titleCase = (value) => {
    const normalized = String(value || "API").replace(/[-_]+/g, " ").trim();
    return normalized.replace(/\b\w/g, (letter) => letter.toUpperCase()) || "API";
  };

  const friendlyTagName = (tag) => titleCase(String(tag || "untagged").replace(/[.:/]+/g, " "));

  const inferSection = (path) => {
    const parts = String(path || "")
      .split("/")
      .filter((part) => part && !part.startsWith("{"));
    if (parts[0] === "api" && /^v\d+$/i.test(parts[1] || "")) {
      return titleCase(parts[2] || parts[1] || "API");
    }
    return titleCase(parts[0] || "API");
  };

  const sectionIcon = (section) => {
    const normalized = String(section).toLowerCase();
    if (normalized.includes("auth") || normalized.includes("user")) {
      return "lock";
    }
    if (normalized.includes("admin")) {
      return "admin_panel_settings";
    }
    if (normalized.includes("payment") || normalized.includes("billing")) {
      return "payments";
    }
    if (normalized.includes("event") || normalized.includes("calendar")) {
      return "event";
    }
    return "folder";
  };

  const normalizeSearchText = (value) => String(value || "").replace(/\s+/g, " ").trim().toLowerCase();

  const setSwaggerFilter = (value) => {
    const filterValue = value || "";
    try {
      window.swaggerUi?.getSystem?.().layoutActions?.updateFilter?.(filterValue);
    } catch {
      // Swagger's native input fallback below handles versions without layoutActions.
    }
    const nativeSearch = document.querySelector(".swagger-ui .filter-container input");
    if (nativeSearch instanceof HTMLInputElement) {
      nativeSearch.value = filterValue;
      nativeSearch.dispatchEvent(new Event("input", { bubbles: true }));
    }
  };

  const getOperationSearchText = (operation) => normalizeSearchText([
    operation.querySelector(".opblock-summary-method")?.textContent,
    operation.querySelector(".opblock-summary-path")?.textContent,
    operation.querySelector(".opblock-summary-description")?.textContent
  ].join(" "));

  const applyCaseInsensitiveFilter = (value, attempt = 0) => {
    const query = normalizeSearchText(value);
    const tagSections = [...document.querySelectorAll(".swagger-ui .opblock-tag-section")];
    if (!tagSections.length && attempt < 20) {
      window.setTimeout(() => applyCaseInsensitiveFilter(value, attempt + 1), 80);
      return;
    }

    tagSections.forEach((section) => {
      const tagName = normalizeSearchText(section.querySelector(".opblock-tag")?.textContent);
      let visibleOperations = 0;
      section.querySelectorAll(".opblock").forEach((operation) => {
        const matches = !query || tagName.includes(query) || getOperationSearchText(operation).includes(query);
        operation.hidden = !matches;
        if (matches) {
          visibleOperations += 1;
        }
      });
      section.hidden = Boolean(query && visibleOperations === 0 && !tagName.includes(query));
    });
  };

  const scheduleCaseInsensitiveFilter = (value) => {
    applyCaseInsensitiveFilter(value);
    window.setTimeout(() => applyCaseInsensitiveFilter(value), 80);
    window.setTimeout(() => applyCaseInsensitiveFilter(value), 220);
  };

  const normalizeTagText = (value) => String(value || "").replace(/\s+/g, " ").trim().toLowerCase();

  const findSwaggerTagElement = (tag) => {
    const expected = normalizeTagText(tag);
    return [...document.querySelectorAll(".swagger-ui .opblock-tag")].find((element) => {
      const actual = normalizeTagText(element.textContent);
      return actual === expected || actual.startsWith(`${expected} `);
    });
  };

  const activateSidebarTag = (tag) => {
    document.querySelectorAll(".tag-link").forEach((link) => {
      link.classList.toggle("active", link.dataset.tagName === tag);
    });
  };

  const revealTagSection = (tag, attempt = 0) => {
    const tagElement = findSwaggerTagElement(tag);
    if (tagElement instanceof HTMLElement) {
      const section = tagElement.closest(".opblock-tag-section");
      (section || tagElement).scrollIntoView({ behavior: "smooth", block: "start" });
      return;
    }
    if (attempt < 20) {
      window.setTimeout(() => revealTagSection(tag, attempt + 1), 80);
    }
  };

  const openTagSection = (tag) => {
    setSwaggerFilter("");
    activateSidebarTag(tag);
    window.location.hash = `/${encodeURIComponent(tag)}`;
    revealTagSection(tag);
  };

  const syncTagFromHash = () => {
    const hash = window.location.hash.replace(/^#\/?/, "");
    if (!hash || hash === "overview" || hash === "api-explorer") {
      return;
    }
    const tag = decodeURIComponent(hash.split("/")[0]);
    activateSidebarTag(tag);
    revealTagSection(tag);
  };

  window.addEventListener("hashchange", syncTagFromHash);

  const makeIcon = (name, className = "") => {
    const icon = document.createElement("span");
    icon.className = `material-symbols-outlined ${className}`.trim();
    icon.setAttribute("aria-hidden", "true");
    icon.textContent = name;
    return icon;
  };

  const renderSectionTree = (spec) => {
    const tree = document.getElementById("api-section-tree");
    if (!tree) {
      return;
    }

    const sections = new Map();
    Object.entries(spec.paths || {}).forEach(([path, methods]) => {
      const sectionName = inferSection(path);
      const section = sections.get(sectionName) || new Map();
      Object.entries(methods || {}).forEach(([method, operation]) => {
        if (!operationMethods.has(method.toLowerCase()) || !operation) {
          return;
        }
        const tags = Array.isArray(operation.tags) && operation.tags.length ? operation.tags : [sectionName];
        tags.forEach((tag) => section.set(tag, (section.get(tag) || 0) + 1));
      });
      sections.set(sectionName, section);
    });

    const orderedSections = [...sections.entries()]
      .filter(([, tags]) => tags.size > 0)
      .sort(([left], [right]) => left.localeCompare(right));

    if (!orderedSections.length) {
      tree.innerHTML = '<p class="nav-loading">No API sections found.</p>';
      return;
    }

    tree.textContent = "";
    orderedSections.forEach(([section, tags], index) => {
      const item = document.createElement("div");
      item.className = "section-item";
      item.dataset.open = index < 2 ? "true" : "false";

      const toggle = document.createElement("button");
      toggle.className = "section-toggle";
      toggle.type = "button";

      const main = document.createElement("span");
      main.className = "nav-link-main";
      main.append(makeIcon(sectionIcon(section)), document.createTextNode(section));

      const meta = document.createElement("span");
      meta.className = "section-meta";
      const count = document.createElement("span");
      count.className = "section-count";
      count.textContent = String(tags.size);
      meta.append(count, makeIcon("expand_more", "section-chevron"));
      toggle.append(main, meta);

      const panel = document.createElement("div");
      panel.className = "section-panel";
      [...tags.entries()]
        .sort(([left], [right]) => friendlyTagName(left).localeCompare(friendlyTagName(right)))
        .forEach(([tag, countValue]) => {
          const tagButton = document.createElement("button");
          tagButton.className = "tag-link";
          tagButton.type = "button";
          tagButton.dataset.tagName = tag;

          const label = document.createElement("span");
          label.textContent = friendlyTagName(tag);
          const tagCount = document.createElement("span");
          tagCount.className = "tag-count";
          tagCount.textContent = String(countValue);
          tagButton.append(label, tagCount);
          tagButton.addEventListener("click", () => openTagSection(tag));
          panel.appendChild(tagButton);
        });

      toggle.addEventListener("click", () => {
        item.dataset.open = item.dataset.open === "true" ? "false" : "true";
      });

      item.append(toggle, panel);
      tree.appendChild(item);
    });
  };

  document.querySelector("[data-schema-link]")?.addEventListener("click", (event) => {
    event.preventDefault();
    setSwaggerFilter("");
    const modelsSection = document.querySelector(".swagger-ui section.models");
    if (modelsSection instanceof HTMLElement) {
      modelsSection.id = "schemas";
      modelsSection.scrollIntoView({ behavior: "smooth", block: "start" });
      return;
    }
    document.getElementById("api-explorer")?.scrollIntoView({ behavior: "smooth", block: "start" });
  });

  const applyTheme = (theme) => {
    const nextTheme = theme === "dark" ? "dark" : "light";
    document.documentElement.dataset.theme = nextTheme;
    localStorage.setItem(themeStorageKey, nextTheme);
    const isDark = nextTheme === "dark";
    document.querySelectorAll("[data-theme-icon]").forEach((icon) => {
      icon.textContent = isDark ? "light_mode" : "dark_mode";
    });
    document.querySelectorAll("[data-theme-toggle]").forEach((button) => {
      const label = isDark ? "Switch to light theme" : "Switch to dark theme";
      button.setAttribute("aria-label", label);
      button.setAttribute("title", label);
    });
  };

  applyTheme(document.documentElement.dataset.theme);
  document.querySelectorAll("[data-theme-toggle]").forEach((button) => {
    button.addEventListener("click", () => {
      const currentTheme = document.documentElement.dataset.theme === "dark" ? "dark" : "light";
      applyTheme(currentTheme === "dark" ? "light" : "dark");
    });
  });

  const normalizeBearerToken = (value) => value.trim().replace(/^Bearer\s+/i, "").trim();

  const preauthorizeSwagger = () => {
    if (!bearerToken || !window.swaggerUi || typeof window.swaggerUi.preauthorizeApiKey !== "function") {
      return;
    }
    bearerSchemeNames.forEach((schemeName) => {
      try {
        window.swaggerUi.preauthorizeApiKey(schemeName, bearerToken);
      } catch {
        // The request interceptor remains the source of truth for actual requests.
      }
    });
  };

  const authModal = document.getElementById("bearer-auth-modal");
  const authInput = document.getElementById("bearer-token-input");
  const authStatus = document.getElementById("bearer-auth-status");
  const authSave = document.getElementById("bearer-token-save");
  const authClear = document.getElementById("bearer-token-clear");
  const syncAuthModalState = () => {
    if (authStatus) {
      authStatus.textContent = bearerToken ? "Bearer token is currently authorized for requests." : "";
    }
    if (authSave) {
      authSave.textContent = bearerToken ? "Update authorization" : "Authorize";
    }
    if (authClear instanceof HTMLButtonElement) {
      authClear.disabled = !bearerToken;
    }
  };
  const openAuthModal = () => {
    if (!authModal || !(authInput instanceof HTMLTextAreaElement)) {
      return;
    }
    authInput.value = bearerToken;
    syncAuthModalState();
    authModal.setAttribute("aria-hidden", "false");
    authInput.focus();
  };
  const closeAuthModal = () => {
    if (authModal) {
      authModal.setAttribute("aria-hidden", "true");
    }
  };

  document.querySelectorAll("[data-auth-open]").forEach((button) => {
    button.addEventListener("click", openAuthModal);
  });
  document.querySelectorAll("[data-auth-close]").forEach((button) => {
    button.addEventListener("click", closeAuthModal);
  });
  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape") {
      closeAuthModal();
    }
  });
  document.addEventListener("click", (event) => {
    const authButton = event.target.closest(
      ".swagger-ui .authorization__btn, .swagger-ui .authorize, .swagger-ui button.authorize"
    );
    if (!authButton) {
      return;
    }
    event.preventDefault();
    event.stopPropagation();
    openAuthModal();
  }, true);

  document.getElementById("bearer-token-save")?.addEventListener("click", () => {
    if (!(authInput instanceof HTMLTextAreaElement)) {
      return;
    }
    const nextToken = normalizeBearerToken(authInput.value);
    if (!nextToken) {
      if (authStatus) {
        authStatus.textContent = "Paste a bearer token before authorizing.";
      }
      return;
    }
    bearerToken = nextToken;
    localStorage.setItem(tokenStorageKey, bearerToken);
    preauthorizeSwagger();
    syncAuthModalState();
    if (authStatus) {
      authStatus.textContent = "Bearer token authorized for API requests.";
    }
  });

  document.getElementById("bearer-token-clear")?.addEventListener("click", () => {
    bearerToken = "";
    localStorage.removeItem(tokenStorageKey);
    try {
      window.swaggerUi?.getSystem?.().authActions?.logout?.(bearerSchemeNames);
    } catch {
      // Request interception has already stopped sending the token.
    }
    if (authInput instanceof HTMLTextAreaElement) {
      authInput.value = "";
    }
    syncAuthModalState();
    if (authStatus) {
      authStatus.textContent = "Bearer token logged out.";
    }
  });

  const summarizeSecurity = (schemes) => {
    const names = Object.values(schemes || {}).map((scheme) => {
      if (!scheme || !scheme.type) {
        return "";
      }
      if (scheme.type === "http" && scheme.scheme) {
        return scheme.scheme.toUpperCase();
      }
      if (scheme.type === "apiKey") {
        return "API Key";
      }
      if (scheme.type === "oauth2") {
        return "OAuth2";
      }
      return titleCase(scheme.type);
    }).filter(Boolean);
    return names.length ? [...new Set(names)].slice(0, 2).join(", ") : "None";
  };

  fetch(openapiUrl, { credentials: "same-origin" })
    .then((response) => response.ok ? response.json() : null)
    .then((spec) => {
      if (!spec) {
        return;
      }
      const schemes = (spec.components && spec.components.securitySchemes) || {};
      bearerSchemeNames = Object.entries(schemes)
        .filter(([, scheme]) => scheme && scheme.type === "http" && String(scheme.scheme).toLowerCase() === "bearer")
        .map(([name]) => name);
      preauthorizeSwagger();
      renderSectionTree(spec);
      syncTagFromHash();

      const endpointCount = Object.values(spec.paths || {}).reduce((total, methods) => {
        return total + Object.keys(methods || {}).filter((method) => operationMethods.has(method.toLowerCase())).length;
      }, 0);
      const tagNames = new Set();
      Object.values(spec.paths || {}).forEach((methods) => {
        Object.values(methods || {}).forEach((operation) => {
          if (operation && Array.isArray(operation.tags)) {
            operation.tags.forEach((tag) => tagNames.add(tag));
          }
        });
      });
      const schemaCount = Object.keys((spec.components && spec.components.schemas) || {}).length;
      const version = spec.info && spec.info.version ? `v${spec.info.version}` : document.getElementById("header-version")?.textContent || "Versioned";

      setText("stat-endpoints", String(endpointCount));
      setText("stat-tags", String(tagNames.size));
      setText("stat-schemas", String(schemaCount));
      setText("stat-auth", summarizeSecurity(schemes));
      setText("header-version", version);
    })
    .catch(() => {
      setText("stat-endpoints", "Unavailable");
      setText("stat-tags", "Unavailable");
      setText("stat-schemas", "Unavailable");
      setText("stat-auth", "Unknown");
    });

  document.addEventListener("input", (event) => {
    const nativeSearch = event.target;
    if (!(nativeSearch instanceof HTMLInputElement) || !nativeSearch.closest(".swagger-ui .filter-container")) {
      return;
    }
    event.stopImmediatePropagation();
    scheduleCaseInsensitiveFilter(nativeSearch.value);
  }, true);
})();

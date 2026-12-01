let currentPath = "";
let currentItems = [];
let viewMode = localStorage.getItem("taosdrive_view_mode") || "list";

document.addEventListener("DOMContentLoaded", () => {
    setViewMode(viewMode);
    loadDirectory("");
    loadRootInfo();

    document.getElementById("fileInput").addEventListener("change", (e) => uploadFiles(e.target.files, false));
    document.getElementById("folderInput").addEventListener("change", (e) => uploadFiles(e.target.files, true));
    document.getElementById("listViewButton").addEventListener("click", () => setViewMode("list"));
    document.getElementById("gridViewButton").addEventListener("click", () => setViewMode("grid"));
    document.getElementById("copyLanUrlBtn").addEventListener("click", copyLanUrl);

    setupDragAndDrop();
});

async function loadRootInfo() {
    try {
        const response = await fetch("/api/root-info");
        const json = await response.json();
        document.getElementById("rootPathText").textContent = json.root || "-";
        document.getElementById("lanUrlText").textContent = json.lan_url || window.location.origin;
    } catch (error) {
        // Silencioso: no es crítico para el resto de la interfaz.
    }
}

async function copyLanUrl() {
    const urlText = document.getElementById("lanUrlText").textContent;
    const btn = document.getElementById("copyLanUrlBtn");
    if (!urlText || urlText === "-") return;

    try {
        if (navigator.clipboard && window.isSecureContext) {
            await navigator.clipboard.writeText(urlText);
        } else {
            const temp = document.createElement("textarea");
            temp.value = urlText;
            document.body.appendChild(temp);
            temp.select();
            document.execCommand("copy");
            document.body.removeChild(temp);
        }
        const orig = btn.textContent;
        btn.textContent = "Copiada ✓";
        setTimeout(() => { btn.textContent = orig; }, 1600);
    } catch (error) {
        // Ignorar si el navegador bloquea el portapapeles.
    }
}

async function loadDirectory(path) {
    const response = await fetch(`/api/list?path=${encodeURIComponent(path)}`);
    const json = await response.json();

    if (!json.success) {
        alert(json.message || "Error al cargar la carpeta.");
        return;
    }

    currentPath = json.path;
    currentItems = json.items || [];
    renderBreadcrumbs(currentPath);
    renderItems(currentItems);
}

function renderBreadcrumbs(path) {
    const container = document.getElementById("breadcrumbs");
    container.innerHTML = "";

    const rootLink = document.createElement("a");
    rootLink.textContent = "Inicio";
    rootLink.onclick = () => loadDirectory("");
    container.appendChild(rootLink);

    if (!path) return;

    const parts = path.split("/");
    let accumulated = "";
    parts.forEach((part) => {
        accumulated = accumulated ? `${accumulated}/${part}` : part;
        const sep = document.createElement("span");
        sep.className = "sep";
        sep.textContent = "/";
        container.appendChild(sep);

        const link = document.createElement("a");
        link.textContent = part;
        const targetPath = accumulated;
        link.onclick = () => loadDirectory(targetPath);
        container.appendChild(link);
    });
}

function renderItems(items) {
    const emptyMessage = document.getElementById("emptyMessage");
    const table = document.getElementById("fileTable");
    const grid = document.getElementById("fileGrid");

    if (!items || items.length === 0) {
        emptyMessage.hidden = false;
        table.hidden = true;
        grid.hidden = true;
        return;
    }
    emptyMessage.hidden = true;

    if (viewMode === "grid") {
        table.hidden = true;
        grid.hidden = false;
        renderGridView(items);
    } else {
        table.hidden = false;
        grid.hidden = true;
        renderListView(items);
    }
}

function renderListView(items) {
    const tbody = document.getElementById("fileTableBody");
    tbody.innerHTML = "";

    items.forEach((item) => {
        const row = document.createElement("tr");
        row.className = "item-row";

        const icon = getFileIcon(item);
        const nameClass = item.is_dir ? "item-name is-dir" : "item-name";

        row.innerHTML = `
            <td class="item-icon">${icon}</td>
            <td class="${nameClass}">${escapeHtml(item.name)}</td>
            <td>${item.is_dir ? "-" : escapeHtml(item.formatted_size)}</td>
            <td>${escapeHtml(item.modified)}</td>
            <td><a class="download-link" href="/api/download?path=${encodeURIComponent(item.relpath)}">
                ${item.is_dir ? "Descargar .zip" : "Descargar"}
            </a></td>
        `;

        const nameCell = row.querySelector(".item-name");
        if (item.is_dir) {
            nameCell.onclick = () => loadDirectory(item.relpath);
        }

        tbody.appendChild(row);
    });
}

function renderGridView(items) {
    const grid = document.getElementById("fileGrid");
    grid.innerHTML = "";

    items.forEach((item) => {
        const card = document.createElement("div");
        card.className = "grid-item";

        const icon = getFileIcon(item);

        card.innerHTML = `
            <div class="grid-item-icon">${icon}</div>
            <div class="grid-item-name" title="${escapeHtml(item.name)}">${escapeHtml(item.name)}</div>
            <div class="grid-item-meta">${item.is_dir ? "Carpeta" : escapeHtml(item.formatted_size)}</div>
            <a class="grid-item-download" href="/api/download?path=${encodeURIComponent(item.relpath)}">
                ${item.is_dir ? "⬇ .zip" : "⬇ Descargar"}
            </a>
        `;

        const nameEl = card.querySelector(".grid-item-name");
        const iconEl = card.querySelector(".grid-item-icon");
        if (item.is_dir) {
            nameEl.onclick = () => loadDirectory(item.relpath);
            iconEl.onclick = () => loadDirectory(item.relpath);
            card.classList.add("is-dir");
        }

        grid.appendChild(card);
    });
}

function getFileIcon(item) {
    if (item.is_dir) return "📁";

    const ext = (item.name.split(".").pop() || "").toLowerCase();
    if (["jpg", "jpeg", "png", "gif", "webp", "svg", "bmp"].includes(ext)) return "🖼️";
    if (["zip", "rar", "7z", "tar", "gz"].includes(ext)) return "🗜️";
    if (["mp3", "wav", "flac", "ogg"].includes(ext)) return "🎵";
    if (["mp4", "mkv", "avi", "mov"].includes(ext)) return "🎬";
    if (ext === "pdf") return "📕";
    if (["doc", "docx"].includes(ext)) return "📘";
    if (["xls", "xlsx", "csv"].includes(ext)) return "📗";
    if (["txt", "md", "log"].includes(ext)) return "📝";
    if (["js", "py", "java", "html", "css", "json", "xml", "yml"].includes(ext)) return "💻";
    return "📄";
}

function setViewMode(mode) {
    viewMode = mode;
    localStorage.setItem("taoshub_view_mode", mode);

    document.getElementById("listViewButton").classList.toggle("active", mode === "list");
    document.getElementById("gridViewButton").classList.toggle("active", mode === "grid");

    renderItems(currentItems);
}

/**
 * Sube una lista de pares {file, relpath}. relpath vacío/igual al nombre
 * significa "fichero suelto en la carpeta actual"; si contiene "/", se
 * recrea la estructura de subcarpetas dentro de la carpeta actual.
 */
async function uploadEntries(entries) {
    if (!entries || entries.length === 0) return;

    const statusEl = document.getElementById("uploadStatus");
    statusEl.textContent = `Subiendo ${entries.length} elemento(s)...`;

    const formData = new FormData();
    entries.forEach(({ file, relpath }) => {
        formData.append("files", file);
        formData.append("relpaths", relpath || file.name);
    });

    try {
        const response = await fetch(`/api/upload?path=${encodeURIComponent(currentPath)}`, {
            method: "POST",
            body: formData,
        });
        const json = await response.json();

        statusEl.textContent = json.message || "";
        if (json.success) {
            loadDirectory(currentPath);
        }
    } catch (error) {
        statusEl.textContent = "Error de conexión al subir.";
    }
}

function uploadFiles(fileList, isFolder) {
    if (!fileList || fileList.length === 0) return;

    const entries = Array.from(fileList).map((file) => ({
        file,
        relpath: isFolder ? file.webkitRelativePath : file.name,
    }));

    uploadEntries(entries).finally(() => {
        document.getElementById("fileInput").value = "";
        document.getElementById("folderInput").value = "";
    });
}

/**
 * Drag & drop de ficheros sueltos y/o carpetas completas sobre TODA la
 * ventana (no solo la lista de ficheros), con un overlay a pantalla
 * completa que se muestra mientras se arrastra. Usa la API
 * webkitGetAsEntry para recorrer recursivamente las carpetas soltadas y
 * conservar su estructura (equivalente a webkitRelativePath del input).
 */
function setupDragAndDrop() {
    const overlay = document.getElementById("dropOverlay");
    let dragCounter = 0;

    window.addEventListener("dragenter", (e) => {
        e.preventDefault();
        if (!hasFiles(e)) return;
        dragCounter++;
        overlay.classList.add("visible");
    });

    window.addEventListener("dragover", (e) => {
        e.preventDefault();
    });

    window.addEventListener("dragleave", (e) => {
        e.preventDefault();
        if (!hasFiles(e)) return;
        dragCounter = Math.max(0, dragCounter - 1);
        if (dragCounter === 0) {
            overlay.classList.remove("visible");
        }
    });

    window.addEventListener("drop", async (e) => {
        e.preventDefault();
        dragCounter = 0;
        overlay.classList.remove("visible");

        const items = e.dataTransfer.items;
        if (!items || items.length === 0) return;

        const entries = [];
        for (let i = 0; i < items.length; i++) {
            const entry = items[i].webkitGetAsEntry ? items[i].webkitGetAsEntry() : null;
            if (entry) entries.push(entry);
        }

        const collected = [];
        for (const entry of entries) {
            await traverseEntry(entry, "", collected);
        }

        await uploadEntries(collected);
    });
}

function hasFiles(dragEvent) {
    const types = dragEvent.dataTransfer && dragEvent.dataTransfer.types;
    return !!types && Array.from(types).includes("Files");
}

function traverseEntry(entry, basePath, collected) {
    return new Promise((resolve) => {
        if (entry.isFile) {
            entry.file((file) => {
                collected.push({ file, relpath: basePath ? `${basePath}/${entry.name}` : entry.name });
                resolve();
            });
        } else if (entry.isDirectory) {
            const nextBasePath = basePath ? `${basePath}/${entry.name}` : entry.name;
            const reader = entry.createReader();
            const allEntries = [];

            const readBatch = () => {
                reader.readEntries(async (results) => {
                    if (results.length === 0) {
                        for (const child of allEntries) {
                            await traverseEntry(child, nextBasePath, collected);
                        }
                        resolve();
                    } else {
                        allEntries.push(...results);
                        readBatch();
                    }
                });
            };
            readBatch();
        } else {
            resolve();
        }
    });
}

function escapeHtml(str) {
    if (str === null || str === undefined) return "";
    return String(str)
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;")
        .replace(/'/g, "&#039;");
}

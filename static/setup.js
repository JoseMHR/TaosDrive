document.addEventListener("DOMContentLoaded", async () => {
    const pathInput = document.getElementById("pathInput");
    const useButton = document.getElementById("useButton");
    const upButton = document.getElementById("upButton");
    const errorEl = document.getElementById("setupError");
    const cancelLink = document.getElementById("cancelLink");

    useButton.addEventListener("click", () => submitPath(pathInput.value.trim()));
    upButton.addEventListener("click", () => {
        if (upButton.dataset.parent) {
            browse(upButton.dataset.parent);
        }
    });

    // Si ya hay una carpeta base configurada, es que venimos a "cambiar carpeta".
    try {
        const rootInfo = await fetch("/api/root-info").then((r) => r.json());
        if (rootInfo.configured) {
            cancelLink.hidden = false;
            pathInput.value = rootInfo.root;
            browse(rootInfo.root);
            return;
        }
    } catch (error) {
        // Ignorar y continuar con el flujo de primer arranque.
    }

    try {
        const defaultInfo = await fetch("/api/default-root").then((r) => r.json());
        pathInput.value = defaultInfo.path || "";
    } catch (error) {
        // Sin sugerencia disponible, el usuario puede escribirla a mano.
    }

    browse("");
});

async function browse(path) {
    const listEl = document.getElementById("explorerList");
    const currentPathEl = document.getElementById("explorerCurrentPath");
    const upButton = document.getElementById("upButton");

    listEl.innerHTML = '<p class="explorer-loading">Cargando...</p>';

    try {
        const response = await fetch(`/api/browse?path=${encodeURIComponent(path || "")}`);
        const json = await response.json();

        currentPathEl.textContent = json.current_path || "Unidades disponibles";
        upButton.disabled = !json.parent_path;
        upButton.dataset.parent = json.parent_path || "";

        renderEntries(json.entries || []);
    } catch (error) {
        listEl.innerHTML = '<p class="explorer-loading">No se pudo listar la ruta.</p>';
    }
}

function renderEntries(entries) {
    const listEl = document.getElementById("explorerList");
    listEl.innerHTML = "";

    if (entries.length === 0) {
        listEl.innerHTML = '<p class="explorer-loading">No hay subcarpetas.</p>';
        return;
    }

    entries.forEach((entry) => {
        const row = document.createElement("div");
        row.className = "explorer-row";

        const nameSpan = document.createElement("span");
        nameSpan.className = "explorer-entry-name";
        nameSpan.textContent = `📁 ${entry.name}`;
        nameSpan.onclick = () => browse(entry.full_path);

        const useEntryButton = document.createElement("button");
        useEntryButton.className = "explorer-use-button";
        useEntryButton.textContent = "Usar";
        useEntryButton.onclick = (event) => {
            event.stopPropagation();
            document.getElementById("pathInput").value = entry.full_path;
        };

        row.appendChild(nameSpan);
        row.appendChild(useEntryButton);
        listEl.appendChild(row);
    });
}

async function submitPath(path) {
    const errorEl = document.getElementById("setupError");
    errorEl.hidden = true;

    if (!path) {
        errorEl.textContent = "Debes indicar una ruta válida.";
        errorEl.hidden = false;
        return;
    }

    try {
        const response = await fetch("/api/set-root", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ path }),
        });
        const json = await response.json();

        if (json.success) {
            window.location.href = "/";
        } else {
            errorEl.textContent = json.message || "No se pudo configurar la carpeta.";
            errorEl.hidden = false;
        }
    } catch (error) {
        errorEl.textContent = "Error de conexión con el servidor.";
        errorEl.hidden = false;
    }
}

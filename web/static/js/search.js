(() => {
    const form = document.getElementById("header-search");

    if (!form) return;

    const input = form.querySelector('[name="q"]');
    const panel = document.getElementById("search-results");
    const list = document.getElementById("search-results-list");
    const status = document.getElementById("search-status");

    let timer = null;
    let controller = null;
    let version = 0;

    function closeSearch() {
        version += 1;

        clearTimeout(timer);
        timer = null;

        if (controller) {
            controller.abort();
            controller = null;
        }

        panel.hidden = true;
        list.replaceChildren();
        status.textContent = "";
    }

    async function loadSuggestions(query, requestVersion) {
        if (requestVersion !== version) return;

        const activeController = new AbortController();
        controller = activeController;

        panel.hidden = false;
        status.textContent = "Поиск…";

        const url = new URL(form.action);
        url.searchParams.set("q", query);

        try {
            const response = await fetch(url, {
                credentials: "same-origin",
                cache: "no-store",
                headers: {
                    Accept: "application/json",
                },
                signal: activeController.signal,
            });

            if (!response.ok) {
                throw new Error(
                    `Ошибка поиска: HTTP ${response.status}`
                );
            }

            const data = await response.json();

            if (requestVersion !== version) return;

            if (!Array.isArray(data.results)) {
                throw new Error("Некорректный ответ поиска");
            }

            for (const question of data.results) {
                const item = document.createElement("li");
                const link = document.createElement("a");

                link.className = "search-result-link";
                link.href = question.url;
                link.textContent = question.title;

                item.append(link);
                list.append(item);
            }

            status.textContent = data.results.length
                ? "Найденные вопросы:"
                : "Ничего не найдено.";
        } catch (error) {
            if (
                error.name === "AbortError" ||
                requestVersion !== version
            ) {
                return;
            }

            status.textContent =
                "Не удалось выполнить поиск. Попробуйте ещё раз.";

            console.error(error);
        } finally {
            if (controller === activeController) {
                controller = null;
            }
        }
    }

    function scheduleSearch(delay = 300) {
        closeSearch();

        const query = input.value.trim();

        if (query.length < 2) return;

        const requestVersion = version;

        timer = setTimeout(
            () => loadSuggestions(query, requestVersion),
            delay
        );
    }

    input.addEventListener("input", () => scheduleSearch());

    input.addEventListener("focus", () => scheduleSearch());

    form.addEventListener("submit", (event) => {
        event.preventDefault();
        scheduleSearch(0);
    });

    form.addEventListener("keydown", (event) => {
        if (event.key === "Escape") {
            event.preventDefault();
            input.focus();
            closeSearch();
        }
    });

    document.addEventListener("click", (event) => {
        if (!form.contains(event.target)) {
            closeSearch();
        }
    });

    form.addEventListener("focusout", (event) => {
        if (!form.contains(event.relatedTarget)) {
            closeSearch();
        }
    });
})();
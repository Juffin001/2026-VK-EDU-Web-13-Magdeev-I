(() => {
    const configElement = document.getElementById(
        "question-realtime-config"
    );

    if (!configElement) return;

    if (typeof window.Centrifuge !== "function") {
        console.error("Не удалось загрузить SDK Centrifugo.");
        return;
    }

    const config = JSON.parse(configElement.textContent);
    const pageNumber = Number(config.page_number);

    const root = document.getElementById("answers-root");
    const liveSection = document.getElementById("live-answers");
    const liveList = document.getElementById("live-answers-list");
    const countElement = document.getElementById("answers-count");
    const pagination = document.getElementById("pagination-container");

    if (!root || !liveSection || !liveList || !countElement || !pagination) {
        console.error("Не найдены элементы для обновления ответов.");
        return;
    }

    // Ответы, которые уже находятся на странице или обработаны.
    const seen = new Set(
        Array.from(root.querySelectorAll("[data-answer-id]"))
            .map((card) => card.dataset.answerId)
    );

    // Ответы, карточки которых уже ожидают загрузки.
    const pending = new Set();

    // Загружаем карточки последовательно.
    let queue = Promise.resolve();

    async function getToken() {
        const response = await fetch(config.token_url, {
            credentials: "same-origin",
            cache: "no-store",
            headers: {
                "Accept": "application/json",
            },
        });

        if (!response.ok) {
            throw new Error(
                `Не удалось получить токен: HTTP ${response.status}`
            );
        }

        const data = await response.json();

        if (typeof data.token !== "string" || !data.token) {
            throw new Error("Сервер не вернул токен подключения.");
        }

        return data.token;
    }

    async function insertAnswer(answerId) {
        if (document.getElementById(`answer-${answerId}`)) {
            seen.add(answerId);
            return;
        }

        const path = config.fragment_url_template.replace(
            "{answer_id}",
            answerId
        );

        const url = new URL(path, window.location.origin);
        url.searchParams.set("page", String(pageNumber));

        const response = await fetch(url, {
            credentials: "same-origin",
            cache: "no-store",
            headers: {
                "Accept": "application/json",
            },
        });

        if (response.status === 404) {
            seen.add(answerId);
            return;
        }

        if (!response.ok) {
            throw new Error(
                `Не удалось загрузить ответ: HTTP ${response.status}`
            );
        }

        const data = await response.json();

        if (
            String(data.answer_id) !== answerId ||
            Number(data.question_id) !== Number(config.question_id)
        ) {
            throw new Error("Сервер вернул карточку другого ответа.");
        }

        const template = document.createElement("template");
        template.innerHTML = data.html.trim();

        const card = template.content.firstElementChild;

        if (!card || card.dataset.answerId !== answerId) {
            throw new Error("Сервер вернул некорректную карточку.");
        }

        liveList.prepend(card);
        liveSection.hidden = false;

        document.getElementById("answers-empty")?.remove();

        countElement.textContent = String(data.total_count);
        pagination.innerHTML = data.pagination_html;

        seen.add(answerId);
    }

    const client = new window.Centrifuge(config.ws_url, {
        getToken: getToken,
    });

    const subscription = client.newSubscription(config.channel);

    subscription.on("publication", (context) => {
        const data = context.data;

        if (
            !data ||
            data.type !== "answer_created" ||
            Number(data.question_id) !== Number(config.question_id)
        ) {
            return;
        }

        const answerNumber = Number(data.answer_id);

        if (!Number.isSafeInteger(answerNumber) || answerNumber <= 0) {
            return;
        }

        const answerId = String(answerNumber);

        if (
            seen.has(answerId) ||
            pending.has(answerId) ||
            document.getElementById(`answer-${answerId}`)
        ) {
            return;
        }

        if (pageNumber !== 1) {
            seen.add(answerId);
            window.alert("Появился новый ответ на этот вопрос.");
            return;
        }

        pending.add(answerId);

        queue = queue
            .then(() => insertAnswer(answerId))
            .catch((error) => {
                console.error("Ошибка загрузки нового ответа:", error);
                window.alert(
                    "Не удалось загрузить новый ответ. Обновите страницу."
                );
            })
            .finally(() => {
                pending.delete(answerId);
            });
    });

    client.on("connected", () => {
        console.info("Centrifugo: соединение установлено.");
    });

    client.on("error", (context) => {
        console.error("Ошибка соединения Centrifugo:", context);
    });

    subscription.on("subscribed", () => {
        console.info("Подписка на канал:", config.channel);
    });

    subscription.on("error", (context) => {
        console.error("Ошибка подписки Centrifugo:", context);
    });

    subscription.subscribe();
    client.connect();
})();
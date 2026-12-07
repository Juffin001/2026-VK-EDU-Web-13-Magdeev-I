async function postAction(url, fields) {
    const token = document.querySelector(
        'input[name="csrfmiddlewaretoken"]'
    )?.value;

    const response = await fetch(url, {
        method: "POST",
        mode: "same-origin",
        credentials: "same-origin",
        headers: {
            "Accept": "application/json",
            "X-CSRFToken": token || "",
        },
        body: new URLSearchParams(fields),
    });

    const isJson = response.headers
        .get("Content-Type")
        ?.includes("application/json");

    const result = isJson ? await response.json() : null;

    if (!response.ok || !result) {
        throw new Error(
            result?.error ||
            "Не удалось выполнить действие. Обновите страницу и попробуйте снова."
        );
    }

    return result;
}


function showActionError(error) {
    window.alert(
        error instanceof TypeError
            ? "Не удалось связаться с сервером. Проверьте соединение."
            : error.message
    );
}


// Голосование за вопросы и ответы.
document.addEventListener("click", async (event) => {
    if (!(event.target instanceof Element)) return;

    const button = event.target.closest("button[data-vote]");

    if (!button || button.disabled) return;

    const group = button.closest("[data-vote-url]");

    if (!group || group.dataset.votePending === "1") return;

    event.preventDefault();

    const value = button.dataset.vote === group.dataset.myVote
        ? "0"
        : button.dataset.vote;

    group.dataset.votePending = "1";

    for (const item of group.querySelectorAll("button[data-vote]")) {
        item.disabled = true;
    }

    try {
        const result = await postAction(
            group.dataset.voteUrl,
            { value }
        );

        group.dataset.myVote = String(result.my_vote);
        group.querySelector("[data-rating]").textContent = result.rating;

        for (const item of group.querySelectorAll("button[data-vote]")) {
            item.setAttribute(
                "aria-pressed",
                String(item.dataset.vote === group.dataset.myVote)
            );
        }
    } catch (error) {
        showActionError(error);
    } finally {
        delete group.dataset.votePending;

        for (const item of group.querySelectorAll("button[data-vote]")) {
            item.disabled = false;
        }
    }
});


// Выбор правильного ответа.
document.addEventListener("click", async (event) => {
    if (!(event.target instanceof Element)) return;

    const control = event.target.closest("[data-select-correct]");

    if (!control || control.disabled) return;

    const root = control.closest("[data-correct-url]");
    const card = control.closest("[data-answer-id]");

    if (!root || !card) return;

    // Checkbox уже переключился при клике.
    // До ответа сервера возвращаем подтверждённое состояние.
    if (control.type === "checkbox") {
        control.checked = card.classList.contains(
            "answer-card-correct"
        );
    } else {
        event.preventDefault();
    }

    if (root.dataset.correctPending === "1") return;

    root.dataset.correctPending = "1";

    for (const item of root.querySelectorAll("[data-select-correct]")) {
        item.disabled = true;
    }

    try {
        const result = await postAction(
            root.dataset.correctUrl,
            { answer_id: card.dataset.answerId }
        );

        for (const answer of root.querySelectorAll("[data-answer-id]")) {
            const selected = answer.dataset.answerId === String(
                result.correct_answer_id
            );

            answer.classList.toggle(
                "answer-card-correct",
                selected
            );

            const label = answer.querySelector("[data-correct-label]");

            if (label) {
                label.hidden = !selected;
            }

            const picker = answer.querySelector("[data-select-correct]");

            if (picker?.type === "checkbox") {
                picker.checked = selected;
            } else if (picker) {
                picker.setAttribute("aria-pressed", String(selected));
            }
        }
    } catch (error) {
        showActionError(error);
    } finally {
        delete root.dataset.correctPending;

        for (const item of root.querySelectorAll("[data-select-correct]")) {
            item.disabled = false;
        }
    }
});
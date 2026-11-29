async function postAction(url, fields) {
    const token = document.querySelector('input[name="csrfmiddlewaretoken"]')?.value;
    const response = await fetch(url, {
        method: "POST",
        mode: "same-origin",
        headers: { "Accept": "application/json", "X-CSRFToken": token || "" },
        body: new URLSearchParams(fields),
    });
    const isJson = response.headers.get("Content-Type")?.includes("application/json");
    const result = isJson ? await response.json() : null;
    if (!response.ok || !result) {
        throw new Error(result?.error || "Не удалось выполнить действие. Обновите страницу и попробуйте снова.");
    }
    return result;
}

function showActionError(error) {
    window.alert(error instanceof TypeError ? "Не удалось связаться с сервером. Проверьте соединение." : error.message);
}

for (const group of document.querySelectorAll("[data-vote-url]")) {
    const buttons = group.querySelectorAll("button[data-vote]");
    group.addEventListener("click", async (event) => {
        const button = event.target.closest("button[data-vote]");
        if (!button || button.disabled) return;

        const value = button.dataset.vote === group.dataset.myVote ? "0" : button.dataset.vote;
        for (const item of buttons) item.disabled = true;
        try {
            const result = await postAction(group.dataset.voteUrl, { value });
            group.dataset.myVote = String(result.my_vote);
            group.querySelector("[data-rating]").textContent = result.rating;
            for (const item of buttons) {
                item.setAttribute("aria-pressed", String(item.dataset.vote === group.dataset.myVote));
            }
        } catch (error) {
            showActionError(error);
        } finally {
            for (const item of buttons) item.disabled = false;
        }
    });
}

for (const list of document.querySelectorAll("[data-correct-url]")) {
    const controls = list.querySelectorAll("[data-select-correct]");
    list.addEventListener("click", async (event) => {
        const control = event.target.closest("[data-select-correct]");
        if (!control || control.disabled) return;

        const card = control.closest("[data-answer-id]");
        // Браузер уже переключил checkbox. Показываем последнее подтверждённое состояние до ответа сервера.
        if (control.type === "checkbox") control.checked = card.classList.contains("answer-card-correct");
        for (const item of controls) item.disabled = true;
        try {
            const result = await postAction(list.dataset.correctUrl, { answer_id: card.dataset.answerId });
            for (const answer of list.querySelectorAll("[data-answer-id]")) {
                const selected = answer.dataset.answerId === String(result.correct_answer_id);
                answer.classList.toggle("answer-card-correct", selected);
                const label = answer.querySelector("[data-correct-label]");
                if (label) label.hidden = !selected;
                const picker = answer.querySelector("[data-select-correct]");
                if (picker?.type === "checkbox") picker.checked = selected;
                else if (picker) picker.setAttribute("aria-pressed", String(selected));
            }
        } catch (error) {
            showActionError(error);
        } finally {
            for (const item of controls) item.disabled = false;
        }
    });
}
